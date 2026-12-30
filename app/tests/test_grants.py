"""The database permissions the website gets (silvercare/grants.sql).

These tests read the file as text. They cannot prove what Azure SQL will do,
but they stop the file from drifting away from what the code needs, and from
quietly giving the website more than it should have.
"""

import re
from pathlib import Path

import pytest

from silvercare import db

PACKAGE = Path(__file__).parents[1] / "silvercare"
ROLE = "silvercare_app"
# Tables the website's code touches today. A new feature adds its own table here
# and in grants.sql in the same change.
TABLES_IN_USE = {"caregivers", "users", "audit_events", "activities", "bookings", "care_requests", "reminders", "senior_details", "messages", "medicines"}


@pytest.fixture(scope="module")
def statements():
    return db.grants_statements()


@pytest.fixture(scope="module")
def sql(statements):
    return "\n".join(statements)


def grants(statements):
    return [s for s in statements if re.match(r"(GRANT|DENY)\b", s, re.IGNORECASE)]


def test_the_file_splits_into_statements(statements):
    assert len(statements) >= 5


def test_the_role_is_created_only_if_missing(statements):
    first = statements[0]
    assert "DATABASE_PRINCIPAL_ID" in first and f"CREATE ROLE {ROLE}" in first


def test_every_grant_and_deny_is_for_the_website_role_only(statements):
    for statement in grants(statements):
        assert re.search(rf"\b(TO)\s+{ROLE}\s*;?\s*$", statement, re.IGNORECASE), statement


def test_nothing_is_granted_to_public_or_a_broad_role(sql):
    for word in ("db_owner", "db_datawriter", "db_datareader", "db_ddladmin", "PUBLIC", "WITH GRANT OPTION"):
        assert not re.search(word, sql, re.IGNORECASE), word


def test_the_file_adds_no_member_so_the_admin_chooses_who_joins(sql):
    assert not re.search(r"ADD\s+MEMBER", sql, re.IGNORECASE)


def test_only_tables_in_use_are_mentioned(statements):
    for statement in grants(statements):
        table = re.search(r"ON\s+(?:OBJECT::)?dbo\.(\w+)", statement, re.IGNORECASE)
        assert table and table.group(1) in TABLES_IN_USE, statement


def test_no_table_level_update_or_delete_is_granted(statements):
    for statement in grants(statements):
        if statement.upper().startswith("GRANT"):
            verbs = re.match(r"GRANT\s+(.*?)\s+ON\b", statement, re.IGNORECASE | re.DOTALL).group(1)
            if "DELETE" in verbs.upper():
                # Only activities (admin screen) and a senior's own medicines may be deleted.
                assert re.search(
                    r"ON\s+dbo\.(activities|medicines|caregivers)\s+TO\s+" + ROLE, statement, re.IGNORECASE
                ), statement
            if "UPDATE" in verbs.upper():
                # The column list follows the table name: ON dbo.users (a, b)
                assert re.search(r"ON\s+dbo\.\w+\s*\(", statement, re.IGNORECASE), statement


def test_audit_events_cannot_be_changed_or_deleted_by_the_website(sql):
    assert re.search(
        r"DENY\s+UPDATE,\s*DELETE\s+ON\s+dbo\.audit_events\s+TO\s+" + ROLE, sql, re.IGNORECASE
    )


def test_users_cannot_be_deleted_by_the_website(sql):
    assert re.search(r"DENY\s+DELETE\s+ON\s+dbo\.users\s+TO\s+" + ROLE, sql, re.IGNORECASE)


def test_users_can_only_have_the_lock_and_own_account_columns_updated(sql):
    updates = re.findall(r"GRANT\s+UPDATE\s+ON\s+dbo\.users\s*\(([^)]*)\)", sql, re.IGNORECASE)
    assert len(updates) == 1
    assert {c.strip() for c in updates[0].split(",")} == {
        "failed_attempts",
        "locked_until",
        "display_name",
        "password_hash",
        "session_version",
        "reset_code_hash",
        "reset_code_expires_at",
        "reset_code_tries",
    }


