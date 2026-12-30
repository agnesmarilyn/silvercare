"""Cancelling an event (staff) and Messages (seniors): the pages, access and the whole story.

The stores are in-memory stand-ins that follow the same rules as the SQL ones.
"""

import re
from datetime import datetime, timedelta

import pytest
from test_admin import ACTIVITY, FakeAdminStore
from test_admin_care import FakeAdminCare
from test_admin_pages import FakeAdminPages
from test_auth import GOOD_PASSWORD, KEY, START, Browser, Clock, FakeDetails, FakeStore
from test_medicines import FakeMedicines

from silvercare import create_app
from silvercare.admin import CANCEL_REASON_KEYS

LATER = datetime(2026, 12, 17, 6, 0)  # 14:00 in Singapore
STARTED = datetime(2026, 12, 14, 6, 0)
REASON_WORDS = {
    "room": "The room is not available",
    "weather": "Bad weather",
    "instructor": "The instructor is unwell",
    "numbers": "Not enough people signed up",
}


class World:
    """The bookings and messages behind both stand-in stores."""

    def __init__(self, store):
        self.store = store
        self.bookings = {}  # activity id -> list of senior ids still booked
        self.messages = []  # dicts: id, senior_id, activity_id, created_at, read_at
        self.next_id = 1

    def sync_unread(self):
        for user in self.store.users.values():
            user["unread_messages"] = sum(
                1 for m in self.messages if m["senior_id"] == user["id"] and m["read_at"] is None
            )


class CancellingAdminStore(FakeAdminStore):
    def __init__(self, world):
        super().__init__()
        self.world = world

    def activities(self):
        rows = super().activities()
        for row in rows:
            row["booked"] = len(self.world.bookings.get(row["id"], []))
            row["told"] = sum(1 for m in self.world.messages if m["activity_id"] == row["id"])
        return rows

    def cancel_activity(self, activity_id, reason, now):
        row = next((a for a in self.activity_rows if a["id"] == activity_id), None)
        if row is None:
            return "missing", 0
        if row["starts_at"] < now:
            return "started", 0
        if row.get("cancelled_at") is not None:
            return "already", 0
        row.update(cancelled_at=now, cancel_reason=reason)
        seniors = self.world.bookings.pop(activity_id, [])
        for senior_id in seniors:
            self.world.messages.append(
                {"id": self.world.next_id, "senior_id": senior_id, "activity_id": activity_id,
                 "created_at": now, "read_at": None}
            )
            self.world.next_id += 1
        self.world.sync_unread()
        return "cancelled", len(seniors)


class FakeMessages:
    def __init__(self, world, admin_store):
        self.world = world
        self.admin_store = admin_store

    def _activity(self, activity_id):
        return next(a for a in self.admin_store.activity_rows if a["id"] == activity_id)

    def _shape(self, m):
        a = self._activity(m["activity_id"])
        return {"id": m["id"], "activity_id": a["id"], "title": a["title"], "place": a["place"],
                "starts_at": a["starts_at"], "cancel_reason": a.get("cancel_reason"),
                "created_at": m["created_at"], "read": m["read_at"] is not None}

    def inbox(self, senior_id):
        mine = [m for m in self.world.messages if m["senior_id"] == senior_id]
        return [self._shape(m) for m in sorted(mine, key=lambda m: (m["created_at"], m["id"]), reverse=True)]

    def for_home(self, senior_id, from_time, limit):
        found = [m for m in self.inbox(senior_id) if not m["read"] and m["starts_at"] >= from_time]
        return found[:limit]

    def mark_read(self, senior_id, message_id, now):
        for m in self.world.messages:
            if m["id"] == message_id and m["senior_id"] == senior_id and m["read_at"] is None:
                m["read_at"] = now
                self.world.sync_unread()
                return True
        return False

    def told(self, activity_id):
        return [
            {"senior": self.world.store.users[m["senior_id"]]["display_name"],
             "phone": "91234567" if m["senior_id"] == 1 else None, "read": m["read_at"] is not None}
            for m in self.world.messages if m["activity_id"] == activity_id
        ]


