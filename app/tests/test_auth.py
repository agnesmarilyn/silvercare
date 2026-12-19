"""Sign-in, lockout, CSRF, cookies and role guards.

The tests use an in-memory stand-in for the database (FakeStore), because the
real one is Azure SQL. A separate test checks the SQL the real store sends.
"""

import logging
import re
from datetime import datetime, timedelta

import pytest
from werkzeug.security import check_password_hash, generate_password_hash

from silvercare import create_app, db
from silvercare.accounts import DuplicateUsername, SqlUserStore

KEY = "k" * 48
GOOD_PASSWORD = "correct horse battery"
START = datetime(2026, 12, 15, 9, 0, 0)  # naive UTC, like the database


class FakeStore:
    """Same behavior as SqlUserStore, kept in memory."""

    def __init__(self):
        self.users = {}
        self.next_id = 1
        self.events = []

    def add(self, username, password, role="Senior", display_name="Test Person"):
        user = {
            "id": self.next_id,
            "username": username,
            "display_name": display_name,
            "password_hash": generate_password_hash(password),
            "role": role,
            "failed_attempts": 0,
            "locked_until": None,
            "session_version": 1,
            "reset_code_hash": None,
            "reset_code_expires_at": None,
            "reset_code_tries": 0,
            "unread_messages": 0,
        }
        self.users[self.next_id] = user
        self.next_id += 1
        return user

    def get_by_username(self, username):
        for user in self.users.values():
            if user["username"].casefold() == username.casefold():
                return dict(user)
        return None

    def get_by_id(self, user_id):
        user = self.users.get(user_id)
        return dict(user) if user else None

    def create(self, username, display_name, password_hash):
        if self.get_by_username(username):
            raise DuplicateUsername(username)
        user = self.add(username, "unused", display_name=display_name)
        user["password_hash"] = password_hash
        return user["id"]

    def increment_failures(self, user_id):
        self.users[user_id]["failed_attempts"] += 1
        return self.users[user_id]["failed_attempts"]

    def lock(self, user_id, until):
        self.users[user_id]["locked_until"] = until

    def reset_failures(self, user_id):
        self.users[user_id]["failed_attempts"] = 0
        self.users[user_id]["locked_until"] = None

    def change_password(self, user_id, password_hash):
        user = self.users.get(user_id)
        if user is None or user["role"] != "Senior":
            return None
        user["password_hash"] = password_hash
        user["session_version"] += 1
        self.reset_failures(user_id)
        return user["session_version"]

    def give_reset_code(self, user_id, code_hash, expires_at):
        user = self.users.get(user_id)
        if user is None or user["role"] != "Senior":
            return False
        user.update(reset_code_hash=code_hash, reset_code_expires_at=expires_at, reset_code_tries=0)
        return True

    def count_reset_try(self, user_id):
        self.users[user_id]["reset_code_tries"] += 1
        return self.users[user_id]["reset_code_tries"]

    def use_reset_code(self, user_id, code_hash, password_hash, now):
        user = self.users.get(user_id)
        if (
            user is None
            or user["role"] != "Senior"
            or user["reset_code_hash"] != code_hash
            or user["reset_code_expires_at"] <= now
            or user["reset_code_tries"] > 5
        ):
            return None
        user.update(reset_code_hash=None, reset_code_expires_at=None, reset_code_tries=0)
        return self.change_password(user_id, password_hash)

    def add_audit_event(self, actor_id, action, record):
        self.events.append((actor_id, action, record))


