"""Bookings: a senior books an activity, sees their bookings and cancels one.

Two people booking the last place at the same moment must not both get it. The
booking runs in one transaction that first locks the activity's row, so a second
booking for the same activity waits until the first has finished, then counts
the places again. The table's unique key also stops one senior booking the same
activity twice.
"""

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from silvercare import auth
from silvercare.activities import CATEGORY_KEYS, activity_icon, utc_iso, when
from silvercare.auth import current_user, login_required

BOOKED, ALREADY, FULL, CLOSED = "booked", "already", "full", "closed"
MINE_KEYS = ("activity_id", "title", "place", "starts_at")

bp = Blueprint("bookings", __name__)


class SqlBookingStore:
    """Reads and changes the bookings table. `connect` returns a new connection."""

    def __init__(self, connect):
        self._connect = connect

    def book(self, senior_id, activity_id, now):
        """Book one place. Returns BOOKED, ALREADY, FULL or CLOSED (missing, started or cancelled)."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            # The lock hint makes other bookings for this activity wait here until we commit.
            cursor.execute(
                "SELECT capacity, starts_at, cancelled_at FROM activities WITH (UPDLOCK, HOLDLOCK) WHERE id = ?",
                (activity_id,),
            )
            activity = cursor.fetchone()
            if activity is None or activity[1] < now or activity[2] is not None:
                connection.rollback()
                return CLOSED
            capacity = activity[0]
            cursor.execute(
                "SELECT status FROM bookings WHERE activity_id = ? AND senior_id = ?",
                (activity_id, senior_id),
            )
            existing = cursor.fetchone()
            if existing is not None and existing[0] == "Booked":
                connection.rollback()
                return ALREADY
            cursor.execute(
                "SELECT COUNT(*) FROM bookings WHERE activity_id = ? AND status = 'Booked'",
                (activity_id,),
            )
            if cursor.fetchone()[0] >= capacity:
                connection.rollback()
                return FULL
            if existing is None:
                cursor.execute(
                    "INSERT INTO bookings (senior_id, activity_id, status) VALUES (?, ?, 'Booked')",
                    (senior_id, activity_id),
                )
            else:
                # A cancelled booking is switched back on: the unique key allows one row each.
                cursor.execute(
                    "UPDATE bookings SET status = 'Booked' WHERE activity_id = ? AND senior_id = ?",
                    (activity_id, senior_id),
                )
            connection.commit()
            return BOOKED
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def cancel(self, senior_id, activity_id, now):
        """Cancel this senior's own booking for an activity that has not started. True if one was cancelled."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE bookings SET status = 'Cancelled', attended = NULL "
                "WHERE senior_id = ? AND activity_id = ? AND status = 'Booked' "
                "AND activity_id IN (SELECT id FROM activities WHERE starts_at >= ?)",
                (senior_id, activity_id, now),
            )
            changed = cursor.rowcount > 0
            connection.commit()
            return changed
        finally:
            connection.close()

    def mine(self, senior_id, now):
        """This senior's active bookings for activities that have not started, soonest first."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT a.id, a.title, a.place, a.starts_at FROM bookings b "
                "JOIN activities a ON a.id = b.activity_id "
                "WHERE b.senior_id = ? AND b.status = 'Booked' AND a.starts_at >= ? "
                "ORDER BY a.starts_at, a.id",
                (senior_id, now),
            )
            return [dict(zip(MINE_KEYS, row, strict=True)) for row in cursor.fetchall()]
        finally:
            connection.close()


def _senior():
    user = current_user()
    if user["role"] != "Senior":
        abort(404)
    return user


def _audit(user, action, activity_id):
    current_app.config["STORE"].add_audit_event(user["id"], action, f"activities/{activity_id}")


def _back(default):
    """Where to go after booking or cancelling.

    The activities page sends `return_to=activities` (and the category being viewed) so the
    person stays there. Anything else goes to `default`. Only known category keys are used.
    """
    if request.form.get("return_to") == "activities":
        category = request.form.get("category", "")
        if category in CATEGORY_KEYS:
            return redirect(url_for("activities.list_activities", category=category))
        return redirect(url_for("activities.list_activities"))
    return redirect(default)


@bp.before_request
def guard():
    if request.method == "POST":
        auth.require_csrf()


@bp.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.get("/bookings")
@login_required
def my_bookings():
    user = _senior()
    now = current_app.config["CLOCK"]()
    rows = current_app.config["BOOKING_STORE"].mine(user["id"], now)
    bookings = [
        {
            "id": r["activity_id"],
            "title": r["title"],
            "icon": activity_icon(r["title"]),
            "place": r["place"],
            "starts_at_iso": utc_iso(r["starts_at"]),
            "when": when(r["starts_at"]),
        }
        for r in rows
    ]
    return render_template(
        "bookings/mine.html", bookings=bookings, user=user, csrf_token=auth.csrf_token()
    )


@bp.post("/activities/<int:activity_id>/book")
@login_required
def book(activity_id):
    user = _senior()
    now = current_app.config["CLOCK"]()
    result = current_app.config["BOOKING_STORE"].book(user["id"], activity_id, now)
    if result == BOOKED:
        _audit(user, "booking.create", activity_id)
        flash("Your place has been booked.")
        return _back("/bookings")
    flash(
        {
            ALREADY: "You have already booked this activity.",
            FULL: "Sorry, this activity is full.",
            CLOSED: "This activity can no longer be booked.",
        }[result],
        "error",
    )
    return _back("/activities")


@bp.post("/bookings/<int:activity_id>/cancel")
@login_required
def cancel(activity_id):
    user = _senior()
    now = current_app.config["CLOCK"]()
    if current_app.config["BOOKING_STORE"].cancel(user["id"], activity_id, now):
        _audit(user, "booking.cancel", activity_id)
        flash("Your booking has been cancelled.")
    else:
        flash("That booking could not be cancelled.", "error")
    return _back("/bookings")
