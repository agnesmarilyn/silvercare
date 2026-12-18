"""Administrator screens for activities and bookings: access and the SQL."""

import re
from datetime import datetime

import pytest
from test_auth import GOOD_PASSWORD, KEY, Browser, Clock, FakeStore

from silvercare import create_app
from silvercare.admin import SqlAdminStore

ACTIVITY = {
    "id": 1,
    "title": "Craft hour",
    "place": "Community Club",
    "starts_at": datetime(2026, 12, 17, 6, 0),
    "capacity": 5,
    "booked": 2,
    "category": "arts",
}


class FakeAdminStore:
    def __init__(self):
        self.activity_rows = [dict(ACTIVITY)]
        self.booking_rows = [
            {
                "id": 1,
                "senior": "Rani Devi",
                "title": "Craft hour",
                "status": "Booked",
                "starts_at": datetime(2026, 12, 17, 6, 0),
            }
        ]
        self.next_id = 2
        self.reordered = None

    def activities(self):
        return [dict(a) for a in self.activity_rows]

    def bookings(self):
        return [dict(b) for b in self.booking_rows]

    def create_activity(self, title, place, starts_at, capacity, category="social",
                        getting_there="", step_free=False):
        activity = {
            "id": self.next_id,
            "title": title,
            "place": place,
            "starts_at": starts_at,
            "capacity": capacity,
            "booked": 0,
            "category": category,
            "getting_there": getting_there,
            "step_free": step_free,
        }
        self.next_id += 1
        self.activity_rows.append(activity)
        return activity["id"]

    def update_activity(self, activity_id, title, place, starts_at, capacity, category="social",
                        getting_there="", step_free=False):
        for activity in self.activity_rows:
            if activity["id"] == activity_id:
                activity.update(title=title, place=place, starts_at=starts_at, capacity=capacity,
                                category=category, getting_there=getting_there, step_free=step_free)
                return True
        return False

    def delete_activity(self, activity_id):
        for activity in self.activity_rows:
            if activity["id"] == activity_id:
                if activity["booked"] > 0:
                    return "booked"
                self.activity_rows.remove(activity)
                return "deleted"
        return "missing"

    def reorder(self, activity_ids):
        self.reordered = list(activity_ids)


@pytest.fixture
def store():
    store = FakeStore()
    store.add("rani", GOOD_PASSWORD, display_name="Rani Devi")
    store.add("boss", GOOD_PASSWORD, role="Administrator", display_name="The Boss")
    return store


@pytest.fixture
def admin_store():
    return FakeAdminStore()


@pytest.fixture
def browser(store, admin_store):
    app = create_app(
        store=store,
        admin_store=admin_store,
        clock=Clock(),
        environ={"SILVERCARE_SECRET_KEY": KEY},
    )
    app.testing = True
    return Browser(app)


def token(browser):
    html = browser.get("/account").get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


def activities_page(browser):
    response = browser.get("/admin/activities")
    assert response.status_code == 200
    return response.get_data(as_text=True)


# --- who may use it ---------------------------------------------------------


def test_a_visitor_is_sent_to_sign_in(browser):
    assert browser.get("/admin/activities").status_code == 302
    assert browser.get("/admin/bookings").status_code == 302


def test_a_senior_gets_not_found(browser):
    browser.login("rani")
    assert browser.get("/admin/activities").status_code == 404
    assert browser.get("/admin/bookings").status_code == 404


def test_an_administrator_sees_activities_and_bookings(browser):
    browser.login("boss")
    html = activities_page(browser)
    assert "Craft hour" in html
    assert "2 of 5 booked" in html
    bookings = browser.get("/admin/bookings").get_data(as_text=True)
    assert "Rani Devi" in bookings


# --- creating and editing ---------------------------------------------------


def test_an_administrator_creates_an_activity(browser, admin_store, store):
    browser.login("boss")
    response = browser.post(
        "/admin/activities",
        {
            "csrf_token": token(browser),
            "title": "Karaoke",
            "place": "Hall",
            "starts_at": "2026-12-20 15:00",
            "capacity": "10",
            "category": "arts",
        },
    )
    assert response.status_code == 302
    assert any(a["title"] == "Karaoke" for a in admin_store.activity_rows)
    assert any(action == "activity.create" for _a, action, _r in store.events)


def test_an_unknown_category_is_refused(browser, admin_store):
    browser.login("boss")
    response = browser.post(
        "/admin/activities",
        {
            "csrf_token": token(browser),
            "title": "Karaoke",
            "place": "Hall",
            "starts_at": "2026-12-20 15:00",
            "capacity": "10",
            "category": "nonsense",
        },
    )
    assert response.status_code == 400
    assert len(admin_store.activity_rows) == 1


def test_a_bad_activity_form_is_refused(browser, admin_store):
    browser.login("boss")
    response = browser.post(
        "/admin/activities",
        {
            "csrf_token": token(browser),
            "title": "X",
            "place": "Hall",
            "starts_at": "not a date",
            "capacity": "0",
        },
    )
    assert response.status_code == 400
    assert len(admin_store.activity_rows) == 1


