import sqlite3
import sys
import types
from collections import Counter
from datetime import date, datetime

import pytest

import seed_demo
from silvercare import db
from silvercare.demo_data import (
    ALMOST_FULL_ACTIVITY,
    FULL_ACTIVITY,
    build_demo_data,
)
from silvercare.details import NEEDS, contact_problem, read_phone

TODAY = date(2026, 12, 15)
GOOD_ENV = {
    "SILVERCARE_SQL_SERVER": "silvercare-demo.database.windows.net",
    "SILVERCARE_SQL_DATABASE": "silvercare",
}


# --- connection settings and wake-up retry ---------------------------------


def test_connection_string_is_encrypted_and_has_no_password():
    text = db.connection_string(GOOD_ENV)
    assert "Encrypt=yes" in text
    assert "TrustServerCertificate=no" in text
    assert "Authentication=ActiveDirectoryMSI" in text
    assert "Password" not in text and "UID" not in text


@pytest.mark.parametrize(
    "change",
    [
        {"SILVERCARE_SQL_SERVER": "evil.example.com"},
        {"SILVERCARE_SQL_SERVER": "a.database.windows.net;Encrypt=no"},
        {"SILVERCARE_SQL_SERVER": ""},
        {"SILVERCARE_SQL_DATABASE": "db;Authentication=SqlPassword"},
        {"SILVERCARE_SQL_AUTH": "SqlPassword"},
    ],
)
def test_bad_settings_are_refused(change):
    with pytest.raises(db.ConfigError):
        db.connection_string({**GOOD_ENV, **change})


def test_connect_waits_for_a_paused_database_then_succeeds():
    calls, sleeps = [], []

    def open_connection(_conn_str):
        calls.append(1)
        if len(calls) < 3:
            raise RuntimeError("Database is not currently available (40613)")
        return "connected"

    result = db.connect(GOOD_ENV, open_connection, attempts=5, delay_seconds=7, sleep=sleeps.append)
    assert result == "connected"
    assert sleeps == [7, 7]


def test_connect_gives_up_after_the_last_attempt():
    def open_connection(_conn_str):
        raise RuntimeError("error 40613")

    with pytest.raises(db.DatabaseUnavailable, match="40613"):
        db.connect(GOOD_ENV, open_connection, attempts=3, sleep=lambda _s: None)


# The real driver's message has no error number, only these words.
REAL_PAUSED_MESSAGE = (
    "Driver Error: General error; DDBC Error: [Microsoft][SQL Server]Database "
    "'silvercare' on server 'sql-silvercare-6u6bnx.database.windows.net' is not "
    "currently available.  Please retry the connection later."
)


def test_connect_recognises_the_real_paused_message_with_no_number():
    calls = []

    def open_connection(_conn_str):
        calls.append(1)
        if len(calls) < 2:
            raise RuntimeError(REAL_PAUSED_MESSAGE)
        return "connected"

    result = db.connect(GOOD_ENV, open_connection, attempts=3, sleep=lambda _s: None)
    assert result == "connected"
    assert len(calls) == 2


def test_giving_up_on_the_real_message_raises_database_unavailable():
    def open_connection(_conn_str):
        raise RuntimeError(REAL_PAUSED_MESSAGE)

    with pytest.raises(db.DatabaseUnavailable, match="not currently available"):
        db.connect(GOOD_ENV, open_connection, attempts=2, sleep=lambda _s: None)


# What the driver says when our own short login timeout expires on a paused database.
REAL_TIMEOUT_MESSAGE = (
    "Driver Error: Client unable to establish connection; "
    "DDBC Error: [Microsoft]TCP Provider: Timeout error [258]. "
)


def test_a_login_timeout_counts_as_the_database_waking_up():
    calls = []

    def open_connection(_conn_str):
        calls.append(1)
        if len(calls) < 2:
            raise RuntimeError(REAL_TIMEOUT_MESSAGE)
        return "connected"

    result = db.connect(GOOD_ENV, open_connection, attempts=3, sleep=lambda _s: None)
    assert result == "connected"
    assert len(calls) == 2


def test_giving_up_after_login_timeouts_raises_database_unavailable():
    def open_connection(_conn_str):
        raise RuntimeError(REAL_TIMEOUT_MESSAGE)

    with pytest.raises(db.DatabaseUnavailable, match="Timeout error"):
        db.connect(GOOD_ENV, open_connection, attempts=2, sleep=lambda _s: None)


