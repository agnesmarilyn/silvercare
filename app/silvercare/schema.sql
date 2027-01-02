-- SilverCare stage 2 schema for Azure SQL. Statements are separated by lines
-- that contain only GO, and each one is safe to run again.
-- All times are UTC. The website shows them in Singapore time.

IF OBJECT_ID('dbo.users', 'U') IS NULL
CREATE TABLE dbo.users (
    id              INT IDENTITY(1,1) PRIMARY KEY,
    username        NVARCHAR(50)  NOT NULL UNIQUE,
    display_name    NVARCHAR(100) NOT NULL,
    password_hash   NVARCHAR(255) NOT NULL,
    role            NVARCHAR(20)  NOT NULL
        CONSTRAINT ck_users_role CHECK (role IN ('Senior', 'Administrator')),
    failed_attempts INT           NOT NULL DEFAULT 0,
    locked_until    DATETIME2     NULL,
    is_demo         BIT           NOT NULL DEFAULT 0,
    created_at      DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME(),
    session_version INT           NOT NULL DEFAULT 1
);
GO

-- Add the session number to databases created before the account page. The website
-- copies it into the sign-in cookie; raising it signs out every other device.
IF COL_LENGTH('dbo.users', 'session_version') IS NULL
ALTER TABLE dbo.users ADD session_version INT NOT NULL DEFAULT 1;
GO

-- One-time password code that care centre staff give a senior who forgot their password.
-- Only a hash of the code is kept. It ends at the expiry time or after five wrong tries.
IF COL_LENGTH('dbo.users', 'reset_code_hash') IS NULL
ALTER TABLE dbo.users ADD reset_code_hash NVARCHAR(255) NULL;
GO

IF COL_LENGTH('dbo.users', 'reset_code_expires_at') IS NULL
ALTER TABLE dbo.users ADD reset_code_expires_at DATETIME2 NULL;
GO

IF COL_LENGTH('dbo.users', 'reset_code_tries') IS NULL
ALTER TABLE dbo.users ADD reset_code_tries INT NOT NULL DEFAULT 0;
GO

-- What a senior chooses to add about themselves. Everything is optional, and a
-- senior who has added nothing has no row. Phone numbers are eight digits.
IF OBJECT_ID('dbo.senior_details', 'U') IS NULL
CREATE TABLE dbo.senior_details (
    senior_id            INT PRIMARY KEY REFERENCES dbo.users (id),
    phone                NVARCHAR(8)   NULL,
    needs_wheelchair     BIT           NOT NULL DEFAULT 0,
    needs_walking        BIT           NOT NULL DEFAULT 0,
    needs_hearing        BIT           NOT NULL DEFAULT 0,
    needs_large_print    BIT           NOT NULL DEFAULT 0,
    contact_name         NVARCHAR(100) NULL,
    contact_relationship NVARCHAR(20)  NULL
        CONSTRAINT ck_senior_details_relationship CHECK (
            contact_relationship IN ('son', 'daughter', 'spouse', 'friend', 'other')
        ),
    contact_phone        NVARCHAR(8)   NULL
);
GO

