"""Admin pages: Overview, Seniors, Bookings with attendance, Activity log and password codes.

Every page is for an administrator only; a senior gets "not found". The pages are English
only, as the design says. Staff read a senior's details but cannot change them. The code
a staff member gives to a senior is shown once, on the page that answers the button, and
is never put in a notice, a log or the activity log.
"""

from datetime import UTC, timedelta

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
)

from silvercare import auth, password_help
from silvercare.activities import SINGAPORE, when
from silvercare.auth import admin_required, current_user
from silvercare.details import NEED_NAMES, RELATIONSHIP_NAMES, show_phone

PAGE_SIZE = 50
LOG_LIMIT = 200
RECENT_DAYS = 30
OVERVIEW_REQUESTS = 5
NEARLY_FULL_PLACES = 2
SIGN_INS = ("sign_in", "sign_out")

# What each recorded action is called on the Activity log page.
PLAIN_ACTIONS = {
    "sign_in": "signed in",
    "sign_out": "signed out",
    "sign_in_failed": "typed a wrong password",
    "account_locked": "was locked out after too many wrong passwords",
    "registered": "created an account",
    "details_changed": "changed their details",
    "contact_changed": "changed their emergency contact",
    "password_changed": "changed their password",
    "password_change_failed": "typed a wrong current password",
    "reset_code_given": "gave a one-time code",
    "reset_code_used": "used a one-time code to set a new password",
    "reset_code_failed": "typed a wrong one-time code",
    "activity.create": "created an activity",
    "activity.update": "changed an activity",
    "activity.delete": "deleted an activity",
    "activity.cancel": "cancelled an event",
    "activities.reorder": "changed the order of the activities",
    "booking.create": "booked an activity",
    "booking.cancel": "cancelled a booking",
    "attendance_marked": "marked who came",
    "care_request.create": "sent a care request",
    "care_request.cancel": "cancelled a care request",
    "care_request.start": "started a care request",
    "care_request.complete": "completed a care request",
    "care_request.decline": "declined a care request",
}

SENIOR_KEYS = ("id", "username", "display_name")
CARE_KEYS = ("type", "message", "status", "created_at")
BOOKING_KEYS = ("title", "place", "starts_at")
ATTENDANCE_KEYS = ("id", "activity_id", "title", "starts_at", "senior", "status", "attended")
LOG_KEYS = ("actor", "action", "record", "occurred_at")

bp = Blueprint("admin_pages", __name__)


def plain_action(action):
    """The plain words for an action, or the action as stored when it is not recognised."""
    return PLAIN_ACTIONS.get(action, action)


def _like(text):
    """The words as a LIKE pattern, with the characters that mean something made ordinary."""
    for mark in ("\\", "%", "_", "["):
        text = text.replace(mark, "\\" + mark)
    return f"%{text}%"


