"""The activities page: who can see it, what it shows, and the SQL behind it.

Like test_auth.py, these tests use an in-memory stand-in for the database.
"""

from datetime import datetime

import pytest
from test_auth import GOOD_PASSWORD, KEY, START, Browser, Clock, FakeDetails, FakeStore

from silvercare import create_app
from silvercare.activities import SqlActivityStore

# 06:00 UTC is 14:00 in Singapore.
CRAFT = {
    "id": 1,
    "title": "Craft hour",
    "place": "Community Club, Room 2",
    "starts_at": datetime(2026, 12, 17, 6, 0),
    "capacity": 5,
    "booked": 2,
    "category": "social",
}
FULL = {**CRAFT, "id": 2, "title": "Karaoke afternoon", "capacity": 20, "booked": 20}


class FakeActivities:
    def __init__(self, rows):
        self.rows = rows
        self.asked_at = None

    def upcoming(self, now):
        self.asked_at = now
        return [dict(row) for row in self.rows if row["starts_at"] >= now]


class NoBookings:
    def mine(self, senior_id, now):
        return []


@pytest.fixture
def activities():
    return FakeActivities([CRAFT, FULL])


@pytest.fixture
def store():
    store = FakeStore()
    store.add("rani", GOOD_PASSWORD, display_name="Rani Devi")
    store.add("boss", GOOD_PASSWORD, role="Administrator", display_name="The Boss")
    return store


@pytest.fixture
def browser(store, activities):
    app = create_app(
        store=store,
        details_store=FakeDetails(store),
        activity_store=activities,
        booking_store=NoBookings(),
        clock=Clock(),
        environ={"SILVERCARE_SECRET_KEY": KEY},
    )
    app.testing = True
    return Browser(app)


def page(browser, category="social"):
    response = browser.get(f"/activities?category={category}")
    assert response.status_code == 200
    return response.get_data(as_text=True)


def test_signed_in_page_has_language_and_display_controls(browser):
    browser.login("rani")
    html = page(browser)
    assert 'id="openLang"' in html
    assert 'data-lang="zh"' in html
    assert 'id="larger"' in html
    assert 'id="smaller"' in html
    assert 'id="contrast"' in html
    assert 'id="darkMode"' in html
    assert 'id="translations"' in html
    assert 'src="/static/page.js"' in html


# --- who may see it ---------------------------------------------------------------------------


def test_the_main_page_shows_a_card_for_each_category(browser):
    browser.login("rani")
    html = page(browser, category="")
    for name in ("Exercise", "Learning", "Social &amp; Leisure", "Arts &amp; Music"):
        assert name in html
    assert "<h2 data-db=\"act:Craft hour\">" not in html  # activities appear only inside a category
    assert 'href="/activities?category=social"' in html


def test_a_category_card_counts_its_activities(browser):
    browser.login("rani")
    html = page(browser, category="")
    assert 'data-n="2"' in html  # Craft hour and Karaoke are both "social"


def test_a_category_page_lists_only_that_category(browser, activities):
    activities.rows = [CRAFT, {**CRAFT, "id": 3, "title": "Tai chi", "category": "exercise"}]
    browser.login("rani")
    html = page(browser, category="exercise")
    assert "Tai chi" in html
    assert "<h2 data-db=\"act:Craft hour\">" not in html
    assert "All activities" in html


def test_an_unknown_category_shows_the_category_cards(browser):
    browser.login("rani")
    html = page(browser, category="nonsense")
    assert "<h2 data-db=\"act:Craft hour\">" not in html
    assert 'href="/activities?category=exercise"' in html


def test_an_activity_without_a_category_counts_as_social(browser, activities):
    row = {k: v for k, v in CRAFT.items() if k != "category"}
    activities.rows = [row]
    browser.login("rani")
    assert "Craft hour" in page(browser, category="social")


def test_a_visitor_who_is_not_signed_in_is_sent_to_sign_in(browser):
    response = browser.get("/activities")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_a_signed_in_senior_can_see_the_page(browser):
    browser.login("rani")
    assert "Craft hour" in page(browser)


def test_an_administrator_can_see_the_page_too(browser):
    browser.login("boss")
    assert "Craft hour" in page(browser)