def test_connect_does_not_retry_other_errors():
    calls = []

    def open_connection(_conn_str):
        calls.append(1)
        raise RuntimeError("Login failed for user")

    with pytest.raises(RuntimeError, match="Login failed"):
        db.connect(GOOD_ENV, open_connection, sleep=lambda _s: None)
    assert len(calls) == 1


def test_schema_has_the_tables_and_runs_again_safely():
    statements = db.schema_statements()
    assert len(statements) == 22
    for table in (
        "users",
        "senior_details",
        "activities",
        "bookings",
        "care_requests",
        "reminders",
        "audit_events",
        "medicines",
    ):
        assert any(f"dbo.{table} (" in s and "IF OBJECT_ID" in s for s in statements), table
    assert "uq_bookings_activity_senior" in "\n".join(statements)
    assert any("dbo.messages (" in s and "IF OBJECT_ID" in s for s in statements)
    assert "uq_messages_senior_activity_kind" in "\n".join(statements)
    assert any("COL_LENGTH('dbo.activities', 'cancelled_at')" in s for s in statements)
    assert any("COL_LENGTH('dbo.activities', 'cancel_reason')" in s for s in statements)
    assert any("sort_order" in s for s in statements)
    assert any("COL_LENGTH('dbo.activities', 'category')" in s for s in statements)
    assert any("COL_LENGTH('dbo.activities', 'getting_there')" in s for s in statements)
    assert any("COL_LENGTH('dbo.activities', 'step_free')" in s for s in statements)
    assert any("COL_LENGTH('dbo.users', 'session_version')" in s and "DEFAULT 1" in s for s in statements)


# --- the demo data ----------------------------------------------------------


@pytest.fixture
def data():
    return build_demo_data(TODAY)


def test_demo_data_is_the_same_every_time():
    assert build_demo_data(TODAY) == build_demo_data(TODAY)


def test_demo_data_row_counts(data):
    assert len(data["users"]) == 9
    assert [u["role"] for u in data["users"]].count("Administrator") == 1
    assert len(data["activities"]) == 10
    assert 20 <= len(data["bookings"]) <= 40
    assert len(data["care_requests"]) == 10
    assert 15 <= len(data["reminders"]) <= 30
    assert len(data["audit_events"]) == 15


def test_demo_data_has_no_duplicates_and_stays_within_capacity(data):
    pairs = Counter((b["username"], b["title"]) for b in data["bookings"])
    assert max(pairs.values()) == 1
    capacity = {a["title"]: a["capacity"] for a in data["activities"]}
    booked = Counter(b["title"] for b in data["bookings"] if b["status"] == "Booked")
    assert all(booked[title] <= capacity[title] for title in capacity)
    assert booked[FULL_ACTIVITY] == capacity[FULL_ACTIVITY]
    assert booked[ALMOST_FULL_ACTIVITY] == capacity[ALMOST_FULL_ACTIVITY] - 1
    reminder_keys = Counter((r["username"], r["title"]) for r in data["reminders"])
    assert max(reminder_keys.values()) == 1


def test_demo_data_covers_every_care_request_status(data):
    statuses = {r["status"] for r in data["care_requests"]}
    assert statuses == {"Submitted", "In progress", "Completed", "Declined", "Cancelled"}


def test_demo_activities_are_all_in_the_future(data):
    midnight = datetime(TODAY.year, TODAY.month, TODAY.day)
    assert all(a["starts_at"] > midnight for a in data["activities"])


def test_demo_details_follow_the_sites_own_rules(data):
    seniors = {u["username"] for u in data["users"] if u["role"] == "Senior"}
    numbers = []
    for row in data["senior_details"]:
        assert row["username"] in seniors
        assert row["needs"] <= set(NEEDS)
        assert read_phone(row["phone"]) == row["phone"]
        contact = (row["contact_name"], row["contact_relationship"], row["contact_phone"])
        assert all(contact) and contact_problem(*contact) is None
        numbers += [row["phone"], row["contact_phone"]]
    assert sorted(numbers) == [f"3000000{n}" for n in range(1, 9)]


def test_demo_data_holds_no_passwords(data):
    assert not any("password" in key for rows in data.values() for row in rows for key in row)


# --- the seed script, checked on an in-memory SQLite copy -------------------
# SQLite stands in for Azure SQL here, so this proves the seed's logic (adds,
# updates, repeats, reset) but not that Azure SQL accepts it.

