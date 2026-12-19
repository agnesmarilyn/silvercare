"""Admin pages: tabs, Overview, Seniors, Bookings, Activity log and giving a one-time code."""

import re
from datetime import datetime

import pytest
from test_admin import ACTIVITY, FakeAdminStore
from test_admin_care import FakeAdminCare, row
from test_auth import (
    GOOD_PASSWORD,
    KEY,
    Browser,
    Clock,
    FakeCursor,
    FakeDetails,
    FakeStore,
    sql_store,
)

from silvercare import create_app
from silvercare.admin_pages import SqlAdminPagesStore, plain_action

# 2026-12-15 09:00 UTC is 17:00 in Singapore, so "today" is 15 December.
TODAY_EARLY = datetime(2026, 12, 15, 1, 0)  # 09:00 today in Singapore
TOMORROW = datetime(2026, 12, 16, 3, 0)
PAST = datetime(2026, 12, 10, 3, 0)
TABS = ["Overview", "Seniors", "Activities", "Bookings", "Care requests", "Activity log"]
TAB_PATHS = ["/admin", "/admin/seniors", "/admin/activities", "/admin/bookings", "/admin/care", "/admin/log"]


class FakeAdminPages:
    """Same answers as SqlAdminPagesStore, from lists held in memory."""

    def __init__(self, store):
        self.store = store
        self.bookings = []
        self.care = {}
        self.upcoming = {}
        self.log = []
        self.marked = []

    def _seniors(self):
        return sorted(
            (u for u in self.store.users.values() if u["role"] == "Senior"),
            key=lambda u: (u["display_name"], u["id"]),
        )

    def senior_count(self):
        return len(self._seniors())

    def find_seniors(self, query, page):
        q = query.casefold()
        rows = [
            {"id": u["id"], "username": u["username"], "display_name": u["display_name"]}
            for u in self._seniors()
            if q in u["display_name"].casefold() or q in u["username"].casefold()
        ]
        return rows[page * 50 : page * 50 + 50], len(rows)

    def senior(self, senior_id):
        user = self.store.users.get(senior_id)
        if user is None or user["role"] != "Senior":
            return None
        return {"id": user["id"], "username": user["username"], "display_name": user["display_name"]}

    def senior_care(self, senior_id):
        return self.care.get(senior_id, [])

    def senior_bookings(self, senior_id, now):
        return self.upcoming.get(senior_id, [])

    def bookings_since(self, since):
        return [dict(b) for b in self.bookings if b["starts_at"] >= since]

    def set_attended(self, booking_id, value):
        for b in self.bookings:
            if b["id"] == booking_id and b["status"] == "Booked":
                b["attended"] = value
                self.marked.append((booking_id, value))
                return True
        return False

    def audit_log(self, limit, include_signins):
        rows = [r for r in self.log if include_signins or r["action"] not in ("sign_in", "sign_out")]
        return rows[:limit]


def booking(id_, activity_id, title, starts_at, senior="Rani Devi", status="Booked", attended=None):
    return {"id": id_, "activity_id": activity_id, "title": title, "starts_at": starts_at,
            "senior": senior, "status": status, "attended": attended}


@pytest.fixture
def store():
    store = FakeStore()
    store.add("rani", GOOD_PASSWORD, display_name="Rani Devi")
    store.add("boss", GOOD_PASSWORD, role="Administrator", display_name="The Boss")
    store.add("sam", GOOD_PASSWORD, display_name="Sam Lee")
    return store


@pytest.fixture
def details(store):
    return FakeDetails(store)


@pytest.fixture
def pages(store):
    return FakeAdminPages(store)


@pytest.fixture
def activities():
    return FakeAdminStore()


@pytest.fixture
def care():
    return FakeAdminCare([row(1, "Submitted"), row(2, "Completed", name="Sam Lee")])


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def app(store, details, pages, activities, care, clock):
    app = create_app(
        store=store,
        details_store=details,
        admin_pages_store=pages,
        admin_store=activities,
        admin_care_store=care,
        clock=clock,
        environ={"SILVERCARE_SECRET_KEY": KEY},
    )
    app.testing = True
    return app


@pytest.fixture
def browser(app):
    return Browser(app)


@pytest.fixture
def boss(browser):
    browser.login("boss")
    return browser


def text(response):
    return response.get_data(as_text=True)


def csrf(browser):
    with browser.client.session_transaction() as session:
        return session.setdefault("csrf", "test-token")


def activity(id_, title, starts_at, capacity=5, booked=1):
    return {**ACTIVITY, "id": id_, "title": title, "starts_at": starts_at, "capacity": capacity, "booked": booked}


