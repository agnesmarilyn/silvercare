"""Messages: what a senior is told, and what staff can see about who has read it.

Today the only message is that an event they were booked on is cancelled (staff do that in
admin.py). A senior sees only their own messages: every query here is for the id the caller
gives, which the pages take from the signed-in session, never from the address. A message is
marked read only when the senior presses "I've read this", never by opening a page.
"""

from datetime import UTC

from flask import Blueprint, abort, current_app, redirect, render_template, request

from silvercare import auth
from silvercare.activities import SINGAPORE, activity_icon, utc_iso, when
from silvercare.auth import current_user, login_required

HOME_LIMIT = 2
INBOX_KEYS = ("id", "activity_id", "title", "place", "starts_at", "cancel_reason", "created_at", "read_at")
# What a reason is called in translations.json.
REASON_LABELS = {
    "room": "cancelReasonRoom",
    "weather": "cancelReasonWeather",
    "instructor": "cancelReasonInstructor",
    "numbers": "cancelReasonNumbers",
}

bp = Blueprint("messages", __name__)
bp.before_request(auth.guard)
bp.after_request(auth.no_cache)


class SqlMessageStore:
    """Reads and changes the messages table. `connect` returns a new connection."""

    def __init__(self, connect):
        self._connect = connect

    def _rows(self, sql, params):
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(sql, params)
            return cursor.fetchall()
        finally:
            connection.close()

    def _messages(self, sql, params):
        found = []
        for row in self._rows(sql, params):
            message = dict(zip(INBOX_KEYS, row, strict=True))
            message["read"] = message.pop("read_at") is not None
            found.append(message)
        return found

    _SELECT = (
        "m.id, m.activity_id, a.title, a.place, a.starts_at, a.cancel_reason, m.created_at, m.read_at "
        "FROM messages m JOIN activities a ON a.id = m.activity_id "
    )

    def inbox(self, senior_id):
        """Every message this senior has, newest first, read or not."""
        return self._messages(
            f"SELECT {self._SELECT}WHERE m.senior_id = ? ORDER BY m.created_at DESC, m.id DESC",
            (senior_id,),
        )

    def for_home(self, senior_id, from_time, limit):
        """This senior's unread messages whose event has not passed, newest first."""
        return self._messages(
            f"SELECT TOP {int(limit)} {self._SELECT}"
            "WHERE m.senior_id = ? AND m.read_at IS NULL AND a.starts_at >= ? "
            "ORDER BY m.created_at DESC, m.id DESC",
            (senior_id, from_time),
        )

    def mark_read(self, senior_id, message_id, now):
        """Mark one of this senior's own messages as read. False if it is not theirs or was read."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE messages SET read_at = ? WHERE id = ? AND senior_id = ? AND read_at IS NULL",
                (now, message_id, senior_id),
            )
            changed = cursor.rowcount > 0
            connection.commit()
            return changed
        finally:
            connection.close()

    def mark_unread(self, senior_id, message_id):
        """Untick: mark the message as not read."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE messages SET read_at = NULL WHERE id = ? AND senior_id = ? AND read_at IS NOT NULL",
                (message_id, senior_id),
            )
            changed = cursor.rowcount > 0
            connection.commit()
            return changed
        finally:
            connection.close()

    def told(self, activity_id):
        """Everyone told about a cancelled event: name, phone (or None) and whether they read it."""
        rows = self._rows(
            "SELECT u.display_name, d.phone, m.read_at FROM messages m "
            "JOIN users u ON u.id = m.senior_id "
            "LEFT JOIN senior_details d ON d.senior_id = m.senior_id "
            "WHERE m.activity_id = ? AND m.kind = 'cancelled' ORDER BY u.display_name, m.id",
            (activity_id,),
        )
        return [{"senior": name, "phone": phone, "read": read_at is not None} for name, phone, read_at in rows]


def _store():
    return current_app.config["MESSAGE_STORE"]


def _now():
    return current_app.config["CLOCK"]()


def today_start(now):
    """The start of today in Singapore, as the UTC time the database stores.

    A cancelled event stays on Home through the day it was due, then drops off."""
    local = now.replace(tzinfo=UTC).astimezone(SINGAPORE)
    start = local.replace(hour=0, minute=0, second=0, microsecond=0)
    return start.astimezone(UTC).replace(tzinfo=None)


def message_cards(rows):
    """Messages as the templates show them."""
    return [
        {
            "id": row["id"],
            "title": row["title"],
            "icon": activity_icon(row["title"]),
            "place": row["place"],
            "when": when(row["starts_at"]),
            "starts_at_iso": utc_iso(row["starts_at"]),
            "reason_key": REASON_LABELS.get(row["cancel_reason"]),
            "read": row["read"],
        }
        for row in rows
    ]


def _senior():
    user = current_user()
    if user["role"] != "Senior":
        abort(404)
    return user


def home_messages(user):
    """The unread messages for Home (at most HOME_LIMIT) and whether more are waiting."""
    found = _store().for_home(user["id"], today_start(_now()), HOME_LIMIT)
    return message_cards(found), user["unread_messages"] > len(found)


@bp.get("/messages")
@login_required
def inbox():
    user = _senior()
    return render_template(
        "messages/inbox.html",
        user=user,
        messages=message_cards(_store().inbox(user["id"])),
        csrf_token=auth.csrf_token(),
    )


@bp.post("/messages/<int:message_id>/read")
@login_required
def read(message_id):
    user = _senior()
    _store().mark_read(user["id"], message_id, _now())
    # A message that is not theirs, or already read, is treated the same: nothing happens.
    return redirect("/" if request.form.get("return_to") == "home" else "/messages")


@bp.post("/messages/<int:message_id>/unread")
@login_required
def untick(message_id):
    user = _senior()
    _store().mark_unread(user["id"], message_id)
    return redirect("/" if request.form.get("return_to") == "home" else "/messages")


@bp.after_app_request
def keep_and_with_video(response):
    """Keep "and Video" together, so a long title wraps before "and"."""
    is_page = response.mimetype == "text/html" and not response.direct_passthrough
    if is_page and not request.path.startswith("/admin"):
        text = response.get_data(as_text=True)
        response.set_data(text.replace("Image and Video", "Image and\u00a0Video"))
    return response
