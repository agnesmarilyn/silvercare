#!/usr/bin/env python3
"""Adds "My Caregivers" to your LOCAL SilverCare copy. It does not commit, push or touch Azure.
Run:  cd ~/gen-capstone/app && python ~/Downloads/add_caregivers.py
"""
import json, os, re, shutil, subprocess, sys, time
from pathlib import Path

APP = Path(os.environ.get("SC_APP", Path.home() / "gen-capstone" / "app"))
os.chdir(APP)

MODULE = '''"""My Caregivers: a senior adds, changes and deletes their own caregivers and photos."""

import re

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from silvercare import auth
from silvercare.auth import current_user, login_required

KEYS = ("id", "name", "relation", "phone", "role", "has_photo")
ROLES = ("emergency", "caregiver")
MAX_CAREGIVERS = 5
MAX_PHOTO_BYTES = 2 * 1024 * 1024

bp = Blueprint("caregivers", __name__)


class SqlCaregiverStore:
    """Reads and changes the caregivers table. `connect` returns a new connection."""

    def __init__(self, connect):
        self._connect = connect

    def _change(self, sql, values):
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(sql, values)
            changed = cursor.rowcount > 0
            connection.commit()
            return changed
        finally:
            connection.close()

    def mine(self, senior_id):
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT id, name, relation, phone, role, CASE WHEN photo IS NULL THEN 0 ELSE 1 END "
                "FROM caregivers WHERE senior_id = ? ORDER BY id",
                (senior_id,),
            )
            return [dict(zip(KEYS, row, strict=True)) for row in cursor.fetchall()]
        finally:
            connection.close()

    def add(self, senior_id, name, relation, phone, role):
        self._change(
            "INSERT INTO caregivers (senior_id, name, relation, phone, role) VALUES (?, ?, ?, ?, ?)",
            (senior_id, name, relation, phone, role),
        )

    def update(self, senior_id, caregiver_id, name, relation, phone, role):
        return self._change(
            "UPDATE caregivers SET name = ?, relation = ?, phone = ?, role = ? "
            "WHERE id = ? AND senior_id = ?",
            (name, relation, phone, role, caregiver_id, senior_id),
        )

    def set_photo(self, senior_id, caregiver_id, photo, photo_type):
        return self._change(
            "UPDATE caregivers SET photo = ?, photo_type = ? WHERE id = ? AND senior_id = ?",
            (photo, photo_type, caregiver_id, senior_id),
        )

    def photo(self, senior_id, caregiver_id):
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT photo, photo_type FROM caregivers "
                "WHERE id = ? AND senior_id = ? AND photo IS NOT NULL",
                (caregiver_id, senior_id),
            )
            row = cursor.fetchone()
            return None if row is None else (bytes(row[0]), row[1])
        finally:
            connection.close()

    def remove(self, senior_id, caregiver_id):
        return self._change(
            "DELETE FROM caregivers WHERE id = ? AND senior_id = ?", (caregiver_id, senior_id)
        )


def _senior():
    user = current_user()
    if user["role"] != "Senior":
        abort(404)
    return user


def _store():
    return current_app.config["CAREGIVER_STORE"]


def _details():
    name = request.form.get("name", "").strip()
    relation = request.form.get("relation", "").strip()
    phone = request.form.get("phone", "").strip()
    role = request.form.get("role", "")
    if not name or len(name) > 100 or len(relation) > 50 or role not in ROLES:
        abort(400)
    if not re.fullmatch(r"\\+?[0-9 ]{3,20}", phone):
        abort(400)
    return name, relation, phone, role


def _image_type(data):
    """The type by the file's first bytes; the browser's claim is not trusted."""
    if data.startswith(b"\\xff\\xd8\\xff"):
        return "image/jpeg"
    if data.startswith(b"\\x89PNG\\r\\n\\x1a\\n"):
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def _save_photo(user_id, caregiver_id):
    upload = request.files.get("photo")
    if upload is None or not upload.filename:
        return
    data = upload.read(MAX_PHOTO_BYTES + 1)
    kind = _image_type(data)
    if kind is None or len(data) > MAX_PHOTO_BYTES:
        flash("cgBadPhoto", "key")
        return
    _store().set_photo(user_id, caregiver_id, data, kind)


def _back():
    return redirect(url_for("caregivers.my_caregivers"))


@bp.before_request
def guard():
    if request.method == "POST":
        request.max_content_length = 3 * 1024 * 1024
        auth.require_csrf()


@bp.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.get("/caregivers")
@login_required
def my_caregivers():
    user = _senior()
    return render_template(
        "caregivers/mine.html",
        caregivers=_store().mine(user["id"]),
        limit=MAX_CAREGIVERS,
        user=user,
        csrf_token=auth.csrf_token(),
    )


@bp.post("/caregivers")
@login_required
def add():
    user = _senior()
    details = _details()
    rows = _store().mine(user["id"])
    if len(rows) < MAX_CAREGIVERS:
        _store().add(user["id"], *details)
        new = {r["id"] for r in _store().mine(user["id"])} - {r["id"] for r in rows}
        if new:
            _save_photo(user["id"], max(new))
    return _back()


@bp.post("/caregivers/<int:caregiver_id>/edit")
@login_required
def edit(caregiver_id):
    user = _senior()
    if not _store().update(user["id"], caregiver_id, *_details()):
        abort(404)
    return _back()


@bp.post("/caregivers/<int:caregiver_id>/photo")
@login_required
def upload_photo(caregiver_id):
    user = _senior()
    if caregiver_id not in {r["id"] for r in _store().mine(user["id"])}:
        abort(404)
    _save_photo(user["id"], caregiver_id)
    return _back()


@bp.get("/caregivers/<int:caregiver_id>/photo")
@login_required
def photo(caregiver_id):
    found = _store().photo(_senior()["id"], caregiver_id)
    if found is None:
        abort(404)
    return Response(found[0], mimetype=found[1])


@bp.post("/caregivers/<int:caregiver_id>/remove")
@login_required
def remove(caregiver_id):
    user = _senior()
    if not _store().remove(user["id"], caregiver_id):
        abort(404)
    return _back()
'''