@pytest.fixture
def store():
    store = FakeStore()
    store.add("rani", GOOD_PASSWORD, display_name="Rani Devi")
    store.add("sam", GOOD_PASSWORD, display_name="Sam Lee")
    store.add("boss", GOOD_PASSWORD, role="Administrator", display_name="The Boss")
    return store


@pytest.fixture
def world(store):
    world = World(store)
    world.bookings[1] = [1, 2]  # Rani and Sam are signed up to event 1
    return world


@pytest.fixture
def admin_store(world):
    admin_store = CancellingAdminStore(world)
    admin_store.activity_rows.append(
        {**ACTIVITY, "id": 2, "title": "Old class", "starts_at": STARTED, "booked": 0}
    )
    return admin_store


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def app(store, world, admin_store, clock):
    class NoBookings:
        def mine(self, senior_id, now):
            return []

    class NoReminders:
        def mine(self, senior_id):
            return []

    app = create_app(
        store=store,
        details_store=FakeDetails(store),
        admin_store=admin_store,
        admin_care_store=FakeAdminCare([]),
        admin_pages_store=FakeAdminPages(store),
        message_store=FakeMessages(world, admin_store),
        booking_store=NoBookings(),
        reminder_store=NoReminders(),
        medicine_store=FakeMedicines(),
        clock=clock,
        environ={"SILVERCARE_SECRET_KEY": KEY},
    )
    app.testing = True
    return app


@pytest.fixture
def browser(app):
    return Browser(app)


def text(response):
    return response.get_data(as_text=True)


def csrf(browser):
    with browser.client.session_transaction() as session:
        return session.setdefault("csrf", "test-token")


def staff(app):
    browser = Browser(app)
    browser.login("boss")
    return browser


def senior(app, name):
    browser = Browser(app)
    browser.login(name)
    return browser


def cancel(browser, activity_id=1, reason="weather"):
    return browser.post(
        f"/admin/activities/{activity_id}/cancel", {"csrf_token": csrf(browser), "reason": reason}
    )


# --- staff: access ------------------------------------------------------------------------------


@pytest.mark.parametrize("path", ["/admin/activities/1/cancel", "/admin/activities/1"])
def test_a_visitor_is_sent_to_sign_in(browser, path):
    assert browser.get(path).status_code == 302


@pytest.mark.parametrize("path", ["/admin/activities/1/cancel", "/admin/activities/1"])
def test_a_senior_gets_not_found(app, path):
    assert senior(app, "rani").get(path).status_code == 404


def test_a_senior_cannot_cancel_an_event(app, admin_store, world):
    rani = senior(app, "rani")
    assert cancel(rani).status_code == 404
    assert admin_store.activity_rows[0].get("cancelled_at") is None and world.messages == []


def test_cancelling_needs_the_csrf_token(app, admin_store):
    boss = staff(app)
    assert boss.post("/admin/activities/1/cancel", {"csrf_token": "wrong", "reason": "weather"}).status_code == 400
    assert admin_store.activity_rows[0].get("cancelled_at") is None


# --- staff: the list ----------------------------------------------------------------------------


def test_the_list_offers_cancel_only_for_an_event_that_has_not_started(app):
    html = text(staff(app).get("/admin/activities"))
    assert 'href="/admin/activities/1/cancel"' in html
    assert 'href="/admin/activities/2/cancel"' not in html


def test_a_cancelled_event_stays_in_the_list_marked_cancelled_without_edit_or_cancel(app):
    boss = staff(app)
    cancel(boss)
    html = text(boss.get("/admin/activities"))
    assert "Craft hour" in html and '<span class="tag">Cancelled</span>' in html
    assert 'href="/admin/activities/1/edit"' not in html and 'href="/admin/activities/1/cancel"' not in html
    assert 'href="/admin/activities/1"' in html  # who was told
    assert "2 of 5 booked" not in html


# --- staff: the confirm page --------------------------------------------------------------------


