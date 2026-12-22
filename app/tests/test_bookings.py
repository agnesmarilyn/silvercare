"""Booking, viewing and cancelling: who may do it, what the pages say, and the SQL behind it.

The routes are tested against an in-memory stand-in. The SQL store is tested with a
scripted cursor: it cannot prove how Azure SQL locks rows, but it checks the order of
the statements that the locking relies on.
"""

import re
from datetime import datetime

import pytest
from test_activities import CRAFT, FakeActivities
from test_auth import GOOD_PASSWORD, KEY, START, Browser, Clock, FakeStore

from silvercare import create_app
from silvercare.bookings import ALREADY, BOOKED, CLOSED, FULL, SqlBookingStore

OTHER = {**CRAFT, "id": 2, "title": "Karaoke afternoon", "capacity": 1, "booked": 0}


class FakeBookings:
    """Same rules as SqlBookingStore, in memory."""

    def __init__(self, activities):
        self.activities = {a["id"]: a for a in activities}
        self.status = {}  # (senior_id, activity_id) -> "Booked" / "Cancelled"

    def _taken(self, activity_id):
        return sum(1 for (_, a), s in self.status.items() if a == activity_id and s == "Booked")

    def book(self, senior_id, activity_id, now):
        activity = self.activities.get(activity_id)
        if activity is None or activity["starts_at"] < now:
            return CLOSED
        if self.status.get((senior_id, activity_id)) == "Booked":
            return ALREADY
        if self._taken(activity_id) >= activity["capacity"]:
            return FULL
        self.status[(senior_id, activity_id)] = "Booked"
        return BOOKED

    def cancel(self, senior_id, activity_id, now):
        if self.status.get((senior_id, activity_id)) != "Booked":
            return False
        self.status[(senior_id, activity_id)] = "Cancelled"
        return True

    def mine(self, senior_id, now):
        return [
            {"activity_id": a, "title": self.activities[a]["title"],
             "place": self.activities[a]["place"], "starts_at": self.activities[a]["starts_at"]}
            for (s, a), st in self.status.items()
            if s == senior_id and st == "Booked" and self.activities[a]["starts_at"] >= now
        ]


@pytest.fixture
def store():
    store = FakeStore()
    store.add("rani", GOOD_PASSWORD, display_name="Rani Devi")
    store.add("sam", GOOD_PASSWORD, display_name="Sam Lee")
    store.add("boss", GOOD_PASSWORD, role="Administrator", display_name="The Boss")
    return store


@pytest.fixture
def bookings():
    return FakeBookings([CRAFT, OTHER])


@pytest.fixture
def browser(store, bookings):
    app = create_app(
        store=store,
        activity_store=FakeActivities([dict(CRAFT), dict(OTHER)]),
        booking_store=bookings,
        clock=Clock(),
        environ={"SILVERCARE_SECRET_KEY": KEY},
    )
    app.testing = True
    return Browser(app)


def csrf(browser):
    """The signed-in session's token, for a page that has no form to read it from."""
    with browser.client.session_transaction() as session:
        return session.setdefault("csrf", "test-token")


def book(browser, activity_id, token=None):
    token = token or csrf(browser)
    return browser.post(f"/activities/{activity_id}/book", {"csrf_token": token})


def cancel(browser, activity_id):
    return browser.post(f"/bookings/{activity_id}/cancel", {"csrf_token": csrf(browser)})


def text(response):
    return response.get_data(as_text=True)


# --- access ------------------------------------------------------------------------------------


def test_a_visitor_must_sign_in_to_see_bookings(browser):
    assert browser.get("/bookings").status_code == 302


def test_a_visitor_cannot_book_or_cancel(browser):
    assert browser.post("/activities/1/book", {}).status_code == 400  # no token, no session
    assert browser.post("/bookings/1/cancel", {}).status_code == 400


def test_booking_needs_the_csrf_token(browser, bookings):
    browser.login("rani")
    assert browser.post("/activities/1/book", {"csrf_token": "wrong"}).status_code == 400
    assert browser.post("/bookings/1/cancel", {}).status_code == 400
    assert bookings.status == {}