def test_an_administrator_edits_an_activity(browser, admin_store):
    browser.login("boss")
    response = browser.post(
        "/admin/activities/1/edit",
        {
            "csrf_token": token(browser),
            "title": "Craft hour plus",
            "place": "New Hall",
            "starts_at": "2026-12-18 10:00",
            "capacity": "8",
            "category": "exercise",
        },
    )
    assert response.status_code == 302
    assert admin_store.activity_rows[0]["title"] == "Craft hour plus"
    assert admin_store.activity_rows[0]["category"] == "exercise"


def test_an_administrator_can_reorder_activities(browser, admin_store, store):
    browser.login("boss")
    response = browser.post(
        "/admin/activities/reorder",
        {"csrf_token": token(browser), "order": "2,1"},
    )
    assert response.status_code == 302
    assert admin_store.reordered == [2, 1]
    assert any(action == "activities.reorder" for _a, action, _r in store.events)


# --- deleting ---------------------------------------------------------------


def test_an_activity_with_bookings_cannot_be_deleted(browser, admin_store):
    browser.login("boss")
    response = browser.post(
        "/admin/activities/1/delete", {"csrf_token": token(browser)}
    )
    assert response.status_code == 302
    assert len(admin_store.activity_rows) == 1


def test_an_empty_activity_can_be_deleted(browser, admin_store):
    admin_store.activity_rows[0]["booked"] = 0
    browser.login("boss")
    response = browser.post(
        "/admin/activities/1/delete", {"csrf_token": token(browser)}
    )
    assert response.status_code == 302
    assert admin_store.activity_rows == []


def test_a_post_without_a_csrf_token_is_refused(browser):
    browser.login("boss")
    assert browser.post("/admin/activities", {"title": "X"}).status_code == 400


# --- the SQL the real store sends -------------------------------------------


class FakeCursor:
    def __init__(self, fetchone=None, fetchall=None, rowcount=1):
        self.calls = []
        self._fetchone = list(fetchone) if fetchone else []
        self._fetchall = fetchall or []
        self.rowcount = rowcount

    def execute(self, sql, params=()):
        self.calls.append((sql, tuple(params)))
        return self

    def fetchone(self):
        return self._fetchone.pop(0)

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
    return SqlAdminStore(lambda: connection), connection


def test_sql_store_create_sends_values_as_parameters():
    starts = datetime(2026, 12, 20, 7, 0)
    cursor = FakeCursor(fetchone=[(3,)])
    store, connection = sql_store(cursor)
    assert store.create_activity("Karaoke", "Hall", starts, 10, "arts") == 3
    sql, params = cursor.calls[0]
    assert params == ("Karaoke", "Hall", starts, 10, "arts", "", 0)
    assert "INSERT INTO activities" in sql
    assert connection.commits == 1


def test_sql_store_update_sends_values_as_parameters():
    starts = datetime(2026, 12, 20, 7, 0)
    cursor = FakeCursor(rowcount=1)
    store, _connection = sql_store(cursor)
    assert store.update_activity(7, "Karaoke", "Hall", starts, 10, "arts") is True
    sql, params = cursor.calls[0]
    assert params == ("Karaoke", "Hall", starts, 10, "arts", "", 0, 7)
    assert "UPDATE activities SET" in sql


def test_sql_store_delete_removes_an_activity_with_no_booking_rows():
    cursor = FakeCursor(rowcount=1)
    store, connection = sql_store(cursor)
    assert store.delete_activity(7) == "deleted"
    assert connection.commits == 1
    assert connection.closed


def test_sql_store_delete_is_blocked_by_any_booking_row_not_only_active_ones():
    # A cancelled booking stays as a row and its foreign key would stop the delete
    # with a database error (a 500 page), so the check must not filter on status.
    cursor = FakeCursor(fetchone=[(1,)], rowcount=0)
    store, connection = sql_store(cursor)
    assert store.delete_activity(7) == "booked"
    delete_sql = cursor.calls[0][0]
    assert "NOT EXISTS" in delete_sql
    assert "status" not in delete_sql
    assert connection.commits == 0
    assert connection.closed


def test_sql_store_delete_reports_a_missing_activity():
    cursor = FakeCursor(fetchone=[(0,)], rowcount=0)
    store, _connection = sql_store(cursor)
    assert store.delete_activity(7) == "missing"


def test_sql_store_bookings_reads_with_a_join():
    cursor = FakeCursor(fetchall=[])
    store, _connection = sql_store(cursor)
    assert store.bookings() == []
    sql = cursor.calls[0][0]
    assert sql.upper().lstrip().startswith("SELECT")
    assert "JOIN users" in sql
    assert "JOIN activities" in sql
    for word in ("INSERT", "UPDATE", "DELETE"):
        assert word not in sql.upper()


def test_sql_store_reorder_writes_each_position():
    cursor = FakeCursor()
    store, connection = sql_store(cursor)
    store.reorder([3, 1])
    assert cursor.calls[0][1] == (0, 3)
    assert cursor.calls[1][1] == (1, 1)
    assert "UPDATE activities SET sort_order" in cursor.calls[0][0]
    assert connection.commits == 1


def test_sql_store_activities_orders_by_the_dragged_order_first():
    cursor = FakeCursor(fetchall=[])
    store, _connection = sql_store(cursor)
    assert store.activities() == []
    sql = cursor.calls[0][0]
    assert "ORDER BY a.sort_order" in sql
