-- What the website may do in the database. The administrator runs this file
-- (see docs/stage2-database-setup.md, section 6); the website never does.
-- Statements are separated by lines that contain only GO, and each one is safe
-- to run again. It creates a role and gives it only what the code uses today.
-- A new feature adds its own table here, in the same change as the feature.

IF DATABASE_PRINCIPAL_ID('silvercare_app') IS NULL
CREATE ROLE silvercare_app;
GO

-- Accounts: read them, add a row, and update the lockout counters, the name, the
-- password, the session number and the one-time code columns. No delete, and no way to change a username, a role
-- or the demo flag. The database cannot limit a column to some rows, so the code
-- does: names, passwords and session numbers change only where the role is Senior,
-- and a test checks it.
-- SQL Server cannot limit INSERT to some columns (only SELECT and UPDATE take a
-- column list), so INSERT is table-wide. The code adds only Seniors: the role is
-- fixed to 'Senior' in accounts.py and a test checks it.
GRANT SELECT ON dbo.users TO silvercare_app;
GO
GRANT INSERT ON dbo.users TO silvercare_app;
GO
GRANT UPDATE ON dbo.users (failed_attempts, locked_until, display_name, password_hash, session_version, reset_code_hash, reset_code_expires_at, reset_code_tries) TO silvercare_app;
GO
DENY DELETE ON dbo.users TO silvercare_app;
GO

-- A senior's own contact details: read, add and change. No delete: clearing a field
-- empties it.
GRANT SELECT ON dbo.senior_details TO silvercare_app;
GO
GRANT INSERT ON dbo.senior_details TO silvercare_app;
GO
GRANT UPDATE ON dbo.senior_details (phone, needs_wheelchair, needs_walking, needs_hearing, needs_large_print, contact_name, contact_relationship, contact_phone) TO silvercare_app;
GO
DENY DELETE ON dbo.senior_details TO silvercare_app;
GO

-- Audit trail: read it and add to it, never change or remove a row. The DENY
-- wins over any other role the website is still in, so it protects the trail
-- even before the old broad roles are removed.
GRANT SELECT, INSERT ON dbo.audit_events TO silvercare_app;
GO
DENY UPDATE, DELETE ON dbo.audit_events TO silvercare_app;
GO

-- Activities page: read the activities and count the bookings against them.
-- Reading only; booking and the admin screens add their own grants later.
GRANT SELECT ON dbo.activities TO silvercare_app;
GO
GRANT SELECT ON dbo.bookings TO silvercare_app;
GO

-- Bookings: book (INSERT), cancel (UPDATE status) and mark whether the senior came (attended). No DELETE: a
-- cancelled booking stays as a row, so the history is kept. A DENY beats any role.
GRANT INSERT ON dbo.bookings TO silvercare_app;
GO
GRANT UPDATE ON dbo.bookings (status, attended) TO silvercare_app;
GO
DENY DELETE ON dbo.bookings TO silvercare_app;
GO

-- Care requests: add one (INSERT cannot take a column list; the code fixes the status
-- to 'Submitted'), read your own, and cancel (UPDATE status and updated_at only).
-- No DELETE: a cancelled request stays as a row. A DENY beats any role.
GRANT SELECT ON dbo.care_requests TO silvercare_app;
GO
GRANT INSERT ON dbo.care_requests TO silvercare_app;
GO
GRANT UPDATE ON dbo.care_requests (status, updated_at) TO silvercare_app;
GO
DENY DELETE ON dbo.care_requests TO silvercare_app;
GO

-- Reminders: read them and mark one as seen. No delete: a reminder stays as a row.
GRANT SELECT ON dbo.reminders TO silvercare_app;
GO
GRANT UPDATE ON dbo.reminders (seen) TO silvercare_app;
GO
DENY DELETE ON dbo.reminders TO silvercare_app;
GO

-- Medicines: a senior reads, adds and removes their own.
GRANT SELECT ON dbo.medicines TO silvercare_app;
GO
GRANT INSERT ON dbo.medicines TO silvercare_app;
GO
GRANT DELETE ON dbo.medicines TO silvercare_app;
GO

-- Admin screens: create, change and delete activities, and read the booking list.
GRANT INSERT ON dbo.activities TO silvercare_app;
GO
GRANT UPDATE ON dbo.activities (title, place, starts_at, capacity, sort_order, category, getting_there, step_free, cancelled_at, cancel_reason) TO silvercare_app;
GO
GRANT DELETE ON dbo.activities TO silvercare_app;
GO

-- Messages: read them, add one (the code adds one for each senior booked on an event it
-- cancels), and set only the read time. No delete: a message stays as a row.
GRANT SELECT ON dbo.messages TO silvercare_app;
GO
GRANT INSERT ON dbo.messages TO silvercare_app;
GO
GRANT UPDATE ON dbo.messages (read_at) TO silvercare_app;
GO
DENY DELETE ON dbo.messages TO silvercare_app;
GO

-- Caregivers: a senior reads, adds, changes and removes their own.
GRANT SELECT ON dbo.caregivers TO silvercare_app;
GO
GRANT INSERT ON dbo.caregivers TO silvercare_app;
GO
GRANT UPDATE ON dbo.caregivers (name, relationship, phone, photo, photo_type) TO silvercare_app;
GO
GRANT DELETE ON dbo.caregivers TO silvercare_app;
GO