def test_role_username_and_demo_flag_are_never_updatable(sql):
    columns = re.search(r"GRANT\s+UPDATE\s+ON\s+dbo\.users\s*\(([^)]*)\)", sql, re.IGNORECASE).group(1)
    assert not {"role", "username", "is_demo"} & {c.strip() for c in columns.split(",")}


def test_senior_details_can_be_read_added_and_changed_but_never_deleted(sql):
    for verb in ("SELECT", "INSERT"):
        assert re.search(rf"GRANT\s+{verb}\s+ON\s+dbo\.senior_details\s+TO\s+{ROLE}", sql, re.IGNORECASE)
    updates = re.findall(r"GRANT\s+UPDATE\s+ON\s+dbo\.senior_details\s*\(([^)]*)\)", sql, re.IGNORECASE)
    assert [{c.strip() for c in u.split(",")} for u in updates] == [
        {
            "phone",
            "needs_wheelchair",
            "needs_walking",
            "needs_hearing",
            "needs_large_print",
            "contact_name",
            "contact_relationship",
            "contact_phone",
        }
    ]
    assert re.search(rf"DENY\s+DELETE\s+ON\s+dbo\.senior_details\s+TO\s+{ROLE}", sql, re.IGNORECASE)


# --- the grants match what the code actually does --------------------------------------------

CODE_SQL = (PACKAGE / "accounts.py").read_text(encoding="utf-8")
ACTIVITY_SQL = (PACKAGE / "activities.py").read_text(encoding="utf-8")
BOOKING_SQL = (PACKAGE / "bookings.py").read_text(encoding="utf-8")
CARE_SQL = (PACKAGE / "care.py").read_text(encoding="utf-8")


def test_the_code_touches_only_the_tables_that_are_granted():
    tables = set(re.findall(r"(?:FROM|INTO|UPDATE)\s+(\w+)", CODE_SQL))
    tables -= {"the", "a", "one"}  # words in comments and docstrings
    assert tables <= TABLES_IN_USE, tables


def test_the_activities_code_reads_only_tables_that_are_granted_for_reading(sql):
    tables = set(re.findall(r"(?:FROM|JOIN)\s+(\w+)", ACTIVITY_SQL))
    tables -= {"the", "a", "one"}
    assert tables == {"activities", "bookings"}, tables
    for table in tables:
        assert re.search(rf"GRANT\s+SELECT\s+ON\s+dbo\.{table}\s+TO\s+{ROLE}", sql, re.IGNORECASE)
    assert not re.search(r"\b(INSERT INTO|UPDATE \w+ SET|DELETE FROM)\b", ACTIVITY_SQL)


def test_every_update_in_the_code_stays_inside_the_granted_columns(sql):
    granted = {
        c.strip()
        for c in re.search(r"GRANT\s+UPDATE\s+ON\s+dbo\.users\s*\(([^)]*)\)", sql, re.IGNORECASE)
        .group(1)
        .split(",")
    }
    for assignments in re.findall(r"UPDATE users SET (.*?)(?:OUTPUT|WHERE)", CODE_SQL, re.DOTALL):
        columns = set(re.findall(r"(\w+)\s*=", assignments))
        assert columns <= granted, columns


def test_every_update_the_website_runs_is_on_granted_columns(sql):
    # UPDATE is granted column by column, so a column the code starts to change must
    # be added to grants.sql in the same change, or the live site gets "permission
    # denied". PR 87 added category to the activity update but not to the grant.
    granted = {}
    for table, columns in re.findall(r"GRANT\s+UPDATE\s+ON\s+dbo\.(\w+)\s*\(([^)]*)\)", sql, re.IGNORECASE):
        granted.setdefault(table, set()).update(c.strip() for c in columns.split(","))
    found = 0
    for path in sorted(PACKAGE.glob("*.py")):
        code = path.read_text(encoding="utf-8")
        for table, assignments in re.findall(r"UPDATE (\w+) SET (.*?)\bWHERE\b", code, re.DOTALL):
            columns = set(re.findall(r"(\w+)\s*=", assignments))
            assert columns <= granted.get(table, set()), (path.name, table, columns - granted.get(table, set()))
            found += 1
    assert found >= 8  # the website's updates: users, activities, bookings, care requests, reminders