TEMPLATE = '''{% extends "site_page.html" %}
{% block title %}My Caregivers{% endblock %}
{% macro t(key) %}<span data-i="{{ key }}">{{ translations.en[key] }}</span>{% endmacro %}
{% macro token() %}<input type="hidden" name="csrf_token" value="{{ csrf_token }}">{% endmacro %}
{% macro fields(uid, person) %}
  <label for="name-{{ uid }}">{{ t("cgName") }}</label>
  <input id="name-{{ uid }}" name="name" maxlength="100" required value="{{ person.name }}">
  <label for="relation-{{ uid }}">{{ t("cgRelation") }}</label>
  <input id="relation-{{ uid }}" name="relation" maxlength="50" value="{{ person.relation }}">
  <label for="phone-{{ uid }}">{{ t("cgPhone") }}</label>
  <input id="phone-{{ uid }}" name="phone" type="tel" maxlength="20" pattern="\\+?[0-9 ]{3,20}" required value="{{ person.phone }}">
  <label for="role-{{ uid }}">{{ t("cgRole") }}</label>
  <select id="role-{{ uid }}" name="role">
    <option value="caregiver" data-i="cgCaregiver"{% if person.role == "caregiver" %} selected{% endif %}>{{ translations.en.cgCaregiver }}</option>
    <option value="emergency" data-i="cgEmergency"{% if person.role == "emergency" %} selected{% endif %}>{{ translations.en.cgEmergency }}</option>
  </select>
{% endmacro %}
{% block body %}
<link rel="stylesheet" href="{{ url_for('static', filename='caregivers.css') }}">
<section class="today">
  <h1>{{ t("caregivers") }}</h1>
  <div class="today-list">
    {% for person in caregivers %}
    <article class="today-event cg-card">
      {% if person.has_photo %}
        <img class="cg-photo" alt="" src="/caregivers/{{ person.id }}/photo">
      {% else %}
        <span class="cg-photo" aria-hidden="true">{{ person.name[:1] }}</span>
      {% endif %}
      <div class="cg-info">
        <h2>{{ person.name }}</h2>
        <span class="tag">{{ t("cgEmergency" if person.role == "emergency" else "cgCaregiver") }}</span>
        <p>{% if person.relation %}{{ person.relation }} · {% endif %}<a href="tel:{{ person.phone|replace(' ', '') }}">{{ person.phone }}</a></p>
      </div>
      <div class="cg-actions">
        <details>
          <summary class="page-button">{{ t("cgPhoto") }}</summary>
          <form class="cg-form" method="post" enctype="multipart/form-data" action="/caregivers/{{ person.id }}/photo">
            {{ token() }}
            <input type="file" name="photo" accept="image/jpeg,image/png,image/webp" required aria-label="{{ person.name }}">
            <small>{{ t("cgPhotoHint") }}</small>
            <button class="page-button" type="submit">{{ t("cgSave") }}</button>
          </form>
        </details>
        <details>
          <summary class="page-button">{{ t("cgEdit") }}</summary>
          <form class="cg-form" method="post" action="/caregivers/{{ person.id }}/edit">
            {{ token() }}{{ fields(person.id, person) }}
            <button class="page-button" type="submit">{{ t("cgSave") }}</button>
          </form>
        </details>
        <details>
          <summary class="page-button cg-delete">{{ t("cgDelete") }}</summary>
          <form class="cg-form" method="post" action="/caregivers/{{ person.id }}/remove">
            {{ token() }}
            <p>{{ t("cgConfirm") }}</p>
            <button class="page-button cg-delete" type="submit">{{ t("cgDelete") }}</button>
          </form>
        </details>
      </div>
    </article>
    {% else %}
    <p>{{ t("cgNone") }}</p>
    {% endfor %}
    {% if caregivers|length < limit %}
    <details class="cg-add">
      <summary class="page-button">+ {{ t("cgAdd") }}</summary>
      <form class="cg-form" method="post" enctype="multipart/form-data" action="/caregivers">
        {{ token() }}{{ fields("new", {"name": "", "relation": "", "phone": "", "role": "caregiver"}) }}
        <label for="photo-new">{{ t("cgPhoto") }}</label>
        <input id="photo-new" type="file" name="photo" accept="image/jpeg,image/png,image/webp">
        <small>{{ t("cgPhotoHint") }}</small>
        <button class="page-button" type="submit">{{ t("cgAdd") }}</button>
      </form>
    </details>
    {% endif %}
  </div>
</section>
{% endblock %}
'''

