"""Reminders: a senior sees their own reminders and marks one as seen."""

from flask import (
    Blueprint,
    abort,
    current_app,
    redirect,
    render_template,
    request,
    url_for,
)

from silvercare import auth
from silvercare.activities import utc_iso, when
from silvercare.auth import current_user, login_required

KEYS = ("id", "title", "remind_at", "seen")

bp = Blueprint("reminders", __name__)


class SqlReminderStore:
    """Reads and changes the reminders table. `connect` returns a new connection."""

    def __init__(self, connect):
        self._connect = connect

    def mine(self, senior_id):
        """This senior's reminders, soonest first."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT id, title, remind_at, seen FROM reminders "
                "WHERE senior_id = ? ORDER BY remind_at, id",
                (senior_id,),
            )
            return [dict(zip(KEYS, row, strict=True)) for row in cursor.fetchall()]
        finally:
            connection.close()

    def mark_seen(self, senior_id, reminder_id):
        """Mark this senior's own unseen reminder as seen. False when there is none."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE reminders SET seen = 1 WHERE id = ? AND senior_id = ? AND seen = 0",
                (reminder_id, senior_id),
            )
            changed = cursor.rowcount > 0
            connection.commit()
            return changed
        finally:
            connection.close()


def _senior():
    user = current_user()
    if user["role"] != "Senior":
        abort(404)
    return user


@bp.before_request
def guard():
    if request.method == "POST":
        auth.require_csrf()


@bp.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.get("/reminders")
@login_required
def my_reminders():
    user = _senior()
    rows = current_app.config["REMINDER_STORE"].mine(user["id"])
    reminders = [
        {
            "id": r["id"],
            "title": r["title"],
            "remind_at_iso": utc_iso(r["remind_at"]),
            "when": when(r["remind_at"]),
            "seen": r["seen"],
        }
        for r in rows
    ]
    return render_template(
        "reminders/mine.html",
        reminders=reminders,
        medicines=current_app.config["MEDICINE_STORE"].mine(user["id"]),
        user=user,
        csrf_token=auth.csrf_token(),
    )


@bp.post("/reminders/<int:reminder_id>/seen")
@login_required
def mark_seen(reminder_id):
    user = _senior()
    if not current_app.config["REMINDER_STORE"].mark_seen(user["id"], reminder_id):
        abort(404)
    return redirect(url_for("reminders.my_reminders"))