def test_an_administrator_cannot_book_or_see_a_booking_list(browser, bookings):
    browser.login("boss")
    assert browser.get("/bookings").status_code == 404
    assert browser.post("/activities/1/book", {"csrf_token": csrf(browser)}).status_code == 404
    assert bookings.status == {}


def test_an_administrator_sees_no_book_buttons(browser):
    browser.login("boss")
    html = text(browser.get("/activities?category=social"))
    assert "Craft hour" in html and '/book"' not in html


# --- booking -----------------------------------------------------------------------------------


def test_a_senior_can_book_and_sees_it_listed(browser):
    browser.login("rani")
    response = book(browser, 1)
    assert response.status_code == 302 and response.headers["Location"].endswith("/bookings")
    html = text(browser.get("/bookings"))
    assert "Craft hour" in html and "Thu 17 Dec, 2:00 pm" in html and "Community Club, Room 2" in html
    assert "Your place has been booked" in html
    assert 'data-datetime="2026-12-17T06:00:00+00:00"' in html


def test_the_activities_page_shows_a_book_button_then_you_are_booked(browser):
    browser.login("rani")
    assert 'action="/activities/1/book"' in text(browser.get("/activities?category=social"))
    book(browser, 1)
    html = text(browser.get("/activities?category=social"))
    assert 'action="/activities/1/book"' not in html
    assert "Your place has been booked" in html


def test_booking_twice_says_so_and_keeps_one_booking(browser, bookings):
    browser.login("rani")
    book(browser, 1)
    book(browser, 1)
    assert "already booked" in text(browser.get("/activities?category=social"))
    assert list(bookings.status.values()) == ["Booked"]


def test_the_last_place_goes_to_only_one_senior(browser, bookings):
    browser.login("rani")
    book(browser, 2)
    browser.client.get("/logout", base_url="https://localhost")
    browser.login("sam")
    book(browser, 2)
    assert "is full" in text(browser.get("/activities?category=social"))
    assert bookings._taken(2) == 1


def test_a_full_activity_has_no_book_button(browser, bookings):
    browser.login("rani")
    book(browser, 2)
    browser.client.get("/logout", base_url="https://localhost")
    browser.login("sam")
    browser.client.application.config["ACTIVITY_STORE"].rows[1]["booked"] = 1
    assert 'action="/activities/2/book"' not in text(browser.get("/activities?category=social"))


def test_an_unknown_activity_cannot_be_booked(browser, bookings):
    browser.login("rani")
    book(browser, 999)
    assert "can no longer be booked" in text(browser.get("/activities?category=social"))
    assert bookings.status == {}


def test_an_activity_that_has_started_cannot_be_booked(browser, bookings):
    browser.login("rani")
    token = csrf(browser)  # the page was open before the start time
    browser.client.application.config["CLOCK"].now = datetime(2026, 12, 18, 0, 0)
    book(browser, 1, token)
    assert bookings.status == {}


def test_booking_is_recorded_in_the_audit_trail(browser, store):
    browser.login("rani")
    book(browser, 1)
    assert any(e[1] == "booking.create" and e[2] == "activities/1" for e in store.events)


def test_a_refused_booking_is_not_recorded_in_the_audit_trail(browser, store):
    browser.login("rani")
    book(browser, 999)
    assert not any(e[1] == "booking.create" for e in store.events)


# --- cancelling --------------------------------------------------------------------------------


def test_a_senior_can_cancel_and_the_place_is_free_again(browser, bookings):
    browser.login("rani")
    book(browser, 2)
    cancel(browser, 2)
    assert "There isn&#39;t any booking yet." in text(browser.get("/bookings"))
    assert bookings._taken(2) == 0


def test_a_cancelled_booking_can_be_booked_again(browser, bookings):
    browser.login("rani")
    book(browser, 1)
    cancel(browser, 1)
    book(browser, 1)
    assert list(bookings.status.values()) == ["Booked"]