def test_the_cancel_page_has_the_four_reasons_the_number_told_and_a_warning(app):
    html = text(staff(app).get("/admin/activities/1/cancel"))
    for key, words in REASON_WORDS.items():
        assert f'value="{key}"' in html and words in html
    assert "2 people will be told" in html
    assert "cannot be undone" in html and "create a new event" in html
    assert 'action="/admin/activities/1/cancel"' in html and 'href="/admin/activities"' in html


def test_one_person_is_told_in_the_singular(app, world):
    world.bookings[1] = [1]
    assert "1 person will be told" in text(staff(app).get("/admin/activities/1/cancel"))


def test_the_reasons_match_the_database_words():
    assert CANCEL_REASON_KEYS == ("room", "weather", "instructor", "numbers")


def test_asking_to_cancel_changes_nothing(app, admin_store, world):
    staff(app).get("/admin/activities/1/cancel")
    assert admin_store.activity_rows[0].get("cancelled_at") is None and world.messages == []


def test_the_cancel_page_for_a_missing_event_is_not_found(app):
    assert staff(app).get("/admin/activities/99/cancel").status_code == 404


def test_an_event_that_has_started_cannot_be_cancelled(app, admin_store):
    boss = staff(app)
    page = boss.get("/admin/activities/2/cancel")
    assert page.status_code == 302
    assert cancel(boss, 2).status_code == 302
    assert admin_store.activity_rows[1].get("cancelled_at") is None
    assert "already started" in text(boss.get("/admin/activities"))


# --- staff: cancelling --------------------------------------------------------------------------


def test_cancelling_marks_the_event_cancels_the_bookings_and_tells_everyone(app, admin_store, world, store):
    boss = staff(app)
    response = cancel(boss, 1, "instructor")
    assert response.status_code == 302 and response.headers["Location"].endswith("/admin/activities/1")
    event = admin_store.activity_rows[0]
    assert event["cancelled_at"] == START and event["cancel_reason"] == "instructor"
    assert world.bookings.get(1, []) == []
    assert sorted(m["senior_id"] for m in world.messages) == [1, 2]
    assert (3, "activity.cancel", "activities/1") in store.events
    assert "2 people were told" in text(boss.get("/admin/activities/1"))


def test_a_reason_must_be_one_of_the_four(app, admin_store):
    boss = staff(app)
    assert cancel(boss, 1, "because").status_code == 400
    assert cancel(boss, 1, "").status_code == 400
    assert admin_store.activity_rows[0].get("cancelled_at") is None


def test_cancelling_twice_tells_nobody_twice(app, world):
    boss = staff(app)
    cancel(boss)
    second = cancel(boss)
    assert second.status_code == 302
    assert len(world.messages) == 2
    assert "already cancelled" in text(boss.get("/admin/activities"))


def test_the_audit_log_never_holds_the_reason_or_the_names(app, store):
    cancel(staff(app), 1, "weather")
    assert all("weather" not in "".join(map(str, e)) and "Rani" not in "".join(map(str, e)) for e in store.events)


def test_a_cancelled_event_cannot_be_edited(app, admin_store):
    boss = staff(app)
    cancel(boss)
    assert boss.get("/admin/activities/1/edit").status_code == 302
    response = boss.post(
        "/admin/activities/1/edit",
        {"csrf_token": csrf(boss), "title": "New", "place": "P", "starts_at": "2026-12-20 10:00",
         "capacity": "5", "category": "arts"},
    )
    assert response.status_code == 302 and admin_store.activity_rows[0]["title"] == "Craft hour"


# --- staff: who was told ------------------------------------------------------------------------


def test_the_page_lists_who_was_told_whether_they_read_it_and_their_phone(app):
    boss = staff(app)
    cancel(boss)
    senior(app, "rani")  # signing in does not read the message
    html = text(boss.get("/admin/activities/1"))
    assert "Rani Devi" in html and "9123 4567" in html and "Sam Lee" in html
    assert "Not read" in html and "Read" in html
    assert "Please call anyone who has not read it." in html


