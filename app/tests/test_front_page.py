"""The front page: the login page for visitors, a senior's own home once signed in."""

import re
from datetime import datetime

import pytest
from test_auth import GOOD_PASSWORD, KEY, Browser, Clock, FakeDetails, FakeStore
from test_medicines import FakeMedicines

from silvercare import create_app

TODAY_YOGA = {
    "activity_id": 1,
    "title": "Chair yoga",
    "place": "Ang Mo Kio Community Club",
    "starts_at": datetime(2026, 12, 15, 2, 0),  # 10:00 am in Singapore, same day as the clock
}
GARDEN = {
    "activity_id": 2,
    "title": "Community garden visit",
    "place": "Bishan Community Garden",
    "starts_at": datetime(2026, 12, 17, 6, 0),  # Thu 17 Dec, 2:00 pm
}
LATER = {**GARDEN, "activity_id": 3, "title": "Third thing"}
MEDICINE = {"id": 1, "title": "Take afternoon medicine", "remind_at": datetime(2026, 12, 15, 6, 0), "seen": False}
SEEN = {"id": 2, "title": "Old reminder", "remind_at": datetime(2026, 12, 14, 6, 0), "seen": True}


class FakeBookings:
    def __init__(self, rows):
        self.rows = rows

    def mine(self, senior_id, now):
        return list(self.rows)


class FakeReminders:
    def __init__(self, rows):
        self.rows = rows

    def mine(self, senior_id):
        return list(self.rows)


def make_browser(bookings=(), reminders=()):
    store = FakeStore()
    store.add("rani", GOOD_PASSWORD, display_name="Rani Devi")
    store.add("boss", GOOD_PASSWORD, role="Administrator", display_name="The Boss")
    app = create_app(
        store=store,
        booking_store=FakeBookings(list(bookings)),
        reminder_store=FakeReminders(list(reminders)),
        medicine_store=FakeMedicines(),
        clock=Clock(),
        environ={"SILVERCARE_SECRET_KEY": KEY},
    )
    app.testing = True
    return Browser(app)


@pytest.fixture
def browser():
    return make_browser([TODAY_YOGA, GARDEN, LATER], [SEEN, MEDICINE])


def text(response):
    return response.get_data(as_text=True)


# --- visitors see the login page ---------------------------------------------


def test_a_visitor_sees_the_login_page_at_the_front_address(browser):
    response = browser.get("/")
    html = text(response)
    assert response.status_code == 200
    assert "Welcome to SilverCare" in html
    assert 'name="username"' in html and 'name="password"' in html
    assert 'name="csrf_token"' in html
    assert 'action="/login"' in html
    assert "no-store" in response.headers["Cache-Control"]


def test_the_sample_home_page_is_gone(browser):
    html = text(browser.get("/"))
    assert 'id="screen-' not in html
    assert "site.js" not in html


def test_the_singpass_button_is_labelled_mockup(browser):
    html = text(browser.get("/"))
    button = re.search(r'<a class="login-button" href="/singpass">(.*?)</a>', html, re.DOTALL)
    assert button is not None
    assert "Log in with Singpass" in button.group(1)
    assert "(mockup)" in button.group(1)


def test_the_singpass_page_does_not_sign_anyone_in(browser):
    response = browser.get("/singpass")
    assert response.status_code == 200
    assert "MOCKUP" in text(response)
    assert browser.get("/account").status_code == 302


def test_a_visitor_can_read_the_help_page(browser):
    assert browser.get("/help").status_code == 200


@pytest.mark.parametrize("path", ["/", "/singpass", "/help"])
def test_every_public_page_has_the_language_and_display_panel(browser, path):
    html = text(browser.get(path))
    assert 'id="openLang"' in html
    assert 'id="panel"' in html
    assert 'id="darkMode"' in html
    assert "/static/page.js" in html


def test_a_wrong_password_shows_the_login_page_again(browser):
    response = browser.login(password="not the password")
    assert response.status_code == 401
    assert "Welcome to SilverCare" in text(response)