def test_a_senior_cannot_cancel_someone_elses_booking(browser, bookings):
    browser.login("rani")
    book(browser, 1)
    browser.client.get("/logout", base_url="https://localhost")
    browser.login("sam")
    cancel(browser, 1)
    assert "could not be cancelled" in text(browser.get("/bookings"))
    assert list(bookings.status.values()) == ["Booked"]


def test_cancelling_is_recorded_in_the_audit_trail(browser, store):
    browser.login("rani")
    book(browser, 1)
    cancel(browser, 1)
    assert any(e[1] == "booking.cancel" and e[2] == "activities/1" for e in store.events)


def test_the_booking_pages_are_not_cached(browser):
    browser.login("rani")
    assert browser.get("/bookings").headers["Cache-Control"] == "no-store"
    assert book(browser, 1).headers["Cache-Control"] == "no-store"


def test_text_from_the_database_is_escaped_in_the_list(browser, bookings):
    bookings.activities[1] = {**CRAFT, "title": "<script>alert(1)</script>"}
    browser.login("rani")
    book(browser, 1)
    html = text(browser.get("/bookings"))
    assert "<script>alert" not in html and "&lt;script&gt;" in html


def test_the_nav_links_to_my_bookings_for_seniors_only(browser):
    browser.login("rani")
    assert 'href="/bookings"' in text(browser.get("/activities?category=social"))
    browser.client.get("/logout", base_url="https://localhost")
    browser.login("boss")
    assert 'href="/bookings"' not in text(browser.get("/activities?category=social"))


# --- staying on the activities page -----------------------------------------------------------


def book_from_activities(browser, activity_id, category="social"):
    return browser.post(
        f"/activities/{activity_id}/book",
        {"csrf_token": csrf(browser), "return_to": "activities", "category": category},
    )


def cancel_from_activities(browser, activity_id, category="social"):
    return browser.post(
        f"/bookings/{activity_id}/cancel",
        {"csrf_token": csrf(browser), "return_to": "activities", "category": category},
    )


def test_booking_from_the_activities_page_stays_on_that_category(browser, bookings):
    browser.login("rani")
    response = book_from_activities(browser, 1, "exercise")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/activities?category=exercise")
    assert list(bookings.status.values()) == ["Booked"]


def test_booking_without_return_to_still_goes_to_my_bookings(browser):
    browser.login("rani")
    assert book(browser, 1).headers["Location"].endswith("/bookings")


def test_an_unknown_category_in_the_form_goes_to_the_category_cards(browser):
    browser.login("rani")
    response = book_from_activities(browser, 1, "https://evil.example")
    assert response.headers["Location"].endswith("/activities")
    assert "evil" not in response.headers["Location"]


def test_cancelling_from_the_activities_page_stays_there(browser, bookings):
    browser.login("rani")
    book(browser, 1)
    response = cancel_from_activities(browser, 1, "social")
    assert response.headers["Location"].endswith("/activities?category=social")
    assert list(bookings.status.values()) == ["Cancelled"]


def test_a_booked_activity_hides_places_left_and_offers_cancel(browser):
    browser.login("rani")
    book(browser, 1)
    html = text(browser.get("/activities?category=social"))
    assert "Your place has been booked" in html
    card = html.split("<article")[1].split("</article>")[0]
    assert "places left" not in card
    assert "/activities?category=social&amp;cancel=1" in card


def test_cancel_asks_before_cancelling(browser, bookings):
    browser.login("rani")
    book(browser, 1)
    html = text(browser.get("/activities?category=social&cancel=1"))
    assert 'data-i="cancelThisBooking"' in html
    assert 'data-i="yesCancel"' in html and 'data-i="noKeep"' in html
    assert list(bookings.status.values()) == ["Booked"]  # asking changes nothing


def test_the_cancel_question_is_only_for_my_own_booked_activity(browser):
    browser.login("rani")
    html = text(browser.get("/activities?category=social&cancel=1"))  # not booked
    assert 'data-i="cancelThisBooking"' not in html


# --- the SQL the real store sends --------------------------------------------------------------


class ScriptedCursor:
    """Answers each fetchone in turn and records every statement."""

    def __init__(self, answers, rowcount=1):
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

    def rollback(self):
        self.events.append("rollback")

    def close(self):
        self.events.append("close")