CSS = """.cg-card { display: flex !important; flex-wrap: wrap; gap: 16px; align-items: center; text-align: left; }
.cg-photo { width: 96px; height: 96px; flex: none; border-radius: 50%; object-fit: cover; display: flex; align-items: center; justify-content: center; font-size: 2.5rem; font-weight: 800; border: 2px solid var(--green); }
.cg-info { flex: 1 1 14rem; min-width: 0; overflow-wrap: anywhere; }
.cg-info h2 { margin: 0 0 4px; font-size: 1.7rem; }
.cg-info p { margin: 6px 0 0; font-size: 1.3rem; }
.cg-info a { color: inherit; }
.cg-actions { display: flex; flex-wrap: wrap; gap: 10px; width: 100%; justify-content: flex-end; align-items: flex-start; }
.cg-actions details[open] { flex-basis: 100%; }
.cg-card summary, .cg-add summary { display: inline-flex; align-items: center; justify-content: center; min-width: 160px; box-sizing: border-box; list-style: none; cursor: pointer; }
.cg-add { text-align: right; }
.cg-form { display: flex; flex-direction: column; gap: 8px; margin-top: 10px; text-align: left; }
.cg-form label { font-weight: 700; }
.cg-form input, .cg-form select { width: 100%; box-sizing: border-box; min-height: 56px; padding: 12px; font-size: 1.1rem; }
.cg-delete { color: #ff8a80 !important; border-color: #ff8a80 !important; }
body:not(.dark) .cg-delete { color: #8a1c1c !important; border-color: #8a1c1c !important; }
"""