# --- a senior's home ---------------------------------------------------------


def test_signing_in_goes_to_the_front_page(browser):
    response = browser.login()
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")


def test_a_senior_sees_their_name_and_next_two_bookings(browser):
    browser.login()
    html = text(browser.get("/"))
    assert "Hello," in html and "Rani Devi" in html
    assert "Chair yoga" in html and "10:00 am" in html and "Ang Mo Kio Community Club" in html
    assert "Today · Booked" in html
    assert "Community garden visit" in html and "Thu 17 Dec" in html
    assert 'data-date="2026-12-17T06:00:00+00:00"' in html
    assert 'data-time="2026-12-17T06:00:00+00:00"' in html
    assert "Third thing" not in html


def test_the_home_cards_show_the_next_unseen_reminder(browser):
    browser.login()
    html = text(browser.get("/"))
    assert "Take afternoon medicine" in html
    assert "Old reminder" not in html
    assert 'href="/reminders"' in html
    assert "/static/art/silvercare_icons-new/pill.png" in html


def test_a_senior_with_no_bookings_or_reminders_sees_friendly_text():
    quiet = make_browser()
    quiet.login()
    html = text(quiet.get("/"))
    assert "No plans yet" in html
    assert "/reminders" in html  # the tile still links there
    assert "today-medication" not in html


@pytest.mark.parametrize("link", ["/bookings", "/activities", "/reminders", "/care", "/account"])
def test_the_home_tiles_go_to_the_real_pages(browser, link):
    browser.login()
    assert f'href="{link}"' in text(browser.get("/"))


def test_my_caregivers_is_marked_coming_soon_and_is_not_a_link(browser):
    browser.login()
    html = text(browser.get("/"))
    tile = re.search(r'<span class="tile tile-soon.*?</small></span></span>', html, re.DOTALL)
    assert tile is not None
    assert "My Caregivers" in tile.group(0) and "Coming soon" in tile.group(0)
    assert "<a" not in tile.group(0)


def test_the_signed_in_home_has_the_panel_and_help_goes_to_ask_for_help(browser):
    browser.login()
    html = text(browser.get("/"))
    assert 'id="openLang"' in html and 'id="panel"' in html
    assert re.search(r'<a class="help" href="/care"', html)


def test_an_administrator_is_sent_to_the_admin_page(browser):
    browser.login("boss")
    response = browser.get("/")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/admin")


def test_the_home_page_is_not_cached(browser):
    browser.login()
    assert "no-store" in browser.get("/").headers["Cache-Control"]


def test_every_label_on_the_new_pages_can_be_translated(browser):
    import json
    from pathlib import Path

    words = json.loads((Path(__file__).parents[1] / "silvercare" / "translations.json").read_text(encoding="utf-8"))
    browser.login()
    pages = text(browser.get("/")) + text(make_browser().get("/")) + text(browser.get("/singpass"))
    labels = set(re.findall(r'data-i="(\w+)"', pages))
    assert labels
    for language in words.values():
        assert labels <= language.keys()


def test_every_label_on_each_signed_in_page_can_be_translated():
    import json
    from pathlib import Path

    from test_activities import CRAFT, FakeActivities
    from test_care import FakeCare

    words = json.loads(
        (Path(__file__).parents[1] / "silvercare" / "translations.json").read_text(encoding="utf-8")
    )
    store = FakeStore()
    store.add("rani", GOOD_PASSWORD, display_name="Rani Devi")
    app = create_app(
        store=store,
        details_store=FakeDetails(store),
        activity_store=FakeActivities([dict(CRAFT)]),
        booking_store=FakeBookings([]),
        care_store=FakeCare(),
        reminder_store=FakeReminders([]),
        medicine_store=FakeMedicines(),
        clock=Clock(),
        environ={"SILVERCARE_SECRET_KEY": KEY},
    )
    app.testing = True
    browser = Browser(app)
    browser.login()
    labels = set()
    for path in (
        "/activities",
        "/activities?category=social",
        "/activities?category=social&cancel=1",
        "/bookings",
        "/care",
        "/reminders",
        "/account",
        "/account/details",
        "/account/contact",
        "/account/password",
    ):
        labels |= set(re.findall(r'data-i="(\w+)"', text(browser.get(path))))
    assert labels
    for language in words.values():
        assert labels <= language.keys()