def sql_store(answers, rowcount=1):
    cursor = ScriptedCursor(answers, rowcount)
    connection = ScriptedConnection(cursor)
    return SqlBookingStore(lambda: connection), cursor, connection


FUTURE = datetime(2026, 12, 17, 6, 0)


def test_booking_locks_the_activity_before_counting_places():
    store, cursor, _ = sql_store([(5, FUTURE, None), None, (2,)])
    assert store.book(7, 1, START) == BOOKED
    first, _second, third, fourth = (c[0] for c in cursor.calls)
    assert "UPDLOCK" in first and "HOLDLOCK" in first and "FROM activities" in first
    assert "COUNT(*)" in third
    assert "INSERT INTO bookings" in fourth


def test_a_successful_booking_commits_once_and_closes():
    store, _cursor, connection = sql_store([(5, FUTURE, None), None, (2,)])
    store.book(7, 1, START)
    assert connection.events == ["commit", "close"]


def test_booking_sends_every_value_as_a_parameter():
    store, cursor, _ = sql_store([(5, FUTURE, None), None, (2,)])
    store.book(7, 1, START)
    assert cursor.calls[0][1] == (1,)
    assert cursor.calls[1][1] == (1, 7)
    assert cursor.calls[3][1] == (7, 1)
    for sql, _params in cursor.calls:
        assert not re.search(r"\b7\b", sql)


def test_a_full_activity_is_refused_and_nothing_is_written():
    store, cursor, connection = sql_store([(5, FUTURE, None), None, (5,)])
    assert store.book(7, 1, START) == FULL
    assert len(cursor.calls) == 3
    assert connection.events == ["rollback", "close"]


def test_an_existing_booking_is_refused_before_counting():
    store, cursor, connection = sql_store([(5, FUTURE, None), ("Booked",)])
    assert store.book(7, 1, START) == ALREADY
    assert len(cursor.calls) == 2
    assert connection.events == ["rollback", "close"]


def test_a_missing_or_started_activity_is_closed():
    assert sql_store([None])[0].book(7, 1, START) == CLOSED
    assert sql_store([(5, datetime(2026, 1, 1), None)])[0].book(7, 1, START) == CLOSED


def test_a_cancelled_booking_is_switched_back_on_not_inserted_again():
    store, cursor, _ = sql_store([(5, FUTURE, None), ("Cancelled",), (2,)])
    assert store.book(7, 1, START) == BOOKED
    last = cursor.calls[-1][0]
    assert last.startswith("UPDATE bookings SET status = 'Booked'")
    assert not any("INSERT" in c[0] for c in cursor.calls)


def test_an_error_while_booking_rolls_back_and_closes():
    class Broken(ScriptedCursor):
        def execute(self, sql, params=()):
            raise RuntimeError("boom")

    connection = ScriptedConnection(Broken([]))
    with pytest.raises(RuntimeError):
        SqlBookingStore(lambda: connection).book(7, 1, START)
    assert connection.events == ["rollback", "close"]


def test_cancel_only_touches_this_seniors_active_booking_that_has_not_started():
    store, cursor, connection = sql_store([])
    assert store.cancel(7, 1, START) is True
    sql, params = cursor.calls[0]
    assert "senior_id = ?" in sql and "status = 'Booked'" in sql and "starts_at >= ?" in sql
    assert params == (7, 1, START)
    assert connection.events == ["commit", "close"]


def test_cancel_reports_when_nothing_changed():
    store, _, _ = sql_store([], rowcount=0)
    assert store.cancel(7, 1, START) is False


def test_mine_filters_to_this_senior_and_maps_rows():
    store, cursor, _ = sql_store([[(1, "Craft hour", "Room 2", FUTURE)]])
    assert store.mine(7, START) == [
        {"activity_id": 1, "title": "Craft hour", "place": "Room 2", "starts_at": FUTURE}
    ]
    assert cursor.calls[0][1] == (7, START)
    assert "ORDER BY a.starts_at" in cursor.calls[0][0]