class FakeDetails:
    """Same behavior as SqlDetailsStore, kept in memory. `store` holds the names."""

    def __init__(self, store):
        self.store = store
        self.rows = {}

    def get(self, senior_id):
        empty = {
            "phone": None,
            "needs": set(),
            "contact_name": None,
            "contact_relationship": None,
            "contact_phone": None,
        }
        return {**empty, **self.rows.get(senior_id, {})}

    def _save(self, senior_id, **values):
        user = self.store.users.get(senior_id)
        if user is None or user["role"] != "Senior":
            return False
        self.rows.setdefault(senior_id, {}).update(values)
        return True

    def save_details(self, senior_id, display_name, phone, needs):
        saved = self._save(senior_id, phone=phone, needs=set(needs))
        if saved:
            self.store.users[senior_id]["display_name"] = display_name
        return saved

    def save_contact(self, senior_id, name, relationship, phone):
        return self._save(
            senior_id, contact_name=name, contact_relationship=relationship, contact_phone=phone
        )


class Clock:
    def __init__(self):
        self.now = START

    def __call__(self):
        return self.now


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
        store=store,
        details_store=FakeDetails(store),
        clock=clock,
        environ={"SILVERCARE_SECRET_KEY": KEY},
    )
    app.testing = True
    return app


class Browser:
    """A test client that always talks HTTPS, like the live site."""

    def __init__(self, app):
        self.client = app.test_client()

    def get(self, path):
        return self.client.get(path, base_url="https://localhost")

    def post(self, path, data=None):
        return self.client.post(path, data=data or {}, base_url="https://localhost")

    def token(self, path="/login"):
        html = self.get(path).get_data(as_text=True)
        return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)

    def login(self, username="rani", password=GOOD_PASSWORD):
        return self.post(
            "/login",
            {"csrf_token": self.token(), "username": username, "password": password},
        )


@pytest.fixture
def browser(app):
    return Browser(app)


def register_form(browser, **overrides):
    data = {
        "csrf_token": browser.token("/register"),
        "username": "newperson",
        "display_name": "New Person",
        "password": "a long enough phrase",
    }
    data.update(overrides)
    return browser.post("/register", data)


# --- without a key the sign-in pages say so; the rest of the site still works --


def test_sign_in_unavailable_without_a_key():
    app = create_app(environ={})
    client = app.test_client()
    assert client.get("/login").status_code == 503
    # The front page is the sign-in page, so it says the same.
    assert client.get("/").status_code == 503
    assert client.get("/health").status_code == 200
    assert client.get("/help").status_code == 200


def test_an_unresolved_key_vault_reference_counts_as_no_key():
    reference = "@Microsoft.KeyVault(SecretUri=https://kv.vault.azure.net/secrets/session-key/)"
    app = create_app(environ={"SILVERCARE_SECRET_KEY": reference})
    assert app.test_client().get("/login").status_code == 503


def test_a_short_key_counts_as_no_key():
    app = create_app(environ={"SILVERCARE_SECRET_KEY": "short"})
    assert app.test_client().get("/login").status_code == 503


# --- CSRF -----------------------------------------------------------------


@pytest.mark.parametrize("path", ["/login", "/register", "/logout"])
def test_forms_carry_a_csrf_token(browser, path):
    browser.login()
    assert re.search(r'name="csrf_token" value="[^"]{20,}"', browser.get(
        "/account" if path == "/logout" else path
    ).get_data(as_text=True))


@pytest.mark.parametrize("path", ["/login", "/register", "/logout"])
def test_post_without_csrf_token_is_refused(browser, path):
    assert browser.post(path, {"username": "rani", "password": GOOD_PASSWORD}).status_code == 400


def test_post_with_wrong_csrf_token_is_refused(browser):
    browser.get("/login")
    response = browser.post(
        "/login", {"csrf_token": "wrong", "username": "rani", "password": GOOD_PASSWORD}
    )
    assert response.status_code == 400


def test_a_csrf_failure_does_not_count_as_a_failed_sign_in(browser, store):
    browser.get("/login")
    browser.post("/login", {"csrf_token": "wrong", "username": "rani", "password": "x"})
    assert store.get_by_username("rani")["failed_attempts"] == 0


# --- register ---------------------------------------------------------------


