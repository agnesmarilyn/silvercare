"""Activities: the list of upcoming activities a signed-in person can browse.

This is the worked example for the other features: a small store class that
holds the SQL (every value sent as a parameter), a blueprint with the route,
and a template. Times are UTC without a time zone in the database and shown in
Singapore time.
"""

from datetime import UTC, timedelta, timezone

from flask import Blueprint, current_app, render_template

from silvercare import auth
from silvercare.auth import current_user, login_required

SINGAPORE = timezone(timedelta(hours=8))
KEYS = ("id", "title", "place", "starts_at", "capacity", "booked")

bp = Blueprint("activities", __name__)


class SqlActivityStore:
    """Reads the activities and bookings tables. `connect` returns a new connection."""

    def __init__(self, connect):
        self._connect = connect

    def upcoming(self, now):
        """Activities starting at or after `now` (UTC), soonest first, with places taken."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT a.id, a.title, a.place, a.starts_at, a.capacity, "
                "(SELECT COUNT(*) FROM bookings b "
                "WHERE b.activity_id = a.id AND b.status = 'Booked') AS booked "
                "FROM activities a WHERE a.starts_at >= ? ORDER BY a.sort_order, a.starts_at, a.id",
                (now,),
            )
            return [dict(zip(KEYS, row, strict=True)) for row in cursor.fetchall()]
        finally:
            connection.close()


def when(starts_at) -> str:
    """For example 'Thu 17 Dec, 2:00 pm', in Singapore time."""
    local = starts_at.replace(tzinfo=UTC).astimezone(SINGAPORE)
    hour = local.hour % 12 or 12
    suffix = "am" if local.hour < 12 else "pm"
    return f"{local:%a} {local.day} {local:%b}, {hour}:{local:%M} {suffix}"


def utc_iso(moment) -> str:
    """The stored time as an ISO 8601 string with a UTC offset.

    The database keeps times without a time zone, meaning UTC. The browser turns
    this string into Singapore time in the visitor's chosen language.
    """
    return moment.replace(tzinfo=UTC).isoformat()


def places_left_text(capacity: int, booked: int) -> str:
    left = max(capacity - booked, 0)
    if left == 0:
        return "Full"
    return f"{left} place left" if left == 1 else f"{left} places left"


@bp.get("/activities")
@login_required
def list_activities():
    now = current_app.config["CLOCK"]()
    rows = current_app.config["ACTIVITY_STORE"].upcoming(now)
    user = current_user()
    is_senior = user["role"] == "Senior"
    mine = set()
    if is_senior:
        mine = {b["activity_id"] for b in current_app.config["BOOKING_STORE"].mine(user["id"], now)}
    activities = [
        {
            "id": row["id"],
            "booked_by_me": row["id"] in mine,
            "title": row["title"],
            "place": row["place"],
            "starts_at_iso": utc_iso(row["starts_at"]),
            "when": when(row["starts_at"]),
            "places": places_left_text(row["capacity"], row["booked"]),
            "places_count": max(row["capacity"] - row["booked"], 0),
            "full": row["booked"] >= row["capacity"],
        }
        for row in rows
    ]
    return render_template(
        "activities/list.html",
        activities=activities,
        user=user,
        can_book=is_senior,
        csrf_token=auth.csrf_token(),
    )


@bp.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-store"
    return response
