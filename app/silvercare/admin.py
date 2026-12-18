"""Administrator screens for activities and bookings.

An administrator creates, changes and deletes activities, and reads the whole
booking list. These pages are English only, as the design says.
"""

from datetime import UTC, datetime, timedelta, timezone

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
from silvercare.activities import CATEGORIES, CATEGORY_KEYS, DEFAULT_CATEGORY, when
from silvercare.auth import admin_required, current_user

SINGAPORE = timezone(timedelta(hours=8))
ACTIVITY_KEYS = ("id", "title", "place", "starts_at", "capacity", "booked", "category", "getting_there", "step_free")
BOOKING_KEYS = ("id", "senior", "title", "status", "starts_at")

bp = Blueprint("admin_console", __name__, url_prefix="/admin")


def parse_starts_at(text):
    """Turn 'YYYY-MM-DD HH:MM' in Singapore time into a naive UTC datetime, or None."""
    try:
        local = datetime.strptime(text.strip(), "%Y-%m-%d %H:%M")
    except (ValueError, AttributeError):
        return None
    return local.replace(tzinfo=SINGAPORE).astimezone(UTC).replace(tzinfo=None)


class SqlAdminStore:
    """Reads and changes the activities and bookings tables for the administrator."""

    def __init__(self, connect):
        self._connect = connect

    def activities(self):
        """Every activity, soonest first, with its booked count."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT a.id, a.title, a.place, a.starts_at, a.capacity, "
                "(SELECT COUNT(*) FROM bookings b "
                "WHERE b.activity_id = a.id AND b.status = 'Booked') AS booked, a.category, "
                "a.getting_there, a.step_free "
                "FROM activities a ORDER BY a.sort_order, a.starts_at, a.id"
            )
            return [dict(zip(ACTIVITY_KEYS, row, strict=True)) for row in cursor.fetchall()]
        finally:
            connection.close()

    def bookings(self):
        """Every booking, with the senior's name and the activity title."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT b.id, u.display_name, a.title, b.status, a.starts_at "
                "FROM bookings b JOIN users u ON u.id = b.senior_id "
                "JOIN activities a ON a.id = b.activity_id "
                "ORDER BY a.starts_at, b.id"
            )
            return [dict(zip(BOOKING_KEYS, row, strict=True)) for row in cursor.fetchall()]
        finally:
            connection.close()

    def create_activity(self, title, place, starts_at, capacity, category=DEFAULT_CATEGORY,
                        getting_there="", step_free=False):
        """Add an activity and return its id."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO activities (title, place, starts_at, capacity, category, sort_order, getting_there, step_free) "
                "OUTPUT INSERTED.id "
                "VALUES (?, ?, ?, ?, ?, (SELECT COALESCE(MAX(sort_order), -1) + 1 FROM activities), ?, ?)",
                (title, place, starts_at, capacity, category, getting_there, 1 if step_free else 0),
            )
            activity_id = cursor.fetchone()[0]
            connection.commit()
            return activity_id
        finally:
            connection.close()

    def update_activity(self, activity_id, title, place, starts_at, capacity, category=DEFAULT_CATEGORY,
                        getting_there="", step_free=False):
        """Change an activity. False when the id does not exist."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE activities SET title = ?, place = ?, starts_at = ?, capacity = ?, category = ?, "
                "getting_there = ?, step_free = ? "
                "WHERE id = ?",
                (title, place, starts_at, capacity, category, getting_there, 1 if step_free else 0, activity_id),
            )
            changed = cursor.rowcount > 0
            connection.commit()
            return changed
        finally:
            connection.close()

    def delete_activity(self, activity_id):
        """Delete an activity that has no booking rows at all. Returns 'deleted', 'booked' or 'missing'.

        A cancelled booking stays as a row (the website may not delete it) and its foreign
        key blocks the delete, so any booking row, not only an active one, keeps the activity.
        One statement checks and deletes together, so a booking made meanwhile is not lost.
        """
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "DELETE FROM activities WHERE id = ? "
                "AND NOT EXISTS (SELECT 1 FROM bookings WHERE activity_id = ?)",
                (activity_id, activity_id),
            )
            if cursor.rowcount > 0:
                connection.commit()
                return "deleted"
            cursor.execute("SELECT COUNT(*) FROM activities WHERE id = ?", (activity_id,))
            return "booked" if cursor.fetchone()[0] > 0 else "missing"
        finally:
            connection.close()

    def reorder(self, activity_ids):
        """Write the dragged order back: the first id becomes position 0."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            for position, activity_id in enumerate(activity_ids):
                cursor.execute(
                    "UPDATE activities SET sort_order = ? WHERE id = ?",
                    (position, activity_id),
                )
            connection.commit()
        finally:
            connection.close()


def _store():
    return current_app.config["ADMIN_STORE"]


def _audit(user, action, activity_id):
    current_app.config["STORE"].add_audit_event(user["id"], action, f"activities/{activity_id}")


def check_activity(title, place, starts_at, capacity, category=DEFAULT_CATEGORY, getting_there="", step_free=False):
    problems = []
    if not title or len(title) > 100:
        problems.append("Title is required (up to 100 characters).")
    if not place or len(place) > 100:
        problems.append("Place is required (up to 100 characters).")
    if starts_at is None:
        problems.append("Date and time must be YYYY-MM-DD HH:MM in Singapore time.")
    if not isinstance(capacity, int) or capacity < 1:
        problems.append("Places must be a whole number of at least 1.")
    if category not in CATEGORY_KEYS:
        problems.append("Choose a category.")
    if len(getting_there) > 200:
        problems.append("Getting there must be 200 characters or fewer.")
    return problems


@bp.before_request
def guard():
    if request.method == "POST":
        auth.require_csrf()


@bp.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.get("/activities")
@admin_required
def activities_page():
    rows = _store().activities()
    activities = [
        {
            "id": r["id"],
            "title": r["title"],
            "place": r["place"],
            "when": when(r["starts_at"]),
            "capacity": r["capacity"],
            "booked": r["booked"],
            "category": {k: n for k, n, _p in CATEGORIES}.get(r.get("category"), ""),
        }
        for r in rows
    ]
    return render_template(
        "admin/activities.html",
        activities=activities,
        user=current_user(),
        csrf_token=auth.csrf_token(),
    )


@bp.get("/activities/new")
@admin_required
def new_activity():
    return _form("New activity", {})


@bp.post("/activities")
@admin_required
def create_activity():
    return _save()


@bp.post("/activities/reorder")
@admin_required
def reorder_activities():
    ids_text = request.form.get("order", "")
    try:
        ids = [int(part) for part in ids_text.split(",") if part.strip()]
    except ValueError:
        abort(400)
    if ids:
        _store().reorder(ids)
        current_app.config["STORE"].add_audit_event(
            current_user()["id"], "activities.reorder", "activities"
        )
    return redirect(url_for("admin_console.activities_page"))


@bp.get("/activities/<int:activity_id>/edit")
@admin_required
def edit_activity(activity_id):
    activity = next((a for a in _store().activities() if a["id"] == activity_id), None)
    if activity is None:
        abort(404)
    local = activity["starts_at"].replace(tzinfo=UTC).astimezone(SINGAPORE)
    form = {
        "title": activity["title"],
        "place": activity["place"],
        "starts_at": local.strftime("%Y-%m-%d %H:%M"),
        "capacity": activity["capacity"],
        "category": activity.get("category") or DEFAULT_CATEGORY,
        "getting_there": activity.get("getting_there") or "",
        "step_free": bool(activity.get("step_free")),
    }
    return _form("Edit activity", form, activity_id=activity_id)


@bp.post("/activities/<int:activity_id>/edit")
@admin_required
def update_activity(activity_id):
    return _save(activity_id)


@bp.post("/activities/<int:activity_id>/delete")
@admin_required
def delete_activity(activity_id):
    result = _store().delete_activity(activity_id)
    if result == "booked":
        flash("That activity has bookings, so it cannot be deleted.", "error")
    elif result == "deleted":
        _audit(current_user(), "activity.delete", activity_id)
        flash("Activity deleted.")
    else:
        flash("That activity could not be found.", "error")
    return redirect(url_for("admin_console.activities_page"))


@bp.get("/bookings")
@admin_required
def bookings_page():
    rows = _store().bookings()
    bookings = [
        {
            "id": r["id"],
            "senior": r["senior"],
            "title": r["title"],
            "status": r["status"],
            "when": when(r["starts_at"]),
        }
        for r in rows
    ]
    return render_template("admin/bookings.html", bookings=bookings, user=current_user())


def _form(title, form, activity_id=None):
    form = {"category": DEFAULT_CATEGORY, "getting_there": "", "step_free": False, **form}
    return render_template(
        "admin/activity_form.html",
        title=title,
        form=form,
        problems=[],
        categories=CATEGORIES,
        activity_id=activity_id,
        user=current_user(),
        csrf_token=auth.csrf_token(),
    )


def _save(activity_id=None):
    title = request.form.get("title", "").strip()
    place = request.form.get("place", "").strip()
    starts_at = parse_starts_at(request.form.get("starts_at", ""))
    capacity_text = request.form.get("capacity", "").strip()
    category = request.form.get("category", "")
    getting_there = request.form.get("getting_there", "").strip()
    step_free = request.form.get("step_free") == "1"
    try:
        capacity = int(capacity_text)
    except ValueError:
        capacity = 0
    problems = check_activity(title, place, starts_at, capacity, category, getting_there, step_free)
    if problems:
        return (
            render_template(
                "admin/activity_form.html",
                title="Edit activity" if activity_id else "New activity",
                form={
                    "title": title,
                    "place": place,
                    "starts_at": request.form.get("starts_at", ""),
                    "capacity": capacity_text,
                    "category": category,
                    "getting_there": getting_there,
                    "step_free": step_free,
                },
                problems=problems,
                categories=CATEGORIES,
                activity_id=activity_id,
                user=current_user(),
                csrf_token=auth.csrf_token(),
            ),
            400,
        )
    if activity_id is None:
        new_id = _store().create_activity(title, place, starts_at, capacity, category, getting_there, step_free)
        _audit(current_user(), "activity.create", new_id)
        flash("Activity created.")
    else:
        if not _store().update_activity(activity_id, title, place, starts_at, capacity, category, getting_there, step_free):
            abort(404)
        _audit(current_user(), "activity.update", activity_id)
        flash("Activity updated.")
    return redirect(url_for("admin_console.activities_page"))