def test_the_page_is_not_cached(browser):
    browser.login("rani")
    assert browser.get("/activities").headers["Cache-Control"] == "no-store"


# --- what it shows ----------------------------------------------------------------------------


def test_it_shows_title_place_and_singapore_time(browser):
    browser.login("rani")
    html = page(browser)
    assert "Community Club, Room 2" in html
    assert "Thu 17 Dec" in html
    assert "2:00 pm" in html
    assert 'data-datetime="2026-12-17T06:00:00+00:00"' in html


def test_it_says_how_many_places_are_left(browser):
    browser.login("rani")
    assert "3 places left" in page(browser)


def test_one_place_left_is_singular(browser, activities):
    activities.rows = [{**CRAFT, "booked": 4}]
    browser.login("rani")
    assert "1 place left" in page(browser)


def test_a_full_activity_says_full(browser):
    browser.login("rani")
    html = page(browser)
    assert "Karaoke afternoon" in html
    assert "Full" in html


def test_places_left_never_goes_below_zero(browser, activities):
    activities.rows = [{**CRAFT, "booked": 9}]
    browser.login("rani")
    html = page(browser)
    title = '<h2 data-db="act:Craft hour">'
    title_position = html.index(title)
    card_start = html.rfind("<article", 0, title_position)
    card_end = html.index("</article>", title_position)
    card = html[card_start:card_end]
    assert '<span class="tag" data-i="full">Full</span>' in card


def test_it_asks_only_for_activities_from_now_on(browser, activities):
    browser.login("rani")
    page(browser)
    assert activities.asked_at == START


def test_a_past_activity_is_not_listed(browser, activities):
    activities.rows = [{**CRAFT, "starts_at": datetime(2026, 12, 1, 6, 0)}]
    browser.login("rani")
    html = page(browser)
    assert "<h2 data-db=\"act:Craft hour\">" not in html
    assert "No activities has been planned." in html


def test_text_from_the_database_is_escaped(browser, activities):
    activities.rows = [{**CRAFT, "title": "<script>alert(1)</script>"}]
    browser.login("rani")
    html = page(browser)
    assert "<script>alert(1)" not in html
    assert "&lt;script&gt;" in html


def test_the_account_page_links_to_the_activities_page(browser):
    browser.login("rani")
    assert 'href="/activities"' in browser.get("/account").get_data(as_text=True)


# --- the SQL the real store sends --------------------------------------------------------------


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows
        self.calls = []

    def execute(self, sql, params=()):
        self.calls.append((sql, tuple(params)))
        return self

    def fetchall(self):
        return self.rows


class FakeConnection:
    def __init__(self, cursor):
        self._cursor = cursor
        self.closed = False

    def cursor(self):
        return self._cursor

    def close(self):
        self.closed = True


def sql_store(rows):
    cursor = FakeCursor(rows)
    connection = FakeConnection(cursor)
    return SqlActivityStore(lambda: connection), cursor, connection


def test_sql_store_sends_the_time_as_a_parameter():
    store, cursor, connection = sql_store([])
    store.upcoming(START)
    sql, params = cursor.calls[0]
    assert params == (START,)
    assert "2026" not in sql
    assert connection.closed


def test_sql_store_only_reads():
    store, cursor, _ = sql_store([])
    store.upcoming(START)
    sql = cursor.calls[0][0].upper()
    assert sql.lstrip().startswith("SELECT")
    for word in ("INSERT", "UPDATE", "DELETE", "DROP", "ALTER"):
        assert word not in sql


def test_sql_store_counts_only_active_bookings_and_sorts_by_time():
    store, cursor, _ = sql_store([])
    store.upcoming(START)
    sql = cursor.calls[0][0]
    assert "'Booked'" in sql
    assert "ORDER BY" in sql.upper()


def test_sql_store_maps_rows_to_activities():
    row = (1, "Craft hour", "Community Club, Room 2", datetime(2026, 12, 17, 6, 0), 5, 2, "social",
           "Bus 71 to Ang Mo Kio", True)
    store, _, _ = sql_store([row])
    assert store.upcoming(START) == [{**CRAFT, "getting_there": "Bus 71 to Ang Mo Kio", "step_free": True}]