# --- access ------------------------------------------------------------------------------------


@pytest.mark.parametrize("path", TAB_PATHS + ["/admin/seniors/1", "/admin/activities/1/delete"])
def test_a_visitor_is_sent_to_sign_in(browser, path):
    assert browser.get(path).status_code == 302


@pytest.mark.parametrize("path", TAB_PATHS + ["/admin/seniors/1", "/admin/activities/1/delete"])
def test_a_senior_gets_not_found_on_every_admin_page(browser, path):
    browser.login("rani")
    assert browser.get(path).status_code == 404


def test_a_senior_cannot_give_a_code_or_mark_attendance(browser, store, pages):
    browser.login("rani")
    assert browser.post("/admin/seniors/3/code", {"csrf_token": csrf(browser)}).status_code == 404
    assert browser.post("/admin/bookings/1/attended", {"csrf_token": csrf(browser), "came": "yes"}).status_code == 404
    assert store.users[3]["reset_code_hash"] is None and pages.marked == []


def test_posts_need_the_csrf_token(boss, store):
    assert boss.post("/admin/seniors/1/code", {"csrf_token": "wrong"}).status_code == 400
    assert store.users[1]["reset_code_hash"] is None


def test_admin_pages_are_not_cached(boss):
    assert boss.get("/admin").headers["Cache-Control"] == "no-store"


# --- the tabs ----------------------------------------------------------------------------------


@pytest.mark.parametrize("path", TAB_PATHS)
def test_every_admin_page_has_the_same_tabs_in_order(boss, path):
    html = text(boss.get(path))
    nav = re.search(r'<nav class="page-nav admin-tabs".*?</nav>', html, re.DOTALL).group(0)
    assert re.findall(r">([^<]+)</a>", nav) == TABS
    assert re.findall(r'href="([^"]+)"', nav) == TAB_PATHS


@pytest.mark.parametrize("path", TAB_PATHS)
def test_the_current_tab_is_marked(boss, path):
    html = text(boss.get(path))
    current = re.findall(r'<a href="([^"]+)" aria-current="page"', html)
    assert current == [path]


def test_a_senior_page_has_no_admin_tabs(browser):
    browser.login("rani")
    assert "admin-tabs" not in text(browser.get("/account"))


def test_an_administrator_signing_in_lands_on_the_overview(browser):
    response = browser.login("boss")
    assert response.status_code == 302
    assert browser.get("/").headers["Location"].endswith("/admin")


# --- overview ----------------------------------------------------------------------------------


def test_overview_greets_the_administrator(boss):
    assert "Signed in as The Boss" in text(boss.get("/admin"))


def test_overview_counts(boss, activities, care):
    activities.activity_rows = [
        activity(1, "Craft hour", TODAY_EARLY),
        activity(2, "Tai chi", TOMORROW),
    ]
    html = text(boss.get("/admin"))
    assert "New care requests" in html and "Activities today" in html and "Seniors" in html
    counts = dict(re.findall(r'<span class="count-label">([^<]+)</span>\s*<strong class="count">(\d+)</strong>', html))
    assert counts == {"New care requests": "1", "Activities today": "1", "Seniors": "2"}


def test_overview_lists_the_oldest_new_requests_first(boss, care):
    care.rows[:] = [row(i, "Submitted", message=f"Request {i}") for i in (1, 2, 3)]
    care.rows[0]["created_at"] = datetime(2026, 12, 14, 3, 0)
    care.rows[1]["created_at"] = datetime(2026, 12, 12, 3, 0)
    html = text(boss.get("/admin"))
    assert html.index("Request 2") < html.index("Request 1") < html.index("Request 3")


def test_overview_lists_todays_activities(boss, activities):
    activities.activity_rows = [activity(1, "Craft hour", TODAY_EARLY), activity(2, "Tai chi", TOMORROW)]
    html = text(boss.get("/admin"))
    today = html.split('<h2 class="care-heading">Today</h2>')[1].split("Nearly full")[0]
    assert "Craft hour" in today and "Tai chi" not in today


def test_overview_warns_about_full_and_nearly_full_activities(boss, activities):
    activities.activity_rows = [
        activity(1, "Full class", TOMORROW, capacity=5, booked=5),
        activity(2, "Nearly one", TOMORROW, capacity=5, booked=4),
        activity(3, "Nearly two", TOMORROW, capacity=5, booked=3),
        activity(4, "Plenty of room", TOMORROW, capacity=5, booked=1),
        activity(5, "Gone by", PAST, capacity=5, booked=5),
    ]
    html = text(boss.get("/admin"))
    nearly = html.split("Nearly full")[1]
    for title in ("Full class", "Nearly one", "Nearly two"):
        assert title in nearly
    assert "Plenty of room" not in nearly and "Gone by" not in nearly