def test_register_makes_a_senior_with_a_hashed_password(browser, store):
    response = register_form(browser)
    assert response.status_code == 302
    user = store.get_by_username("newperson")
    assert user["role"] == "Senior"
    assert user["password_hash"] != "a long enough phrase"
    assert check_password_hash(user["password_hash"], "a long enough phrase")


@pytest.mark.real_password_hashes
def test_the_site_stores_slow_scrypt_hashes(browser, store):
    # The other tests use a fast hash (see conftest.py); the website must not.
    register_form(browser)
    assert store.get_by_username("newperson")["password_hash"].startswith("scrypt:")


def test_register_signs_the_new_person_in(browser):
    register_form(browser)
    page = browser.get("/account")
    assert page.status_code == 200
    assert "New Person" in page.get_data(as_text=True)


def test_register_ignores_a_role_in_the_form(browser, store):
    register_form(browser, role="Administrator")
    assert store.get_by_username("newperson")["role"] == "Senior"


@pytest.mark.parametrize(
    "overrides",
    [
        {"password": "short"},
        {"password": "x" * 129},
        {"password": "newperson"},
        {"username": "ab"},
        {"username": "has space"},
        {"username": "semi;colon"},
        {"username": "<script>"},
        {"display_name": ""},
        {"display_name": "n" * 101},
    ],
)
def test_register_refuses_bad_input(browser, store, overrides):
    before = len(store.users)
    response = register_form(browser, **overrides)
    assert response.status_code == 400
    assert len(store.users) == before


def test_register_refuses_a_name_already_taken_in_any_letter_case(browser, store):
    response = register_form(browser, username="RANI")
    assert response.status_code == 400
    assert "already" in response.get_data(as_text=True).lower()


def test_register_page_escapes_what_was_typed(browser):
    response = register_form(browser, username="<b>x</b>", display_name="<i>y</i>")
    page = response.get_data(as_text=True)
    assert "<b>x</b>" not in page and "&lt;b&gt;x&lt;/b&gt;" in page


# --- sign in, sign out --------------------------------------------------------


def test_sign_in_shows_the_account_page(browser):
    assert browser.login().status_code == 302
    page = browser.get("/account")
    assert page.status_code == 200
    assert "Rani Devi" in page.get_data(as_text=True)


def test_wrong_password_and_unknown_name_look_the_same(browser):
    wrong = browser.login(password="not the password")
    unknown = browser.login(username="nobody", password="not the password")
    assert wrong.status_code == unknown.status_code == 401
    assert _message(wrong) == _message(unknown)
    assert "incorrect" in _message(wrong).lower()


def _message(response):
    return re.search(r'<p class="page-message page-message--error"[^>]*>(.*?)</p>', response.get_data(as_text=True), re.DOTALL).group(1)


def test_sign_in_refuses_an_overlong_password_without_hashing_it(browser):
    assert browser.login(password="x" * 5000).status_code == 401


def test_sign_in_issues_a_new_csrf_token(browser):
    before = browser.token()
    browser.login()
    html = browser.get("/account").get_data(as_text=True)
    assert before not in html


def test_sign_out_ends_the_session(browser):
    browser.login()
    token = re.search(r'name="csrf_token" value="([^"]+)"', browser.get("/account").get_data(as_text=True)).group(1)
    assert browser.post("/logout", {"csrf_token": token}).status_code == 302
    assert browser.get("/account").status_code == 302


def test_sign_out_by_a_plain_link_does_not_work(browser):
    browser.login()
    assert browser.get("/logout").status_code == 405
    assert browser.get("/account").status_code == 200


# --- lockout: five failures, fifteen minutes ------------------------------------


def fail(browser, times):
    for _ in range(times):
        browser.login(password="not the password")


def test_four_failures_do_not_lock_the_account(browser):
    fail(browser, 4)
    assert browser.login().status_code == 302


def test_five_failures_lock_the_account_even_for_the_right_password(browser):
    fail(browser, 5)
    response = browser.login()
    assert response.status_code == 429
    assert browser.get("/account").status_code == 302