def test_insert_and_delete_never_have_a_column_list(statements):
    # SQL Server rejects a column list on INSERT or DELETE (only SELECT, UPDATE and
    # REFERENCES take one). Azure SQL refused the first version of this file.
    for statement in grants(statements):
        verbs = re.match(r"(?:GRANT|DENY)\s+(.*?)\s+ON\b", statement, re.IGNORECASE | re.DOTALL).group(1)
        if re.search(r"INSERT|DELETE", verbs, re.IGNORECASE):
            assert not re.search(r"ON\s+dbo\.\w+\s*\(", statement, re.IGNORECASE), statement


def test_users_can_be_inserted_by_the_website(sql):
    assert re.search(r"GRANT\s+INSERT\s+ON\s+dbo\.users\s+TO\s+" + ROLE, sql, re.IGNORECASE)


def test_the_code_only_ever_inserts_a_senior():
    # INSERT is table-wide, so the role must stay fixed in the code, never a parameter.
    insert = re.search(r"INSERT INTO users \(([^)]*)\).*?VALUES \(([^)]*)\)", CODE_SQL, re.DOTALL)
    columns = [c.strip() for c in insert.group(1).split(",")]
    values = [v.strip() for v in insert.group(2).split(",")]
    assert values[columns.index("role")] == "'Senior'"
    assert "is_demo" not in insert.group(1)


def test_the_code_reads_users_and_audit_events_and_adds_audit_rows(sql):
    assert re.search(r"GRANT\s+SELECT\s+ON\s+dbo\.users\s+TO\s+" + ROLE, sql, re.IGNORECASE)
    assert re.search(r"GRANT\s+SELECT,\s*INSERT\s+ON\s+dbo\.audit_events\s+TO\s+" + ROLE, sql, re.IGNORECASE)


# --- applying the file ---------------------------------------------------------------------------


class Cursor:
    def __init__(self):
        self.executed = []

    def execute(self, statement):
        self.executed.append(statement)


class Connection:
    def __init__(self):
        self.cursor_ = Cursor()
        self.commits = 0

    def cursor(self):
        return self.cursor_

    def commit(self):
        self.commits += 1


def test_apply_grants_runs_every_statement_then_commits():
    connection = Connection()
    db.apply_grants(connection)
    assert connection.cursor_.executed == db.grants_statements()
    assert connection.commits == 1


def test_bookings_can_be_added_and_only_the_status_changed_but_never_deleted(sql):
    assert re.search(r"GRANT\s+INSERT\s+ON\s+dbo\.bookings\s+TO\s+" + ROLE, sql, re.IGNORECASE)
    updates = re.findall(r"GRANT\s+UPDATE\s+ON\s+dbo\.bookings\s*\(([^)]*)\)", sql, re.IGNORECASE)
    assert [{c.strip() for c in u.split(",")} for u in updates] == [{"status", "attended"}]
    assert re.search(r"DENY\s+DELETE\s+ON\s+dbo\.bookings\s+TO\s+" + ROLE, sql, re.IGNORECASE)


def test_the_booking_code_stays_inside_what_is_granted():
    assert not re.search(r"DELETE\s+FROM", BOOKING_SQL, re.IGNORECASE)
    tables = set(re.findall(r"(?:FROM|JOIN|INTO|UPDATE)\s+(\w+)", BOOKING_SQL))
    tables -= {"the", "a", "one"}  # words in comments and docstrings
    assert tables == {"activities", "bookings"}, tables
    for statement in re.findall(r'UPDATE bookings SET ([^"]*)', BOOKING_SQL):
        assignments = statement.split("WHERE")[0]
        assert set(re.findall(r"(\w+)\s*=", assignments)) <= {"status", "attended"}
    # Reading activities with a lock hint needs only SELECT; the code never changes an activity.
    assert not re.search(r"UPDATE\s+activities|INSERT\s+INTO\s+activities", BOOKING_SQL, re.IGNORECASE)


