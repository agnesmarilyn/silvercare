"""Administrator care screens: staff see every request and move its status.

The senior side (care.py) owns creating and cancelling a request. This module
only reads the whole queue and changes a status. Statuses follow the design:
Submitted -> In progress -> Completed or Declined, with Submitted allowed again
if staff need to reopen a request.
"""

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
from silvercare.activities import when
from silvercare.auth import admin_required, current_user

ADMIN_STATUSES = ("Submitted", "In progress", "Completed", "Declined")
KEYS = ("id", "senior", "type", "message", "status", "created_at")

bp = Blueprint("care_admin", __name__, url_prefix="/admin")


class SqlCareAdminStore:
    """Reads the whole care-requests queue and changes a status."""

    def __init__(self, connect):
        self._connect = connect

    def queue(self):
        """Every request, oldest first, with the senior's name."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT r.id, u.display_name, r.type, r.message, r.status, r.created_at "
                "FROM care_requests r JOIN users u ON u.id = r.senior_id "
                "ORDER BY r.created_at, r.id"
            )
            return [dict(zip(KEYS, row, strict=True)) for row in cursor.fetchall()]
        finally:
            connection.close()

    def set_status(self, request_id, status):
        """Change a request's status. False when the id does not exist."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE care_requests SET status = ?, updated_at = SYSUTCDATETIME() WHERE id = ?",
                (status, request_id),
            )
            changed = cursor.rowcount > 0
            connection.commit()
            return changed
        finally:
            connection.close()


def _store():
    return current_app.config["CARE_ADMIN_STORE"]


def _audit(user, action, request_id):
    current_app.config["STORE"].add_audit_event(user["id"], action, f"care_requests/{request_id}")


@bp.before_request
def guard():
    if request.method == "POST":
        auth.require_csrf()


@bp.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.get("/requests")
@admin_required
def queue_page():
    rows = _store().queue()
    rows = [{**row, "when": when(row["created_at"])} for row in rows]
    return render_template(
        "care/admin.html",
        rows=rows,
        user=current_user(),
        statuses=ADMIN_STATUSES,
        csrf_token=auth.csrf_token(),
    )


@bp.post("/requests/<int:request_id>/status")
@admin_required
def change_status(request_id):
    status = request.form.get("status", "")
    if status not in ADMIN_STATUSES:
        abort(400)
    if _store().set_status(request_id, status):
        _audit(current_user(), "care_request.status", request_id)
        flash(f"Request {request_id} is now {status}.")
    else:
        flash("That request could not be found.")
    return redirect(url_for("care_admin.queue_page"))
