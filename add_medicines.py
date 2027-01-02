#!/usr/bin/env python3
"""Adds "My medicines" to your LOCAL SilverCare copy. It does not push or touch Azure.
Run:  cd ~/gen-capstone/app && .venv/bin/python ~/Downloads/add_medicines.py
"""
import os, shutil, subprocess, sys, time
from pathlib import Path

app = Path.home() / "gen-capstone" / "app"
os.chdir(app)

def change_files():
    import json, re
    from pathlib import Path
    def rep(f, old, new):
        p=Path(f); b=p.read_bytes(); s=b.decode("utf-8")
        nl="\r\n" if "\r\n" in s else "\n"
        old=old.replace("\n",nl); new=new.replace("\n",nl)
        assert s.count(old)==1, (f,old,s.count(old))
        p.write_bytes(s.replace(old,new).encode("utf-8"))

    Path("silvercare/medicines.py").write_text('''"""My medicines: a senior keys in their own medicines; the home page card lists them."""

from flask import Blueprint, abort, current_app, redirect, request, url_for

from silvercare import auth
from silvercare.auth import current_user, login_required

KEYS = ("id", "name", "instructions")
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
                "SELECT id, name, instructions FROM medicines WHERE senior_id = ? ORDER BY id",
                (senior_id,),
            )
            return [dict(zip(KEYS, row, strict=True)) for row in cursor.fetchall()]
        finally:
            connection.close()

    def add(self, senior_id, name, instructions):
        connection = self._connect()
        try:
            connection.cursor().execute(
                "INSERT INTO medicines (senior_id, name, instructions) VALUES (?, ?, ?)",
                (senior_id, name, instructions),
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
    if not name or len(name) > MAX_LENGTH or len(instructions) > MAX_LENGTH:
        abort(400)
    store = current_app.config["MEDICINE_STORE"]
    if len(store.mine(user["id"])) < MAX_MEDICINES:
        store.add(user["id"], name, instructions)
    return redirect(url_for("reminders.my_reminders"))


@bp.post("/reminders/medicines/<int:medicine_id>/remove")
@login_required
def remove_medicine(medicine_id):
    user = _senior()
    if not current_app.config["MEDICINE_STORE"].remove(user["id"], medicine_id):
        abort(404)
    return redirect(url_for("reminders.my_reminders"))
''', encoding="utf-8")

    I="silvercare/__init__.py"
    rep(I,"    home,\n    messages,\n","    home,\n    medicines,\n    messages,\n")
    rep(I,"from silvercare.details import SqlDetailsStore\n","from silvercare.details import SqlDetailsStore\nfrom silvercare.medicines import SqlMedicineStore\n")
    rep(I,"message_store=None, clock=None","message_store=None, medicine_store=None, clock=None")
    rep(I,"        ADMIN_STORE=(\n","        MEDICINE_STORE=(\n            medicine_store\n            if medicine_store is not None\n            else SqlMedicineStore(lambda: _web_connect(environ))\n        ),\n        ADMIN_STORE=(\n")
    rep(I,"    app.register_blueprint(reminders.bp)\n","    app.register_blueprint(reminders.bp)\n    app.register_blueprint(medicines.bp)\n")
    rep(I,"                reminder=home.next_reminder(reminders),\n",'                reminder=home.next_reminder(reminders),\n                medicines=app.config["MEDICINE_STORE"].mine(user["id"]),\n')

    R="silvercare/reminders.py"
    rep(R,'"reminders/mine.html", reminders=reminders, user=user, csrf_token=auth.csrf_token()','"reminders/mine.html",\n        reminders=reminders,\n        medicines=current_app.config["MEDICINE_STORE"].mine(user["id"]),\n        user=user,\n        csrf_token=auth.csrf_token(),')

    M="silvercare/templates/reminders/mine.html"
    rep(M,"  {% if reminders %}",'''  <link rel="stylesheet" href="{{ url_for('static', filename='medicines.css') }}">
  <div class="today-list">
    <h2 data-i="medMine">{{ translations.en.medMine }}</h2>
    {% for medicine in medicines %}
    <article class="today-event">
      <div class="med-item">
        <h2>{{ medicine.name }}</h2>
        <p>{{ medicine.instructions }}</p>
      </div>
      <form method="post" action="/reminders/medicines/{{ medicine.id }}/remove">
        <input type="hidden" name="csrf_token" value="{{ csrf_token }}">
        <button class="page-button" type="submit"><span data-i="medRemove">{{ translations.en.medRemove }}</span><span class="visually-hidden"> {{ medicine.name }}</span></button>
      </form>
    </article>
    {% endfor %}
    <form class="med-form" method="post" action="/reminders/medicines">
      <input type="hidden" name="csrf_token" value="{{ csrf_token }}">
      <label for="med-name" data-i="medName">{{ translations.en.medName }}</label>
      <input id="med-name" name="name" maxlength="100" required autocomplete="off">
      <label for="med-how" data-i="medHow">{{ translations.en.medHow }}</label>
      <input id="med-how" name="instructions" maxlength="100" autocomplete="off">
      <button class="page-button" type="submit" data-i="medAdd">{{ translations.en.medAdd }}</button>
    </form>
  </div>
  {% if reminders %}''')
    Path("silvercare/static/medicines.css").write_text(""".med-form { display: flex; flex-direction: column; gap: 8px; text-align: left; }
.med-form input { width: 100%; box-sizing: border-box; padding: 12px; font-size: 1.1rem; }
.med-form button { margin-top: 8px; }
.med-item { min-width: 0; overflow-wrap: anywhere; }
""", encoding="utf-8")

    S="silvercare/schema.sql"
    p=Path(S); s=p.read_bytes().decode("utf-8"); nl="\r\n" if "\r\n" in s else "\n"
    rep(S,"IF OBJECT_ID('dbo.audit_events', 'U') IS NULL\n","""IF OBJECT_ID('dbo.medicines', 'U') IS NULL
CREATE TABLE dbo.medicines (
    id           INT IDENTITY(1,1) PRIMARY KEY,
    senior_id    INT NOT NULL REFERENCES dbo.users (id),
    name         NVARCHAR(100) NOT NULL,
    instructions NVARCHAR(100) NOT NULL DEFAULT ''
);
GO

IF OBJECT_ID('dbo.audit_events', 'U') IS NULL
""")
    G="silvercare/grants.sql"
    rep(G,"-- Admin screens: create, change","""-- Medicines: a senior reads, adds and removes their own.
GRANT SELECT ON dbo.medicines TO silvercare_app;
GO
GRANT INSERT ON dbo.medicines TO silvercare_app;
GO
GRANT DELETE ON dbo.medicines TO silvercare_app;
GO

-- Admin screens: create, change""")
    T="tests/test_grants.py"
    rep(T,'"senior_details", "messages"}','"senior_details", "messages", "medicines"}')
    rep(T,"# Only the administrator's activity screen may delete, and only activities.","# Only activities (admin screen) and a senior's own medicines may be deleted.")
    rep(T,'r"ON\\s+dbo\\.activities\\s+TO\\s+" + ROLE','r"ON\\s+dbo\\.(activities|medicines)\\s+TO\\s+" + ROLE')

    # translations: add keys at the start of each language, keeping the file's layout
    W={"en":["Medication","I have taken my medication","No medicines added yet. Add them in My Medical Plan.","My medicines","Medicine name and dose","How to take it","Add medicine","Remove"],
    "zh":["药物","我已服药了","还没有添加药物。请到“我的医疗计划”添加。","我的药物","药物名称和剂量","服用方法","添加药物","删除"],
    "ms":["Ubat","Saya sudah makan ubat","Belum ada ubat. Tambah di Pelan Ubat.","Ubat saya","Nama ubat dan dos","Cara mengambil ubat","Tambah ubat","Buang"],
    "ta":["மருந்து","நான் மருந்து எடுத்துவிட்டேன்","இன்னும் மருந்துகள் சேர்க்கப்படவில்லை. மருந்துத் திட்டத்தில் சேர்க்கவும்.","எனது மருந்துகள்","மருந்தின் பெயர் மற்றும் அளவு","எப்படி எடுப்பது","மருந்தைச் சேர்","நீக்கு"]}
    K=["medTag","medTaken","medNone","medMine","medName","medHow","medAdd","medRemove"]
    p=Path("silvercare/translations.json"); s=p.read_bytes().decode("utf-8"); nl="\r\n" if "\r\n" in s else "\n"
    for lang,vals in W.items():
        add="".join(f'{nl}    "{k}": {json.dumps(v,ensure_ascii=False)},' for k,v in zip(K,vals))
        s,n=re.subn(rf'("{lang}": \{{)',lambda m:m.group(1)+add,s); assert n==1,(lang,n)
    json.loads(s); p.write_bytes(s.encode("utf-8"))

    # tests: a stand-in store, the new tests, and the table list
    Path("tests/test_medicines.py").write_text('''"""My medicines: a senior adds and removes their own."""

import pytest
from test_auth import GOOD_PASSWORD, KEY, Browser, Clock, FakeDetails, FakeStore

from silvercare import create_app


class FakeMedicines:
    def __init__(self):
        self.rows = []

    def mine(self, senior_id):
        return [dict(r) for r in self.rows if r["senior_id"] == senior_id]

    def add(self, senior_id, name, instructions):
        self.rows.append(
            {"id": len(self.rows) + 1, "senior_id": senior_id, "name": name, "instructions": instructions}
        )

    def remove(self, senior_id, medicine_id):
        before = len(self.rows)
        self.rows = [r for r in self.rows if (r["senior_id"], r["id"]) != (senior_id, medicine_id)]
        return len(self.rows) < before


class NoRows:
    def mine(self, *args):
        return []


@pytest.fixture()
def setup():
    store, medicines = FakeStore(), FakeMedicines()
    store.add("rani", GOOD_PASSWORD, display_name="Rani Devi")
    app = create_app(
        store=store,
        details_store=FakeDetails(store),
        reminder_store=NoRows(),
        booking_store=NoRows(),
        medicine_store=medicines,
        clock=Clock(),
        environ={"SILVERCARE_SECRET_KEY": KEY},
    )
    app.testing = True
    browser = Browser(app)
    browser.post("/login", {"username": "rani", "password": GOOD_PASSWORD, "csrf_token": browser.token()})
    return browser, medicines, store.get_by_username("rani")["id"]


def test_a_medicine_keyed_in_shows_on_the_home_card(setup):
    browser, medicines, senior_id = setup
    assert "medNone" in browser.get("/").get_data(as_text=True)
    token = browser.token("/reminders")
    browser.client.post(
        "/reminders/medicines",
        data={"csrf_token": token, "name": "Vitamin C 500mg", "instructions": "After breakfast"},
        base_url="https://localhost",
    )
    home = browser.get("/").get_data(as_text=True)
    assert "Vitamin C 500mg" in home and "After breakfast" in home and "med-taken" in home


def test_someone_elses_medicine_cannot_be_removed(setup):
    browser, medicines, senior_id = setup
    medicines.add(senior_id + 1, "Other", "")
    token = browser.token("/reminders")
    response = browser.client.post(
        "/reminders/medicines/1/remove", data={"csrf_token": token}, base_url="https://localhost"
    )
    assert response.status_code == 404 and len(medicines.rows) == 1
''', encoding="utf-8")
    for f in ("tests/test_front_page.py","tests/test_reminders.py","tests/test_cancel_pages.py"):
        s=Path(f).read_bytes().decode("utf-8"); nl="\r\n" if "\r\n" in s else "\n"
        s,n=re.subn(r"^( +)(reminder_store=[^\r\n]*,)(\r?\n)",lambda m:f"{m[1]}{m[2]}{m[3]}{m[1]}medicine_store=FakeMedicines(),{m[3]}",s,flags=re.M); assert n>=1
        s,n=re.subn(r"^from test_auth import [^\r\n]*\r?\n",lambda m:m[0]+"from test_medicines import FakeMedicines"+nl,s,flags=re.M); assert n==1
        Path(f).write_bytes(s.encode("utf-8"))
    D="tests/test_database.py"
    rep(D,"def test_schema_has_the_seven_tables_","def test_schema_has_the_tables_")
    rep(D,"assert len(statements) == 19","assert len(statements) == 20")
    rep(D,'        "audit_events",\n    ):','        "audit_events",\n        "medicines",\n    ):')

    # home card: built from what the senior keyed in
    Path("silvercare/templates/medication_section.html").write_text('''<link rel="stylesheet" href="{{ url_for('static', filename='medication.css') }}">
<div class="today-event med-box">
  <span class="tag" data-i="medTag">{{ translations.en.medTag }}</span>
  {% for medicine in medicines %}
  <p class="med-small"><strong>{{ medicine.name }}</strong>{% if medicine.instructions %}<br>{{ medicine.instructions }}{% endif %}</p>
  {% else %}
  <p class="med-small"><a href="/reminders" data-i="medNone">{{ translations.en.medNone }}</a></p>
  {% endfor %}
  {% if medicines %}
  <label class="med-row"><input type="checkbox" id="med-taken"> <span data-i="medTaken">{{ translations.en.medTaken }}</span></label>
  {% endif %}
  <img class="med-pill" alt="" src="{{ url_for('static', filename='art/silvercare_icons-new/pill.png') }}">
</div>
{% if medicines %}
<script src="{{ url_for('static', filename='medication.js') }}" defer></script>
{% endif %}
''', encoding="utf-8")
    h=Path("silvercare/templates/home.html")
    if "medication_section.html" not in h.read_text(encoding="utf-8"):
        rep(str(h),"        {% if reminder %}\n",'        {% include "medication_section.html" %}\n        {% if reminder %}\n')

