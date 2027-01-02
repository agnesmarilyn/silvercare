"""My medicines: a senior keys in their own medicines; the home page card lists them."""

from flask import Blueprint, abort, current_app, redirect, request, url_for

from silvercare import auth
from silvercare.auth import current_user, login_required

KEYS = ("id", "name", "instructions", "kind")
KINDS = ("pill", "tablet", "sachet", "cream", "eardrop", "eyedrop", "lotion", "bottle", "inhaler")
MAX_LENGTH = 100
MAX_MEDICINES = 10

bp = Blueprint("medicines", __name__)


class SqlMedicineStore:
    """Reads and changes the medicines table. `connect` returns a new connection."""

    def __init__(self, connect):
        self._connect = connect

    def mine(self, senior_id):
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT id, name, instructions, kind FROM medicines WHERE senior_id = ? ORDER BY id",
                (senior_id,),
            )
            return [dict(zip(KEYS, row, strict=True)) for row in cursor.fetchall()]
        finally:
            connection.close()

    def add(self, senior_id, name, instructions, kind=""):
        connection = self._connect()
        try:
            connection.cursor().execute(
                "INSERT INTO medicines (senior_id, name, instructions, kind) VALUES (?, ?, ?, ?)",
                (senior_id, name, instructions, kind),
            )
            connection.commit()
        finally:
            connection.close()

    def remove(self, senior_id, medicine_id):
        """Remove this senior's own medicine. False when there is none."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "DELETE FROM medicines WHERE id = ? AND senior_id = ?",
                (medicine_id, senior_id),
            )
            changed = cursor.rowcount > 0
            connection.commit()
            return changed
        finally:
            connection.close()


def _senior():
    user = current_user()
    if user["role"] != "Senior":
        abort(404)
    return user


@bp.before_request
def guard():
    if request.method == "POST":
        auth.require_csrf()


@bp.post("/reminders/medicines")
@login_required
def add_medicine():
    user = _senior()
    name = request.form.get("name", "").strip()
    instructions = request.form.get("instructions", "").strip()
    if request.form.get("food") in ("before", "after"):
        instructions += ":" + request.form["food"]
    if not name or len(name) > MAX_LENGTH or len(instructions) > MAX_LENGTH:
        abort(400)
    kind = request.form.get("kind", "")
    extra = [kind] if kind in KINDS else []
    store = current_app.config["MEDICINE_STORE"]
    if len(store.mine(user["id"])) < MAX_MEDICINES:
        store.add(user["id"], name, instructions, *extra)
    return redirect(url_for("reminders.my_reminders"))


@bp.post("/reminders/medicines/<int:medicine_id>/remove")
@login_required
def remove_medicine(medicine_id):
    user = _senior()
    if not current_app.config["MEDICINE_STORE"].remove(user["id"], medicine_id):
        abort(404)
    return redirect(url_for("reminders.my_reminders"))


@bp.post("/reminders/medicines/<int:medicine_id>/edit")
@login_required
def edit_medicine(medicine_id):
    user = _senior()
    name = request.form.get("name", "").strip()
    slot = request.form.get("slot")
    food = request.form.get("food")
    if not name or len(name) > MAX_LENGTH:
        abort(400)
    if slot not in ("morning", "afternoon", "night") or food not in ("before", "after"):
        abort(400)
    store = current_app.config["MEDICINE_STORE"]
    if medicine_id not in [m["id"] for m in store.mine(user["id"])]:
        abort(404)
    kind = request.form.get("kind", "")
    extra = [kind] if kind in KINDS else []
    store.add(user["id"], name, f"{slot}:{food}", *extra)
    store.remove(user["id"], medicine_id)
    return redirect(url_for("reminders.my_reminders"))
