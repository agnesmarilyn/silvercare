"""Admin: the care centre staff see every care request and move it along.

A request goes Submitted -> In progress -> Completed, and can be Declined from
either of the first two. Cancelled is the senior's own choice, so staff cannot
set it and cannot change a request once it is Completed, Declined or Cancelled.
"""

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
)

from silvercare import auth
from silvercare.activities import when
from silvercare.auth import admin_required, current_user
from silvercare.details import NEED_NAMES, NEEDS, show_phone

OPEN = ("Submitted", "In progress")
# new status -> the statuses it may be set from
ALLOWED_FROM = {
    "In progress": ("Submitted",),
    "Completed": ("In progress",),
    "Declined": ("Submitted", "In progress"),
}
# new status -> the audit action recorded
ACTIONS = {
    "In progress": "care_request.start",
    "Completed": "care_request.complete",
    "Declined": "care_request.decline",
}
# what staff can do from each status: (new status, button label)
CHOICES = {
    "Submitted": (("In progress", "Start"), ("Declined", "Decline")),
    "In progress": (("Completed", "Complete"), ("Declined", "Decline")),
}
LIMIT = 200
KEYS = ("id", "senior_name", "type", "message", "status", "created_at")
# KEYS, then the senior's phone and one flag for each of NEEDS (all empty when they added nothing).
ROW_KEYS = (*KEYS, "phone", *(f"needs_{need}" for need in NEEDS))

bp = Blueprint("admin_care", __name__)


def _request(row):
    """A request as a dict: the senior's phone as eight digits or None, and their needs as words."""
    found = dict(zip(ROW_KEYS, row, strict=True))
    flags = {need: found.pop(f"needs_{need}") for need in NEEDS}
    found["needs"] = [NEED_NAMES[need] for need in NEEDS if flags[need]]
    return found


class SqlAdminCareStore:
    """Reads every care request and changes its status. `connect` returns a new connection."""

    def __init__(self, connect):
        self._connect = connect

    def all(self):
        """The newest requests (at most LIMIT) with the senior's name, newest first."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                f"SELECT TOP {int(LIMIT)} c.id, u.display_name, c.type, c.message, c.status, c.created_at, "
                "d.phone, d.needs_wheelchair, d.needs_walking, d.needs_hearing, d.needs_large_print "
                "FROM care_requests c JOIN users u ON u.id = c.senior_id "
                "LEFT JOIN senior_details d ON d.senior_id = c.senior_id "
                "ORDER BY c.created_at DESC, c.id DESC"
            )
            return [_request(row) for row in cursor.fetchall()]
        finally:
            connection.close()

    def set_status(self, request_id, new_status):
        """Move a request on if it is in a status that allows it. True if it changed."""
        allowed = ALLOWED_FROM[new_status]
        marks = ", ".join("?" for _ in allowed)
        connection = self._connect()
        try:
            cursor = connection.cursor()
            # The old status is part of the WHERE, so a stale click or two staff
            # clicking at once cannot reopen or overwrite a finished request.
            cursor.execute(
                "UPDATE care_requests SET status = ?, updated_at = SYSUTCDATETIME() "
                f"WHERE id = ? AND status IN ({marks})",
                (new_status, request_id, *allowed),
            )
            changed = cursor.rowcount > 0
            connection.commit()
            return changed
        finally:
            connection.close()


@bp.before_request
def guard():
    if request.method == "POST":
        auth.require_csrf()


@bp.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.get("/admin/care")
@admin_required
def requests_list():
    rows = current_app.config["ADMIN_CARE_STORE"].all()
    items = [
        {
            **row,
            "phone": show_phone(row["phone"]) if row["phone"] else None,
            "when": when(row["created_at"]),
            "choices": CHOICES.get(row["status"], ()),
        }
        for row in rows
    ]
    return render_template(
        "admin/care.html",
        open_items=[i for i in items if i["status"] in OPEN],
        closed_items=[i for i in items if i["status"] not in OPEN],
        user=current_user(),
        csrf_token=auth.csrf_token(),
    )


@bp.post("/admin/care/<int:request_id>/status")
@admin_required
def change_status(request_id):
    new_status = request.form.get("status", "")
    if new_status not in ALLOWED_FROM:
        abort(400)
    user = current_user()
    if current_app.config["ADMIN_CARE_STORE"].set_status(request_id, new_status):
        current_app.config["STORE"].add_audit_event(
            user["id"], ACTIONS[new_status], f"care_requests/{request_id}"
        )
        flash(f"Request marked {new_status}.")
    else:
        flash("That request has already changed, so nothing was done.", "error")
    return redirect("/admin/care")