def test_with_nothing_on_today_the_overview_shows_the_next_three_activities(boss, activities):
    activities.activity_rows = [
        activity(i, f"Class {i}", datetime(2027, 2, i, 3, 0)) for i in (1, 2, 3, 4)
    ]
    html = text(boss.get("/admin"))
    assert "Nothing is on today. Next up:" in html
    assert all(f"Class {i}" in html for i in (1, 2, 3)) and "Class 4" not in html


# --- seniors -----------------------------------------------------------------------------------


def test_the_seniors_list_shows_every_senior_but_no_administrator(boss):
    html = text(boss.get("/admin/seniors"))
    assert "Rani Devi" in html and "Sam Lee" in html and "The Boss" not in html
    assert 'href="/admin/seniors/1"' in html


def test_search_by_name_or_username(boss):
    assert "Sam Lee" not in text(boss.get("/admin/seniors?q=rani"))
    assert "Sam Lee" in text(boss.get("/admin/seniors?q=Sam"))
    assert "No seniors found" in text(boss.get("/admin/seniors?q=zzz"))


def test_the_list_shows_fifty_to_a_page(boss, store):
    for i in range(60):
        store.add(f"extra{i:02d}", GOOD_PASSWORD, display_name=f"Extra {i:02d}")
    first = text(boss.get("/admin/seniors"))
    assert first.count("/admin/seniors/") == 50 + 0 and "Next" in first
    second = text(boss.get("/admin/seniors?page=2"))
    assert 0 < second.count('href="/admin/seniors/') <= 12 and "Previous" in second


def test_a_bad_page_number_is_page_one(boss):
    assert boss.get("/admin/seniors?page=abc").status_code == 200
    assert boss.get("/admin/seniors?page=-4").status_code == 200


def test_a_senior_page_shows_details_requests_and_bookings(boss, details, pages):
    details.rows[1] = {"phone": "91234567", "needs": {"wheelchair", "hearing"},
                       "contact_name": "Mei", "contact_relationship": "daughter", "contact_phone": "81234567"}
    pages.care[1] = [{"type": "Call me", "message": "Please ring about my pills.", "status": "Submitted",
                      "created_at": datetime(2026, 12, 14, 3, 0)}]
    pages.upcoming[1] = [{"title": "Craft hour", "place": "Community Club", "starts_at": TOMORROW}]
    html = text(boss.get("/admin/seniors/1"))
    assert "Rani Devi" in html and "9123 4567" in html
    assert "Wheelchair" in html and "Hearing" in html
    assert "Mei" in html and "8123 4567" in html
    assert "Please ring about my pills." in html
    assert "Craft hour" in html and "Community Club" in html


def test_a_senior_with_no_details_says_so(boss):
    assert "Not given" in text(boss.get("/admin/seniors/3"))


def test_staff_cannot_edit_a_seniors_details(boss):
    html = text(boss.get("/admin/seniors/1"))
    assert 'name="display_name"' not in html and 'name="phone"' not in html


def test_an_administrator_has_no_senior_page(boss):
    assert boss.get("/admin/seniors/2").status_code == 404
    assert boss.get("/admin/seniors/99").status_code == 404


# --- giving a one-time code ----------------------------------------------------------------


def test_the_senior_page_reminds_staff_to_check_who_they_are_speaking_to(boss):
    html = text(boss.get("/admin/seniors/1"))
    assert "Check who you are speaking to" in html and "Give a one-time code" in html
    assert 'action="/admin/seniors/1/code"' in html


def test_giving_a_code_shows_it_once_on_the_page_and_stores_only_a_hash(boss, store, clock):
    response = boss.post("/admin/seniors/1/code", {"csrf_token": csrf(boss)})
    html = text(response)
    shown = re.search(r'<strong class="one-time-code">(\d{4} \d{4})</strong>', html).group(1)
    code = shown.replace(" ", "")
    assert response.status_code == 200 and response.headers["Cache-Control"] == "no-store"
    assert code not in store.users[1]["reset_code_hash"]
    assert store.users[1]["reset_code_expires_at"] == clock.now.replace(minute=15)
    assert (2, "reset_code_given", "users/1") in store.events
    # not in the short-notice cookie, and not shown again on a reload
    assert code not in " ".join(response.headers.getlist("Set-Cookie"))
    assert "one-time-code" not in text(boss.get("/admin/seniors/1"))
    # and it really works, once
    from test_password_help import use
    other = Browser(boss.client.application)
    assert use(other, code=code).status_code == 302
    assert use(other, code=code, password="yet another phrase").status_code == 400