def test_the_lock_ends_after_fifteen_minutes(browser, clock):
    fail(browser, 5)
    clock.now += timedelta(minutes=14, seconds=59)
    assert browser.login().status_code == 429
    clock.now += timedelta(seconds=2)
    assert browser.login().status_code == 302


def test_a_success_clears_the_failures(browser, store):
    fail(browser, 3)
    browser.login()
    assert store.get_by_username("rani")["failed_attempts"] == 0
    browser2 = Browser(browser.client.application)
    fail(browser2, 4)
    assert browser2.login().status_code == 302


def test_failures_after_a_lock_do_not_extend_it_forever(browser, clock, store):
    fail(browser, 5)
    locked_until = store.get_by_username("rani")["locked_until"]
    fail(browser, 3)
    assert store.get_by_username("rani")["locked_until"] == locked_until


def test_an_expired_lock_gives_a_fresh_set_of_attempts(browser, clock):
    fail(browser, 5)
    clock.now += timedelta(minutes=16)
    fail(browser, 4)
    assert browser.login().status_code == 302


# --- cookie -----------------------------------------------------------------------


def test_session_cookie_is_secure_httponly_and_samesite(browser):
    response = browser.get("/login")
    cookie = response.headers["Set-Cookie"]
    assert "Secure" in cookie
    assert "HttpOnly" in cookie
    assert "SameSite=Lax" in cookie


def test_the_cookie_does_not_hold_the_password_or_role(browser):
    browser.login()
    cookie = browser.client.get_cookie("session", domain="localhost")
    assert cookie is not None
    assert GOOD_PASSWORD not in cookie.value
    assert "Administrator" not in cookie.value


def test_auth_pages_are_not_cached(browser):
    for path in ("/login", "/register"):
        assert "no-store" in browser.get(path).headers["Cache-Control"]
    browser.login()
    assert "no-store" in browser.get("/account").headers["Cache-Control"]


# --- roles and guards ----------------------------------------------------------------


def test_account_needs_sign_in(browser):
    response = browser.get("/account")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_admin_page_needs_sign_in(browser):
    response = browser.get("/admin")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_a_senior_gets_not_found_on_the_admin_page(browser):
    browser.login()
    assert browser.get("/admin").status_code == 404


def test_a_session_for_a_deleted_account_stops_working(browser, store):
    browser.login()
    store.users.clear()
    assert browser.get("/account").status_code == 302


def test_a_role_change_applies_at_once(browser, store):
    browser.login("boss")
    store.users[2]["role"] = "Senior"
    assert browser.get("/admin").status_code == 404


# --- the SQL the real store sends ----------------------------------------------------------


class FakeCursor:
    def __init__(self, rows=None, rowcount=1):
        self.calls = []
        self.rows = rows or []
        self.rowcount = rowcount

    def execute(self, sql, params=()):
        self.calls.append((sql, tuple(params)))
        return self

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return list(self.rows)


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
    return SqlUserStore(lambda: connection), connection


def test_sql_store_sends_the_name_as_a_parameter_never_in_the_text():
    cursor = FakeCursor(rows=[(1, "x", "X", "hash", "Senior", 0, None, 1, None, None, 0, 0)])
    store, connection = sql_store(cursor)
    store.get_by_username("x' OR '1'='1")
    sql, params = cursor.calls[0]
    assert "OR '1'" not in sql
    assert params == ("x' OR '1'='1",)
    assert connection.closed


def test_sql_store_maps_a_row_to_a_user():
    until = datetime(2026, 12, 15, 9, 15)
    cursor = FakeCursor(rows=[(7, "rani", "Rani Devi", "hash", "Senior", 2, until, 4, None, None, 0, 3)])
    store, _ = sql_store(cursor)
    assert store.get_by_username("rani") == {
        "id": 7,
        "username": "rani",
        "display_name": "Rani Devi",
        "password_hash": "hash",
        "role": "Senior",
        "failed_attempts": 2,
        "locked_until": until,
        "session_version": 4,
        "reset_code_hash": None,
        "reset_code_expires_at": None,
        "reset_code_tries": 0,
        "unread_messages": 3,
    }