if Path("silvercare/medicines.py").exists():
    print("Code already added.")
else:
    backup = Path.home() / ("silvercare-backup-" + time.strftime("%H%M%S"))
    for name in ("silvercare", "tests"):
        shutil.copytree(name, backup / name)
    try:
        change_files()
    except BaseException:
        for name in ("silvercare", "tests"):
            shutil.rmtree(name)
            shutil.copytree(backup / name, name)
        print("Could not add the code. Nothing was changed. Send me the error below.")
        raise
    print("Code added. Backup of the old files:", backup)

css = Path("silvercare/static/medication.css")
text = css.read_text(encoding="utf-8") if css.exists() else ""
if "/* phone */" not in text:
    css.write_text(text + "/* phone */\n@media (max-width: 600px) { .today-event.med-box { padding-right: 18px; } .med-box img.med-pill { top: 12px; bottom: auto; right: 16px; } }\n", encoding="utf-8")

import mssql_python
pw = Path.home().joinpath(".sc_sql_pw").read_text().strip()
connection = mssql_python.connect("Server=127.0.0.1,14333;Database=silvercare_real;UID=sa;PWD=" + pw + ";Encrypt=yes;TrustServerCertificate=yes")
connection.cursor().execute("""IF OBJECT_ID('dbo.medicines', 'U') IS NULL
CREATE TABLE dbo.medicines (
    id           INT IDENTITY(1,1) PRIMARY KEY,
    senior_id    INT NOT NULL REFERENCES dbo.users (id),
    name         NVARCHAR(100) NOT NULL,
    instructions NVARCHAR(100) NOT NULL DEFAULT ''
)""")
connection.commit()
connection.close()
print("Database table ready.")
print("Running tests...")
result = subprocess.run([sys.executable, "-m", "pytest", "-q"], capture_output=True, text=True)
print("\n".join(result.stdout.strip().splitlines()[-4:]))
print("DONE" if result.returncode == 0 else "Some tests failed. Send me the lines above.")
