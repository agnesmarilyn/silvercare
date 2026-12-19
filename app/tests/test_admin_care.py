"""Admin care requests: who can see them, which status changes are allowed, and the SQL behind them."""

import re
from datetime import datetime

import pytest
from test_auth import GOOD_PASSWORD, KEY, Browser, Clock, FakeDetails, FakeStore

from silvercare import create_app
from silvercare.admin_care import ACTIONS, ALLOWED_FROM, LIMIT, OPEN, SqlAdminCareStore

WHEN = datetime(2026, 12, 16, 3, 0)  # 11:00 in Singapore


class FakeAdminCare:
    """Same rules as SqlAdminCareStore, in memory."""

    def __init__(self, rows):
        self.rows = rows

    def all(self):
        return [dict(r) for r in sorted(self.rows, key=lambda r: (r["created_at"], r["id"]), reverse=True)]

    def set_status(self, request_id, new_status):
        for row in self.rows:
            if row["id"] == request_id and row["status"] in ALLOWED_FROM[new_status]:
                row["status"] = new_status
                return True
        return False


def row(id_, status, kind="Ride", message="A lift please.", name="Rani Devi"):
    return {"id": id_, "senior_name": name, "type": kind, "message": message, "status": status, "created_at": WHEN,
            "phone": None, "needs": []}


@pytest.fixture
def store():
    store = FakeStore()
    store.add("rani", GOOD_PASSWORD, display_name="Rani Devi")
    store.add("boss", GOOD_PASSWORD, role="Administrator", display_name="The Boss")
    return store


@pytest.fixture
def rows():
    return [row(1, "Submitted"), row(2, "In progress", "Call me", "Please call.", "Sam Lee"),
            row(3, "Completed"), row(4, "Cancelled")]


@pytest.fixture
def admin_care(rows):
    return FakeAdminCare(rows)


@pytest.fixture
def browser(store, admin_care):
    app = create_app(
        store=store,
        details_store=FakeDetails(store),
        admin_care_store=admin_care,
        clock=Clock(),
        environ={"SILVERCARE_SECRET_KEY": KEY},
    )
    app.testing = True
    return Browser(app)


def csrf(browser):
    with browser.client.session_transaction() as session:
        return session.setdefault("csrf", "test-token")


def change(browser, request_id, status):
    return browser.post(f"/admin/care/{request_id}/status", {"csrf_token": csrf(browser), "status": status})


def text(response):
    return response.get_data(as_text=True)


# --- access ------------------------------------------------------------------------------------


def test_a_visitor_is_sent_to_sign_in(browser):
    assert browser.get("/admin/care").status_code == 302


def test_a_senior_gets_not_found(browser, admin_care):
    browser.login("rani")
    assert browser.get("/admin/care").status_code == 404
    assert change(browser, 1, "In progress").status_code == 404
    assert admin_care.rows[0]["status"] == "Submitted"


def test_changing_a_status_needs_the_csrf_token(browser, admin_care):
    browser.login("boss")
    response = browser.post("/admin/care/1/status", {"csrf_token": "wrong", "status": "In progress"})
    assert response.status_code == 400
    assert admin_care.rows[0]["status"] == "Submitted"


def test_the_page_is_not_cached(browser):
    browser.login("boss")
    assert browser.get("/admin/care").headers["Cache-Control"] == "no-store"


def test_the_admin_nav_links_to_care_requests_but_a_senior_nav_does_not(browser):
    browser.login("boss")
    assert 'href="/admin/care"' in text(browser.get("/account"))
    browser.client.get("/logout", base_url="https://localhost")
    browser.login("rani")
    assert 'href="/admin/care"' not in text(browser.get("/account"))


# --- the list ----------------------------------------------------------------------------------


def test_the_list_shows_who_what_status_and_time(browser):
    browser.login("boss")
    html = text(browser.get("/admin/care"))
    assert "Rani Devi" in html and "Sam Lee" in html
    assert "A lift please." in html and "Please call." in html
    assert "Wed 16 Dec, 11:00 am" in html


def test_open_requests_come_before_finished_ones(browser):
    browser.login("boss")
    html = text(browser.get("/admin/care"))
    assert "Open (2)" in html
    assert html.index("Open (2)") < html.index("Please call.") < html.index("Finished")
    tag = '<span class="tag">'
    assert html.index("Finished") < html.index(tag + "Completed")
    assert html.index("Finished") < html.index(tag + "Cancelled")


def test_buttons_match_each_status(browser):
    browser.login("boss")
    html = text(browser.get("/admin/care"))
    assert 'action="/admin/care/1/status"' in html  # Submitted: Start, Decline
    assert 'value="In progress"' in html and 'value="Completed"' in html and html.count('value="Declined"') == 2
    # Completed and Cancelled requests have no buttons.
    assert 'action="/admin/care/3/status"' not in html and 'action="/admin/care/4/status"' not in html


def test_text_from_seniors_is_escaped(browser, rows):
    rows[0]["message"] = "<script>alert(1)</script>"
    rows[0]["senior_name"] = "<b>Eve</b>"
    browser.login("boss")
    html = text(browser.get("/admin/care"))
    assert "<script>alert" not in html and "&lt;script&gt;" in html
    assert "<b>Eve</b>" not in html