def test_the_unread_count_comes_from_the_account_lookup_so_no_extra_connection_is_opened():
    cursor = FakeCursor(rows=[(7, "rani", "Rani Devi", "hash", "Senior", 0, None, 1, None, None, 0, 2)])
    store, _connection = sql_store(cursor)
    assert store.get_by_id(7)["unread_messages"] == 2
    assert len(cursor.calls) == 1
    sql = cursor.calls[0][0]
    assert "FROM messages" in sql and "read_at IS NULL" in sql and "senior_id = users.id" in sql


def test_sql_store_returns_none_for_no_row():
    store, _ = sql_store(FakeCursor())
    assert store.get_by_username("nobody") is None
    assert store.get_by_id(99) is None


def test_sql_store_creates_only_a_senior_account():
    cursor = FakeCursor(rows=[(5,)])
    store, connection = sql_store(cursor)
    assert store.create("rani", "Rani", "hash") == 5
    sql, params = cursor.calls[0]
    assert "'Senior'" in sql
    assert params == ("rani", "Rani", "hash")
    assert connection.commits == 1


def test_sql_store_reports_a_duplicate_name():
    class DriverError(Exception):
        pass

    class Duplicate(FakeCursor):
        def execute(self, sql, params=()):
            raise DriverError("Violation of UNIQUE KEY constraint (2627)")

    store, _ = sql_store(Duplicate())
    with pytest.raises(DuplicateUsername):
        store.create("rani", "Rani", "hash")


def test_sql_store_counts_a_failure_in_one_statement():
    cursor = FakeCursor(rows=[(3,)])
    store, connection = sql_store(cursor)
    assert store.increment_failures(7) == 3
    sql, params = cursor.calls[0]
    assert "failed_attempts + 1" in sql
    assert params == (7,)
    assert connection.commits == 1


def test_sql_change_password_is_one_statement_for_a_senior_only():
    cursor = FakeCursor(rows=[(5,)])
    store, connection = sql_store(cursor)
    assert store.change_password(7, "new-hash") == 5
    assert len(cursor.calls) == 1
    sql, params = cursor.calls[0]
    assert sql.startswith("UPDATE users SET")
    assert "session_version = session_version + 1" in sql
    assert "failed_attempts = 0" in sql and "locked_until = NULL" in sql
    assert sql.endswith("WHERE id = ? AND role = 'Senior'")
    assert params == ("new-hash", 7)
    assert connection.commits == 1


def test_sql_change_password_says_when_nothing_changed():
    store, _ = sql_store(FakeCursor())
    assert store.change_password(7, "new-hash") is None


# --- a paused database ---------------------------------------------------------------------


class PausedStore(FakeStore):
    def get_by_username(self, username):
        raise db.DatabaseUnavailable("Database 'silvercare' is not currently available")


def test_a_paused_database_shows_a_friendly_page_not_a_crash(clock):
    app = create_app(
        store=PausedStore(), clock=clock, environ={"SILVERCARE_SECRET_KEY": KEY}
    )
    app.testing = False  # in production the error handler decides, not the test runner
    browser = Browser(app)
    response = browser.login()
    page = response.get_data(as_text=True)
    assert response.status_code == 503
    assert response.headers["Retry-After"] == "30"
    assert "waking up" in page
    assert "Traceback" not in page and "not currently available" not in page


