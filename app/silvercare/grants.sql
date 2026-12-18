-- What the website may do in the database. The administrator runs this file
-- (see docs/stage2-database-setup.md, section 6); the website never does.
-- Statements are separated by lines that contain only GO, and each one is safe
-- to run again. It creates a role and gives it only what the code uses today.
-- A new feature adds its own table here, in the same change as the feature.

IF DATABASE_PRINCIPAL_ID('silvercare_app') IS NULL
CREATE ROLE silvercare_app;
GO

-- Accounts: read them, add a row, and update only the lockout counters.
-- No delete, and no way to change a password, a role or the demo flag.
-- SQL Server cannot limit INSERT to some columns (only SELECT and UPDATE take a
-- column list), so INSERT is table-wide. The code adds only Seniors: the role is
-- fixed to 'Senior' in accounts.py and a test checks it.
GRANT SELECT ON dbo.users TO silvercare_app;
GO
GRANT INSERT ON dbo.users TO silvercare_app;
GO
GRANT UPDATE ON dbo.users (failed_attempts, locked_until) TO silvercare_app;
GO
DENY DELETE ON dbo.users TO silvercare_app;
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

-- Bookings: book (INSERT) and cancel (UPDATE the status column only). No DELETE: a
-- cancelled booking stays as a row, so the history is kept. A DENY beats any role.
GRANT INSERT ON dbo.bookings TO silvercare_app;
GO
GRANT UPDATE ON dbo.bookings (status) TO silvercare_app;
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

-- Admin screens: create, change and delete activities, and read the booking list.
GRANT INSERT ON dbo.activities TO silvercare_app;
GO
GRANT UPDATE ON dbo.activities (title, place, starts_at, capacity, sort_order, category, getting_there, step_free) TO silvercare_app;
GO
GRANT DELETE ON dbo.activities TO silvercare_app;
GO
