"""Fictional demo data for the SilverCare proof of concept.

Nothing here is real: names, places, messages and phone numbers are made up, and no
medical or identity details appear. Passwords are not stored here; the seed
script hashes them when it runs.

Reminders and audit events are built from `today`; activities use fixed
February 2027 dates. The same day and
seed always give the same data.
"""

import random
from datetime import UTC, date, datetime, time, timedelta, timezone

SEED = 20261215
SINGAPORE = timezone(timedelta(hours=8))

ADMIN = {"username": "admin", "display_name": "Care Centre Administrator", "role": "Administrator"}

SENIORS = [
    ("mei.lim", "Mei Ling Lim"),
    ("raj.kumar", "Raj Kumar"),
    ("sofia.tan", "Sofia Tan"),
    ("ahmad.hassan", "Ahmad Hassan"),
    ("grace.ong", "Grace Ong"),
    ("kumar.pillay", "Kumar Pillay"),
    ("aisha.rahman", "Aisha Rahman"),
    ("david.goh", "David Goh"),
]

# username, phone, what helps them, contact's name, relationship, contact's phone.
# The other seniors have added nothing, so the demo shows both cases. The numbers are
# made up: they run from 3000 0001 to 3000 0008.
SENIOR_DETAILS = [
    ("mei.lim", "30000001", {"walking", "large_print"}, "Daniel Lim", "son", "30000002"),
    ("raj.kumar", "30000003", {"hearing"}, "Priya Kumar", "daughter", "30000004"),
    ("grace.ong", "30000005", {"wheelchair"}, "Peter Ong", "spouse", "30000006"),
    ("ahmad.hassan", "30000007", set(), "Siti Hassan", "friend", "30000008"),
]

# title, place, day, hour in Singapore, capacity
# Fixed to the 3rd and 4th weeks of February 2027 (15-27 Feb) for the demo.
ACTIVITIES = [
    ("Craft hour", "Ang Mo Kio Community Club, Room 2", date(2027, 2, 16), 14, 5),
    ("Tai chi in the park", "Bishan Park, Lawn A", date(2027, 2, 15), 8, 20),
    ("Tea and chat", "Ang Mo Kio Community Club, Hall B", date(2027, 2, 15), 15, 15),
    ("Phone skills class", "Library, Meeting Room 3", date(2027, 2, 17), 10, 6),
    ("Karaoke afternoon", "Ang Mo Kio Community Club, Hall A", date(2027, 2, 18), 14, 20),
    ("Walking club", "Riverside Walk, Gate 2", date(2027, 2, 19), 7, 12),
    ("Chair yoga", "Active Ageing Centre", date(2027, 2, 22), 9, 10),
    ("Board games", "Ang Mo Kio Community Club, Room 1", date(2027, 2, 23), 15, 8),
    ("Gardening morning", "Ang Mo Kio Community Club, Rooftop Garden", date(2027, 2, 25), 9, 8),
    ("Movie matinee", "Community Club, Hall B", date(2027, 2, 27), 14, 25),
]
CATEGORY_OF = {"Craft hour": "arts", "Tai chi in the park": "exercise", "Tea and chat": "social", "Phone skills class": "learning", "Karaoke afternoon": "arts", "Walking club": "exercise", "Chair yoga": "exercise", "Board games": "social", "Gardening morning": "social", "Movie matinee": "arts"}
FULL_ACTIVITY = "Craft hour"
ALMOST_FULL_ACTIVITY = "Phone skills class"

GETTING_THERE = {
    "Craft hour": "Bus 71 or 133 to Ang Mo Kio; 5 minutes from Ang Mo Kio MRT",
    "Tai chi in the park": "Bishan MRT exit B; cross to the park entrance",
    "Tea and chat": "Bus 71 to Ang Mo Kio; near Ang Mo Kio MRT",
    "Phone skills class": "Bus 130 to the library; 3 minutes from the stop",
    "Karaoke afternoon": "Ang Mo Kio MRT; 4-minute walk",
    "Walking club": "Bus 52 to the riverside; meet at Gate 2",
    "Chair yoga": "Ang Mo Kio MRT; 2-minute walk",
    "Board games": "Bus 71 to Ang Mo Kio; lift to Room 1",
    "Gardening morning": "Ang Mo Kio MRT; lift to the rooftop",
    "Movie matinee": "Bus 71 to Ang Mo Kio; Hall B is on level 1",
}
STEP_FREE = {
    "Craft hour", "Tea and chat", "Phone skills class", "Karaoke afternoon",
    "Board games", "Chair yoga", "Gardening morning", "Movie matinee",
}

