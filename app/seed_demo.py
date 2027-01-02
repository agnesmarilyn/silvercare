"""Fill the SilverCare database with fictional demo data.

Run by the owner, signed in with `az login` as the database's Entra admin:

    set SILVERCARE_SQL_SERVER=<name>.database.windows.net
    set SILVERCARE_SQL_DATABASE=<database>
    set SILVERCARE_SQL_AUTH=ActiveDirectoryDefault
    set DEMO_PASSWORD=...        (at least 12 characters, shared by the demo seniors)
    set ADMIN_PASSWORD=...       (at least 12 characters)
    python seed_demo.py [--reset]

Running it again updates the demo rows instead of adding copies. `--reset`
first deletes only rows the seed created, and refuses to run unless
SILVERCARE_ENV=demo. Passwords are read from the environment, hashed, and never
printed or saved.
"""

import argparse
import os
import sys
from datetime import UTC, datetime

from werkzeug.security import generate_password_hash

from silvercare import db
from silvercare.demo_data import build_demo_data
from silvercare.details import NEEDS

MIN_PASSWORD_LENGTH = 12


def _one(cursor, sql, *params):
    cursor.execute(sql, params)
    row = cursor.fetchone()
    return None if row is None else row[0]


def _ids(cursor, table, column):
    cursor.execute(f"SELECT {column}, id FROM {table} WHERE is_demo = 1")
    return {row[0]: row[1] for row in cursor.fetchall()}


def reset_demo_rows(cursor) -> None:
    """Delete only what the seed created, children before parents."""
    # Messages point at both seniors and activities, so they go first.
    cursor.execute(
        "DELETE FROM messages WHERE senior_id IN (SELECT id FROM users WHERE is_demo = 1) "
        "OR activity_id IN (SELECT id FROM activities WHERE is_demo = 1)"
    )
    for table, column in (
        ("senior_details", "senior_id"),
        ("bookings", "senior_id"),
        ("care_requests", "senior_id"),
        ("reminders", "senior_id"),
        ("audit_events", "actor_id"),
    ):
        cursor.execute(
            f"DELETE FROM {table} WHERE {column} IN "
            "(SELECT id FROM users WHERE is_demo = 1)"
        )
    cursor.execute(
        "DELETE FROM bookings WHERE activity_id IN (SELECT id FROM activities WHERE is_demo = 1)"
    )
    cursor.execute("DELETE FROM activities WHERE is_demo = 1")
    cursor.execute("DELETE FROM users WHERE is_demo = 1")


