import json
import mimetypes
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

from flask import Flask, jsonify, redirect, render_template, url_for
from jinja2 import StrictUndefined

from silvercare import (
    activities,
    admin,
    admin_care,
    admin_pages,
    auth,
    bookings,
    care,
    caregivers,
    db,
    home,
    medicines,
    messages,
    my_account,
    password_help,
    reminders,
    selfhelp,
)
from silvercare.accounts import SqlUserStore
from silvercare.activities import SqlActivityStore
from silvercare.admin import SqlAdminStore
from silvercare.admin_care import SqlAdminCareStore
from silvercare.admin_pages import SqlAdminPagesStore
from silvercare.bookings import SqlBookingStore
from silvercare.care import SqlCareStore
from silvercare.caregivers import SqlCaregiverStore
from silvercare.details import SqlDetailsStore
from silvercare.medicines import SqlMedicineStore
from silvercare.messages import SqlMessageStore
from silvercare.reminders import SqlReminderStore

# Windows can report a different type for SVG files, which browsers refuse to show.
mimetypes.add_type("image/svg+xml", ".svg")

TRANSLATIONS_FILE = Path(__file__).with_name("translations.json")


def _utc_now() -> datetime:
    """Now in UTC with no time zone attached, the way the database stores it."""
    return datetime.now(UTC).replace(tzinfo=None)


# gunicorn stops a request after 30 seconds. A paused database can hold a connection
# open until it wakes, so one web request tries twice and gives up on each try after
# 8 seconds (at most 19 seconds in all). The database keeps waking meanwhile, and the
# visitor sees a friendly "try again in a minute" page. The seed script waits much longer.
WEB_ATTEMPTS = 2
WEB_DELAY_SECONDS = 3
WEB_LOGIN_TIMEOUT_SECONDS = 8


def _web_connect(environ):
    return db.connect(
        environ,
        open_connection=db.opener(WEB_LOGIN_TIMEOUT_SECONDS),
        attempts=WEB_ATTEMPTS,
        delay_seconds=WEB_DELAY_SECONDS,
    )


