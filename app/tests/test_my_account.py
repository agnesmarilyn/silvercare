"""The Your account pages: what a senior sees, changes and cannot reach."""

import json
import re
from pathlib import Path

import pytest
from test_auth import GOOD_PASSWORD, KEY, Browser, Clock, FakeDetails, FakeStore

from silvercare import create_app
from silvercare.accounts import MESSAGES

RANI, BOSS, TOM = 1, 2, 3
CONTACT = {
    "contact_name": "Anna Tan",
    "contact_relationship": "daughter",
    "contact_phone": "3000 0002",
}
WORDS = json.loads(
    (Path(__file__).parents[1] / "silvercare" / "translations.json").read_text(encoding="utf-8")
)


@pytest.fixture
def store():
    store = FakeStore()
    store.add("rani", GOOD_PASSWORD, display_name="Rani Devi")
    store.add("boss", GOOD_PASSWORD, role="Administrator", display_name="The Boss")
    store.add("tom", GOOD_PASSWORD, display_name="Tom Lee")
    return store


@pytest.fixture
def details(store):
    return FakeDetails(store)


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def app(store, details, clock):
    app = create_app(
        store=store, details_store=details, clock=clock, environ={"SILVERCARE_SECRET_KEY": KEY}
    )
    app.testing = True
    return app


@pytest.fixture
def browser(app):
    browser = Browser(app)
    browser.login()
    return browser


def text(response):
    return response.get_data(as_text=True)


def save(browser, path, **fields):
    """Open the form, then post it with its token."""
    return browser.post(path, {"csrf_token": browser.token(path), **fields})


def labels(html):
    return set(re.findall(r'data-i="(\w+)"', html))


# --- the page ------------------------------------------------------------------------------------


def test_a_senior_sees_four_cards_and_sign_out(browser):
    html = text(browser.get("/account"))
    assert {
        "yourDetails",
        "emergencyContact",
        "password",
        "languageAndText",
        "thisDeviceOnly",
        "privacyNote",
        "demoDetailsNote",
        "signOut",
    } <= labels(html)
    assert "data-open-language" in html
    assert 'href="/account/details"' in html and 'href="/account/contact"' in html


def test_empty_details_say_not_given(browser):
    assert "notGiven" in labels(text(browser.get("/account")))


def test_signed_out_visitors_go_to_sign_in(app):
    visitor = Browser(app)
    for path in ("/account", "/account/details", "/account/contact"):
        response = visitor.get(path)
        assert response.status_code == 302 and response.headers["Location"] == "/login"


def test_an_administrator_sees_the_page_they_had_and_no_forms(app):
    boss = Browser(app)
    boss.login("boss")
    page = boss.get("/account")
    assert page.status_code == 200
    assert "The Boss" in text(page) and "emergencyContact" not in labels(text(page))
    token = boss.token("/account")
    for path in ("/account/details", "/account/contact"):
        assert boss.get(path).status_code == 404
        assert boss.post(path, {"csrf_token": token, "display_name": "X"}).status_code == 404


def test_pages_are_not_cached(browser):
    for path in ("/account", "/account/details", "/account/contact"):
        assert browser.get(path).headers["Cache-Control"] == "no-store"


def test_the_page_is_unavailable_without_a_key():
    client = create_app(environ={}).test_client()
    for path in ("/account", "/account/details"):
        assert client.get(path).status_code == 503


# --- details -------------------------------------------------------------------------------------


def test_details_are_saved_and_shown(browser, details):
    response = save(
        browser,
        "/account/details",
        display_name=" Rani D ",
        phone="+65 3000 0001",
        needs=["wheelchair", "large_print"],
    )
    assert response.status_code == 302 and response.headers["Location"] == "/account"
    assert details.get(RANI)["phone"] == "30000001"
    assert details.get(RANI)["needs"] == {"wheelchair", "large_print"}
    html = text(browser.get("/account"))
    assert "Rani D<" in html and "3000 0001" in html
    assert {"needWheelchair", "needLargePrint", "detailsSaved"} <= labels(html)
    assert "needHearing" not in labels(html)
    assert "detailsSaved" not in labels(text(browser.get("/account")))  # said once


def test_the_form_opens_with_what_is_stored(browser, details):
    details.save_details(RANI, "Rani Devi", "30000001", {"hearing"})
    html = text(browser.get("/account/details"))
    assert 'value="Rani Devi"' in html and 'value="3000 0001"' in html
    assert re.search(r'value="hearing" checked', html)
    assert not re.search(r'value="wheelchair" checked', html)


def test_clearing_a_field_removes_it(browser, details):
    details.save_details(RANI, "Rani Devi", "30000001", {"hearing"})
    save(browser, "/account/details", display_name="Rani Devi", phone="")
    assert details.get(RANI)["phone"] is None
    assert details.get(RANI)["needs"] == set()


@pytest.mark.parametrize(
    "fields, problem",
    [
        ({"display_name": "Rani New", "phone": "12 34"}, "phoneNotValid"),
        ({"display_name": "  ", "phone": "12 34"}, "nameNeeded"),
        ({"display_name": "Rani\x07", "phone": "12 34"}, "nameNotAllowed"),
    ],
)
def test_a_mistake_keeps_what_was_typed(browser, store, details, fields, problem):
    response = save(browser, "/account/details", needs=["walking"], **fields)
    html = text(response)
    assert response.status_code == 400
    assert problem in labels(html)
    assert 'value="12 34"' in html
    assert re.search(r'value="walking" checked', html)
    assert details.rows == {} and store.users[RANI]["display_name"] == "Rani Devi"