# senior index, type, message, status
CARE_REQUESTS = [
    (0, "Call me", "Please call me about the class time.", "Submitted"),
    (1, "Ride", "I would like a lift to the tea and chat on Thursday.", "In progress"),
    (2, "Call me", "Could someone explain how to join the phone skills class?", "Completed"),
    (3, "Home help", "My porch light needs a new bulb.", "In progress"),
    (4, "Other", "Is there a quiet seat near the front at karaoke?", "Completed"),
    (5, "Ride", "I need a wheelchair space on the walking club bus.", "Submitted"),
    (6, "Call me", "I would like to change my booking.", "Cancelled"),
    (7, "Home help", "Please send someone to look at a loose handrail.", "Declined"),
    (0, "Other", "Thank you for the tai chi class. It was lovely.", "Completed"),
    (3, "Call me", "Please remind me about next week's schedule.", "Submitted"),
]

REMINDER_TITLES = [
    "Morning walk",
    "Drink a glass of water",
    "Call a family member",
    "Tea time",
    "Take your pills",
    "Water the plants",
    "Evening stretch",
]

AUDIT_ACTIONS = [
    ("activity.create", "Craft hour"),
    ("activity.create", "Tai chi in the park"),
    ("activity.edit", "Tea and chat"),
    ("booking.cancel", "Gardening morning"),
    ("care_request.status", "In progress"),
    ("care_request.status", "Completed"),
    ("activity.edit", "Karaoke afternoon"),
    ("booking.cancel", "Board games"),
    ("care_request.status", "Declined"),
    ("activity.create", "Movie matinee"),
    ("activity.edit", "Walking club"),
    ("care_request.status", "Completed"),
    ("booking.cancel", "Chair yoga"),
    ("activity.edit", "Phone skills class"),
    ("activity.create", "Gardening morning"),
]


def _utc(day: date, hour: int) -> datetime:
    local = datetime.combine(day, time(hour), SINGAPORE)
    return local.astimezone(UTC).replace(tzinfo=None)


def build_demo_data(today: date, seed: int = SEED) -> dict:
    rng = random.Random(seed)
    usernames = [username for username, _ in SENIORS]

    users = [ADMIN] + [
        {"username": username, "display_name": name, "role": "Senior"}
        for username, name in SENIORS
    ]

    senior_details = [
        {
            "username": username,
            "phone": phone,
            "needs": set(needs),
            "contact_name": contact_name,
            "contact_relationship": relationship,
            "contact_phone": contact_phone,
        }
        for username, phone, needs, contact_name, relationship, contact_phone in SENIOR_DETAILS
    ]

    activities = [
        {
            "title": title,
            "place": place,
            "starts_at": _utc(day, hour),
            "capacity": capacity,
            "category": CATEGORY_OF[title],
            "getting_there": GETTING_THERE[title],
            "step_free": title in STEP_FREE,
        }
        for title, place, day, hour, capacity in ACTIVITIES
    ]

    bookings = []
    for title, _place, _days, _hour, capacity in ACTIVITIES:
        if title == FULL_ACTIVITY:
            booked = capacity
        elif title == ALMOST_FULL_ACTIVITY:
            booked = capacity - 1
        else:
            booked = rng.randint(1, 4)
        for username in rng.sample(usernames, booked):
            bookings.append({"username": username, "title": title, "status": "Booked"})
        # A cancelled booking never counts towards capacity.
        if title not in (FULL_ACTIVITY, ALMOST_FULL_ACTIVITY) and rng.random() < 0.4:
            booked_names = {b["username"] for b in bookings if b["title"] == title}
            spare = [name for name in usernames if name not in booked_names]
            if spare:
                bookings.append(
                    {"username": rng.choice(spare), "title": title, "status": "Cancelled"}
                )

    care_requests = [
        {"username": usernames[index], "type": kind, "message": message, "status": status}
        for index, kind, message, status in CARE_REQUESTS
    ]

    reminders = []
    for number, username in enumerate(usernames):
        for offset in range(2 + number % 2 + 1):
            title = REMINDER_TITLES[(number * 3 + offset) % len(REMINDER_TITLES)]
            if any(r["username"] == username and r["title"] == title for r in reminders):
                continue
            reminders.append(
                {
                    "username": username,
                    "title": title,
                    "remind_at": _utc(today + timedelta(days=offset), 8 + offset * 4),
                    "seen": rng.random() < 0.3,
                }
            )

    now = datetime.combine(today, time(4), UTC).replace(tzinfo=None)
    audit_events = [
        {
            "actor": ADMIN["username"],
            "action": action,
            "record": record,
            "occurred_at": now - timedelta(hours=7 * (len(AUDIT_ACTIONS) - number)),
        }
        for number, (action, record) in enumerate(AUDIT_ACTIONS)
    ]

    return {
        "users": users,
        "senior_details": senior_details,
        "activities": activities,
        "bookings": bookings,
        "care_requests": care_requests,
        "reminders": reminders,
        "audit_events": audit_events,
    }
