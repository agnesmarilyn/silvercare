"""What the signed-in senior's home page shows: the next bookings and the next reminder."""

from datetime import UTC

from silvercare.activities import SINGAPORE, utc_iso, when

# The picture for an activity, chosen from its title. Others get no picture.
ICONS = (
    ("yoga", "Yoga.png"),
    ("board game", "BG.png"),
    ("walk", "walk.png"),
    ("tea and chat", "TCC.png"),
    ("teatime", "TCC.png"),
    ("tai chi", "Taichi.png"),
    ("garden", "sunflower.png"),
    ("karaoke", "ktv.png"),
    ("sing", "ktv.png"),
    ("kampung", "kampung-makan.png"),
    ("makan", "kampung-makan.png"),
    ("paint", "watercolour-palette.png"),
    ("garden", "sunflower.png"),
    ("karaoke", "ktv.png"),
    ("sing", "ktv.png"),
)
MAX_BOOKINGS = 2


def _icon(title):
    lowered = title.lower()
    return next((file for word, file in ICONS if word in lowered), None)


def _local(moment):
    return moment.replace(tzinfo=UTC).astimezone(SINGAPORE)


def booking_cards(rows, now):
    """The next bookings as small cards. `rows` are soonest first, as the store returns them."""
    today = _local(now).date()
    cards = []
    for row in rows[:MAX_BOOKINGS]:
        date_text, time_text = when(row["starts_at"]).split(", ")
        cards.append(
            {
                "title": row["title"],
                "place": row["place"],
                "starts_at_iso": utc_iso(row["starts_at"]),
                "date": date_text,
                "time": time_text,
                "today": _local(row["starts_at"]).date() == today,
                "icon": _icon(row["title"]),
            }
        )
    return cards


def next_reminder(rows):
    """The soonest reminder that has not been seen, or None."""
    for row in rows:
        if not row["seen"]:
            title = row["title"]
            return {
                "title": title,
                "remind_at_iso": utc_iso(row["remind_at"]),
                "when": when(row["remind_at"]),
                "pill": "medic" in title.lower(),
            }
    return None


