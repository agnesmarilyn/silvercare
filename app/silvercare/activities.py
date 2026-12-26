"""Activities: the list of upcoming activities a signed-in person can browse.

This is the worked example for the other features: a small store class that
holds the SQL (every value sent as a parameter), a blueprint with the route,
and a template. Times are UTC without a time zone in the database and shown in
Singapore time.
"""

from datetime import UTC, timedelta, timezone

from flask import Blueprint, current_app, render_template, request

from silvercare import auth
from silvercare.auth import current_user, login_required

SINGAPORE = timezone(timedelta(hours=8))
KEYS = ("id", "title", "place", "starts_at", "capacity", "booked", "category", "getting_there", "step_free")

# key, English name, picture. The key is what the database stores.
CATEGORIES = (
    ("exercise", "Exercise", "art/silvercare_icons-new/Cheerful_Senior_Chair_Yoga_Stretch-1.png"),
    ("learning", "Learning", "art/silvercare_icons-new/Reading.png"),
    ("social", "Social & Leisure", "art/silvercare_icons-new/kampung-makan.png"),
    ("arts", "Arts & Music", "art/silvercare_icons-new/watercolour-palette.png"),
)
CATEGORY_KEYS = tuple(key for key, _name, _picture in CATEGORIES)
DEFAULT_CATEGORY = "social"
# The picture for an activity, chosen from its title.
ICONS = (
    ("korea", "silvercare_icons-new/Korea.png"), ("flower arrangement", "silvercare_icons-new/FAC.png"), ("generative ai", "silvercare_icons-new/AI.png"), ("movie", "silvercare_icons-new/MM.png"),
    ("phone", "silvercare_icons-new/PSC.png"),
    ("craft", "silvercare_icons-new/watercolour-palette.png"),
    ("chair yoga", "silvercare_icons-new/Cheerful_Senior_Chair_Yoga_Stretch-1.png"),
    ("yoga", "silvercare_icons-new/Yoga.png"),
    ("board game", "silvercare_icons-new/BG.png"),
    ("walk", "silvercare_icons-new/walk.png"),
    ("tea and chat", "silvercare_icons-new/TCC.png"),
    ("teatime", "silvercare_icons-new/TCC.png"),
    ("tai chi", "silvercare_icons-new/Taichi.png"),
    ("garden", "silvercare_icons-new/sunflower.png"),
    ("karaoke", "silvercare_icons-new/ktv.png"),
    ("sing", "silvercare_icons-new/ktv.png"),
    ("kampung", "silvercare_icons-new/kampung-makan.png"),
    ("makan", "silvercare_icons-new/kampung-makan.png"),
    ("paint", "silvercare_icons-new/watercolour-palette.png"),
)

def activity_icon(title):
    lowered = title.lower()
    return next((file for word, file in ICONS if word in lowered), None)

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
                "WHERE b.activity_id = a.id AND b.status = 'Booked') AS booked, a.category, "
                "a.getting_there, a.step_free "
                "FROM activities a WHERE a.starts_at >= ? AND a.cancelled_at IS NULL ORDER BY a.sort_order, a.starts_at, a.id",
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


def category_cards(activities):
    """One card per category: how many activities it holds and how many the person booked."""
    cards = []
    for key, name, picture in CATEGORIES:
        inside = [a for a in activities if a["category"] == key]
        cards.append(
            {
                "key": key,
                "name": name,
                "picture": picture,
                "count": len(inside),
                "booked": sum(1 for a in inside if a["booked_by_me"]),
            }
        )
    return cards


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
            "icon": activity_icon(row["title"]),
            "place": row["place"],
            "starts_at_iso": utc_iso(row["starts_at"]),
            "when": when(row["starts_at"]),
            "places": places_left_text(row["capacity"], row["booked"]),
            "places_count": max(row["capacity"] - row["booked"], 0),
            "full": row["booked"] >= row["capacity"],
            "category": row.get("category") or DEFAULT_CATEGORY,
            "getting_there": row.get("getting_there") or "",
            "step_free": bool(row.get("step_free")),
        }
        for row in rows
    ]
    chosen = request.args.get("category", "")
    chosen = chosen if chosen in CATEGORY_KEYS else None
    confirm = request.args.get("cancel", type=int) if chosen else None
    cards = category_cards(activities)
    if chosen:
        activities = [a for a in activities if a["category"] == chosen]
    return render_template(
        "activities/list.html",
        activities=activities,
        categories=cards,
        chosen=next((c for c in cards if c["key"] == chosen), None),
        confirm_id=confirm,
        user=user,
        can_book=is_senior,
        csrf_token=auth.csrf_token(),
    )


@bp.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-store"
    return response