def create_app(*, store=None, details_store=None, activity_store=None, booking_store=None, care_store=None, admin_care_store=None, reminder_store=None, admin_store=None, admin_pages_store=None, message_store=None, medicine_store=None, caregiver_store=None, clock=None, environ=None) -> Flask:
    """Build the site. `store` and `clock` are replaced in tests."""
    environ = os.environ if environ is None else environ
    app = Flask(__name__)
    app.jinja_env.undefined = StrictUndefined

    # Sign-in needs a key from Key Vault. Without a usable one the rest of the
    # site still works and the sign-in pages say they are unavailable.
    key = environ.get("SILVERCARE_SECRET_KEY")
    app.config.update(
        AUTH_ENABLED=auth.usable_key(key),
        STORE=store if store is not None else SqlUserStore(lambda: _web_connect(environ)),
        DETAILS_STORE=(
            details_store
            if details_store is not None
            else SqlDetailsStore(lambda: _web_connect(environ))
        ),
        ACTIVITY_STORE=(
            activity_store
            if activity_store is not None
            else SqlActivityStore(lambda: _web_connect(environ))
        ),
        BOOKING_STORE=(
            booking_store
            if booking_store is not None
            else SqlBookingStore(lambda: _web_connect(environ))
        ),
        CARE_STORE=(
            care_store if care_store is not None else SqlCareStore(lambda: _web_connect(environ))
        ),
        REMINDER_STORE=(
            reminder_store
            if reminder_store is not None
            else SqlReminderStore(lambda: _web_connect(environ))
        ),
        MEDICINE_STORE=(
            medicine_store
            if medicine_store is not None
            else SqlMedicineStore(lambda: _web_connect(environ))
        ),
        CAREGIVER_STORE=(
            caregiver_store
            if caregiver_store is not None
            else SqlCaregiverStore(lambda: _web_connect(environ))
        ),
        ADMIN_STORE=(
            admin_store if admin_store is not None else SqlAdminStore(lambda: _web_connect(environ))
        ),
        MESSAGE_STORE=(
            message_store
            if message_store is not None
            else SqlMessageStore(lambda: _web_connect(environ))
        ),
        ADMIN_PAGES_STORE=(
            admin_pages_store
            if admin_pages_store is not None
            else SqlAdminPagesStore(lambda: _web_connect(environ))
        ),
        ADMIN_CARE_STORE=(
            admin_care_store
            if admin_care_store is not None
            else SqlAdminCareStore(lambda: _web_connect(environ))
        ),
        CLOCK=clock if clock is not None else _utc_now,
        SESSION_COOKIE_SECURE=True,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=auth.SESSION_HOURS),
    )
    if app.config["AUTH_ENABLED"]:
        app.secret_key = key
    app.register_blueprint(auth.bp)
    app.register_blueprint(password_help.bp)
    app.register_blueprint(my_account.bp)
    app.register_blueprint(activities.bp)
    app.register_blueprint(bookings.bp)
    app.register_blueprint(care.bp)
    app.register_blueprint(selfhelp.bp)
    app.register_blueprint(reminders.bp)
    app.register_blueprint(medicines.bp)
    app.register_blueprint(caregivers.bp)
    app.register_blueprint(messages.bp)
    app.register_blueprint(admin.bp)
    app.register_blueprint(admin_care.bp)
    app.register_blueprint(admin_pages.bp)
    translations = json.loads(TRANSLATIONS_FILE.read_text(encoding="utf-8"))

    @app.context_processor
    def inject_translations():
        return {"translations": translations}

    @app.get("/")
    def front_page():
        """The login page for visitors; a senior's own home page once signed in."""
        if not app.config["AUTH_ENABLED"]:
            return render_template("auth/unavailable.html"), 503
        user = auth.current_user()
        if user is None:
            page, status = auth.login_page("", None, 200)
        elif user["role"] != "Senior":
            return redirect(url_for("admin_pages.overview"))
        else:
            now = app.config["CLOCK"]()
            bookings = app.config["BOOKING_STORE"].mine(user["id"], now)
            reminders = app.config["REMINDER_STORE"].mine(user["id"])
            # Nothing is read from the messages table when the senior has none unread.
            waiting, more_waiting = (
                messages.home_messages(user) if user["unread_messages"] else ([], False)
            )
            page, status = render_template(
                "home.html",
                user=user,
                bookings=home.booking_cards(bookings, now),
                reminder=home.next_reminder(reminders),
                medicines=app.config["MEDICINE_STORE"].mine(user["id"]),
                messages=waiting,
                more_messages=more_waiting,
                csrf_token=auth.csrf_token(),
            ), 200
        response = app.make_response((page, status))
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/singpass")
    def singpass():
        return render_template("singpass.html")

    @app.get("/help")
    def public_help():
        return render_template("public_help.html")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/health/database")
    def database_ready():
        """One quick try, so the waking page can ask "is it awake yet?". Opening the
        connection also nudges a paused database to wake."""
        try:
            conn = db.connect(
                environ, open_connection=db.opener(WEB_LOGIN_TIMEOUT_SECONDS), attempts=1
            )
        except db.DatabaseUnavailable:
            ready = False
        else:
            conn.close()
            ready = True
        response = jsonify({"ready": ready})
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(db.DatabaseUnavailable)
    def database_waking(_error):
        response = app.make_response(render_template("auth/database_waking.html"))
        response.status_code = 503
        response.headers["Retry-After"] = "30"
        return response

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("not_found.html", translations=translations), 404

    @app.after_request
    def add_security_headers(response):
        # Only this site's own files may load, so injected code cannot run.
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; connect-src 'self' https://api.open-meteo.com https://api.bigdatacloud.net; object-src 'none'; base-uri 'none'; "
            "form-action 'self'; frame-ancestors 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        # Browsers ignore this over plain HTTP, so local testing is unaffected.
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )
        return response

    return app
