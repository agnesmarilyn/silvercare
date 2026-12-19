"""Administrator screens for activities.

An administrator creates, changes and deletes activities (asking "Are you sure?" before
a delete). The booking list is on the Bookings tab (admin_pages.py). These pages are English only, as the design says.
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
from silvercare.details import show_phone

SINGAPORE = timezone(timedelta(hours=8))
ACTIVITY_KEYS = (
    "id", "title", "place", "starts_at", "capacity", "booked", "category", "getting_there", "step_free",
    "cancelled_at", "cancel_reason", "told",
)
# The reasons staff can give for cancelling, in the order shown: the word the database stores,
# and the plain words staff see. Seniors see the same four in their own language.
CANCEL_REASONS = (
    ("room", "The room is not available"),
    ("weather", "Bad weather"),
    ("instructor", "The instructor is unwell"),
    ("numbers", "Not enough people signed up"),
)
CANCEL_REASON_KEYS = tuple(key for key, _text in CANCEL_REASONS)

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
                "a.getting_there, a.step_free, a.cancelled_at, a.cancel_reason, "
                "(SELECT COUNT(*) FROM messages m WHERE m.activity_id = a.id AND m.kind = 'cancelled') AS told "
                "FROM activities a ORDER BY a.sort_order, a.starts_at, a.id"
            )
            return [dict(zip(ACTIVITY_KEYS, row, strict=True)) for row in cursor.fetchall()]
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
                "WHERE id = ? AND cancelled_at IS NULL",
                (title, place, starts_at, capacity, category, getting_there, 1 if step_free else 0, activity_id),
            )
            changed = cursor.rowcount > 0
            connection.commit()
            return changed
        finally:
            connection.close()

    def cancel_activity(self, activity_id, reason, now):
        """Cancel an event that has not started, and tell everyone booked on it.

        Returns ("cancelled", how many were told), or ("missing", 0), ("started", 0) or
        ("already", 0) when nothing was changed. Everything happens in one transaction that
        first locks the event's row, the way booking does, so nobody can book during the
        change and miss the message, and a second cancel waits and finds it already done.
        """
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT starts_at, cancelled_at FROM activities WITH (UPDLOCK, HOLDLOCK) WHERE id = ?",
                (activity_id,),
            )
            found = cursor.fetchone()
            if found is None or found[0] < now or found[1] is not None:
                connection.rollback()
                outcome = "missing" if found is None else "started" if found[0] < now else "already"
                return outcome, 0
            cursor.execute(
                "UPDATE activities SET cancelled_at = ?, cancel_reason = ? WHERE id = ?",
                (now, reason, activity_id),
            )
            # One message for each senior still booked; made before their bookings are cancelled.
            cursor.execute(
                "INSERT INTO messages (senior_id, activity_id, kind, created_at) "
                "SELECT senior_id, activity_id, 'cancelled', ? FROM bookings "
                "WHERE activity_id = ? AND status = 'Booked'",
                (now, activity_id),
            )
            told = cursor.rowcount
            cursor.execute(
                "UPDATE bookings SET status = 'Cancelled', attended = NULL "
                "WHERE activity_id = ? AND status = 'Booked'",
                (activity_id,),
            )
            connection.commit()
            return "cancelled", told
        except Exception:
            connection.rollback()
            raise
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
            "cancelled": r.get("cancelled_at") is not None,
            "can_cancel": r.get("cancelled_at") is None and r["starts_at"] >= current_app.config["CLOCK"](),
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


def _find(activity_id):
    activity = next((a for a in _store().activities() if a["id"] == activity_id), None)
    if activity is None:
        abort(404)
    return activity


def _refuse_if_cancelled(activity):
    """A cancelled event cannot be changed: send staff back to the list with a note."""
    if activity.get("cancelled_at") is None:
        return None
    flash("That event is cancelled, so it cannot be edited.", "error")
    return redirect(url_for("admin_console.activities_page"))


@bp.get("/activities/<int:activity_id>/edit")
@admin_required
def edit_activity(activity_id):
    activity = _find(activity_id)
    if refused := _refuse_if_cancelled(activity):
        return refused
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
    if refused := _refuse_if_cancelled(_find(activity_id)):
        return refused
    return _save(activity_id)


def _cancel_problem(activity, now):
    """Why this event cannot be cancelled now, or None."""
    if activity.get("cancelled_at") is not None:
        return "That event is already cancelled."
    if activity["starts_at"] < now:
        return "That event has already started, so it cannot be cancelled."
    return None


@bp.get("/activities/<int:activity_id>/cancel")
@admin_required
def confirm_cancel(activity_id):
    activity = _find(activity_id)
    if problem := _cancel_problem(activity, current_app.config["CLOCK"]()):
        flash(problem, "error")
        return redirect(url_for("admin_console.activities_page"))
    count = activity["booked"]
    return render_template(
        "admin/cancel_event.html",
        activity={**activity, "when": when(activity["starts_at"])},
        reasons=CANCEL_REASONS,
        told_text=f"{count} person will be told" if count == 1 else f"{count} people will be told",
        user=current_user(),
        csrf_token=auth.csrf_token(),
    )


@bp.post("/activities/<int:activity_id>/cancel")
@admin_required
def cancel_activity(activity_id):
    reason = request.form.get("reason", "")
    if reason not in CANCEL_REASON_KEYS:
        abort(400)
    result, _told = _store().cancel_activity(activity_id, reason, current_app.config["CLOCK"]())
    if result == "missing":
        abort(404)
    if result == "cancelled":
        _audit(current_user(), "activity.cancel", activity_id)
        flash("Event cancelled. Everyone who was booked has been told.")
        return redirect(url_for("admin_console.cancelled_event", activity_id=activity_id))
    flash(
        "That event is already cancelled."
        if result == "already"
        else "That event has already started, so it cannot be cancelled.",
        "error",
    )
    return redirect(url_for("admin_console.activities_page"))


@bp.get("/activities/<int:activity_id>")
@admin_required
def cancelled_event(activity_id):
    activity = _find(activity_id)
    if activity.get("cancelled_at") is None:
        abort(404)
    told = current_app.config["MESSAGE_STORE"].told(activity_id)
    return render_template(
        "admin/cancelled_event.html",
        activity={**activity, "when": when(activity["starts_at"])},
        reason=dict(CANCEL_REASONS).get(activity.get("cancel_reason"), ""),
        told=[{**t, "phone": show_phone(t["phone"]) if t["phone"] else None} for t in told],
        unread=sum(1 for t in told if not t["read"]),
        user=current_user(),
    )


@bp.get("/activities/<int:activity_id>/delete")
@admin_required
def confirm_delete(activity_id):
    activity = next((a for a in _store().activities() if a["id"] == activity_id), None)
    if activity is None:
        abort(404)
    return render_template(
        "admin/confirm_delete.html",
        activity={**activity, "when": when(activity["starts_at"])},
        user=current_user(),
        csrf_token=auth.csrf_token(),
    )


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