SQLITE_SCHEMA = """
CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT UNIQUE, display_name TEXT,
    password_hash TEXT, role TEXT, failed_attempts INT DEFAULT 0, locked_until TEXT,
    is_demo INT DEFAULT 0, session_version INT DEFAULT 1);
CREATE TABLE senior_details (senior_id INTEGER PRIMARY KEY, phone TEXT, needs_wheelchair INT,
    needs_walking INT, needs_hearing INT, needs_large_print INT, contact_name TEXT,
    contact_relationship TEXT, contact_phone TEXT);
CREATE TABLE activities (id INTEGER PRIMARY KEY, title TEXT, place TEXT, starts_at TEXT,
    capacity INT, category TEXT DEFAULT 'social', getting_there TEXT DEFAULT '',
    step_free INT DEFAULT 0, is_demo INT DEFAULT 0, cancelled_at TEXT, cancel_reason TEXT);
CREATE TABLE bookings (id INTEGER PRIMARY KEY, senior_id INT, activity_id INT, status TEXT,
    UNIQUE (activity_id, senior_id));
CREATE TABLE messages (id INTEGER PRIMARY KEY, senior_id INT, activity_id INT, kind TEXT,
    created_at TEXT, read_at TEXT);
CREATE TABLE care_requests (id INTEGER PRIMARY KEY, senior_id INT, type TEXT, message TEXT,
    status TEXT);
CREATE TABLE reminders (id INTEGER PRIMARY KEY, senior_id INT, title TEXT, remind_at TEXT,
    seen INT);
CREATE TABLE audit_events (id INTEGER PRIMARY KEY, actor_id INT, action TEXT, record TEXT,
    occurred_at TEXT);
"""
TABLES = (
    "users",
    "senior_details",
    "activities",
    "bookings",
    "messages",
    "care_requests",
    "reminders",
    "audit_events",
)


@pytest.fixture
def cursor():
    sqlite3.register_adapter(datetime, lambda value: value.isoformat(sep=" "))
    conn = sqlite3.connect(":memory:")
    conn.executescript(SQLITE_SCHEMA)
    yield conn.cursor()
    conn.close()


def counts(cursor):
    result = {}
    for table in TABLES:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        result[table] = cursor.fetchone()[0]
    return result


def hashes_for(data):
    return {user["username"]: f"hash-of-{user['username']}" for user in data["users"]}


def test_seed_fills_every_table(cursor, data):
    seed_demo.seed(cursor, data, hashes_for(data))
    found = counts(cursor)
    assert found["users"] == 9
    assert found["senior_details"] == 4
    assert found["activities"] == 10
    assert found["bookings"] == len(data["bookings"])
    assert found["care_requests"] == 10
    assert found["reminders"] == len(data["reminders"])
    assert found["audit_events"] == 15


def test_seed_puts_each_activity_value_in_its_own_column(cursor, data):
    # The INSERT once listed title before getting_there but passed it last, so every
    # demo activity got its bus directions as its title.
    seed_demo.seed(cursor, data, hashes_for(data))
    cursor.execute("SELECT title, place, getting_there, step_free FROM activities")
    stored = {row[0]: row[1:] for row in cursor.fetchall()}
    for activity in data["activities"]:
        place, getting_there, step_free = stored[activity["title"]]
        assert place == activity["place"]
        assert getting_there == activity["getting_there"]
        assert bool(step_free) == activity["step_free"]


def test_seeding_twice_adds_nothing(cursor, data):
    seed_demo.seed(cursor, data, hashes_for(data))
    first = counts(cursor)
    seed_demo.seed(cursor, data, hashes_for(data))
    assert counts(cursor) == first


def test_seeding_again_refreshes_the_password_hash_and_clears_a_lockout(cursor, data):
    seed_demo.seed(cursor, data, hashes_for(data))
    cursor.execute("UPDATE users SET failed_attempts = 5, locked_until = 'later'")
    changed = {name: "new-hash" for name in hashes_for(data)}
    seed_demo.seed(cursor, data, changed)
    cursor.execute("SELECT DISTINCT password_hash, failed_attempts FROM users")
    assert cursor.fetchall() == [("new-hash", 0)]


def test_seed_puts_each_detail_in_its_own_column(cursor, data):
    seed_demo.seed(cursor, data, hashes_for(data))
    cursor.execute(
        "SELECT d.phone, d.needs_wheelchair, d.needs_walking, d.needs_hearing, "
        "d.needs_large_print, d.contact_name, d.contact_relationship, d.contact_phone "
        "FROM senior_details d JOIN users u ON u.id = d.senior_id WHERE u.username = 'mei.lim'"
    )
    assert cursor.fetchall() == [("30000001", 0, 1, 0, 1, "Daniel Lim", "son", "30000002")]


