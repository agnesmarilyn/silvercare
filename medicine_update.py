"""Update 2: before/after food, show only what is due. LOCAL copy only."""
import json, os, re, shutil, subprocess, sys, time
from pathlib import Path

os.chdir(Path.home() / "gen-capstone" / "app")
CARD = Path("silvercare/templates/medication_section.html")
MINE = Path("silvercare/templates/reminders/mine.html")

NEW_CARD = """<link rel="stylesheet" href="{{ url_for('static', filename='medication.css') }}">
<div class="today-event med-box">
  <span class="tag" data-i="medTag">{{ translations.en.medTag }}</span>
  {% for slot in ['morning', 'afternoon', 'night'] %}
  {% set group = medicines|selectattr('instructions', 'in', [slot, slot ~ ':before', slot ~ ':after'])|list %}
  {% if group %}
  <section class="med-slot" data-slot="{{ slot }}" data-ids="{{ group|map(attribute='id')|join('-') }}">
    <h3 data-i="med_{{ slot }}">{{ translations.en['med_' ~ slot] }}</h3>
    {% for medicine in group %}{% set food = medicine.instructions.split(':')[1:]|join %}
    <p class="med-small med-line"><strong>{{ medicine.name }}</strong>{% if food %}<span class="med-food" data-i="medFood_{{ food }}">{{ translations.en['medFood_' ~ food] }}</span>{% endif %}</p>{% endfor %}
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
  {% for medicine in medicines if medicine.instructions.split(':')[0] not in ['morning', 'afternoon', 'night'] %}
  <p class="med-small"><strong>{{ medicine.name }}</strong><br><span data-i="medUnset">{{ translations.en.medUnset }}</span></p>
  {% endfor %}
  <p class="med-small med-nothing" data-i="medNothing" hidden>{{ translations.en.medNothing }}</p>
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
    part.hidden = state === 'Later' || (state === 'Done' && now >= due + 120);
    part.querySelectorAll('[data-state]').forEach((s) => { s.hidden = s.dataset.state !== state; });
  });
  const parts = [...document.querySelectorAll('.med-slot')];
  const none = document.querySelector('.med-nothing');
  if (none) none.hidden = !parts.length || parts.some((p) => !p.hidden);
}
update();
setInterval(update, 30000);
"""

WORDS = {
    "med_morning": ["Morning", "早上", "Pagi", "காலை"],
    "med_afternoon": ["Afternoon", "下午", "Petang", "மதியம்"],
    "med_night": ["Night", "晚上", "Malam", "இரவு"],
    "medFood": ["Before or after food", "饭前或饭后", "Sebelum atau selepas makan", "உணவுக்கு முன் அல்லது பின்"],
    "medFood_before": ["Before food", "饭前", "Sebelum makan", "உணவுக்கு முன்"],
    "medFood_after": ["After food", "饭后", "Selepas makan", "உணவுக்குப் பின்"],
    "medNothing": ["No medicine due now.", "现在没有要服的药。", "Tiada ubat perlu diambil sekarang.", "இப்போது எடுக்க வேண்டிய மருந்து இல்லை."],
}
FOOD = """<label for="med-food" data-i="medFood">{{ translations.en.medFood }}</label>
      <select id="med-food" name="food" required>
        <option value="">-</option>
        <option value="before" data-i="medFood_before">{{ translations.en.medFood_before }}</option>
        <option value="after" data-i="medFood_after">{{ translations.en.medFood_after }}</option>
      </select>
      """
LIST = """{% set slot, food = medicine.instructions.split(':')[0], medicine.instructions.split(':')[1:]|join %}{% if slot in ['morning', 'afternoon', 'night'] %}<p><span data-i="med_{{ slot }}">{{ translations.en['med_' ~ slot] }}</span>{% if food %} · <span data-i="medFood_{{ food }}">{{ translations.en['medFood_' ~ food] }}</span>{% endif %}</p>{% else %}<p data-i="medUnset">{{ translations.en.medUnset }}</p>{% endif %}"""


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
    mine = swap(mine, r"\{% if medicine\.instructions in \[[^\n]*\{% endif %\}", LIST)
    mine = swap(mine, r'(?=<button class="page-button" type="submit" data-i="medAdd">)', FOOD)
    write(MINE, mine)

    py = Path("silvercare/medicines.py")
    write(py, swap(read(py), r'instructions = request\.form\.get\("instructions", ""\)\.strip\(\)',
                   'instructions = request.form.get("instructions", "").strip()\n'
                   '    if request.form.get("food") in ("before", "after"):\n'
                   '        instructions += ":" + request.form["food"]'))

    path = Path("silvercare/translations.json")
    text = read(path)
    for i, lang in enumerate(["en", "zh", "ms", "ta"]):
        start = text.index('"%s": {' % lang) + len('"%s": {' % lang)
        head, tail = text[:start], text[start:]
        for key, values in WORDS.items():
            line = json.dumps(key) + ": " + json.dumps(values[i], ensure_ascii=False)
            found = re.search(json.dumps(key) + r': "[^"\n]*"', tail)
            if key.startswith("med_"):
                assert found, key
                tail = tail[:found.start()] + line + tail[found.end():]
            else:
                head += "\n    " + line + ","
        text = head + tail
    json.loads(text)
    write(path, text)

    write(CARD, NEW_CARD)
    write(Path("silvercare/static/medication.js"), SCRIPT)
    css = Path("silvercare/static/medication.css")
    write(css, read(css) + "\n.med-slot { margin-top: 12px; }\n.med-slot h3 { margin: 0; }\n.med-state { font-weight: 700; }\n"
          ".med-line { display: flex; justify-content: space-between; gap: 12px; }\n.med-food { white-space: nowrap; }\n"
          ".med-tick { display: flex; align-items: center; justify-content: space-between; gap: 12px; }\n"
          ".med-box .med-tick img.med-pill { position: static; transform: none; flex: none; margin-right: -61px; }\n"
          "@media (max-width: 600px) { .med-box .med-tick img.med-pill { margin-right: 0; } }\n")
    css = Path("silvercare/static/medicines.css")
    write(css, read(css) + '\n.med-form select { width: 100%; min-height: 56px; padding: 12px; font-size: 1.1rem; }\n'
          '.today-list:has(h2[data-i="medMine"]) { margin-top: 0; gap: 8px; }\n'
          'h2[data-i="medMine"] { margin: 4px 0; }\n')


card_now = read(CARD)
if "med-food" in card_now:
    sys.exit("Already updated.")
if "med-slot" not in card_now:
    sys.exit("Run medicine_times.py first.")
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