IF OBJECT_ID('dbo.activities', 'U') IS NULL
CREATE TABLE dbo.activities (
    id         INT IDENTITY(1,1) PRIMARY KEY,
    title      NVARCHAR(100) NOT NULL,
    place      NVARCHAR(100) NOT NULL,
    starts_at  DATETIME2     NOT NULL,
    capacity   INT           NOT NULL
        CONSTRAINT ck_activities_capacity CHECK (capacity > 0),
    sort_order INT           NOT NULL DEFAULT 0,
    category   NVARCHAR(20)  NOT NULL DEFAULT 'social',
    getting_there NVARCHAR(200) NOT NULL DEFAULT '',
    step_free     BIT            NOT NULL DEFAULT 0,
    is_demo    BIT           NOT NULL DEFAULT 0,
    created_at DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

-- Add the sort_order column to databases created before the reorder feature.
IF COL_LENGTH('dbo.activities', 'sort_order') IS NULL
ALTER TABLE dbo.activities ADD sort_order INT NOT NULL DEFAULT 0;
GO

-- Add the category column to databases created before the activity categories.
IF COL_LENGTH('dbo.activities', 'category') IS NULL
ALTER TABLE dbo.activities ADD category NVARCHAR(20) NOT NULL DEFAULT 'social';
GO

-- Add the getting there and step-free columns to existing databases.
IF COL_LENGTH('dbo.activities', 'getting_there') IS NULL
ALTER TABLE dbo.activities ADD getting_there NVARCHAR(200) NOT NULL DEFAULT '';
GO

IF COL_LENGTH('dbo.activities', 'step_free') IS NULL
ALTER TABLE dbo.activities ADD step_free BIT NOT NULL DEFAULT 0;
GO

-- The unique key stops a senior booking the same activity twice.
IF OBJECT_ID('dbo.bookings', 'U') IS NULL
CREATE TABLE dbo.bookings (
    id          INT IDENTITY(1,1) PRIMARY KEY,
    senior_id   INT NOT NULL REFERENCES dbo.users (id),
    activity_id INT NOT NULL REFERENCES dbo.activities (id),
    status      NVARCHAR(20) NOT NULL
        CONSTRAINT ck_bookings_status CHECK (status IN ('Booked', 'Cancelled')),
    created_at  DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    CONSTRAINT uq_bookings_activity_senior UNIQUE (activity_id, senior_id)
);
GO

IF OBJECT_ID('dbo.care_requests', 'U') IS NULL
CREATE TABLE dbo.care_requests (
    id         INT IDENTITY(1,1) PRIMARY KEY,
    senior_id  INT NOT NULL REFERENCES dbo.users (id),
    type       NVARCHAR(30)   NOT NULL,
    message    NVARCHAR(1000) NOT NULL,
    status     NVARCHAR(20)   NOT NULL
        CONSTRAINT ck_care_requests_status CHECK (
            status IN ('Submitted', 'In progress', 'Completed', 'Declined', 'Cancelled')
        ),
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

IF OBJECT_ID('dbo.reminders', 'U') IS NULL
CREATE TABLE dbo.reminders (
    id        INT IDENTITY(1,1) PRIMARY KEY,
    senior_id INT NOT NULL REFERENCES dbo.users (id),
    title     NVARCHAR(100) NOT NULL,
    remind_at DATETIME2     NOT NULL,
    seen      BIT           NOT NULL DEFAULT 0
);
GO

IF OBJECT_ID('dbo.medicines', 'U') IS NULL
CREATE TABLE dbo.medicines (
    id           INT IDENTITY(1,1) PRIMARY KEY,
    senior_id    INT NOT NULL REFERENCES dbo.users (id),
    name         NVARCHAR(100) NOT NULL,
    instructions NVARCHAR(100) NOT NULL DEFAULT ''
);
GO

IF OBJECT_ID('dbo.audit_events', 'U') IS NULL
CREATE TABLE dbo.audit_events (
    id          INT IDENTITY(1,1) PRIMARY KEY,
    actor_id    INT NOT NULL REFERENCES dbo.users (id),
    action      NVARCHAR(50)  NOT NULL,
    record      NVARCHAR(100) NOT NULL,
    occurred_at DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

-- Whether a booked senior came. Empty until staff mark it; cleared if the booking is cancelled.
IF COL_LENGTH('dbo.bookings', 'attended') IS NULL
ALTER TABLE dbo.bookings ADD attended BIT NULL;
GO

-- Cancelling an event. cancelled_at is empty for an event that is on. The reason is one
-- of four fixed words, so no typed text is stored.
IF COL_LENGTH('dbo.activities', 'cancelled_at') IS NULL
ALTER TABLE dbo.activities ADD cancelled_at DATETIME2 NULL;
GO

IF COL_LENGTH('dbo.activities', 'cancel_reason') IS NULL
ALTER TABLE dbo.activities ADD cancel_reason NVARCHAR(20) NULL
    CONSTRAINT ck_activities_cancel_reason CHECK (
        cancel_reason IN ('room', 'weather', 'instructor', 'numbers')
    );
GO

-- In-app messages to a senior. Today the only kind is an event being cancelled. One message
-- for each senior, activity and kind. read_at is empty until the senior presses
-- "I've read this".
IF OBJECT_ID('dbo.messages', 'U') IS NULL
CREATE TABLE dbo.messages (
    id          INT IDENTITY(1,1) PRIMARY KEY,
    senior_id   INT NOT NULL REFERENCES dbo.users (id),
    activity_id INT NOT NULL REFERENCES dbo.activities (id),
    kind        NVARCHAR(20) NOT NULL
        CONSTRAINT ck_messages_kind CHECK (kind IN ('cancelled')),
    created_at  DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    read_at     DATETIME2 NULL,
    CONSTRAINT uq_messages_senior_activity_kind UNIQUE (senior_id, activity_id, kind)
);
GO

IF OBJECT_ID('dbo.caregivers', 'U') IS NULL
CREATE TABLE dbo.caregivers (
    id           INT IDENTITY(1,1) PRIMARY KEY,
    senior_id    INT NOT NULL REFERENCES dbo.users (id),
    name         NVARCHAR(100) NOT NULL,
    relationship NVARCHAR(20)  NOT NULL,
    phone        NVARCHAR(8)   NOT NULL DEFAULT '',
    photo        VARBINARY(MAX) NULL,
    photo_type   NVARCHAR(20)  NULL
);
GO

IF COL_LENGTH('dbo.medicines', 'kind') IS NULL
ALTER TABLE dbo.medicines ADD kind NVARCHAR(20) NOT NULL DEFAULT '';