def test_seeding_again_restores_the_demo_details(cursor, data):
    seed_demo.seed(cursor, data, hashes_for(data))
    cursor.execute("UPDATE senior_details SET phone = '99999999'")
    cursor.execute(
        "INSERT INTO senior_details (senior_id, phone) "
        "SELECT id, '99999999' FROM users WHERE username = 'sofia.tan'"
    )
    seed_demo.seed(cursor, data, hashes_for(data))
    cursor.execute("SELECT phone FROM senior_details ORDER BY phone")
    assert [row[0] for row in cursor.fetchall()] == ["30000001", "30000003", "30000005", "30000007"]


def test_seeding_again_leaves_a_real_seniors_details_alone(cursor, data):
    cursor.execute(
        "INSERT INTO users (id, username, display_name, password_hash, role, is_demo) "
        "VALUES (500, 'real.user', 'Real', 'x', 'Senior', 0)"
    )
    cursor.execute("INSERT INTO senior_details (senior_id, phone) VALUES (500, '80000001')")
    seed_demo.seed(cursor, data, hashes_for(data))
    seed_demo.reset_demo_rows(cursor)
    cursor.execute("SELECT senior_id, phone FROM senior_details")
    assert cursor.fetchall() == [(500, "80000001")]


def _cancel_a_demo_event_and_tell_someone(cursor):
    cursor.execute("SELECT id FROM activities ORDER BY id LIMIT 1")
    activity = cursor.fetchone()[0]
    cursor.execute("SELECT id FROM users WHERE is_demo = 1 AND role = 'Senior' ORDER BY id LIMIT 1")
    senior = cursor.fetchone()[0]
    cursor.execute(
        "UPDATE activities SET cancelled_at = '2026-12-15 01:00:00', cancel_reason = 'weather' WHERE id = ?",
        (activity,),
    )
    cursor.execute(
        "INSERT INTO messages (senior_id, activity_id, kind, created_at) VALUES (?, ?, 'cancelled', '2026-12-15')",
        (senior, activity),
    )
    return activity


def test_seeding_again_reopens_a_cancelled_demo_event_and_removes_its_messages(cursor, data):
    seed_demo.seed(cursor, data, hashes_for(data))
    activity = _cancel_a_demo_event_and_tell_someone(cursor)
    seed_demo.seed(cursor, data, hashes_for(data))
    cursor.execute("SELECT cancelled_at, cancel_reason FROM activities WHERE id = ?", (activity,))
    assert cursor.fetchone() == (None, None)
    cursor.execute("SELECT COUNT(*) FROM messages")
    assert cursor.fetchone()[0] == 0


def test_reset_removes_messages_before_the_rows_they_point_to(cursor, data):
    seed_demo.seed(cursor, data, hashes_for(data))
    _cancel_a_demo_event_and_tell_someone(cursor)
    statements = []
    seed_demo.reset_demo_rows(_Recorder(cursor, statements))
    first_message = next(i for i, s in enumerate(statements) if s.startswith("DELETE FROM messages"))
    others = [i for i, s in enumerate(statements) if s.startswith(("DELETE FROM bookings", "DELETE FROM activities", "DELETE FROM users"))]
    assert others and first_message < min(others)
    cursor.execute("SELECT COUNT(*) FROM messages")
    assert cursor.fetchone()[0] == 0


class _Recorder:
    """Passes every statement on and remembers it, so the order can be checked."""

    def __init__(self, cursor, statements):
        self._cursor, self._statements = cursor, statements

    def execute(self, sql, params=()):
        self._statements.append(sql)
        return self._cursor.execute(sql, params)

    def fetchone(self):
        return self._cursor.fetchone()


def test_seeding_again_signs_out_old_sessions(cursor, data):
    # The seed resets the demo passwords, so a device signed in with the old one must not stay in.
    seed_demo.seed(cursor, data, hashes_for(data))
    seed_demo.seed(cursor, data, hashes_for(data))
    cursor.execute("SELECT DISTINCT session_version FROM users")
    assert cursor.fetchall() == [(2,)]


