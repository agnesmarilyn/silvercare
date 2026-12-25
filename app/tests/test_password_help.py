"""Password help: the sign-in page link, the one-time code form, and the rules for a code.

Staff giving a code is tested with the senior pages (test_admin_pages.py).
"""

import logging
import re
from datetime import timedelta

import pytest
from test_auth import GOOD_PASSWORD, KEY, Browser, Clock, FakeDetails, FakeStore
from werkzeug.security import generate_password_hash

from silvercare import create_app, password_help

NEW_PASSWORD = "a brand new phrase"
CODE = "12345678"
SAME_ANSWER = "That did not work"


@pytest.fixture
def store():
    store = FakeStore()
    store.add("rani", GOOD_PASSWORD, display_name="Rani Devi")
    store.add("boss", GOOD_PASSWORD, role="Administrator", display_name="The Boss")
    return store


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def app(store, clock):
    app = create_app(
        store=store, details_store=FakeDetails(store), clock=clock, environ={"SILVERCARE_SECRET_KEY": KEY}
    )
    app.testing = True
    return app


@pytest.fixture
def browser(app):
    return Browser(app)


def give(store, clock, user_id=1, code=CODE):
    store.give_reset_code(
        user_id, generate_password_hash(code), clock.now + timedelta(minutes=password_help.CODE_MINUTES)
    )


def use(browser, username="rani", code=CODE, password=NEW_PASSWORD, again=None):
    return browser.post(
        "/forgot",
        {
            "csrf_token": browser.token("/forgot"),
            "username": username,
            "code": code,
            "new_password": password,
            "new_password_again": password if again is None else again,
        },
    )


def text(response):
    return response.get_data(as_text=True)


# --- the pages ---------------------------------------------------------------------------------


def test_the_sign_in_page_links_to_password_help(browser):
    assert 'href="/forgot"' in text(browser.get("/login"))


def test_the_help_page_says_to_call_or_visit_and_has_the_form(browser):
    response = browser.get("/forgot")
    html = text(response)
    assert response.status_code == 200
    assert "SilverCare centre" in html
    for name in ("username", "code", "new_password", "new_password_again"):
        assert f'name="{name}"' in html
    assert response.headers["Cache-Control"] == "no-store"


def test_the_form_needs_the_csrf_token(browser):
    response = browser.post("/forgot", {"username": "rani", "code": CODE, "new_password": NEW_PASSWORD})
    assert response.status_code == 400


# --- using a code ------------------------------------------------------------------------------


def test_a_good_code_sets_the_password_and_the_senior_signs_in_as_normal(browser, store, clock):
    give(store, clock)
    response = use(browser)
    assert response.status_code == 302 and response.headers["Location"].endswith("/login?reset=1")
    assert browser.login("rani", NEW_PASSWORD).status_code == 302
    assert (1, "reset_code_used", "users/1") in store.events


def test_a_code_works_once(browser, store, clock):
    give(store, clock)
    assert use(browser).status_code == 302
    second = use(browser, password="another new phrase")
    assert second.status_code == 400 and SAME_ANSWER in text(second)
    assert browser.login("rani", NEW_PASSWORD).status_code == 302


def test_a_code_can_be_typed_with_spaces(browser, store, clock):
    give(store, clock)
    assert use(browser, code="1234 5678").status_code == 302


def test_using_a_code_signs_out_every_device_and_clears_the_lock(browser, app, store, clock):
    other = Browser(app)
    other.login("rani")
    assert other.get("/account").status_code == 200
    store.users[1].update(failed_attempts=5, locked_until=clock.now + timedelta(minutes=10))
    give(store, clock)
    use(browser)
    assert other.get("/account").status_code == 302
    assert store.users[1]["locked_until"] is None and store.users[1]["failed_attempts"] == 0


def test_a_code_ends_after_fifteen_minutes(browser, store, clock):
    give(store, clock)
    clock.now += timedelta(minutes=15, seconds=1)
    assert SAME_ANSWER in text(use(browser))


def test_a_new_code_replaces_the_old_one(browser, store, clock):
    give(store, clock, code="11111111")
    give(store, clock, code="22222222")
    assert use(browser, code="11111111").status_code == 400
    assert use(browser, code="22222222").status_code == 302


def test_five_wrong_tries_end_the_code_even_for_the_right_one(browser, store, clock):
    give(store, clock)
    for _ in range(5):
        assert use(browser, code="00000000").status_code == 400
    assert use(browser).status_code == 400
    assert browser.login("rani", NEW_PASSWORD).status_code == 401
    assert store.events.count((1, "reset_code_failed", "users/1")) == 5