# English, Chinese, Malay, Tamil
LANGS = ["en", "zh", "ms", "ta"]
WORDS = {
    "cgName": ["Name", "姓名", "Nama", "பெயர்"],
    "cgRelation": ["Relationship", "关系", "Hubungan", "உறவு"],
    "cgPhone": ["Phone number", "电话号码", "Nombor telefon", "தொலைபேசி எண்"],
    "cgRole": ["Type", "类型", "Jenis", "வகை"],
    "cgCaregiver": ["Caregiver", "看护者", "Penjaga", "பராமரிப்பாளர்"],
    "cgEmergency": ["Emergency contact", "紧急联系人", "Hubungan kecemasan", "அவசரத் தொடர்பு"],
    "cgPhoto": ["Upload photo", "上传照片", "Muat naik foto", "புகைப்படத்தைப் பதிவேற்று"],
    "cgPhotoHint": ["JPG, PNG or WebP, up to 2 MB", "JPG、PNG 或 WebP，最大 2 MB", "JPG, PNG atau WebP, sehingga 2 MB", "JPG, PNG அல்லது WebP, 2 MB வரை"],
    "cgBadPhoto": ["The photo was not saved. Choose a JPG, PNG or WebP up to 2 MB.", "照片未保存。请选择不超过 2 MB 的 JPG、PNG 或 WebP。", "Foto tidak disimpan. Pilih JPG, PNG atau WebP sehingga 2 MB.", "புகைப்படம் சேமிக்கப்படவில்லை. 2 MB வரையிலான JPG, PNG அல்லது WebP ஐத் தேர்ந்தெடுக்கவும்."],
    "cgEdit": ["Edit", "编辑", "Edit", "திருத்து"],
    "cgDelete": ["Delete", "删除", "Padam", "நீக்கு"],
    "cgConfirm": ["Delete this caregiver?", "确定删除这位看护者吗？", "Padam penjaga ini?", "இந்தப் பராமரிப்பாளரை நீக்கவா?"],
    "cgSave": ["Save", "保存", "Simpan", "சேமி"],
    "cgAdd": ["Add caregiver", "添加看护者", "Tambah penjaga", "பராமரிப்பாளரைச் சேர்"],
    "cgNone": ["No caregivers added yet.", "还没有添加看护者。", "Belum ada penjaga.", "இன்னும் பராமரிப்பாளர்கள் சேர்க்கப்படவில்லை."],
}

TABLE = """IF OBJECT_ID('dbo.caregivers', 'U') IS NULL
CREATE TABLE dbo.caregivers (
    id         INT IDENTITY(1,1) PRIMARY KEY,
    senior_id  INT NOT NULL REFERENCES dbo.users (id),
    name       NVARCHAR(100) NOT NULL,
    relation   NVARCHAR(50) NOT NULL DEFAULT '',
    phone      NVARCHAR(20) NOT NULL,
    role       NVARCHAR(20) NOT NULL DEFAULT 'caregiver',
    photo      VARBINARY(MAX) NULL,
    photo_type VARCHAR(20) NULL
)"""

GRANTS = """-- Caregivers: a senior reads, adds, changes and deletes their own.
GRANT SELECT ON dbo.caregivers TO silvercare_app;
GO
GRANT INSERT ON dbo.caregivers TO silvercare_app;
GO
GRANT UPDATE ON dbo.caregivers (name, relation, phone, role, photo, photo_type) TO silvercare_app;
GO
GRANT DELETE ON dbo.caregivers TO silvercare_app;
GO

"""


def read(f):
    return Path(f).read_bytes().decode("utf-8")


def write(f, text):
    Path(f).write_bytes(text.encode("utf-8"))


def rep(f, old, new):
    s = read(f)
    nl = "\r\n" if "\r\n" in s else "\n"
    old, new = old.replace("\n", nl), new.replace("\n", nl)
    assert s.count(old) == 1, (f, old, s.count(old))
    write(f, s.replace(old, new))


def sub(f, pattern, new, flags=0):
    s, n = re.subn(pattern, new, read(f), flags=flags)
    assert n == 1, (f, pattern, n)
    write(f, s)