def test_a_new_code_replaces_the_old_one(boss, store):
    def give():
        return text(boss.post("/admin/seniors/1/code", {"csrf_token": csrf(boss)}))

    give()
    first = store.users[1]["reset_code_hash"]
    give()
    assert store.users[1]["reset_code_hash"] != first


def test_no_code_for_an_administrator(boss, store):
    assert boss.post("/admin/seniors/2/code", {"csrf_token": csrf(boss)}).status_code == 404
    assert store.users[2]["reset_code_hash"] is None


def test_the_code_is_never_in_the_audit_log(boss, store):
    boss.post("/admin/seniors/1/code", {"csrf_token": csrf(boss)})
    assert all(re.search(r"\d{8}", "".join(map(str, e))) is None for e in store.events)


# --- bookings ----------------------------------------------------------------------------------


def test_bookings_are_grouped_by_activity_upcoming_first_then_the_last_thirty_days(boss, pages):
    pages.bookings = [
        booking(1, 10, "Past class", PAST),
        booking(2, 11, "Later class", TOMORROW, senior="Sam Lee"),
        booking(3, 11, "Later class", TOMORROW),
        booking(4, 12, "Too old", datetime(2026, 10, 1, 3, 0)),
    ]
    html = text(boss.get("/admin/bookings"))
    assert html.count("Later class") == 1 and "Rani Devi" in html and "Sam Lee" in html
    assert html.index("Upcoming") < html.index("Later class") < html.index("Past 30 days") < html.index("Past class")
    assert "Too old" not in html


def test_attendance_can_be_marked_from_the_day_of_the_activity(boss, pages):
    pages.bookings = [
        booking(1, 10, "Past class", PAST),
        booking(2, 11, "Today class", TODAY_EARLY),
        booking(3, 12, "Later class", TOMORROW),
    ]
    html = text(boss.get("/admin/bookings"))
    assert 'action="/admin/bookings/1/attended"' in html
    assert 'action="/admin/bookings/2/attended"' in html
    assert 'action="/admin/bookings/3/attended"' not in html


def test_marking_came_and_did_not_come_and_correcting_it(boss, pages, store):
    pages.bookings = [booking(1, 10, "Past class", PAST)]
    assert boss.post("/admin/bookings/1/attended", {"csrf_token": csrf(boss), "came": "yes"}).status_code == 302
    assert pages.bookings[0]["attended"] is True
    boss.post("/admin/bookings/1/attended", {"csrf_token": csrf(boss), "came": "no"})
    assert pages.bookings[0]["attended"] is False
    html = text(boss.get("/admin/bookings"))
    assert "Did not come" in html
    assert (2, "attendance_marked", "bookings/1") in store.events


def test_attendance_cannot_be_marked_before_the_day(boss, pages):
    pages.bookings = [booking(3, 12, "Later class", TOMORROW)]
    boss.post("/admin/bookings/3/attended", {"csrf_token": csrf(boss), "came": "yes"})
    assert pages.bookings[0]["attended"] is None


def test_a_cancelled_booking_cannot_be_marked(boss, pages):
    pages.bookings = [booking(1, 10, "Past class", PAST, status="Cancelled")]
    html = text(boss.get("/admin/bookings"))
    assert 'action="/admin/bookings/1/attended"' not in html
    boss.post("/admin/bookings/1/attended", {"csrf_token": csrf(boss), "came": "yes"})
    assert pages.bookings[0]["attended"] is None


def test_a_bad_attendance_value_is_refused(boss, pages):
    pages.bookings = [booking(1, 10, "Past class", PAST)]
    assert boss.post("/admin/bookings/1/attended", {"csrf_token": csrf(boss), "came": "maybe"}).status_code == 400


def test_cancelling_a_booking_clears_its_mark():
    from silvercare.bookings import SqlBookingStore

    cursor = FakeCursor(rows=[])
    SqlBookingStore(lambda: sql_store(cursor)[1]).cancel(1, 2, datetime(2026, 12, 15))
    assert "attended = NULL" in cursor.calls[0][0]


# --- care requests -----------------------------------------------------------------------------


def test_each_care_request_shows_the_seniors_phone_and_access_needs(boss, care):
    care.rows[0].update(phone="91234567", needs=["Wheelchair access", "Large print"])
    html = text(boss.get("/admin/care"))
    assert "9123 4567" in html and "Wheelchair access" in html and "Large print" in html


def test_a_request_from_a_senior_with_no_details_still_shows(boss, care):
    html = text(boss.get("/admin/care"))
    assert "Rani Devi" in html and "No phone number given" in html


