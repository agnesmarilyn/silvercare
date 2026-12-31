"""Morning, afternoon and night medicine reminders. LOCAL copy only: no push, no Azure.
Run:  cd ~/gen-capstone/app && .venv/bin/python <path to>/medicine_times.py
"""
import json, os, re, shutil, subprocess, sys, time
from pathlib import Path

os.chdir(Path.home() / "gen-capstone" / "app")
CARD = Path("silvercare/templates/medication_section.html")
MINE = Path("silvercare/templates/reminders/mine.html")
JSON = Path("silvercare/translations.json")

NEW_CARD = """<link rel="stylesheet" href="{{ url_for('static', filename='medication.css') }}">
<div class="today-event med-box">
  <span class="tag" data-i="medTag">{{ translations.en.medTag }}</span>
  {% for slot in ['morning', 'afternoon', 'night'] %}
  {% set group = medicines|selectattr('instructions', 'equalto', slot)|list %}
  {% if group %}
  <section class="med-slot" data-slot="{{ slot }}" data-ids="{{ group|map(attribute='id')|join('-') }}">
    <h3 data-i="med_{{ slot }}">{{ translations.en['med_' ~ slot] }}</h3>
    {% for medicine in group %}<p class="med-small"><strong>{{ medicine.name }}</strong></p>{% endfor %}
    <p class="med-small" data-i="medWith_{{ slot }}">{{ translations.en['medWith_' ~ slot] }}</p>
    <p class="med-state" role="status">
      {% for state in ['Later', 'Soon', 'Now', 'Late', 'Done'] %}<span data-state="{{ state }}" data-i="med{{ state }}" hidden>{{ translations.en['med' ~ state] }}</span>{% endfor %}
    </p>
    <div class="med-tick">
      <label class="med-row"><input type="checkbox" id="med-taken-{{ slot }}"> <span data-i="medTaken">{{ translations.en.medTaken }}</span></label>
      <img class="med-pill" alt="" src="{{ url_for('static', filename='art/silvercare_icons-new/pill.png') }}">
    </div>
  </section>
  {% endif %}
  {% endfor %}
  {% for medicine in medicines|rejectattr('instructions', 'in', ['morning', 'afternoon', 'night']) %}
  <p class="med-small"><strong>{{ medicine.name }}</strong><br><span data-i="medUnset">{{ translations.en.medUnset }}</span></p>
  {% endfor %}
  {% if not medicines %}<p class="med-small"><a href="/reminders" data-i="medNone">{{ translations.en.medNone }}</a></p>{% endif %}
  {% if not medicines %}<img class="med-pill" alt="" src="{{ url_for('static', filename='art/silvercare_icons-new/pill.png') }}">{% endif %}
</div>
<script src="{{ url_for('static', filename='medication.js') }}" defer></script>
"""

SCRIPT = """const times = { morning: 8 * 60, afternoon: 13 * 60, night: 20 * 60 };
function update() {
  const sg = new Date(Date.now() + 8 * 3600000);
  const day = sg.toISOString().slice(0, 10);
  const test = new URLSearchParams(location.search).get('now');
  let now = sg.getUTCHours() * 60 + sg.getUTCMinutes();
  if (/^\\d\\d:\\d\\d$/.test(test)) now = Number(test.slice(0, 2)) * 60 + Number(test.slice(3));
  document.querySelectorAll('.med-slot').forEach((part) => {
    const box = part.querySelector('input');
    const key = ['med', day, part.dataset.slot, part.dataset.ids].join(':');
    let saved = box.checked;
    try { saved = localStorage.getItem(key) === '1'; } catch (e) {}
    box.checked = saved;
    box.onchange = () => {
      try { localStorage.setItem(key, box.checked ? '1' : '0'); } catch (e) {}
      update();
    };
    const due = times[part.dataset.slot];
    const state = saved ? 'Done' : now < due - 120 ? 'Later' : now < due ? 'Soon' : now < due + 120 ? 'Now' : 'Late';
    part.querySelectorAll('[data-state]').forEach((s) => { s.hidden = s.dataset.state !== state; });
  });
}
update();
setInterval(update, 30000);
"""

KEYS = ["med_morning", "med_afternoon", "med_night", "medWith_morning", "medWith_afternoon", "medWith_night",
        "medLater", "medSoon", "medNow", "medLate", "medDone", "medUnset", "medWhen"]
