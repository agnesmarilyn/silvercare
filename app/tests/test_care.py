"""Care requests: who may use them, what the form checks, and the SQL behind them."""

from datetime import datetime

import pytest
from test_auth import GOOD_PASSWORD, KEY, Browser, Clock, FakeStore

from silvercare import create_app
from silvercare.care import MAX_MESSAGE, MAX_OPEN, SqlCareStore


class FakeCare:
    """Same rules as SqlCareStore, in memory."""

    def __init__(self):
        self.rows = []

    def create(self, senior_id, kind, message):
        open_now = [r for r in self.rows if r["senior_id"] == senior_id and r["status"] in ("Submitted", "In progress")]
        if len(open_now) >= MAX_OPEN:
            return None
        row = {"id": len(self.rows) + 1, "senior_id": senior_id, "type": kind, "message": message,
               "status": "Submitted", "created_at": datetime(2026, 12, 16, 3, 0)}
        self.rows.append(row)
        return row["id"]

    def mine(self, senior_id):
        return [dict(r) for r in reversed(self.rows) if r["senior_id"] == senior_id]

    def cancel(self, senior_id, request_id):
        for r in self.rows:
            if r["id"] == request_id and r["senior_id"] == senior_id and r["status"] == "Submitted":
                r["status"] = "Cancelled"
                return True
        return False


@pytest.fixture
def store():
    store = FakeStore()
    store.add("rani", GOOD_PASSWORD, display_name="Rani Devi")
    store.add("sam", GOOD_PASSWORD, display_name="Sam Lee")
    store.add("boss", GOOD_PASSWORD, role="Administrator", display_name="The Boss")
    return store


@pytest.fixture
def care():
    return FakeCare()


@pytest.fixture
def browser(store, care):
    app = create_app(store=store, care_store=care, clock=Clock(), environ={"SILVERCARE_SECRET_KEY": KEY})
    app.testing = True
    return Browser(app)


def csrf(browser):
    with browser.client.session_transaction() as session:
        return session.setdefault("csrf", "test-token")


def send(browser, kind="Ride", message="A lift to the clinic please.", token=None):
    return browser.post("/care", {"csrf_token": token or csrf(browser), "type": kind, "message": message})


def text(response):
    return response.get_data(as_text=True)


# --- access ------------------------------------------------------------------------------------


def test_a_visitor_is_sent_to_sign_in(browser):
    assert browser.get("/care").status_code == 302


def test_a_visitor_cannot_post(browser):
    assert browser.post("/care", {}).status_code == 400
    assert browser.post("/care/1/cancel", {}).status_code == 400


def test_the_form_needs_the_csrf_token(browser, care):
    browser.login("rani")
    assert browser.post("/care", {"csrf_token": "wrong", "type": "Ride", "message": "x"}).status_code == 400
    assert browser.post("/care/1/cancel", {}).status_code == 400
    assert care.rows == []


def test_an_administrator_gets_not_found(browser, care):
    browser.login("boss")
    assert browser.get("/care").status_code == 404
    assert send(browser).status_code == 404
    assert browser.post("/care/1/cancel", {"csrf_token": csrf(browser)}).status_code == 404
    assert care.rows == []


def test_the_nav_links_to_ask_for_help_for_seniors_only(browser):
    browser.login("rani")
    assert 'href="/care"' in text(browser.get("/care"))
    browser.client.get("/logout", base_url="https://localhost")
    browser.login("boss")
    assert 'href="/care"' not in text(browser.get("/account"))


def test_the_pages_are_not_cached(browser):
    browser.login("rani")
    assert browser.get("/care").headers["Cache-Control"] == "no-store"
    assert send(browser).headers["Cache-Control"] == "no-store"


# --- sending a request -------------------------------------------------------------------------


def test_the_page_offers_each_kind_of_help(browser):
    browser.login("rani")
    html = text(browser.get("/care"))
    for kind in ("Call me", "Ride", "Home help", "Other"):
        assert f'value="{kind}"' in html
    assert "You have not asked for help yet." in html


def test_a_senior_can_send_a_request_and_sees_it(browser, care):
    browser.login("rani")
    response = send(browser, "Ride", "A lift to the clinic please.")
    assert response.status_code == 302 and response.headers["Location"].endswith("/care")
    html = text(browser.get("/care"))
    assert "Your request has been sent" in html
    assert "A lift to the clinic please." in html and "Submitted" in html
    assert "Wed 16 Dec, 11:00 am" in html  # 03:00 UTC is 11:00 in Singapore
    assert 'data-datetime="2026-12-16T03:00:00+00:00"' in html
    assert care.rows[0]["senior_id"] == 1 and care.rows[0]["status"] == "Submitted"


def test_the_message_is_trimmed(browser, care):
    browser.login("rani")
    send(browser, message="   hello   ")
    assert care.rows[0]["message"] == "hello"


@pytest.mark.parametrize("kind", ["", "Money", "ride"])
def test_an_unknown_kind_is_refused_and_the_text_kept(browser, care, kind):
    browser.login("rani")
    response = send(browser, kind, "Please help")
    assert response.status_code == 400
    assert "choose what kind of help" in text(response) and "Please help" in text(response)
    assert care.rows == []


def test_an_empty_message_is_refused(browser, care):
    browser.login("rani")
    response = send(browser, message="   ")
    assert response.status_code == 400 and "tell us a little" in text(response)
    assert care.rows == []