def test_when_everyone_has_read_it_staff_are_told_so(app):
    boss = staff(app)
    cancel(boss)
    for name in ("rani", "sam"):
        person = senior(app, name)
        mid = re.search(r'/messages/(\d+)/read', text(person.get("/messages"))).group(1)
        person.post(f"/messages/{mid}/read", {"csrf_token": csrf(person)})
    html = text(boss.get("/admin/activities/1"))
    assert "Everyone has read it." in html and "Please call anyone" not in html


def test_an_event_that_is_not_cancelled_has_no_told_page(app):
    assert staff(app).get("/admin/activities/1").status_code == 404


def test_overview_leaves_out_a_cancelled_event(app, admin_store):
    boss = staff(app)
    assert "Old class" not in text(boss.get("/admin"))  # started already: not counted either
    soon = {**ACTIVITY, "id": 6, "title": "Evening class", "starts_at": START + timedelta(hours=3), "booked": 0}
    admin_store.activity_rows.append(soon)
    assert "Evening class" in text(boss.get("/admin"))
    cancel(boss, 6)
    assert "Evening class" not in text(boss.get("/admin"))


# --- seniors: Home ------------------------------------------------------------------------------


def test_an_unread_message_sits_on_home_with_what_why_and_two_buttons(app):
    cancel(staff(app), 1, "weather")
    html = text(senior(app, "rani").get("/"))
    assert 'data-i="messageCancelled"' in html and "Craft hour" in html and 'data-i="cancelReasonWeather"' in html
    assert 'data-i="doNotTravel"' in html
    assert re.search(r'action="/messages/\d+/read"', html) and 'name="return_to" value="home"' in html
    assert 'href="/activities"' in html and 'data-i="findAnother"' in html


def test_only_the_seniors_own_messages_show(app, world):
    cancel(staff(app))
    world.bookings[3] = []
    other = senior(app, "sam")
    html = text(other.get("/"))
    assert html.count('action="/messages/') == 1


def test_home_shows_at_most_two_newest_first_with_a_link_to_the_rest(app, admin_store, world, clock):
    for n in (3, 4, 5):
        admin_store.activity_rows.append({**ACTIVITY, "id": n, "title": f"Class {n}", "booked": 0,
                                          "starts_at": LATER + timedelta(days=n)})
        world.bookings[n] = [1]
    boss = staff(app)
    for n in (1, 3, 4, 5):
        clock.now += timedelta(minutes=1)
        cancel(boss, n)
    html = text(senior(app, "rani").get("/"))
    assert html.count('action="/messages/') == 2
    assert html.index("Class 5") < html.index("Class 4") and "Class 3" not in html
    assert 'href="/messages"' in html and 'data-i="seeAllMessages"' in html


def test_there_is_no_link_to_the_rest_when_everything_is_shown(app):
    cancel(staff(app))
    assert 'data-i="seeAllMessages"' not in text(senior(app, "rani").get("/"))


def test_home_has_no_message_when_there_is_none(app):
    html = text(senior(app, "rani").get("/"))
    assert 'data-i="messageCancelled"' not in html and 'action="/messages/' not in html


def test_once_the_events_day_has_passed_it_leaves_home_but_not_the_inbox(app, clock):
    cancel(staff(app))
    clock.now = datetime(2026, 12, 17, 15, 0)  # the same day, 23:00 in Singapore
    rani = senior(app, "rani")  # signs in again: the clock moved on
    assert 'data-i="messageCancelled"' in text(rani.get("/"))
    clock.now = datetime(2026, 12, 17, 16, 30)  # 00:30 the next day in Singapore
    rani = senior(app, "rani")
    assert 'data-i="messageCancelled"' not in text(rani.get("/"))
    assert "Craft hour" in text(rani.get("/messages"))


def test_a_read_message_leaves_home_but_stays_in_the_inbox(app):
    cancel(staff(app))
    rani = senior(app, "rani")
    mid = re.search(r"/messages/(\d+)/read", text(rani.get("/"))).group(1)
    response = rani.post(f"/messages/{mid}/read", {"csrf_token": csrf(rani), "return_to": "home"})
    assert response.status_code == 302 and response.headers["Location"].endswith("/")
    assert 'data-i="messageCancelled"' not in text(rani.get("/"))
    assert "Craft hour" in text(rani.get("/messages"))