def test_unknown_name_wrong_code_and_expired_code_get_the_same_answer(browser, store, clock):
    give(store, clock)
    unknown = use(browser, username="nobody")
    wrong = use(browser, code="00000000")
    clock.now += timedelta(minutes=20)
    expired = use(browser)
    assert text(unknown) == text(wrong) or SAME_ANSWER in text(unknown)
    for response in (unknown, wrong, expired):
        assert response.status_code == 400 and SAME_ANSWER in text(response)
    assert re.sub(r'value="[^"]*"', "", text(unknown)) == re.sub(r'value="[^"]*"', "", text(expired))


def test_a_weak_password_is_refused_without_using_up_the_code(browser, store, clock):
    give(store, clock)
    response = use(browser, password="short")
    assert response.status_code == 400 and "12 to 128" in text(response)
    assert store.users[1]["reset_code_tries"] == 0
    assert use(browser).status_code == 302


def test_two_different_new_passwords_are_refused(browser, store, clock):
    give(store, clock)
    response = use(browser, again="a different phrase")
    assert response.status_code == 400 and "do not match" in text(response)
    assert store.users[1]["reset_code_hash"] is not None


def test_an_administrator_never_gets_in_this_way(browser, store, clock):
    store.users[2].update(
        reset_code_hash=generate_password_hash(CODE), reset_code_expires_at=clock.now + timedelta(minutes=5)
    )
    assert SAME_ANSWER in text(use(browser, username="boss"))
    assert browser.login("boss", GOOD_PASSWORD).status_code == 302


def test_nothing_secret_is_logged_or_audited(browser, store, clock, caplog):
    give(store, clock)
    with caplog.at_level(logging.DEBUG):
        use(browser, code="00000000")
        use(browser)
    for event in store.events:
        assert CODE not in "".join(map(str, event)) and NEW_PASSWORD not in "".join(map(str, event))
    assert CODE not in caplog.text and NEW_PASSWORD not in caplog.text and "00000000" not in caplog.text


def test_a_code_is_stored_only_as_a_hash(store, clock):
    give(store, clock)
    assert CODE not in store.users[1]["reset_code_hash"]


def test_make_code_is_eight_digits():
    codes = {password_help.make_code() for _ in range(50)}
    assert all(re.fullmatch(r"[0-9]{8}", code) for code in codes) and len(codes) > 1


# --- the SQL the real store sends ----------------------------------------------------------------


def test_sql_giving_a_code_is_for_seniors_only_and_sends_values_as_parameters():
    from test_auth import FakeCursor, sql_store

    cursor = FakeCursor(rows=[(1,)])
    store, connection = sql_store(cursor)
    assert store.give_reset_code(1, "hash", "later") is True
    sql, params = cursor.calls[0]
    assert "role = 'Senior'" in sql and "= 'hash'" not in sql
    assert params == ("hash", "later", 1)
    assert connection.commits == 1


def test_sql_using_a_code_checks_and_changes_in_one_statement():
    from test_auth import FakeCursor, sql_store

    cursor = FakeCursor(rows=[(5,)])
    store, _ = sql_store(cursor)
    assert store.use_reset_code(1, "code-hash", "new-hash", "now") == 5
    sql, params = cursor.calls[0]
    for part in ("role = 'Senior'", "reset_code_hash = ?", "reset_code_expires_at > ?", "reset_code_tries <= 5",
                 "session_version = session_version + 1", "locked_until = NULL"):
        assert part in sql
    assert params == ("new-hash", 1, "code-hash", "now")
    assert sql_store(FakeCursor(rows=[]))[0].use_reset_code(1, "a", "b", "c") is None


def test_sql_a_try_is_counted_in_the_same_statement_that_returns_the_count():
    from test_auth import FakeCursor, sql_store

    cursor = FakeCursor(rows=[(3,)])
    store, connection = sql_store(cursor)
    assert store.count_reset_try(1) == 3
    sql, params = cursor.calls[0]
    assert "reset_code_tries = reset_code_tries + 1" in sql and "OUTPUT INSERTED.reset_code_tries" in sql
    assert params == (1,) and connection.commits == 1


def test_a_try_is_counted_before_the_code_is_checked_so_parallel_guesses_all_count(browser, store, clock):
    give(store, clock)
    store.users[1]["reset_code_tries"] = 5  # five guesses already in flight
    assert use(browser).status_code == 400  # even the right code is one guess too many
    assert store.users[1]["reset_code_hash"] is not None