def test_one_web_request_cannot_outlast_gunicorns_thirty_second_limit(monkeypatch):
    import silvercare

    seen = {}

    def fake_connect(environ=None, **kwargs):
        seen.update(kwargs)
        return "connection"

    monkeypatch.setattr(db, "connect", fake_connect)
    app = create_app(environ={"SILVERCARE_SECRET_KEY": KEY})
    assert app.config["STORE"]._connect() == "connection"
    worst = (
        silvercare.WEB_ATTEMPTS * silvercare.WEB_LOGIN_TIMEOUT_SECONDS
        + (silvercare.WEB_ATTEMPTS - 1) * silvercare.WEB_DELAY_SECONDS
    )
    assert worst < 25, "leave room for the page itself"
    assert seen["attempts"] == silvercare.WEB_ATTEMPTS
    assert seen["delay_seconds"] == silvercare.WEB_DELAY_SECONDS
    assert callable(seen["open_connection"])


def test_the_waking_page_checks_by_itself_and_goes_to_sign_in(clock):
    app = create_app(store=PausedStore(), clock=clock, environ={"SILVERCARE_SECRET_KEY": KEY})
    app.testing = False
    page = Browser(app).login().get_data(as_text=True)
    assert "waking.js" in page
    script = app.test_client().get("/static/waking.js").get_data(as_text=True)
    assert "/health/database" in script and "/login" in script


def test_the_sign_in_page_wakes_the_database_while_the_visitor_types(clock):
    app = create_app(store=FakeStore(), clock=clock, environ={"SILVERCARE_SECRET_KEY": KEY})
    client = app.test_client()
    for address in ("/login", "/"):
        assert "wake.js" in client.get(address).get_data(as_text=True)
    script = client.get("/static/wake.js").get_data(as_text=True)
    assert "/health/database" in script
    assert "sessionStorage" in script, "ask once per while, not on every reload"


def test_other_pages_do_not_wake_the_database(clock):
    app = create_app(store=FakeStore(), clock=clock, environ={"SILVERCARE_SECRET_KEY": KEY})
    client = app.test_client()
    assert "wake.js" not in client.get("/register").get_data(as_text=True)
    assert "wake.js" not in client.get("/help").get_data(as_text=True)


def test_the_sign_in_form_waits_for_a_waking_database_and_then_sends_itself(clock):
    import json
    from pathlib import Path

    app = create_app(store=FakeStore(), clock=clock, environ={"SILVERCARE_SECRET_KEY": KEY})
    client = app.test_client()
    page = client.get("/login").get_data(as_text=True)
    assert 'id="login-form"' in page and "login-wait.js" in page
    assert 'id="login-waking"' in page and 'id="login-waking-slow"' in page
    script = client.get("/static/login-wait.js").get_data(as_text=True)
    assert "/health/database" in script and "form.submit()" in script
    # The typed details stay in the form: never copied, never stored.
    assert "password" not in script.lower()
    assert "localStorage" not in script and "sessionStorage" not in script
    words = json.loads((Path(__file__).parents[1] / "silvercare" / "translations.json").read_text(encoding="utf-8"))
    for language in words.values():
        assert language["loginWaking"] and language["loginWakingSlow"]


def test_database_status_says_not_ready_while_paused_and_ready_once_awake(monkeypatch):
    app = create_app(environ={"SILVERCARE_SECRET_KEY": KEY})
    client = app.test_client()

    def paused(environ=None, **kwargs):
        assert kwargs["attempts"] == 1, "one quick try, not a long wait"
        raise db.DatabaseUnavailable("not currently available")

    monkeypatch.setattr(db, "connect", paused)
    response = client.get("/health/database")
    assert response.get_json() == {"ready": False}
    assert response.headers["Cache-Control"] == "no-store"

    closed = []

    class Conn:
        def close(self):
            closed.append(True)

    monkeypatch.setattr(db, "connect", lambda environ=None, **kwargs: Conn())
    assert client.get("/health/database").get_json() == {"ready": True}
    assert closed == [True]


# --- audit events ----------------------------------------------------------------------------


def actions(store):
    return [action for _actor, action, _record in store.events]