def test_seed_refuses_to_overwrite_a_real_account(cursor, data):
    cursor.execute(
        "INSERT INTO users (username, display_name, password_hash, role, is_demo) "
        "VALUES ('mei.lim', 'A real person', 'x', 'Senior', 0)"
    )
    with pytest.raises(RuntimeError, match="not demo data"):
        seed_demo.seed(cursor, data, hashes_for(data))


def test_reset_removes_only_demo_rows(cursor, data):
    cursor.execute(
        "INSERT INTO users (username, display_name, password_hash, role, is_demo) "
        "VALUES ('real.user', 'Real', 'x', 'Senior', 0)"
    )
    cursor.execute(
        "INSERT INTO activities (title, place, starts_at, capacity, is_demo) "
        "VALUES ('Real class', 'Hall', '2026-12-20 02:00:00', 10, 0)"
    )
    seed_demo.seed(cursor, data, hashes_for(data))
    seed_demo.reset_demo_rows(cursor)
    remaining = counts(cursor)
    assert remaining == {
        "users": 1,
        "senior_details": 0,
        "messages": 0,
        "activities": 1,
        "bookings": 0,
        "care_requests": 0,
        "reminders": 0,
        "audit_events": 0,
    }


def test_reset_flag_needs_the_demo_environment(monkeypatch):
    monkeypatch.delenv("SILVERCARE_ENV", raising=False)
    with pytest.raises(SystemExit, match="SILVERCARE_ENV=demo"):
        seed_demo.main(["--reset"])


def test_short_passwords_are_refused(monkeypatch):
    monkeypatch.setenv("DEMO_PASSWORD", "short")
    with pytest.raises(SystemExit, match="at least 12"):
        seed_demo.main([])


def test_every_user_gets_a_different_salted_hash(data):
    hashes = seed_demo.password_hashes(data, "demo-password-123", "admin-password-456")
    assert len(set(hashes.values())) == len(data["users"])
    assert all("password" not in value for value in hashes.values())


def test_admin_and_demo_passwords_must_differ(monkeypatch):
    monkeypatch.setenv("DEMO_PASSWORD", "the-same-password-1")
    monkeypatch.setenv("ADMIN_PASSWORD", "the-same-password-1")
    with pytest.raises(SystemExit, match="must differ"):
        seed_demo.main([])


# --- how long one connection attempt may take ----------------------------------------------


def test_opener_gives_the_driver_the_login_timeout_it_was_asked_for(monkeypatch):
    seen = {}

    def fake_connect(conn_str, timeout):
        seen["timeout"] = timeout
        return "connection"

    fake_driver = types.SimpleNamespace(connect=fake_connect)
    monkeypatch.setitem(sys.modules, "mssql_python", fake_driver)
    assert db.opener(8)("Server=x") == "connection"
    assert seen["timeout"] == 8


def test_the_default_login_timeout_is_unchanged_for_the_seed_script(monkeypatch):
    seen = {}
    fake_driver = types.SimpleNamespace(
        connect=lambda conn_str, timeout: seen.setdefault("timeout", timeout)
    )
    monkeypatch.setitem(sys.modules, "mssql_python", fake_driver)
    db._open("Server=x")
    assert seen["timeout"] == db.LOGIN_TIMEOUT_SECONDS == 60


def test_a_connection_that_never_returns_becomes_a_waking_database(monkeypatch):
    import threading

    monkeypatch.setattr(db, "HARD_DEADLINE_GRACE_SECONDS", 0)
    release = threading.Event()
    closed = []

    class Late:
        def close(self):
            closed.append(True)

    def hangs(conn_str, login_timeout):
        release.wait(5)
        return Late()

    open_connection = db.opener(0.05, open_connection=hangs)
    with pytest.raises(db.DatabaseUnavailable):
        db.connect(
            {"SILVERCARE_SQL_SERVER": "s.database.windows.net", "SILVERCARE_SQL_DATABASE": "d"},
            open_connection=open_connection,
            attempts=2,
            delay_seconds=0,
        )
    release.set()  # the stuck attempts finish late; their connections are closed
    for _ in range(100):
        if len(closed) == 2:
            break
        threading.Event().wait(0.02)
    assert len(closed) == 2


def test_the_hard_deadline_passes_a_real_driver_error_through():
    def refuses(conn_str, login_timeout):
        raise RuntimeError("Login failed for user")

    with pytest.raises(RuntimeError, match="Login failed"):
        db.opener(5, open_connection=refuses)("conn")


def test_a_connection_that_answers_in_time_is_returned():
    assert db.opener(5, open_connection=lambda c, t: "conn")("x") == "conn"