def test_care_requests_can_be_read_added_and_only_status_and_updated_at_changed_never_deleted(sql):
    for verb in ("SELECT", "INSERT"):
        assert re.search(rf"GRANT\s+{verb}\s+ON\s+dbo\.care_requests\s+TO\s+" + ROLE, sql, re.IGNORECASE)
    updates = re.findall(r"GRANT\s+UPDATE\s+ON\s+dbo\.care_requests\s*\(([^)]*)\)", sql, re.IGNORECASE)
    assert [{c.strip() for c in u.split(",")} for u in updates] == [{"status", "updated_at"}]
    assert re.search(r"DENY\s+DELETE\s+ON\s+dbo\.care_requests\s+TO\s+" + ROLE, sql, re.IGNORECASE)


def test_the_care_code_stays_inside_what_is_granted():
    assert not re.search(r"DELETE\s+FROM", CARE_SQL, re.IGNORECASE)
    tables = set(re.findall(r"(?:FROM|JOIN|INTO|UPDATE)\s+(\w+)", CARE_SQL))
    tables -= {"the", "a", "one"}  # words in comments and docstrings
    assert tables == {"care_requests"}, tables
    for statement in re.findall(r'UPDATE care_requests SET ([^"]*)', CARE_SQL):
        assignments = statement.split("WHERE")[0]
        assert set(re.findall(r"(\w+)\s*=", assignments)) == {"status", "updated_at"}


def test_the_code_only_ever_inserts_a_submitted_care_request():
    # INSERT is table-wide, so the status must stay fixed in the code, never a parameter.
    insert = re.search(r"INSERT INTO care_requests \(([^)]*)\).*?SELECT ([^W]*?)WHERE", CARE_SQL, re.DOTALL)
    columns = [c.strip() for c in insert.group(1).split(",")]
    values = [v.replace('"', "").strip() for v in insert.group(2).split(",")]
    assert dict(zip(columns, values, strict=True))["status"] == "'Submitted'"


def test_the_details_code_stays_inside_what_is_granted():
    code = (PACKAGE / "details.py").read_text(encoding="utf-8")
    assert set(re.findall(r"(?:FROM|INTO|UPDATE)\s+(\w+)", code)) == {"users", "senior_details"}
    assert not re.search(r"DELETE\s+FROM", code)


def test_name_password_and_session_number_change_only_for_a_senior():
    # The database cannot limit these columns to some rows, so every statement must.
    found = []
    for path in sorted(PACKAGE.glob("*.py")):
        code = path.read_text(encoding="utf-8")
        for statement in re.findall(r"UPDATE users SET .*?\bWHERE\b[^)]*", code, re.DOTALL):
            if re.search(r"(display_name|password_hash|session_version)\s*=", statement):
                assert "role = 'Senior'" in statement, (path.name, statement)
                found.append(path.name)
    # A new statement, or one this search no longer sees, must be looked at by hand.
    assert found == ["accounts.py", "accounts.py", "details.py"]  # change_password, use_reset_code


# --- cancelling an event and messages --------------------------------------------------------------


def test_activities_can_also_have_the_two_cancel_columns_updated(sql):
    updates = re.findall(r"GRANT\s+UPDATE\s+ON\s+dbo\.activities\s*\(([^)]*)\)", sql, re.IGNORECASE)
    assert len(updates) == 1
    assert {"cancelled_at", "cancel_reason"} <= {c.strip() for c in updates[0].split(",")}


def test_messages_can_be_read_and_added_and_only_the_read_time_changed_never_deleted(sql):
    for verb in ("SELECT", "INSERT"):
        assert re.search(rf"GRANT\s+{verb}\s+ON\s+dbo\.messages\s+TO\s+{ROLE}", sql, re.IGNORECASE)
    updates = re.findall(r"GRANT\s+UPDATE\s+ON\s+dbo\.messages\s*\(([^)]*)\)", sql, re.IGNORECASE)
    assert [{c.strip() for c in u.split(",")} for u in updates] == [{"read_at"}]
    assert re.search(rf"DENY\s+DELETE\s+ON\s+dbo\.messages\s+TO\s+{ROLE}", sql, re.IGNORECASE)