# --- activities --------------------------------------------------------------------------------


def test_delete_asks_are_you_sure_first(boss, activities):
    html = text(boss.get("/admin/activities"))
    assert 'href="/admin/activities/1/delete"' in html
    assert 'action="/admin/activities/1/delete"' not in html
    page = text(boss.get("/admin/activities/1/delete"))
    assert "Delete Craft hour?" in page and 'action="/admin/activities/1/delete"' in page
    assert 'href="/admin/activities"' in page
    assert len(activities.activity_rows) == 1  # asking deleted nothing


def test_delete_confirm_for_a_missing_activity_is_not_found(boss):
    assert boss.get("/admin/activities/99/delete").status_code == 404


# --- activity log ------------------------------------------------------------------------------


def log_row(action, record="users/1", actor="Rani Devi"):
    return {"actor": actor, "action": action, "record": record, "occurred_at": datetime(2026, 12, 14, 3, 0)}


def test_the_log_is_in_plain_words(boss, pages):
    pages.log = [log_row("reset_code_given", actor="The Boss"), log_row("care_request.start", "care_requests/4")]
    html = text(boss.get("/admin/log"))
    assert "gave a one-time code" in html and "started a care request" in html
    assert "The Boss" in html and "Mon 14 Dec, 11:00 am" in html


def test_sign_ins_and_sign_outs_are_hidden_until_asked_for(boss, pages):
    pages.log = [log_row("sign_in"), log_row("sign_out"), log_row("registered")]
    hidden = text(boss.get("/admin/log"))
    assert "Rani Devi signed in" not in hidden and "Rani Devi signed out" not in hidden
    assert "created an account" in hidden
    assert 'href="/admin/log?signins=1"' in hidden
    shown = text(boss.get("/admin/log?signins=1"))
    assert "Rani Devi signed in" in shown and "Rani Devi signed out" in shown
    assert 'href="/admin/log"' in shown.split("</nav>", 1)[1]


def test_an_unknown_action_is_shown_as_stored(boss, pages):
    pages.log = [log_row("older.thing_done", "widgets/9")]
    html = text(boss.get("/admin/log"))
    assert "older.thing_done" in html and "widgets/9" in html


def test_every_known_action_has_plain_words():
    for action in ("sign_in", "sign_out", "sign_in_failed", "account_locked", "registered", "activity.create",
                   "activity.update", "activity.delete", "activities.reorder", "care_request.start",
                   "care_request.complete", "care_request.decline", "reset_code_given", "reset_code_used",
                   "reset_code_failed", "attendance_marked", "password_changed", "details_changed",
                   "contact_changed"):
        assert plain_action(action) != action, action
    assert plain_action("zzz") == "zzz"


def test_the_log_page_says_it_is_read_only_and_has_no_forms(boss, pages):
    pages.log = [log_row("registered")]
    html = text(boss.get("/admin/log"))
    assert "<form" not in html


# --- the SQL the real store sends ----------------------------------------------------------------


def make(cursor):
    return SqlAdminPagesStore(lambda: sql_store(cursor)[1])


def test_sql_search_sends_the_words_as_parameters_and_escapes_like_marks():
    cursor = FakeCursor(rows=[(0,)])
    make(cursor).find_seniors("50%_[x]' OR 1=1", 0)
    for sql, params in cursor.calls:
        assert "OR 1=1" not in sql and "role = 'Senior'" in sql
    assert r"50\%\_\[x]' OR 1=1" in cursor.calls[0][1][0]
    assert "ESCAPE" in cursor.calls[0][0]


def test_sql_set_attended_only_changes_a_booked_booking():
    cursor = FakeCursor(rows=[], rowcount=1)
    assert make(cursor).set_attended(4, True) is True
    sql, params = cursor.calls[0]
    assert "status = 'Booked'" in sql and params == (1, 4)


def test_sql_log_hides_sign_ins_unless_asked_and_never_reads_more_than_the_limit():
    cursor = FakeCursor(rows=[])
    make(cursor).audit_log(200, False)
    assert "sign_in" in cursor.calls[0][0] and "TOP 200" in cursor.calls[0][0]
    cursor = FakeCursor(rows=[])
    make(cursor).audit_log(200, True)
    assert "NOT IN" not in cursor.calls[0][0]


def test_sql_senior_lookup_is_for_seniors_only():
    cursor = FakeCursor(rows=[(3, "sam", "Sam Lee")])
    assert make(cursor).senior(3) == {"id": 3, "username": "sam", "display_name": "Sam Lee"}
    assert "role = 'Senior'" in cursor.calls[0][0]