def change():
    write("silvercare/caregivers.py", MODULE)
    Path("silvercare/templates/caregivers").mkdir(exist_ok=True)
    write("silvercare/templates/caregivers/mine.html", TEMPLATE)
    write("silvercare/static/caregivers.css", CSS)

    I = "silvercare/__init__.py"
    rep(I, "    care,\n    db,\n", "    care,\n    caregivers,\n    db,\n")
    rep(I, "from silvercare.care import SqlCareStore\n",
        "from silvercare.care import SqlCareStore\nfrom silvercare.caregivers import SqlCaregiverStore\n")
    rep(I, "clock=None, environ=None", "caregiver_store=None, clock=None, environ=None")
    rep(I, "        ADMIN_STORE=(\n",
        "        CAREGIVER_STORE=(\n            caregiver_store\n            if caregiver_store is not None\n"
        "            else SqlCaregiverStore(lambda: _web_connect(environ))\n        ),\n        ADMIN_STORE=(\n")
    rep(I, "    app.register_blueprint(care.bp)\n",
        "    app.register_blueprint(care.bp)\n    app.register_blueprint(caregivers.bp)\n")

    # Replace the greyed-out "Coming soon" tile with a link, on every page that has it.
    tile = re.compile(r'<span class="tile tile-soon tile-with-icon" aria-disabled="true">(\s*<img[^>]*>)\s*'
                      r'<span>(<span data-i="caregivers">.*?</span>)\s*<small data-i="comingSoon">.*?</small></span></span>', re.S)
    for name, current in (("home.html", ""), ("site_page.html", "{% if request.path.startswith('/caregivers') %} is-current{% endif %}")):
        f = "silvercare/templates/" + name
        sub(f, tile, lambda m: f'<a class="tile tile-with-icon{current}" href="/caregivers">{m[1]}{m[2]}</a>')

    rep("silvercare/schema.sql", "IF OBJECT_ID('dbo.audit_events', 'U') IS NULL\n",
        TABLE + ";\nGO\n\nIF OBJECT_ID('dbo.audit_events', 'U') IS NULL\n")
    rep("silvercare/grants.sql", "-- Admin screens: create, change", GRANTS + "-- Admin screens: create, change")

    path = "silvercare/translations.json"
    s = read(path)
    nl = "\r\n" if "\r\n" in s else "\n"
    for i, lang in enumerate(LANGS):
        add = "".join(f"{nl}    {json.dumps(k)}: {json.dumps(v[i], ensure_ascii=False)}," for k, v in WORDS.items())
        s, n = re.subn(rf'("{lang}": \{{)', lambda m: m[1] + add, s)
        assert n == 1, lang
    json.loads(s)
    write(path, s)

    sub("tests/test_grants.py", r'(TABLES_IN_USE = \{[^}]*)\}', r'\1, "caregivers"}')
    sub("tests/test_grants.py", r'(dbo\\\.\(activities[\w|]*)\)', r'\1|caregivers)')
    d = "tests/test_database.py"
    sub(d, r"len\(statements\) == (\d+)(?=\s+for table)", lambda m: f"len(statements) == {int(m[1]) + 1}")
    sub(d, r'(for table in \([^)]*?"audit_events",)', r'\1 "caregivers",')


def tests():
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], capture_output=True, text=True)
    failed = {line.split(" - ")[0] for line in r.stdout.splitlines() if line.startswith(("FAILED", "ERROR"))}
    if " passed" not in r.stdout:
        sys.exit("Your tests could not run:\n" + (r.stdout + r.stderr)[-1500:]
                 + "\nRun this with your project's Python (.venv/bin/python or your py315).")
    return r, failed


if Path("silvercare/caregivers.py").exists():
    print("Code already added.")
else:
    print("Running your tests first...")
    _, before = tests()
    backup = Path.home() / ("silvercare-caregivers-backup-" + time.strftime("%H%M%S"))
    for name in ("silvercare", "tests"):
        shutil.copytree(name, backup / name)

    def restore():
        for name in ("silvercare", "tests"):
            shutil.rmtree(name)
            shutil.copytree(backup / name, name)

    try:
        change()
        print("Code added. Running tests again...")
        result, after = tests()
    except BaseException:
        restore()
        print("Nothing was changed. Send me the error below.")
        raise
    print("\n".join(result.stdout.strip().splitlines()[-8:]))
    if after - before or result.returncode not in (0, 1):
        restore()
        sys.exit("New test failures, so your old files are back. Send me the lines above.")
    print("Backup of the old files:", backup)

if "SC_APP" not in os.environ:
    import mssql_python
    pw = Path.home().joinpath(".sc_sql_pw").read_text().strip()
    connection = mssql_python.connect("Server=127.0.0.1,14333;Database=silvercare_real;UID=sa;PWD=" + pw
                                      + ";Encrypt=yes;TrustServerCertificate=yes")
    connection.cursor().execute(TABLE)
    connection.commit()
    connection.close()
    print("Local database table ready.")
print("DONE")
