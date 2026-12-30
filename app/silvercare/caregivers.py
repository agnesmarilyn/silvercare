"""My caregivers: a senior adds, edits and removes their own, with a photo."""

from flask import (
    Blueprint,
    abort,
    current_app,
    make_response,
    redirect,
    render_template,
    request,
    url_for,
)

from silvercare import auth
from silvercare.auth import current_user, login_required

KEYS = ("id", "name", "relationship", "phone", "has_photo")
RELATIONSHIPS = ("son", "daughter", "spouse", "friend", "helper", "other")
MAX_CAREGIVERS = 5
MAX_PHOTO = 2 * 1024 * 1024

bp = Blueprint("caregivers", __name__)


class SqlCaregiverStore:
    def __init__(self, connect):
        self._connect = connect

    def _change(self, sql, values):
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(sql, values)
            changed = cursor.rowcount != 0
            connection.commit()
            return changed
        finally:
            connection.close()

    def mine(self, senior_id):
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT id, name, relationship, phone, CASE WHEN photo IS NULL THEN 0 ELSE 1 END "
                "FROM caregivers WHERE senior_id = ? ORDER BY id",
                (senior_id,),
            )
            return [dict(zip(KEYS, row, strict=True)) for row in cursor.fetchall()]
        finally:
            connection.close()

    def photo(self, senior_id, caregiver_id):
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT photo_type, photo FROM caregivers WHERE id = ? AND senior_id = ?",
                (caregiver_id, senior_id),
            )
            row = cursor.fetchone()
            return (row[0], bytes(row[1])) if row and row[1] is not None else None
        finally:
            connection.close()

    def add(self, senior_id, name, relationship, phone, photo, photo_type):
        columns = "senior_id, name, relationship, phone"
        values = [senior_id, name, relationship, phone]
        if photo is not None:
            columns += ", photo, photo_type"
            values += [photo, photo_type]
        marks = ", ".join("?" for _ in values)
        self._change(f"INSERT INTO caregivers ({columns}) VALUES ({marks})", tuple(values))

    def update(self, senior_id, caregiver_id, name, relationship, phone, photo, photo_type):
        sets = "name = ?, relationship = ?, phone = ?"
        values = [name, relationship, phone]
        if photo is not None:
            sets += ", photo = ?, photo_type = ?"
            values += [photo, photo_type]
        values += [caregiver_id, senior_id]
        return self._change(f"UPDATE caregivers SET {sets} WHERE id = ? AND senior_id = ?", tuple(values))

    def remove(self, senior_id, caregiver_id):
        return self._change("DELETE FROM caregivers WHERE id = ? AND senior_id = ?", (caregiver_id, senior_id))


def _senior():
    user = current_user()
    if user["role"] != "Senior":
        abort(404)
    return user


def _store():
    return current_app.config["CAREGIVER_STORE"]


def _photo_type(data):
    if data.startswith(bytes.fromhex("ffd8ff")):
        return "image/jpeg"
    if data.startswith(bytes.fromhex("89504e470d0a1a0a")):
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def _form():
    """The typed fields and the photo (None when no file was chosen)."""
    name = request.form.get("name", "").strip()
    relationship = request.form.get("relationship", "")
    phone = request.form.get("phone", "").strip()
    if not name or len(name) > 100 or relationship not in RELATIONSHIPS:
        abort(400)
    if phone and not (len(phone) == 8 and phone.isascii() and phone.isdigit()):
        abort(400)
    upload = request.files.get("photo")
    data = upload.read(MAX_PHOTO + 1) if upload and upload.filename else None
    kind = _photo_type(data) if data is not None else None
    bad = data is not None and (kind is None or len(data) > MAX_PHOTO)
    return (name, relationship, phone, data, kind), bad


@bp.before_request
def guard():
    if request.method == "POST":
        auth.require_csrf()


@bp.get("/caregivers")
@login_required
def mine():
    user = _senior()
    response = make_response(render_template(
        "caregivers.html",
        user=user,
        caregivers=_store().mine(user["id"]),
        relationships=RELATIONSHIPS,
        limit=MAX_CAREGIVERS,
        photo_error=request.args.get("error") == "photo",
        csrf_token=auth.csrf_token(),
    ))
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.post("/caregivers")
@login_required
def add():
    user = _senior()
    fields, bad = _form()
    if bad:
        return redirect(url_for("caregivers.mine", error="photo"))
    if len(_store().mine(user["id"])) < MAX_CAREGIVERS:
        _store().add(user["id"], *fields)
    return redirect(url_for("caregivers.mine"))


@bp.post("/caregivers/<int:caregiver_id>/edit")
@login_required
def edit(caregiver_id):
    user = _senior()
    fields, bad = _form()
    if bad:
        return redirect(url_for("caregivers.mine", error="photo"))
    if not _store().update(user["id"], caregiver_id, *fields):
        abort(404)
    return redirect(url_for("caregivers.mine"))


@bp.post("/caregivers/<int:caregiver_id>/remove")
@login_required
def remove(caregiver_id):
    user = _senior()
    if not _store().remove(user["id"], caregiver_id):
        abort(404)
    return redirect(url_for("caregivers.mine"))


@bp.get("/caregivers/<int:caregiver_id>/photo")
@login_required
def photo(caregiver_id):
    user = _senior()
    found = _store().photo(user["id"], caregiver_id)
    if found is None:
        abort(404)
    response = make_response(found[1])
    response.headers["Content-Type"] = found[0]
    response.headers["Cache-Control"] = "no-store"
    return response