WORDS = {
    "en": ["Morning, 8:00 am", "Afternoon, 1:00 pm", "Night, 8:00 pm",
           "Take every morning with water", "Take every afternoon with water", "Take every night with water",
           "Later today", "Due within 2 hours", "Time to take your medicine",
           "Not ticked yet. If unsure, ask a pharmacist before taking it.", "Taken",
           "Time not set. Remove it and add it again.", "When to take it"],
    "zh": ["早上 8:00", "下午 1:00", "晚上 8:00", "每天早上用水服用", "每天下午用水服用", "每天晚上用水服用",
           "今天稍后服用", "两小时内要服药", "现在该服药了", "尚未打勾。如不确定，服药前请先问药剂师。", "已服用",
           "未设定时间。请删除后重新添加。", "服药时间"],
    "ms": ["Pagi, 8:00 pagi", "Petang, 1:00 petang", "Malam, 8:00 malam",
           "Ambil setiap pagi dengan air", "Ambil setiap petang dengan air", "Ambil setiap malam dengan air",
           "Kemudian hari ini", "Perlu diambil dalam 2 jam", "Masa untuk makan ubat",
           "Belum ditanda. Jika tidak pasti, tanya ahli farmasi sebelum makan ubat.", "Sudah diambil",
           "Masa belum ditetapkan. Buang dan tambah semula.", "Bila perlu diambil"],
    "ta": ["காலை 8:00", "மதியம் 1:00", "இரவு 8:00",
           "தினமும் காலையில் தண்ணீருடன் எடுத்துக்கொள்ளவும்", "தினமும் மதியம் தண்ணீருடன் எடுத்துக்கொள்ளவும்",
           "தினமும் இரவில் தண்ணீருடன் எடுத்துக்கொள்ளவும்", "இன்று பின்னர்", "2 மணி நேரத்திற்குள் எடுக்க வேண்டும்",
           "மருந்து எடுக்கும் நேரம்", "இன்னும் குறிக்கப்படவில்லை. உறுதியில்லை என்றால், எடுப்பதற்கு முன் மருந்தாளரிடம் கேளுங்கள்.",
           "எடுத்தாயிற்று", "நேரம் அமைக்கப்படவில்லை. நீக்கி மீண்டும் சேர்க்கவும்.", "எப்போது எடுக்க வேண்டும்"],
}

SELECT = """<label for="med-how" data-i="medWhen">{{ translations.en.medWhen }}</label>
      <select id="med-how" name="instructions" required>
        <option value="">-</option>
        {% for slot in ['morning', 'afternoon', 'night'] %}<option value="{{ slot }}" data-i="med_{{ slot }}">{{ translations.en['med_' ~ slot] }}</option>{% endfor %}
      </select>"""


def read(p):
    return p.read_bytes().decode("utf-8")


def write(p, text):
    p.write_bytes(text.encode("utf-8"))


def swap(text, pattern, new):
    text, n = re.subn(pattern, lambda m: new, text)
    assert n == 1, ("could not find", pattern, n)
    return text


def change():
    mine = read(MINE)
    mine = swap(mine, r'<label for="med-how"[^\n]*?</label>\s*<input id="med-how"[^>]*>', SELECT)
    mine = swap(mine, r"<p>\{\{ medicine\.instructions \}\}</p>",
                "{% if medicine.instructions in ['morning', 'afternoon', 'night'] %}"
                "<p data-i=\"med_{{ medicine.instructions }}\">{{ translations.en['med_' ~ medicine.instructions] }}</p>"
                "{% else %}<p data-i=\"medUnset\">{{ translations.en.medUnset }}</p>{% endif %}")
    write(MINE, mine)

    words = read(JSON).replace('"My medicines"', '"My Medicines"')
    for lang, values in WORDS.items():
        add = "".join(f"\n    {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}," for k, v in zip(KEYS, values))
        words, n = re.subn(rf'("{lang}": \{{)', lambda m: m.group(1) + add, words)
        assert n == 1, lang
    json.loads(words)
    write(JSON, words)

    write(CARD, NEW_CARD)
    write(Path("silvercare/static/medication.js"), SCRIPT)
    css = Path("silvercare/static/medication.css")
    write(css, read(css) + "\n.med-slot { margin-top: 16px; }\n.med-slot h3 { margin: 0; }\n"
          ".med-state { font-weight: 700; }\n.med-tick { display: flex; align-items: center; justify-content: space-between; gap: 12px; }\n.med-tick img.med-pill { position: static; transform: none; flex: none; margin-right: -61px; }\n@media (max-width: 600px) { .med-tick img.med-pill { margin-right: 0; } }\n.med-form select { width: 100%; padding: 12px; font-size: 1.1rem; }\n")

    test = Path("tests/test_medicines.py")
    body = read(test).replace('"instructions": "After breakfast"', '"instructions": "night"')
    write(test, body.replace('"After breakfast" in home', "'data-slot=\"night\"' in home"))


if "med-slot" in read(CARD):
    sys.exit("Already added.")
backup = Path.home() / ("silvercare-times-backup-" + time.strftime("%H%M%S"))
for name in ("silvercare", "tests"):
    shutil.copytree(name, backup / name)


def restore():
    for name in ("silvercare", "tests"):
        shutil.rmtree(name)
        shutil.copytree(backup / name, name)


try:
    change()
    print("Code added. Running tests...")
    result = subprocess.run([sys.executable, "-m", "pytest", "-q"], capture_output=True, text=True)
    print("\n".join(result.stdout.strip().splitlines()[-8:]))
except BaseException:
    restore()
    print("Nothing was changed. Send me the error below.")
    raise
if result.returncode:
    restore()
    sys.exit("Tests failed, so your old files are back. Send me the lines above.")
print("DONE")
