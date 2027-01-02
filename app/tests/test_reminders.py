"""Reminders: who may see them, marking as seen, and the SQL behind it."""

import re
from datetime import datetime

import pytest
from test_auth import GOOD_PASSWORD, KEY, Browser, Clock, FakeDetails, FakeStore
from test_medicines import FakeMedicines

from silvercare import create_app
from silvercare.reminders import SqlReminderStore

REMINDER = {
    "id": 1,
    "title": "Take evening medicine",
    "remind_at": datetime(2026, 12, 16, 10, 0),
    "seen": False,
}


class FakeReminderStore:
    def __init__(self, rows):
        self.rows = [dict(r) for r in rows]

    def mine(self, senior_id):
        return [dict(r) for r in self.rows]

    def mark_seen(self, senior_id, reminder_id):
        for row in self.rows:
            if row["id"] == reminder_id and not row["seen"]:
                row["seen"] = True
                return True
        return False


@pytest.fixture
def store():
    store = FakeStore()
    store.add("rani", GOOD_PASSWORD, display_name="Rani Devi")
    store.add("boss", GOOD_PASSWORD, role="Administrator", display_name="The Boss")
    return store


@pytest.fixture
def reminder_store():
    return FakeReminderStore([REMINDER])


@pytest.fixture
def browser(store, reminder_store):
    app = create_app(
        store=store,
        details_store=FakeDetails(store),
        reminder_store=reminder_store,
        medicine_store=FakeMedicines(),
        clock=Clock(),
        environ={"SILVERCARE_SECRET_KEY": KEY},
    )
    app.testing = True
    return Browser(app)


def token(browser):
    html = browser.get("/account").get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


def page(browser):
    response = browser.get("/reminders")
    assert response.status_code == 200
    return response.get_data(as_text=True)


# --- who may see it ---------------------------------------------------------


def test_a_visitor_is_sent_to_sign_in(browser):
    assert browser.get("/reminders").status_code == 302


def test_an_administrator_gets_not_found(browser):
    browser.login("boss")
    assert browser.get("/reminders").status_code == 404


def test_a_senior_sees_their_reminders(browser):
    browser.login("rani")
    html = page(browser)
    assert "Take evening medicine" in html
    assert "New" in html
    assert 'data-datetime="2026-12-16T10:00:00+00:00"' in html


# --- marking as seen --------------------------------------------------------


def test_a_senior_can_mark_a_reminder_as_seen(browser, reminder_store):
    browser.login("rani")
    response = browser.post("/reminders/1/seen", {"csrf_token": token(browser)})
    assert response.status_code == 302
    assert reminder_store.rows[0]["seen"] is True
    assert "Seen" in page(browser)


def test_marking_without_a_csrf_token_is_refused(browser):
    browser.login("rani")
    assert browser.post("/reminders/1/seen").status_code == 400


def test_an_administrator_cannot_mark_a_reminder(browser, reminder_store):
    browser.login("boss")
    response = browser.post("/reminders/1/seen", {"csrf_token": token(browser)})
    assert response.status_code == 404
    assert reminder_store.rows[0]["seen"] is False


# --- the SQL the real store sends -------------------------------------------


class FakeCursor:
    def __init__(self, fetchall=None, rowcount=1):
        self.calls = []
        self._fetchall = fetchall or []
        self.rowcount = rowcount

    def execute(self, sql, params=()):
        self.calls.append((sql, tuple(params)))
        return self

    def fetchall(self):
        return self._fetchall


class FakeConnection:
    def __init__(self, cursor):
        self._cursor = cursor
        self.commits = 0
        self.closed = False

    def cursor(self):
        return self._cursor

    def commit(self):
        self.commits += 1

    def close(self):
        self.closed = True


def sql_store(cursor):
    connection = FakeConnection(cursor)
    return SqlReminderStore(lambda: connection), connection


def test_sql_store_mine_reads_only_this_seniors_rows():
    cursor = FakeCursor(fetchall=[])
    store, connection = sql_store(cursor)
    assert store.mine(1) == []
    sql, params = cursor.calls[0]
    assert params == (1,)
    assert sql.upper().lstrip().startswith("SELECT")
    for word in ("INSERT", "UPDATE", "DELETE"):
        assert word not in sql.upper()
    assert connection.closed


def test_sql_store_mark_seen_updates_only_an_unseen_own_row():
    cursor = FakeCursor(rowcount=1)
    store, connection = sql_store(cursor)
    assert store.mark_seen(1, 7) is True
    sql, params = cursor.calls[0]
    assert params == (7, 1)
    assert "UPDATE reminders SET seen = 1" in sql
    assert "seen = 0" in sql
    assert connection.commits == 1