def test_an_empty_list_says_so(browser, rows):
    rows.clear()
    browser.login("boss")
    html = text(browser.get("/admin/care"))
    assert "No open requests." in html and "No finished requests yet." in html


# --- changing a status -------------------------------------------------------------------------


def test_the_normal_path_is_start_then_complete(browser, admin_care, store):
    browser.login("boss")
    assert change(browser, 1, "In progress").status_code == 302
    assert admin_care.rows[0]["status"] == "In progress"
    change(browser, 1, "Completed")
    assert admin_care.rows[0]["status"] == "Completed"
    assert "marked Completed" in text(browser.get("/admin/care"))
    actions = [e[1] for e in store.events if e[1].startswith("care_request.")]
    assert actions == ["care_request.start", "care_request.complete"]
    assert all(e[2] == "care_requests/1" for e in store.events if e[1].startswith("care_request."))


@pytest.mark.parametrize("request_id", [1, 2])
def test_a_request_can_be_declined_from_submitted_or_in_progress(browser, admin_care, request_id):
    browser.login("boss")
    change(browser, request_id, "Declined")
    assert next(r for r in admin_care.rows if r["id"] == request_id)["status"] == "Declined"


@pytest.mark.parametrize(
    ("request_id", "new_status"),
    [(1, "Completed"), (3, "In progress"), (3, "Declined"), (4, "In progress"), (4, "Completed")],
)
def test_a_change_that_is_not_allowed_does_nothing_and_says_so(browser, admin_care, store, request_id, new_status):
    browser.login("boss")
    before = next(r for r in admin_care.rows if r["id"] == request_id)["status"]
    change(browser, request_id, new_status)
    assert next(r for r in admin_care.rows if r["id"] == request_id)["status"] == before
    assert "already changed" in text(browser.get("/admin/care"))
    assert not any(e[1].startswith("care_request.") for e in store.events)


@pytest.mark.parametrize("status", ["Cancelled", "Submitted", "Done", ""])
def test_staff_cannot_set_other_statuses(browser, admin_care, status):
    browser.login("boss")
    assert change(browser, 1, status).status_code == 400
    assert admin_care.rows[0]["status"] == "Submitted"


def test_an_unknown_request_changes_nothing(browser):
    browser.login("boss")
    change(browser, 999, "In progress")
    assert "already changed" in text(browser.get("/admin/care"))


def test_the_rules_cover_every_status_staff_can_set():
    assert set(ALLOWED_FROM) == set(ACTIONS)
    assert all(set(sources) <= set(OPEN) | {"In progress"} for sources in ALLOWED_FROM.values())
    assert "Cancelled" not in ALLOWED_FROM


# --- the SQL the real store sends --------------------------------------------------------------


class ScriptedCursor:
    def __init__(self, rows=(), rowcount=1):
        self.rows = rows
        self.calls = []
        self.rowcount = rowcount

    def execute(self, sql, params=()):
        self.calls.append((sql, tuple(params)))
        return self

    def fetchall(self):
        return self.rows


class ScriptedConnection:
    def __init__(self, cursor):
        self._cursor = cursor
        self.events = []

    def cursor(self):
        return self._cursor

    def commit(self):
        self.events.append("commit")

    def close(self):
        self.events.append("close")


def sql_store(rows=(), rowcount=1):
    cursor = ScriptedCursor(rows, rowcount)
    connection = ScriptedConnection(cursor)
    return SqlAdminCareStore(lambda: connection), cursor, connection


def test_all_joins_the_senior_name_newest_first_with_a_limit_and_only_reads():
    store, cursor, connection = sql_store([(1, "Rani", "Ride", "msg", "Submitted", WHEN, "91234567", 1, 0, 0, 1)])
    assert store.all() == [
        {"id": 1, "senior_name": "Rani", "type": "Ride", "message": "msg", "status": "Submitted",
         "created_at": WHEN, "phone": "91234567", "needs": ["Wheelchair access", "Large print"]}
    ]
    sql = cursor.calls[0][0]
    assert f"TOP {LIMIT}" in sql and "JOIN users u ON u.id = c.senior_id" in sql
    assert "ORDER BY c.created_at DESC" in sql
    assert not re.search(r"\b(INSERT|UPDATE|DELETE)\b", sql)
    assert connection.events == ["close"]


@pytest.mark.parametrize("new_status", ["In progress", "Completed", "Declined"])
def test_set_status_checks_the_old_status_in_the_same_statement(new_status):
    store, cursor, connection = sql_store()
    assert store.set_status(7, new_status) is True
    sql, params = cursor.calls[0]
    allowed = ALLOWED_FROM[new_status]
    assert params == (new_status, 7, *allowed)
    assert sql.count("?") == len(params)
    assert "WHERE id = ? AND status IN (" in sql
    assert "updated_at = SYSUTCDATETIME()" in sql
    assert new_status not in sql
    assert connection.events == ["commit", "close"]


def test_set_status_reports_when_nothing_changed():
    store, _, _ = sql_store(rowcount=0)
    assert store.set_status(7, "Completed") is False


def test_set_status_refuses_a_status_staff_may_not_set():
    store, cursor, _ = sql_store()
    with pytest.raises(KeyError):
        store.set_status(7, "Cancelled")
    assert cursor.calls == []