def test_the_typed_name_is_kept_after_a_phone_mistake(browser):
    html = text(save(browser, "/account/details", display_name="Rani New", phone="12"))
    assert 'value="Rani New"' in html


def test_a_made_up_need_is_refused(browser, details):
    response = save(
        browser, "/account/details", display_name="Rani", phone="", needs=["wheelchair", "diabetes"]
    )
    assert response.status_code == 400
    assert details.rows == {}


@pytest.mark.parametrize(
    "name, shown",
    [
        ("陈美玲", "陈美玲"),
        ("ராணி", "ராணி"),
        ("<b>Rani</b>", "&lt;b&gt;Rani&lt;/b&gt;"),
    ],
)
def test_names_in_any_language_are_shown_and_escaped(browser, store, name, shown):
    save(browser, "/account/details", display_name=name, phone="")
    assert store.users[RANI]["display_name"] == name
    html = text(browser.get("/account"))
    assert shown in html and "<b>Rani" not in html


# --- emergency contact ---------------------------------------------------------------------------


def test_a_contact_is_saved_shown_and_cleared(browser, details):
    response = save(browser, "/account/contact", **CONTACT)
    assert response.status_code == 302 and response.headers["Location"] == "/account"
    assert details.get(RANI)["contact_phone"] == "30000002"
    html = text(browser.get("/account"))
    assert "Anna Tan" in html and "3000 0002" in html
    assert {"daughter", "contactSaved"} <= labels(html)
    form = text(browser.get("/account/contact"))
    assert 'value="Anna Tan"' in form and 'value="3000 0002"' in form
    assert re.search(r'value="daughter"[^>]* selected', form)

    save(browser, "/account/contact", contact_name="", contact_relationship="", contact_phone="")
    stored = details.get(RANI)
    assert [stored[k] for k in CONTACT] == [None, None, None]


@pytest.mark.parametrize(
    "change, problem",
    [
        ({"contact_phone": ""}, "contactNeedsAll"),
        ({"contact_phone": "999"}, "phoneNotValid"),
        ({"contact_relationship": "doctor"}, "relationshipNotValid"),
        ({"contact_name": "A" * 101}, "contactNameNotValid"),
    ],
)
def test_a_wrong_contact_is_refused_and_kept_on_the_form(browser, details, change, problem):
    fields = {**CONTACT, **change}
    response = save(browser, "/account/contact", **fields)
    html = text(response)
    assert response.status_code == 400
    assert problem in labels(html)
    assert f'value="{fields["contact_name"]}"' in html
    assert f'value="{fields["contact_phone"]}"' in html
    assert details.rows == {}


def test_saving_one_form_leaves_the_other_alone(browser, details):
    save(browser, "/account/contact", **CONTACT)
    save(browser, "/account/details", display_name="Rani Devi", phone="30000001")
    assert details.get(RANI)["contact_name"] == "Anna Tan"
    assert details.get(RANI)["phone"] == "30000001"


# --- nobody else's details, and nothing in the log -------------------------------------------------


def test_a_form_cannot_name_another_senior(browser, store, details):
    other = {"senior_id": str(TOM), "id": str(TOM), "user_id": str(TOM)}
    save(browser, "/account/details", display_name="Rani X", phone="30000001", **other)
    save(browser, "/account/contact", **CONTACT, **other)
    assert set(details.rows) == {RANI}
    assert store.users[TOM]["display_name"] == "Tom Lee"


def test_another_seniors_details_are_not_shown(browser, details):
    details.save_details(TOM, "Tom Lee", "30000009", set())
    details.save_contact(TOM, "Secret Person", "friend", "30000008")
    for path in ("/account", "/account/details", "/account/contact"):
        html = text(browser.get(path))
        assert "3000 0009" not in html and "Secret Person" not in html


def test_posts_need_the_form_token(browser, details):
    for path in ("/account/details", "/account/contact"):
        browser.get(path)
        fields = {"display_name": "X", **CONTACT}
        assert browser.post(path, fields).status_code == 400
    assert details.rows == {}


def test_changes_are_logged_without_the_values(browser, store):
    store.events.clear()
    save(browser, "/account/details", display_name="Rani Newname", phone="30000001")
    save(browser, "/account/contact", **CONTACT)
    assert store.events == [
        (RANI, "details_changed", "users/1"),
        (RANI, "contact_changed", "users/1"),
    ]


def test_a_refused_form_logs_nothing(browser, store):
    store.events.clear()
    save(browser, "/account/details", display_name="Rani", phone="12")
    assert store.events == []


# --- every language ------------------------------------------------------------------------------


def test_every_label_is_in_all_four_languages(browser, details):
    details.save_details(RANI, "Rani", "30000001", {"wheelchair", "walking", "hearing", "large_print"})
    found = set(MESSAGES)
    for relationship in ("son", "daughter", "spouse", "friend", "other"):
        details.save_contact(RANI, "Anna", relationship, "30000002")
        found |= labels(text(browser.get("/account")))
    for path in ("/account/details", "/account/contact"):
        found |= labels(text(browser.get(path)))
    for language, words in WORDS.items():
        assert found <= words.keys(), (language, found - words.keys())


def test_shared_messages_match_the_registration_page():
    assert {key: WORDS["en"][key] for key in MESSAGES} == MESSAGES
