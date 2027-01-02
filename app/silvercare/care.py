"""Care requests: a senior asks the care centre for help and follows what happens.

A request is a type (call me, a ride, help at home, other) and a short message.
A senior sees only their own requests,code app/silvercare/templates/care/mine.html and can cancel one that nobody has started
on yet. Staff handling the requests is a separate feature (the admin screens).
"""

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
)

from silvercare import auth
from silvercare.activities import utc_iso, when
from silvercare.auth import current_user, login_required

TYPES = ("Call me", "Ride", "Home help", "Other")
MAX_MESSAGE = 1000
MAX_OPEN = 5  # open = Submitted or In progress; stops one person flooding the staff
KEYS = ("id", "type", "message", "status", "created_at")

bp = Blueprint("care", __name__)


class SqlCareStore:
    """Reads and changes the care_requests table. `connect` returns a new connection."""

    def __init__(self, connect):
        self._connect = connect

    def create(self, senior_id, kind, message):
        """Add a Submitted request. Returns its id, or None if the senior already has too many open."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            # One statement, so the limit is checked and the row added together.
            cursor.execute(
                "INSERT INTO care_requests (senior_id, type, message, status) "
                "OUTPUT INSERTED.id "
                "SELECT ?, ?, ?, 'Submitted' "
                "WHERE (SELECT COUNT(*) FROM care_requests "
                "WHERE senior_id = ? AND status IN ('Submitted', 'In progress')) < ?",
                (senior_id, kind, message, senior_id, MAX_OPEN),
            )
            row = cursor.fetchone()
            connection.commit()
            return None if row is None else row[0]
        finally:
            connection.close()

    def mine(self, senior_id):
        """This senior's requests, newest first."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT id, type, message, status, created_at FROM care_requests "
                "WHERE senior_id = ? ORDER BY created_at DESC, id DESC",
                (senior_id,),
            )
            return [dict(zip(KEYS, row, strict=True)) for row in cursor.fetchall()]
        finally:
            connection.close()

    def cancel(self, senior_id, request_id):
        """Cancel this senior's own request if it is still Submitted. True if one was cancelled."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE care_requests SET status = 'Cancelled', updated_at = SYSUTCDATETIME() "
                "WHERE id = ? AND senior_id = ? AND status = 'Submitted'",
                (request_id, senior_id),
            )
            changed = cursor.rowcount > 0
            connection.commit()
            return changed
        finally:
            connection.close()


def check(kind, message):
    """The problems with a submitted form, in plain words. Empty if it is fine."""
    problems = []
    if kind not in TYPES:
        problems.append("Please choose what kind of help you need.")
    if not message:
        problems.append("Please tell us a little about what you need.")
    elif len(message) > MAX_MESSAGE:
        problems.append(f"Please keep your message under {MAX_MESSAGE} characters.")
    return problems


def _senior():
    user = current_user()
    if user["role"] != "Senior":
        abort(404)
    return user


def _audit(user, action, request_id):
    current_app.config["STORE"].add_audit_event(user["id"], action, f"care_requests/{request_id}")


def _page(user, *, kind="", message="", problems=(), status=200):
    rows = current_app.config["CARE_STORE"].mine(user["id"])
    requests = [
        {**row, "when": when(row["created_at"]), "created_at_iso": utc_iso(row["created_at"])}
        for row in rows
    ]
    html = render_template(
        "care/mine.html",
        requests=requests,
        user=user,
        types=TYPES,
        kind=kind,
        message=message,
        problems=problems,
        max_message=MAX_MESSAGE,
        csrf_token=auth.csrf_token(),
    )
    return html, status


@bp.before_request
def guard():
    if request.method == "POST":
        auth.require_csrf()


@bp.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.get("/care")
@login_required
def my_requests():
    return _page(_senior())


@bp.post("/care")
@login_required
def submit():
    user = _senior()
    kind = request.form.get("type", "")
    message = request.form.get("message", "").strip()
    problems = check(kind, message)
    if problems:
        return _page(user, kind=kind, message=message, problems=problems, status=400)
    request_id = current_app.config["CARE_STORE"].create(user["id"], kind, message)
    if request_id is None:
        problem = f"You already have {MAX_OPEN} open requests. Please wait for one to be finished first."
        return _page(user, kind=kind, message=message, problems=[problem], status=400)
    _audit(user, "care_request.create", request_id)
    flash("Your request has been sent. We will contact you as soon as possible.")
    return redirect("/care")


@bp.post("/care/<int:request_id>/cancel")
@login_required
def cancel(request_id):
    user = _senior()
    if current_app.config["CARE_STORE"].cancel(user["id"], request_id):
        _audit(user, "care_request.cancel", request_id)
        flash("Your request is cancelled.")
    else:
        flash("That request could not be cancelled.")
    return redirect("/care")