class SqlAdminPagesStore:
    """Reads for the admin pages, and the attendance mark. `connect` returns a new connection."""

    def __init__(self, connect):
        self._connect = connect

    def _read(self, sql, params=(), *, one=False, commit=False):
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(sql, params)
            result = (cursor.fetchone() if one else cursor.fetchall()) if not commit else cursor.rowcount
            if commit:
                connection.commit()
            return result
        finally:
            connection.close()

    def senior_count(self):
        return self._read("SELECT COUNT(*) FROM users WHERE role = 'Senior'", one=True)[0]

    def find_seniors(self, query, page):
        """One page of seniors whose name or username holds the words, and how many match."""
        like = _like(query)
        where = (
            "WHERE role = 'Senior' AND (display_name LIKE ? ESCAPE '\\' OR username LIKE ? ESCAPE '\\')"
        )
        total = self._read(f"SELECT COUNT(*) FROM users {where}", (like, like), one=True)[0]
        if total == 0:
            return [], 0
        rows = self._read(
            f"SELECT id, username, display_name FROM users {where} "
            "ORDER BY display_name, id OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
            (like, like, page * PAGE_SIZE, PAGE_SIZE),
        )
        return [dict(zip(SENIOR_KEYS, row, strict=True)) for row in rows], total

    def senior(self, senior_id):
        """A senior's id, username and name, or None for anyone else, administrators included."""
        row = self._read(
            "SELECT id, username, display_name FROM users WHERE id = ? AND role = 'Senior'",
            (senior_id,),
            one=True,
        )
        return None if row is None else dict(zip(SENIOR_KEYS, row, strict=True))

    def senior_care(self, senior_id):
        rows = self._read(
            "SELECT TOP 10 type, message, status, created_at FROM care_requests "
            "WHERE senior_id = ? ORDER BY created_at DESC, id DESC",
            (senior_id,),
        )
        return [dict(zip(CARE_KEYS, row, strict=True)) for row in rows]

    def senior_bookings(self, senior_id, now):
        rows = self._read(
            "SELECT a.title, a.place, a.starts_at FROM bookings b "
            "JOIN activities a ON a.id = b.activity_id "
            "WHERE b.senior_id = ? AND b.status = 'Booked' AND a.starts_at >= ? "
            "ORDER BY a.starts_at, b.id",
            (senior_id, now),
        )
        return [dict(zip(BOOKING_KEYS, row, strict=True)) for row in rows]

    def bookings_since(self, since):
        """Every booking for an activity that starts at or after `since`."""
        rows = self._read(
            "SELECT b.id, a.id, a.title, a.starts_at, u.display_name, b.status, b.attended "
            "FROM bookings b JOIN activities a ON a.id = b.activity_id "
            "JOIN users u ON u.id = b.senior_id "
            "WHERE a.starts_at >= ? ORDER BY a.starts_at, u.display_name, b.id",
            (since,),
        )
        found = [dict(zip(ATTENDANCE_KEYS, row, strict=True)) for row in rows]
        for booking in found:
            if booking["attended"] is not None:
                booking["attended"] = bool(booking["attended"])
        return found

    def set_attended(self, booking_id, came):
        """Mark a booked senior as having come or not. False when the booking is not Booked."""
        changed = self._read(
            "UPDATE bookings SET attended = ? WHERE id = ? AND status = 'Booked'",
            (1 if came else 0, booking_id),
            commit=True,
        )
        return changed > 0

    def audit_log(self, limit, include_signins):
        """The newest rows of the activity log, with the name of who did each."""
        hide = "" if include_signins else "WHERE e.action NOT IN ('sign_in', 'sign_out') "
        rows = self._read(
            f"SELECT TOP {int(limit)} u.display_name, e.action, e.record, e.occurred_at "
            "FROM audit_events e JOIN users u ON u.id = e.actor_id "
            f"{hide}ORDER BY e.occurred_at DESC, e.id DESC"
        )
        return [dict(zip(LOG_KEYS, row, strict=True)) for row in rows]


def _store():
    return current_app.config["ADMIN_PAGES_STORE"]


def _now():
    return current_app.config["CLOCK"]()


def _day(moment):
    """The Singapore calendar day of a stored UTC time."""
    return moment.replace(tzinfo=UTC).astimezone(SINGAPORE).date()


def _audit(action, record):
    current_app.config["STORE"].add_audit_event(current_user()["id"], action, record)


@bp.before_request
def guard():
    if request.method == "POST":
        auth.require_csrf()


@bp.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-store"
    return response


def _card(activity):
    return {**activity, "when": when(activity["starts_at"]), "left": activity["capacity"] - activity["booked"]}


@bp.get("/admin")
@admin_required
def overview():
    now = _now()
    today = _day(now)
    activities = sorted(
        (a for a in current_app.config["ADMIN_STORE"].activities() if a.get("cancelled_at") is None),
        key=lambda a: (a["starts_at"], a["id"]),
    )
    todays = [_card(a) for a in activities if _day(a["starts_at"]) == today]
    upcoming = [a for a in activities if a["starts_at"] >= now]
    nearly_full = [_card(a) for a in upcoming if 0 <= a["capacity"] - a["booked"] <= NEARLY_FULL_PLACES]
    new_requests = sorted(
        (r for r in current_app.config["ADMIN_CARE_STORE"].all() if r["status"] == "Submitted"),
        key=lambda r: (r["created_at"], r["id"]),
    )
    return render_template(
        "admin/overview.html",
        user=current_user(),
        new_request_count=len(new_requests),
        oldest_requests=[{**r, "when": when(r["created_at"])} for r in new_requests[:OVERVIEW_REQUESTS]],
        todays=todays,
        next_up=[] if todays else [_card(a) for a in upcoming[:3]],
        nearly_full=nearly_full,
        today_count=len(todays),
        senior_count=_store().senior_count(),
    )


def _page_number():
    try:
        return max(1, int(request.args.get("page", "1")))
    except ValueError:
        return 1


