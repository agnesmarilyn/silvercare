"""Register, sign in, sign out, and the guards that protect other pages.

Rules in one place:
- Forms are protected by a per-session token (CSRF) checked on every POST.
- Five wrong passwords lock the account for fifteen minutes.
- The cookie is HTTPS-only, hidden from scripts and not sent across sites.
- A session ends 8 hours after sign-in however often it is used.
- Sign-ins, failures, locks, registrations and sign-outs go in the audit table.
- Whoever the cookie names is looked up again on every protected page, so a
  deleted account or a changed role takes effect at once.
- The cookie carries the account's session number. Changing the password raises the
  number, so a cookie with an old number, or none, is signed out.
"""

import hmac
import secrets
from datetime import UTC, timedelta
from functools import wraps

from flask import (
    Blueprint,
    abort,
    current_app,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from silvercare.accounts import (
    FIRST_SESSION_VERSION,
    MAX_PASSWORD_LENGTH,
    DuplicateUsername,
    check_new_account,
)

MAX_FAILURES = 5
LOCK_MINUTES = 15
SESSION_HOURS = 2
MIN_KEY_LENGTH = 32
ABSOLUTE_SESSION_HOURS = 8

# Checked when the name is unknown, so a missing account takes as long as a wrong password.
DUMMY_HASH = generate_password_hash("not a real password")
EMPTY_FORM = {"username": "", "display_name": ""}
WRONG = "The username or password is incorrect."

bp = Blueprint("auth", __name__)


def usable_key(value) -> bool:
    """A real key is long, and is not Azure's unresolved Key Vault placeholder."""
    return (
        isinstance(value, str)
        and len(value) >= MIN_KEY_LENGTH
        and not value.startswith("@Microsoft.KeyVault")
    )


def csrf_token() -> str:
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def _now():
    return current_app.config["CLOCK"]()


def _store():
    return current_app.config["STORE"]


def start_session(user_id: int, session_version: int) -> None:
    # A new session, so nothing from before sign-in (including the CSRF token) carries over.
    session.clear()
    session["uid"] = user_id
    session["ver"] = session_version
    session["iat"] = int(_now().replace(tzinfo=UTC).timestamp())
    session.permanent = True


def _session_expired() -> bool:
    """True when the session has no start time or is older than the absolute limit."""
    started = session.get("iat")
    if not isinstance(started, int):
        return True
    age = _now().replace(tzinfo=UTC).timestamp() - started
    return age > ABSOLUTE_SESSION_HOURS * 3600


def _audit(user_id, action):
    _store().add_audit_event(user_id, action, f"users/{user_id}")


def is_locked(user) -> bool:
    """True while too many wrong passwords keep the account locked.

    Once the lock has run out, the person starts again with a full set of tries.
    """
    if not user["locked_until"]:
        return False
    if user["locked_until"] > _now():
        return True
    _store().reset_failures(user["id"])
    return False


def password_matches(password_hash: str, typed: str) -> bool:
    # Hashing a huge password costs real time, so refuse it before hashing.
    return len(typed) <= MAX_PASSWORD_LENGTH and check_password_hash(password_hash, typed)


def record_wrong_password(user, action: str) -> None:
    """Log one wrong password as `action`, count it, and lock the account on the fifth."""
    _audit(user["id"], action)
    if _store().increment_failures(user["id"]) >= MAX_FAILURES:
        _store().lock(user["id"], _now() + timedelta(minutes=LOCK_MINUTES))
        _audit(user["id"], "account_locked")


def require_csrf() -> None:
    """Refuse a form post that does not carry this session's token."""
    sent = request.form.get("csrf_token", "")
    expected = session.get("csrf", "")
    if not expected or not hmac.compare_digest(sent.encode(), expected.encode()):
        abort(400)


@bp.before_request
def guard():
    if not current_app.config["AUTH_ENABLED"]:
        return render_template("auth/unavailable.html"), 503
    if request.method == "POST":
        require_csrf()


@bp.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-store"
    return response


def current_user():
    if "user" not in g:
        user_id = session.get("uid")
        if user_id is not None and _session_expired():
            session.clear()
            user_id = None
        user = _store().get_by_id(user_id) if user_id is not None else None
        if user is not None and session.get("ver") != user["session_version"]:
            session.clear()
            user = None
        g.user = user
    return g.user


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            session.pop("uid", None)
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        # Not found, not forbidden, so a senior cannot tell the page exists.
        if current_user()["role"] != "Administrator":
            abort(404)
        return view(*args, **kwargs)

    return wrapped


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("auth/register.html", csrf_token=csrf_token(), problems=[], form=EMPTY_FORM)
    username = request.form.get("username", "").strip()
    display_name = request.form.get("display_name", "").strip()
    password = request.form.get("password", "")
    problems = check_new_account(username, display_name, password)
    if not problems:
        try:
            user_id = _store().create(username, display_name, generate_password_hash(password))
        except DuplicateUsername:
            problems = ["That username is already taken."]
        else:
            start_session(user_id, FIRST_SESSION_VERSION)
            _audit(user_id, "registered")
            return redirect(url_for("front_page"))
    form = {"username": username, "display_name": display_name}
    return (
        render_template("auth/register.html", csrf_token=csrf_token(), problems=problems, form=form),
        400,
    )


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("auth/login.html", csrf_token=csrf_token(), error=None, username="")
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    store = _store()
    user = store.get_by_username(username) if username else None

    if user and is_locked(user):
        return login_page(username, "Too many wrong tries. Please wait 15 minutes.", 429)

    matches = password_matches(user["password_hash"] if user else DUMMY_HASH, password)
    if user and matches:
        store.reset_failures(user["id"])
        start_session(user["id"], user["session_version"])
        _audit(user["id"], "sign_in")
        return redirect(url_for("front_page"))

    if user:
        record_wrong_password(user, "sign_in_failed")
    else:
        # No account to attach it to, and the typed name could be a mistyped password.
        current_app.logger.warning("sign-in failed for an unknown username")
    return login_page(username, WRONG, 401)


def login_page(username, error, status):
    page = render_template(
        "auth/login.html", csrf_token=csrf_token(), error=error, username=username
    )
    return page, status


@bp.post("/logout")
def logout():
    user = current_user()
    if user:
        _audit(user["id"], "sign_out")
    session.clear()
    return redirect(url_for("auth.login"))


@bp.get("/admin")
@admin_required
def admin():
    return render_template("auth/admin.html", csrf_token=csrf_token(), user=current_user())