def test_the_login_page_shows_the_banner_picture(browser):
    html = text(browser.get("/"))
    assert re.search(r'<img class="art-garden" alt="" src="/static/art/silvercare-banner.jpeg">', html)
    assert browser.get("/static/art/silvercare-banner.jpeg").status_code == 200


def test_the_login_banner_has_square_bottom_corners(browser):
    css = text(browser.get("/static/page.css"))
    rule = re.search(r"\.login-card \.art-garden\s*\{([^}]*)\}", css)
    assert rule is not None
    assert "border-radius" not in rule.group(1)


def test_each_home_tile_has_its_icon(browser):
    browser.login()
    html = text(browser.get("/"))
    for icon in ("My_Plan.png", "Glass.png", "Caregivers.png", "Medical_Plan.png", "Float.png"):
        assert f"/static/art/silvercare_icons-new/{icon}" in html


def test_the_display_panel_has_light_and_dark_mode_buttons(browser):
    browser.login()
    html = text(browser.get("/"))
    assert 'id="lightMode"' in html and 'id="darkMode"' in html


def test_the_reminders_page_links_to_refills_and_appointments(browser):
    browser.login()
    html = text(browser.get("/reminders"))
    assert "Medication Refill" in html and "Book Appointments" in html


@pytest.mark.parametrize("path, names", [
    ("/internet-banking", ("DBS", "UOB", "OCBC")),
    ("/grocery-shopping", ("FairPrice", "Cold Storage", "Sheng Siong")),
])
def test_the_self_help_pages_list_their_links_for_signed_in_seniors(browser, path, names):
    browser.login()
    html = text(browser.get(path))
    for name in names:
        assert name in html
    assert "style=" not in html and "<script>" not in html  # the site's security policy blocks both


@pytest.mark.parametrize("path", ["/internet-banking", "/grocery-shopping"])
def test_the_self_help_pages_need_a_sign_in(browser, path):
    response = browser.get(path)
    assert response.status_code == 302 and "/login" in response.headers["Location"]


def test_the_old_get_help_mockup_is_gone(browser):
    browser.login()
    assert browser.get("/get-help").status_code == 404


def test_every_activity_picture_exists_in_the_static_folder():
    from pathlib import Path

    from silvercare import home

    art = Path(__file__).resolve().parent.parent / "silvercare" / "static" / "art"
    for _word, file in home.ICONS:
        assert (art / file).is_file(), file


@pytest.mark.parametrize("path", ["/activities", "/bookings", "/care", "/reminders", "/account"])
def test_every_page_has_a_home_button_and_the_home_tiles_at_the_bottom(path):
    from test_activities import CRAFT, FakeActivities
    from test_care import FakeCare

    store = FakeStore()
    store.add("rani", GOOD_PASSWORD, display_name="Rani Devi")
    app = create_app(
        store=store,
        details_store=FakeDetails(store),
        activity_store=FakeActivities([dict(CRAFT)]),
        booking_store=FakeBookings([]),
        care_store=FakeCare(),
        reminder_store=FakeReminders([]),
        medicine_store=FakeMedicines(),
        clock=Clock(),
        environ={"SILVERCARE_SECRET_KEY": KEY},
    )
    app.testing = True
    browser = Browser(app)
    browser.login()
    html = text(browser.get(path))
    header, body = html.split("</header>", 1)
    assert 'class="help" href="/"' in header  # the Home button at the top
    for link in ("/bookings", "/activities", "/reminders", "/care"):
        assert f'href="{link}"' in body
    assert body.index('class="tiles page-tiles"') > body.index("<h1")  # tiles come after the content