def test_a_sign_in_is_recorded_for_that_account(browser, store):
    browser.login()
    assert store.events == [(1, "sign_in", "users/1")]


def test_a_wrong_password_is_recorded_for_a_known_account(browser, store):
    browser.login(password="not the password")
    assert store.events == [(1, "sign_in_failed", "users/1")]


def test_the_fifth_failure_also_records_the_lock(browser, store):
    fail(browser, 5)
    assert actions(store) == ["sign_in_failed"] * 5 + ["account_locked"]


def test_tries_on_a_locked_account_add_nothing(browser, store):
    fail(browser, 5)
    count = len(store.events)
    fail(browser, 10)
    assert len(store.events) == count


def test_an_unknown_name_is_not_stored_and_its_text_is_not_logged(browser, store, caplog):
    with caplog.at_level(logging.WARNING):
        browser.login(username="mallory-typed-a-password-here", password="x")
    assert store.events == []
    assert "unknown username" in caplog.text
    assert "mallory" not in caplog.text


def test_registering_is_recorded(browser, store):
    register_form(browser)
    new_id = store.get_by_username("newperson")["id"]
    assert store.events == [(new_id, "registered", f"users/{new_id}")]


def test_signing_out_is_recorded(browser, store):
    browser.login()
    token = re.search(
        r'name="csrf_token" value="([^"]+)"', browser.get("/account").get_data(as_text=True)
    ).group(1)
    browser.post("/logout", {"csrf_token": token})
    assert actions(store) == ["sign_in", "sign_out"]


def test_a_refused_form_records_nothing(browser, store):
    browser.get("/login")
    browser.post("/login", {"csrf_token": "wrong", "username": "rani", "password": "x"})
    assert store.events == []


def test_no_event_holds_a_password_or_a_name_typed_in(browser, store):
    browser.login(password="a secret I typed wrong")
    browser.login()
    text = repr(store.events)
    assert "secret" not in text and GOOD_PASSWORD not in text and "rani" not in text


def test_the_sql_store_writes_an_audit_event_with_parameters():
    cursor = FakeCursor()
    store, connection = sql_store(cursor)
    store.add_audit_event(7, "sign_in", "users/7")
    sql, params = cursor.calls[0]
    assert sql.startswith("INSERT INTO audit_events")
    assert params == (7, "sign_in", "users/7")
    assert connection.commits == 1


# --- the session cannot be kept alive forever ------------------------------------------------


def test_a_session_ends_after_eight_hours_even_if_it_is_still_used(browser, clock):
    browser.login()
    clock.now += timedelta(hours=7, minutes=59)
    assert browser.get("/account").status_code == 200
    clock.now += timedelta(minutes=2)
    assert browser.get("/account").status_code == 302


def test_a_session_without_a_start_time_is_refused(browser, app):
    browser.login()
    with browser.client.session_transaction(base_url="https://localhost") as session:
        del session["iat"]
    assert browser.get("/account").status_code == 302


# --- a new session number signs out every other device ---------------------------------------


def test_a_new_session_number_signs_the_device_out(browser, store):
    browser.login()
    store.users[1]["session_version"] = 2
    assert browser.get("/account").status_code == 302


def test_a_cookie_without_a_session_number_is_signed_out(browser):
    browser.login()
    with browser.client.session_transaction(base_url="https://localhost") as session:
        del session["ver"]
    assert browser.get("/account").status_code == 302


def test_the_front_page_shows_sign_in_to_an_old_session(browser, store):
    browser.login()
    store.users[1]["session_version"] = 2
    page = browser.get("/")
    assert page.status_code == 200
    assert 'id="login-form"' in page.get_data(as_text=True)


def test_signing_in_again_after_a_new_session_number_works(browser, store):
    store.users[1]["session_version"] = 7
    browser.login()
    assert browser.get("/account").status_code == 200


def test_a_new_account_is_signed_in_with_the_first_session_number(browser):
    register_form(browser)
    assert browser.get("/account").status_code == 200
