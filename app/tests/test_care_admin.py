"""The administrator care-request screens: who may use them and the SQL."""

import re
from datetime import datetime

import pytest
from test_auth import GOOD_PASSWORD, KEY, Browser, Clock, FakeStore

from silvercare import create_app
from silvercare.care_admin import SqlCareAdminStore

ROW = {
    "id": 1,
    "senior": "Rani Devi",
    "type": "Ride",
    "message": "Doctor appointment on Friday",
    "status": "Submitted",
    "created_at": datetime(2026, 12, 16, 6, 0),
}


class FakeAdminStore:
    def __init__(self, rows):
        self.rows = [dict(r) for r in rows]
        self.changes = []

    def queue(self):
        return [dict(r) for r in self.rows]

    def set_status(self, request_id, status):
        for row in self.rows:
            if row["id"] == request_id:
                row["status"] = status
                self.changes.append((request_id, status))
                return True
        return False


@pytest.fixture
def store():
    store = FakeStore()
    store.add("rani", GOOD_PASSWORD, display_name="Rani Devi")
    store.add("boss", GOOD_PASSWORD, role="Administrator", display_name="The Boss")
    return store


@pytest.fixture
def admin_store():
    return FakeAdminStore([ROW])


@pytest.fixture
def browser(store, admin_store):
    app = create_app(
        store=store,
        care_admin_store=admin_store,
        clock=Clock(),
        environ={"SILVERCARE_SECRET_KEY": KEY},
    )
    app.testing = True
    return Browser(app)


def token(browser):
    html = browser.get("/account").get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


def page(browser):
    response = browser.get("/admin/requests")
    assert response.status_code == 200
    return response.get_data(as_text=True)


# --- who may see it ---------------------------------------------------------


def test_a_visitor_is_sent_to_sign_in(browser):
    assert browser.get("/admin/requests").status_code == 302


def test_a_senior_gets_not_found(browser):
    browser.login("rani")
    assert browser.get("/admin/requests").status_code == 404


def test_an_administrator_sees_the_queue(browser):
    browser.login("boss")
    html = page(browser)
    assert "Rani Devi" in html
    assert "Ride" in html
    assert "Doctor appointment on Friday" in html


# --- changing a status ------------------------------------------------------


def test_an_administrator_changes_a_status(browser, admin_store, store):
    browser.login("boss")
    response = browser.post(
        "/admin/requests/1/status",
        {"csrf_token": token(browser), "status": "In progress"},
    )
    assert response.status_code == 302
    assert admin_store.changes == [(1, "In progress")]
    assert any(action == "care_request.status" for _a, action, _r in store.events)


def test_an_invalid_status_is_refused(browser, admin_store):
    browser.login("boss")
    response = browser.post(
        "/admin/requests/1/status",
        {"csrf_token": token(browser), "status": "Nonsense"},
    )
    assert response.status_code == 400
    assert admin_store.changes == []


def test_a_status_change_without_a_csrf_token_is_refused(browser):
    browser.login("boss")
    assert browser.post("/admin/requests/1/status", {"status": "Completed"}).status_code == 400


def test_a_senior_cannot_change_a_status(browser, admin_store):
    browser.login("rani")
    response = browser.post(
        "/admin/requests/1/status",
        {"csrf_token": token(browser), "status": "Completed"},
    )
    assert response.status_code == 404
    assert admin_store.changes == []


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
    return SqlCareAdminStore(lambda: connection), connection


def test_sql_store_queue_reads_only():
    cursor = FakeCursor(fetchall=[])
    store, connection = sql_store(cursor)
    assert store.queue() == []
    sql = cursor.calls[0][0]
    assert sql.upper().lstrip().startswith("SELECT")
    assert "JOIN users" in sql
    for word in ("INSERT", "UPDATE", "DELETE"):
        assert word not in sql.upper()
    assert connection.closed


def test_sql_store_set_status_sends_parameters_and_commits():
    cursor = FakeCursor(rowcount=1)
    store, connection = sql_store(cursor)
    assert store.set_status(7, "Completed") is True
    sql, params = cursor.calls[0]
    assert params == ("Completed", 7)
    assert "UPDATE care_requests SET status" in sql
    assert "updated_at" in sql
    assert connection.commits == 1
    assert connection.closed