# --- seniors: the Messages button and page -----------------------------------------------------


@pytest.mark.parametrize("path", ["/", "/bookings", "/account", "/messages"])
def test_every_senior_page_has_a_messages_button_with_the_unread_number(app, path):
    cancel(staff(app))
    html = text(senior(app, "rani").get(path))
    assert 'href="/messages"' in html and 'data-i="navMessages"' in html
    assert '<span class="message-count"' in html and ">1</span>" in html


def test_the_messages_button_shows_no_number_when_nothing_is_unread(app):
    html = text(senior(app, "rani").get("/account"))
    assert 'href="/messages"' in html and "message-count" not in html


def test_an_administrator_has_no_messages_button_or_page(app):
    boss = staff(app)
    assert 'href="/messages"' not in text(boss.get("/admin"))
    assert boss.get("/messages").status_code == 404


def test_a_visitor_is_sent_to_sign_in_for_messages(browser):
    assert browser.get("/messages").status_code == 302


def test_opening_the_page_does_not_mark_anything_read(app, world):
    cancel(staff(app))
    rani = senior(app, "rani")
    rani.get("/messages")
    rani.get("/messages")
    assert [m["read_at"] for m in world.messages if m["senior_id"] == 1] == [None]


def test_the_inbox_keeps_every_message_and_shows_which_are_new(app):
    cancel(staff(app))
    rani = senior(app, "rani")
    html = text(rani.get("/messages"))
    assert "Craft hour" in html and 'data-i="messageNew"' in html
    mid = re.search(r"/messages/(\d+)/read", html).group(1)
    rani.post(f"/messages/{mid}/read", {"csrf_token": csrf(rani)})
    after = text(rani.get("/messages"))
    assert "Craft hour" in after and 'data-i="messageNew"' not in after
    assert 'data-i="messageRead"' in after and "/read" not in after.split("Craft hour")[1].split("</article>")[0]


def test_the_inbox_says_so_when_it_is_empty(app):
    assert 'data-i="noMessages"' in text(senior(app, "rani").get("/messages"))


def test_marking_read_needs_the_csrf_token(app, world):
    cancel(staff(app))
    rani = senior(app, "rani")
    assert rani.post("/messages/1/read", {"csrf_token": "wrong"}).status_code == 400
    assert world.messages[0]["read_at"] is None


def test_a_senior_cannot_mark_or_see_someone_elses_message(app, world):
    cancel(staff(app))
    sams = next(m for m in world.messages if m["senior_id"] == 2)
    rani = senior(app, "rani")
    response = rani.post(f"/messages/{sams['id']}/read", {"csrf_token": csrf(rani)})
    assert response.status_code == 302 and sams["read_at"] is None
    assert str(sams["id"]) not in " ".join(re.findall(r"/messages/(\d+)/read", text(rani.get("/messages"))))


def test_the_messages_pages_are_not_cached(app):
    assert senior(app, "rani").get("/messages").headers["Cache-Control"] == "no-store"


# --- the whole story ----------------------------------------------------------------------------


def test_staff_cancel_an_event_with_two_people_both_see_it_one_reads_it_and_staff_see_the_difference(app):
    boss = staff(app)
    rani, sam = senior(app, "rani"), senior(app, "sam")
    assert 'data-i="messageCancelled"' not in text(rani.get("/"))
    cancel(boss, 1, "room")
    for person in (rani, sam):
        assert "Craft hour" in text(person.get("/")) and 'data-i="cancelReasonRoom"' in text(person.get("/"))
    mid = re.search(r"/messages/(\d+)/read", text(rani.get("/"))).group(1)
    rani.post(f"/messages/{mid}/read", {"csrf_token": csrf(rani), "return_to": "home"})
    html = text(boss.get("/admin/activities/1"))
    assert html.count(">Read<") == 1 and html.count(">Not read<") == 1
    assert "Please call anyone who has not read it." in html