@bp.get("/admin/seniors")
@admin_required
def seniors():
    query = request.args.get("q", "").strip()[:100]
    page = _page_number()
    rows, total = _store().find_seniors(query, page - 1)
    return render_template(
        "admin/seniors.html",
        user=current_user(),
        seniors=rows,
        total=total,
        query=query,
        page=page,
        has_previous=page > 1,
        has_next=page * PAGE_SIZE < total,
    )


def _senior_page(senior_id, code=None, expires=None):
    senior = _store().senior(senior_id)
    if senior is None:
        abort(404)
    details = current_app.config["DETAILS_STORE"].get(senior_id)
    return render_template(
        "admin/senior.html",
        user=current_user(),
        senior=senior,
        phone=show_phone(details["phone"]) if details["phone"] else None,
        needs=[NEED_NAMES[need] for need in NEED_NAMES if need in details["needs"]],
        contact=(
            {
                "name": details["contact_name"],
                "relationship": RELATIONSHIP_NAMES.get(details["contact_relationship"], ""),
                "phone": show_phone(details["contact_phone"]) if details["contact_phone"] else "",
            }
            if details["contact_name"]
            else None
        ),
        care=[{**r, "when": when(r["created_at"])} for r in _store().senior_care(senior_id)],
        bookings=[{**b, "when": when(b["starts_at"])} for b in _store().senior_bookings(senior_id, _now())],
        code=password_help.show_code(code) if code else None,
        code_minutes=password_help.CODE_MINUTES,
        csrf_token=auth.csrf_token(),
    )


@bp.get("/admin/seniors/<int:senior_id>")
@admin_required
def senior(senior_id):
    return _senior_page(senior_id)


@bp.post("/admin/seniors/<int:senior_id>/code")
@admin_required
def give_code(senior_id):
    if _store().senior(senior_id) is None:
        abort(404)
    code = password_help.make_code()
    expires = _now() + timedelta(minutes=password_help.CODE_MINUTES)
    if not current_app.config["STORE"].give_reset_code(senior_id, password_help.hash_code(code), expires):
        abort(404)
    _audit("reset_code_given", f"users/{senior_id}")
    # Shown straight on this page, never through flash(): notices live in a readable cookie.
    return _senior_page(senior_id, code=code)


def _booking_groups(bookings, now):
    today = _day(now)
    groups = {}
    for booking in bookings:
        group = groups.setdefault(
            booking["activity_id"],
            {"title": booking["title"], "starts_at": booking["starts_at"], "when": when(booking["starts_at"]), "people": []},
        )
        group["people"].append(
            {
                **booking,
                "can_mark": booking["status"] == "Booked" and _day(booking["starts_at"]) <= today,
            }
        )
    upcoming = sorted((g for g in groups.values() if g["starts_at"] >= now), key=lambda g: g["starts_at"])
    past = sorted((g for g in groups.values() if g["starts_at"] < now), key=lambda g: g["starts_at"], reverse=True)
    return upcoming, past


@bp.get("/admin/bookings")
@admin_required
def bookings():
    now = _now()
    upcoming, past = _booking_groups(_store().bookings_since(now - timedelta(days=RECENT_DAYS)), now)
    return render_template(
        "admin/bookings.html",
        user=current_user(),
        upcoming=upcoming,
        past=past,
        csrf_token=auth.csrf_token(),
    )


@bp.post("/admin/bookings/<int:booking_id>/attended")
@admin_required
def mark_attended(booking_id):
    came = {"yes": True, "no": False}.get(request.form.get("came", ""))
    if came is None:
        abort(400)
    now = _now()
    found = next(
        (b for b in _store().bookings_since(now - timedelta(days=RECENT_DAYS)) if b["id"] == booking_id), None
    )
    if found is None:
        abort(404)
    if _day(found["starts_at"]) > _day(now):
        flash("You can mark who came from the day of the activity.", "error")
    elif _store().set_attended(booking_id, came):
        _audit("attendance_marked", f"bookings/{booking_id}")
        flash("Saved.")
    else:
        flash("That booking was cancelled, so it cannot be marked.", "error")
    return redirect("/admin/bookings")


@bp.get("/admin/log")
@admin_required
def log():
    include_signins = request.args.get("signins") == "1"
    rows = _store().audit_log(LOG_LIMIT, include_signins)
    return render_template(
        "admin/log.html",
        user=current_user(),
        rows=[{**r, "what": plain_action(r["action"]), "when": when(r["occurred_at"])} for r in rows],
        include_signins=include_signins,
    )