def seed(cursor, data: dict, password_hashes: dict) -> None:
    """Add or update the demo rows. `password_hashes` maps username to a hash."""
    for user in data["users"]:
        existing = _one(cursor, "SELECT is_demo FROM users WHERE username = ?", user["username"])
        hashed = password_hashes[user["username"]]
        if existing is None:
            cursor.execute(
                "INSERT INTO users (username, display_name, password_hash, role, is_demo) "
                "VALUES (?, ?, ?, ?, 1)",
                (user["username"], user["display_name"], hashed, user["role"]),
            )
        elif existing:
            cursor.execute(
                "UPDATE users SET display_name = ?, password_hash = ?, role = ?, "
                "failed_attempts = 0, locked_until = NULL, "
                "session_version = session_version + 1 WHERE username = ?",
                (user["display_name"], hashed, user["role"], user["username"]),
            )
        else:
            raise RuntimeError(f"'{user['username']}' exists and is not demo data; refusing to change it")
    user_ids = _ids(cursor, "users", "username")

    # Replaced as a whole, so details added while showing the demo are cleared too.
    cursor.execute(
        "DELETE FROM senior_details WHERE senior_id IN (SELECT id FROM users WHERE is_demo = 1)"
    )
    for row in data["senior_details"]:
        cursor.execute(
            "INSERT INTO senior_details (senior_id, phone, needs_wheelchair, needs_walking, "
            "needs_hearing, needs_large_print, contact_name, contact_relationship, contact_phone) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                user_ids[row["username"]],
                row["phone"],
                *(1 if need in row["needs"] else 0 for need in NEEDS),
                row["contact_name"],
                row["contact_relationship"],
                row["contact_phone"],
            ),
        )

    # A demo that cancelled an event starts clean: events reopen and their messages go.
    cursor.execute(
        "DELETE FROM messages WHERE activity_id IN (SELECT id FROM activities WHERE is_demo = 1)"
    )
    cursor.execute(
        "UPDATE activities SET cancelled_at = NULL, cancel_reason = NULL WHERE is_demo = 1"
    )
    for activity in data["activities"]:
        found = _one(
            cursor, "SELECT id FROM activities WHERE title = ? AND is_demo = 1", activity["title"]
        )
        values = (activity["place"], activity["starts_at"], activity["capacity"], activity["category"],
                  activity.get("getting_there", ""), 1 if activity.get("step_free") else 0)
        if found is None:
            cursor.execute(
                "INSERT INTO activities (place, starts_at, capacity, category, getting_there, step_free, title, is_demo) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
                (*values, activity["title"]),
            )
        else:
            cursor.execute(
                "UPDATE activities SET place = ?, starts_at = ?, capacity = ?, category = ?, "
                "getting_there = ?, step_free = ? WHERE id = ?",
                (*values, found),
            )
    activity_ids = _ids(cursor, "activities", "title")

    for booking in data["bookings"]:
        senior, activity = user_ids[booking["username"]], activity_ids[booking["title"]]
        found = _one(
            cursor, "SELECT id FROM bookings WHERE senior_id = ? AND activity_id = ?", senior, activity
        )
        if found is None:
            cursor.execute(
                "INSERT INTO bookings (senior_id, activity_id, status) VALUES (?, ?, ?)",
                (senior, activity, booking["status"]),
            )
        else:
            cursor.execute("UPDATE bookings SET status = ? WHERE id = ?", (booking["status"], found))

    for request in data["care_requests"]:
        senior = user_ids[request["username"]]
        found = _one(
            cursor,
            "SELECT id FROM care_requests WHERE senior_id = ? AND message = ?",
            senior,
            request["message"],
        )
        if found is None:
            cursor.execute(
                "INSERT INTO care_requests (senior_id, type, message, status) VALUES (?, ?, ?, ?)",
                (senior, request["type"], request["message"], request["status"]),
            )
        else:
            cursor.execute(
                "UPDATE care_requests SET type = ?, status = ? WHERE id = ?",
                (request["type"], request["status"], found),
            )

    for reminder in data["reminders"]:
        senior = user_ids[reminder["username"]]
        found = _one(
            cursor,
            "SELECT id FROM reminders WHERE senior_id = ? AND title = ?",
            senior,
            reminder["title"],
        )
        seen = 1 if reminder["seen"] else 0
        if found is None:
            cursor.execute(
                "INSERT INTO reminders (senior_id, title, remind_at, seen) VALUES (?, ?, ?, ?)",
                (senior, reminder["title"], reminder["remind_at"], seen),
            )
        else:
            cursor.execute(
                "UPDATE reminders SET remind_at = ?, seen = ? WHERE id = ?",
                (reminder["remind_at"], seen, found),
            )

    # The log has no natural key and its times move with the run day, so it is
    # replaced as a whole instead of updated row by row.
    admin_id = user_ids["admin"]
    cursor.execute("DELETE FROM audit_events WHERE actor_id = ?", (admin_id,))
    for event in data["audit_events"]:
        cursor.execute(
            "INSERT INTO audit_events (actor_id, action, record, occurred_at) VALUES (?, ?, ?, ?)",
            (admin_id, event["action"], event["record"], event["occurred_at"]),
        )


def password_hashes(data: dict, demo_password: str, admin_password: str) -> dict:
    """One salted hash per user, so shared passwords do not show up as equal hashes."""
    return {
        user["username"]: generate_password_hash(
            admin_password if user["role"] == "Administrator" else demo_password
        )
        for user in data["users"]
    }


def _read_password(name: str) -> str:
    value = os.environ.get(name, "")
    if len(value) < MIN_PASSWORD_LENGTH:
        sys.exit(f"{name} must be set to at least {MIN_PASSWORD_LENGTH} characters.")
    return value


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Seed fictional SilverCare demo data.")
    parser.add_argument("--reset", action="store_true", help="delete earlier demo rows first")
    args = parser.parse_args(argv)

    if args.reset and os.environ.get("SILVERCARE_ENV") != "demo":
        sys.exit("--reset only runs when SILVERCARE_ENV=demo.")

    demo_password = _read_password("DEMO_PASSWORD")
    admin_password = _read_password("ADMIN_PASSWORD")
    if demo_password == admin_password:
        sys.exit("ADMIN_PASSWORD must differ from DEMO_PASSWORD.")
    data = build_demo_data(datetime.now(UTC).date())
    hashes = password_hashes(data, demo_password, admin_password)

    conn = db.connect()
    try:
        db.apply_schema(conn)
        cursor = conn.cursor()
        if args.reset:
            reset_demo_rows(cursor)
        seed(cursor, data, hashes)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    print(
        f"Seeded {len(data['users'])} users, {len(data['activities'])} activities, "
        f"{len(data['bookings'])} bookings, {len(data['care_requests'])} care requests, "
        f"{len(data['reminders'])} reminders and {len(data['audit_events'])} audit events."
    )


if __name__ == "__main__":
    main()