def test_a_too_long_message_is_refused(browser, care):
    browser.login("rani")
    assert send(browser, message="x" * MAX_MESSAGE).status_code == 302
    response = send(browser, message="x" * (MAX_MESSAGE + 1))
    assert response.status_code == 400 and "under" in text(response)
    assert len(care.rows) == 1


def test_a_senior_cannot_have_more_than_the_open_limit(browser, care):
    browser.login("rani")
    for _ in range(MAX_OPEN):
        assert send(browser).status_code == 302
    response = send(browser, message="one more")
    assert response.status_code == 400 and "open requests" in text(response)
    assert len(care.rows) == MAX_OPEN


def test_text_is_escaped(browser):
    browser.login("rani")
    send(browser, message="<script>alert(1)</script>")
    html = text(browser.get("/care"))
    assert "<script>alert" not in html and "&lt;script&gt;" in html


def test_sending_is_recorded_without_the_message(browser, store):
    browser.login("rani")
    send(browser, message="private words")
    events = [e for e in store.events if e[1] == "care_request.create"]
    assert events and events[0][2] == "care_requests/1"
    assert "private words" not in repr(store.events)


# --- seeing only your own, and cancelling ------------------------------------------------------


def test_a_senior_sees_only_their_own_requests(browser):
    browser.login("rani")
    send(browser, message="Rani private note")
    browser.client.get("/logout", base_url="https://localhost")
    browser.login("sam")
    assert "Rani private note" not in text(browser.get("/care"))


def test_a_senior_can_cancel_their_own_submitted_request(browser, care, store):
    browser.login("rani")
    send(browser)
    response = browser.post("/care/1/cancel", {"csrf_token": csrf(browser)})
    assert response.status_code == 302
    assert care.rows[0]["status"] == "Cancelled"
    assert "Your request is cancelled" in text(browser.get("/care"))
    assert any(e[1] == "care_request.cancel" and e[2] == "care_requests/1" for e in store.events)


def test_a_senior_cannot_cancel_someone_elses_request(browser, care):
    browser.login("rani")
    send(browser)
    browser.client.get("/logout", base_url="https://localhost")
    browser.login("sam")
    browser.post("/care/1/cancel", {"csrf_token": csrf(browser)})
    assert "could not be cancelled" in text(browser.get("/care"))
    assert care.rows[0]["status"] == "Submitted"


def test_a_request_being_handled_cannot_be_cancelled(browser, care):
    browser.login("rani")
    send(browser)
    care.rows[0]["status"] = "In progress"
    assert 'action="/care/1/cancel"' not in text(browser.get("/care"))
    browser.post("/care/1/cancel", {"csrf_token": csrf(browser)})
    assert care.rows[0]["status"] == "In progress"


# --- the SQL the real store sends --------------------------------------------------------------


class ScriptedCursor:
    def __init__(self, answers=(), rowcount=1):
        self.answers = list(answers)
        self.calls = []
        self.rowcount = rowcount

    def execute(self, sql, params=()):
        self.calls.append((sql, tuple(params)))
        return self

    def fetchone(self):
        return self.answers.pop(0)

    def fetchall(self):
        return self.answers.pop(0)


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


def sql_store(answers=(), rowcount=1):
    cursor = ScriptedCursor(answers, rowcount)
    connection = ScriptedConnection(cursor)
    return SqlCareStore(lambda: connection), cursor, connection


def test_create_is_one_parameterised_insert_with_the_limit_and_a_fixed_status():
    store, cursor, connection = sql_store([(42,)])
    assert store.create(7, "Ride", "my words") == 42
    assert len(cursor.calls) == 1
    sql, params = cursor.calls[0]
    assert "INSERT INTO care_requests (senior_id, type, message, status)" in sql
    assert "'Submitted'" in sql and "COUNT(*)" in sql
    assert params == (7, "Ride", "my words", 7, MAX_OPEN)
    assert "my words" not in sql and "Ride" not in sql
    assert connection.events == ["commit", "close"]


def test_create_returns_none_when_the_limit_is_reached():
    store, _, connection = sql_store([None])
    assert store.create(7, "Ride", "x") is None
    assert connection.events[-1] == "close"


def test_mine_asks_only_for_this_seniors_rows_newest_first():
    when = datetime(2026, 12, 16, 3, 0)
    store, cursor, _ = sql_store([[(1, "Ride", "msg", "Submitted", when)]])
    assert store.mine(7) == [{"id": 1, "type": "Ride", "message": "msg", "status": "Submitted", "created_at": when}]
    sql, params = cursor.calls[0]
    assert params == (7,) and "WHERE senior_id = ?" in sql and "ORDER BY created_at DESC" in sql


def test_cancel_only_touches_this_seniors_submitted_request():
    store, cursor, connection = sql_store(rowcount=1)
    assert store.cancel(7, 3) is True
    sql, params = cursor.calls[0]
    assert params == (3, 7)
    assert "senior_id = ?" in sql and "status = 'Submitted'" in sql
    assert connection.events == ["commit", "close"]


def test_cancel_reports_when_nothing_changed():
    store, _, _ = sql_store(rowcount=0)
    assert store.cancel(7, 3) is False

def test_ask_for_help_has_the_self_help_links(browser):
    browser.login()
    html = text(browser.get("/care"))
    for link in ("https://www.mytransport.sg/", "https://food.grab.com/sg/en/", "/grocery-shopping",
                 "/internet-banking", "https://www.mewatch.sg/", "https://www.youtube.com/"):
        assert f'href="{link}"' in html
