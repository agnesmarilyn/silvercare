import json
import re
import subprocess
from pathlib import Path

import pytest

from silvercare import create_app
from test_auth import Browser, Clock, FakeStore, GOOD_PASSWORD, KEY

SITE_JS = Path(__file__).parents[1] / "silvercare" / "static" / "site.js"
TRANSLATIONS_FILE = Path(__file__).parents[1] / "silvercare" / "translations.json"

_JS_HARNESS = r"""
const fs = require("node:fs");
const vm = require("node:vm");

const input = JSON.parse(fs.readFileSync(0, "utf8"));
const translationsText = fs.readFileSync(input.translationsPath, "utf8");
const siteJs = fs.readFileSync(input.siteJsPath, "utf8");

function makeClassList(initial = []) {
  const set = new Set(initial);
  return {
    add: (...names) => names.forEach((n) => set.add(n)),
    remove: (...names) => names.forEach((n) => set.delete(n)),
    contains: (name) => set.has(name),
    toggle: (name, force) => {
      if (force === undefined) {
        if (set.has(name)) {
          set.delete(name);
          return false;
        }
        set.add(name);
        return true;
      }
      if (force) {
        set.add(name);
        return true;
      }
      set.delete(name);
      return false;
    },
    toArray: () => Array.from(set),
  };
}

function makeElement(id = "", initialDataset = {}) {
  const attrs = {};
  const listeners = {};
  return {
    id,
    textContent: "",
    value: "",
    placeholder: "",
    hidden: false,
    lang: "en-SG",
    dataset: { ...initialDataset },
    classList: makeClassList(),
    style: { setProperty: () => {} },
    setAttribute: (k, v) => {
      attrs[k] = String(v);
    },
    getAttribute: (k) => attrs[k] ?? null,
    addEventListener: (type, fn) => {
      (listeners[type] ||= []).push(fn);
    },
    click: () => (listeners.click || []).forEach((fn) => fn({ target: null })),
    querySelectorAll: () => [],
    querySelector: () => null,
    focus: () => {},
    showModal: () => {},
    close: () => {},
  };
}

const storage = { ...input.initialStorage };
const elementsById = {
  translations: Object.assign(makeElement("translations"), {
    textContent: translationsText,
  }),
  medicationCard: makeElement("medicationCard"),
  medicationActions: makeElement("medicationActions"),
  takenState: makeElement("takenState"),
  takenAt: makeElement("takenAt"),
  homeMedicationCard: makeElement("homeMedicationCard"),
  homeMedicationSchedule: makeElement("homeMedicationSchedule"),
  homeMedicationTaken: makeElement("homeMedicationTaken"),
  homeMedicationTakenAt: makeElement("homeMedicationTakenAt"),
  dayGreeting: makeElement("dayGreeting", { i: "greetingMorning" }),
  daySummary: makeElement("daySummary", { i: "daySummary" }),
  panel: makeElement("panel"),
  status: makeElement("status"),
  message: makeElement("message", { placeholder: "placeholder" }),
  contrast: makeElement("contrast"),
  darkMode: makeElement("darkMode"),
};
elementsById.contrast.setAttribute("aria-pressed", "false");
elementsById.darkMode.setAttribute("aria-pressed", "false");

const langButtons = ["en", "zh", "ms", "ta"].map((code) =>
  makeElement("", { lang: code }),
);
const dataIElements = [elementsById.dayGreeting, elementsById.daySummary];

const RealDate = Date;
let nowMs = new RealDate(input.initialIso).getTime();
function FakeDate(...args) {
  return args.length === 0 ? new RealDate(nowMs) : new RealDate(...args);
}
FakeDate.now = () => nowMs;
FakeDate.UTC = RealDate.UTC;
FakeDate.parse = RealDate.parse;

let nextTimerId = 1;
const timers = new Map();
function fakeSetTimeout(fn, delay) {
  const id = nextTimerId++;
  timers.set(id, { fn, delay });
  return id;
}
function fakeClearTimeout(id) {
  timers.delete(id);
}

const document = {
  readyState: "complete",
  addEventListener: () => {},
  createElement: (tag) => makeElement(tag),
  documentElement: makeElement("html"),
  body: makeElement("body"),
  getElementById: (id) => elementsById[id] || null,
  querySelector: (sel) => {
    if (sel === "#contrast") return elementsById.contrast;
    if (sel === "#darkMode") return elementsById.darkMode;
    return null;
  },
  querySelectorAll: (sel) => {
    if (sel === "[data-i]") return dataIElements;
    if (sel === "[data-lang]") return langButtons;
    if (sel === "#contrast") return [elementsById.contrast];
    if (sel === "#darkMode") return [elementsById.darkMode];
    return [];
  },
};

const windowObj = {
  location: { pathname: "/", search: "", hash: "" },
  addEventListener: () => {},
  open: () => {},
  localStorage: {
    getItem: (k) => (Object.hasOwn(storage, k) ? storage[k] : null),
    setItem: (k, v) => {
      storage[k] = String(v);
    },
  },
  setTimeout: fakeSetTimeout,
  clearTimeout: fakeClearTimeout,
  scrollTo: () => {},
};

const context = vm.createContext({
  Date: FakeDate,
  Intl,
  JSON,
  Number,
  Math,
  Object,
  String,
  document,
  window: windowObj,
  setTimeout: fakeSetTimeout,
  clearTimeout: fakeClearTimeout,
  URLSearchParams,
  location: windowObj.location,
  requestAnimationFrame: (fn) => fn(),
  MutationObserver: class { observe() {} },
  console: { log: () => {}, warn: () => {}, error: () => {} },
});

vm.runInContext(siteJs, context);

const results = [];
for (const step of input.steps) {
  if (step.action === "setLanguage") {
    context.setLanguage(step.lang);
  } else if (step.action === "setTime") {
    nowMs = new RealDate(step.iso).getTime();
    context.updateDayGreeting();
  } else if (step.action === "advanceTimer") {
    nowMs = new RealDate(step.iso).getTime();
    const pending = Array.from(timers.entries());
    timers.clear();
    for (const [, entry] of pending) {
      entry.fn();
    }
  } else if (step.action === "clickContrast") {
    elementsById.contrast.click();
  } else if (step.action === "clickDarkMode") {
    elementsById.darkMode.click();
  }
  results.push({
    greetingKey: elementsById.dayGreeting.dataset.i,
    greetingText: elementsById.dayGreeting.textContent,
    summaryText: elementsById.daySummary.textContent,
    lang: document.documentElement.lang,
    bodyClasses: document.body.classList.toArray().sort(),
    htmlClasses: document.documentElement.classList.toArray().sort(),
    contrastPressed: elementsById.contrast.getAttribute("aria-pressed"),
    darkModePressed: elementsById.darkMode.getAttribute("aria-pressed"),
    storage: { ...storage },
    pendingTimerDelays: Array.from(timers.values()).map((t) => t.delay),
  });
}

process.stdout.write(JSON.stringify(results));
"""


def _run_site_js(steps, *, initial_iso="2026-12-16T09:00:00+08:00", initial_storage=None):
    payload = {
        "siteJsPath": str(SITE_JS),
        "translationsPath": str(TRANSLATIONS_FILE),
        "initialIso": initial_iso,
        "initialStorage": initial_storage or {},
        "steps": steps,
    }
    completed = subprocess.run(
        ["node", "-e", _JS_HARNESS],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=True,
        encoding="utf-8",
    )
    return json.loads(completed.stdout)


class EmptyFeatureStore:
    def mine(self, *_args):
        return []


@pytest.fixture
def browser():
    store = FakeStore()
    store.add("rani", GOOD_PASSWORD, display_name="Rani Devi")
    app = create_app(
        store=store,
        booking_store=EmptyFeatureStore(),
        reminder_store=EmptyFeatureStore(),
        environ={"SILVERCARE_SECRET_KEY": KEY},
        clock=Clock(),
    )
    app.testing = True
    browser = Browser(app)
    browser.login()
    return browser


@pytest.fixture
def client(browser):
    return browser.client


@pytest.fixture
def page(browser):
    return browser.get("/").get_data(as_text=True)


@pytest.fixture
def translations():
    path = Path(__file__).parents[1] / "silvercare" / "translations.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_home_page(client, page):
    assert client.get("/").status_code == 200
    assert "SilverCare" in page


def test_home_day_greeting_has_translated_content(client, page, translations):
    assert 'id="dayGreeting" data-i="greetingMorning">Good Morning</h1>' in page
    assert 'data-i="daySummary">Your day at a glance.</p>' in page
    css = client.get("/static/site.css").get_data(as_text=True)
    summary_style = re.search(r"\.today \.day-summary\s*\{([^}]*)\}", css)
    assert summary_style is not None
    assert re.search(r"\bfont-size:\s*2\.25rem\s*;", summary_style.group(1))
    greeting_style = re.search(r"\.today h1\s*\{([^}]*)\}", css)
    assert greeting_style is not None
    assert (
        'font: 700 clamp(40px, 7vw, 58px)/1 Arial, "Noto Sans", sans-serif;'
        in greeting_style.group(1)
    )
    assert "todayTitle" not in page
    for words in translations.values():
        assert "todayTitle" not in words
        assert all(
            words[key]
            for key in [
                "greetingMorning",
                "greetingAfternoon",
                "greetingEvening",
                "daySummary",
            ]
        )


def test_home_keeps_activities_tile_and_screen(client, page, translations):
    tile = re.search(r'<button[^>]*data-open="activities"[^>]*>.*?</button>', page, re.DOTALL)
    assert tile is not None
    assert 'data-i="activities"' in tile.group(0)
    assert translations["en"]["activities"] == "Find Activities"
    assert '<section class="screen" id="screen-activities" hidden>' in page
    activities_screen = page.split('id="screen-activities"', maxsplit=1)[1].split(
        "</section>",
        maxsplit=1,
    )[0]
    assert 'data-i="activities">Find Activities</h1>' in activities_screen
    css = client.get("/static/site.css").get_data(as_text=True)
    activities_style = re.search(
        r"#screen-activities \.title\s*\{([^}]*)\}",
        css,
    )
    assert activities_style is not None
    assert "font-family: Arial, \"Noto Sans\", sans-serif;" in activities_style.group(1)
    assert "font-weight: 700;" in activities_style.group(1)


def test_plans_label_is_singular(client, page, translations):
    assert translations["en"]["plans"] == "My Plan"
    assert 'data-i="plans">My Plan</button>' in page
    assert 'data-i="plans">My Plan</h1>' in page
    css = client.get("/static/site.css").get_data(as_text=True)
    plans_style = re.search(r"#screen-plans \.title\s*\{([^}]*)\}", css)
    assert plans_style is not None
    assert "font-family: Arial, \"Noto Sans\", sans-serif;" in plans_style.group(1)
    assert "font-weight: 700;" in plans_style.group(1)


@pytest.mark.parametrize(
    ("sgt_iso", "expected_key"),
    [
        ("2026-12-16T00:00:00+08:00", "greetingMorning"),
        ("2026-12-16T11:59:59+08:00", "greetingMorning"),
        ("2026-12-16T12:00:00+08:00", "greetingAfternoon"),
        ("2026-12-16T17:59:59+08:00", "greetingAfternoon"),
        ("2026-12-16T18:00:00+08:00", "greetingEvening"),
        ("2026-12-16T23:59:59+08:00", "greetingEvening"),
    ],
)
def test_home_day_greeting_uses_singapore_time_boundaries_in_all_languages(
    translations, sgt_iso, expected_key
):
    steps = [{"action": "setLanguage", "lang": lang} for lang in ("en", "zh", "ms", "ta")]
    results = _run_site_js(steps, initial_iso=sgt_iso)
    for lang, result in zip(("en", "zh", "ms", "ta"), results, strict=True):
        assert result["greetingKey"] == expected_key
        assert result["greetingText"] == translations[lang][expected_key]
        assert result["summaryText"] == translations[lang]["daySummary"]


def test_home_day_greeting_updates_while_page_is_open(translations):
    results = _run_site_js(
        [
            {"action": "noop"},
            {"action": "advanceTimer", "iso": "2026-12-16T12:00:00+08:00"},
            {"action": "setLanguage", "lang": "ms"},
            {"action": "advanceTimer", "iso": "2026-12-16T18:00:00+08:00"},
        ],
        initial_iso="2026-12-16T11:59:30.250+08:00",
    )
    assert results[0]["greetingKey"] == "greetingMorning"
    assert results[0]["greetingText"] == translations["en"]["greetingMorning"]
    assert results[0]["pendingTimerDelays"] == [29750, 500]
    assert results[1]["greetingKey"] == "greetingAfternoon"
    assert results[1]["greetingText"] == translations["en"]["greetingAfternoon"]
    assert results[2]["greetingText"] == translations["ms"]["greetingAfternoon"]
    assert results[3]["greetingKey"] == "greetingEvening"
    assert results[3]["greetingText"] == translations["ms"]["greetingEvening"]


@pytest.mark.parametrize("path", ["/", "/nope", "/login"])
def test_pages_use_silvercare_favicon(client, path):
    page = client.get(path).get_data(as_text=True)
    assert (
        '<link rel="icon" type="image/svg+xml" '
        'href="/static/art/logo.svg">'
    ) in page


@pytest.mark.parametrize("path", ["/login", "/register"])
def test_auth_pages_with_sign_in_enabled_use_silvercare_favicon(path):
    app = create_app(environ={"SILVERCARE_SECRET_KEY": "k" * 48})
    app.testing = True
    page = app.test_client().get(path).get_data(as_text=True)
    assert (
        '<link rel="icon" type="image/svg+xml" '
        'href="/static/art/logo.svg">'
    ) in page


def test_caregivers_tile_keeps_existing_route(client, page, translations):
    tile = re.search(r'<button class="tile" data-open="people"[^>]*>.*?</button>', page)
    assert tile is not None
    assert 'data-i="caregivers"' in tile.group(0)
    assert translations["en"]["caregivers"] == "My Caregivers"
    assert 'data-i="caregivers">My Caregivers</h1>' in page
    assert 'id="screen-people"' in page
    assert 'data-i="caregivers"' in page
    css = client.get("/static/site.css").get_data(as_text=True)
    caregivers_style = re.search(r"#screen-people \.title\s*\{([^}]*)\}", css)
    assert caregivers_style is not None
    assert "font-family: Arial, \"Noto Sans\", sans-serif;" in caregivers_style.group(1)
    assert "font-weight: 700;" in caregivers_style.group(1)


def test_caregiver_permissions_are_translated(page, translations):
    assert 'data-i="consent"' in page
    assert translations["en"]["consent"] == (
        "Access and book activities on behalf. "
        "Cancellation is allowed up to 2 hours before the appointment."
    )
    assert translations["en"]["daughter"] == "Daughter"
    assert "Can help with bookings" not in page
    assert "See and book the activities on behalf" not in page
    assert translations["en"]["accessActivities"] == "Access activities"
    assert 'data-i="accessActivities"' in page
    assert 'data-notice="demoActivityAccess"' in page
    assert all(words["consent"] for words in translations.values())


def test_text_contact_preference_uses_via(page, translations):
    assert 'data-i="text"' in page
    assert translations["en"]["text"] == "Please contact me via text"
    assert "Please contact me by text" not in page
    assert all(words["text"] for words in translations.values())


def test_seating_label_uses_seat(page, translations):
    assert translations["en"]["seating"] == "Seat available"
    assert 'data-i="seating"' in page
    assert all(words["seating"] for words in translations.values())


def test_help_copy_removes_speaking_sentence(page, translations):
    assert translations["en"]["noSpeech"] == "Choose an option or type."
    assert "You don’t have to speak." not in page
    assert all(words["noSpeech"] for words in translations.values())


def test_help_options_are_in_requested_order(page, translations, client):
    help_screen = page.split(
        '<section class="screen" id="screen-help" hidden>',
        maxsplit=1,
    )[1].split("</section>", maxsplit=1)[0]
    choice_keys = re.findall(r'<(?:button|a) class="phrase"[^>]*data-i="([^"]+)"', help_screen)
    expected_labels = {
        "ride": "I need a ride",
        "booking": "Help me with a booking",
        "publicTransport": "Public Transport",
        "homeHelp": "I need help at home",
        "grabFood": "Grab Food",
        "groceryShopping": "Grocery Shopping",
        "internetBanking": "Internet Banking",
        "text": "Please contact me via text",
    }
    assert choice_keys == list(expected_labels)
    for key, label in expected_labels.items():
        assert translations["en"][key] == label
        assert all(words[key] for words in translations.values())

    css = client.get("/static/site.css").get_data(as_text=True)
    grid_style = re.search(r"\.phrasegrid\s*\{([^}]*)\}", css)
    phrase_style = re.search(r"\.phrase\s*\{([^}]*)\}", css)
    assert grid_style is not None
    assert "grid-template-columns: 1fr 1fr;" in grid_style.group(1)
    assert phrase_style is not None
    assert "cursor: pointer;" in phrase_style.group(1)


def test_help_heading_uses_bold_sans_serif(client, page, translations):
    assert translations["en"]["helpTitle"] == "How can we help?"
    assert 'data-i="helpTitle">How can we help?</h1>' in page
    css = client.get("/static/site.css").get_data(as_text=True)
    help_style = re.search(r"#screen-help \.title\s*\{([^}]*)\}", css)
    assert help_style is not None
    assert "font-family: Arial, \"Noto Sans\", sans-serif;" in help_style.group(1)
    assert "font-weight: 700;" in help_style.group(1)


def test_medication_plan_tile_keeps_existing_route(page, translations):
    tile = re.search(
        r'<button[^>]*class="tile"[^>]*data-open="medication"[^>]*>.*?</button>',
        page,
    )
    assert tile is not None
    assert 'data-i="medicationTab"' in tile.group(0)
    assert translations["en"]["medicationTab"] == "Medical Plan"
    assert all(words["medicationTab"] for words in translations.values())


@pytest.mark.parametrize(("name", "expected_count"), [("logo", 1), ("pill", 2)])
def test_art_loads(client, page, name, expected_count):
    src = f"/static/art/{name}.svg"
    tags = [tag for tag in re.findall(r"<img[^>]*>", page) if src in tag]
    assert len(tags) == expected_count
    assert 'alt=""' in tags[0]
    response = client.get(src)
    assert response.status_code == 200
    assert response.mimetype == "image/svg+xml"


def test_home_banner_uses_supplied_image(client, page):
    banner = re.search(r'<img[^>]*class="art-garden"[^>]*>', page)
    assert banner is not None
    assert 'src="/static/art/silvercare-banner.jpeg"' in banner.group(0)
    assert 'alt=""' in banner.group(0)
    response = client.get("/static/art/silvercare-banner.jpeg")
    assert response.status_code == 200
    assert response.mimetype == "image/jpeg"


def test_home_banner_is_full_width_and_raised_without_distortion(client):
    css = client.get("/static/site.css").get_data(as_text=True)
    banner_style = re.search(r"\.art-garden\s*\{([^}]*)\}", css)
    assert banner_style is not None
    assert re.search(r"\bheight:\s*auto\s*;", banner_style.group(1))
    assert re.search(r"\bwidth:\s*calc\(100% \+ 56px\)\s*;", banner_style.group(1))
    assert re.search(r"\bmargin:\s*-36px -28px 34px\s*;", banner_style.group(1))
    assert not re.search(r"\bobject-fit:\s*cover\s*;", banner_style.group(1))
    mobile_style = re.search(
        r"@media \(max-width: 600px\)\s*\{[\s\S]*?\.art-garden\s*\{([^}]*)\}",
        css,
    )
    assert mobile_style is not None
    assert re.search(
        r"\bwidth:\s*calc\(100% \+ 36px\)\s*;", mobile_style.group(1)
    )
    assert re.search(r"\bmargin:\s*-30px -18px 28px\s*;", mobile_style.group(1))


def test_home_medication_time_has_no_parentheses(translations):
    assert translations["en"]["todayMedTime"] == "Today · 2:00 pm · Afternoon"
    assert all(
        not any(char in words["todayMedTime"] for char in "()（）")
        for words in translations.values()
    )


@pytest.mark.parametrize("lang", ["en", "zh", "ms", "ta"])
def test_languages_kept(page, lang):
    assert f'data-lang="{lang}"' in page


def test_malay_option_is_between_chinese_and_tamil(page, translations):
    assert page.index('data-lang="zh"') < page.index('data-lang="ms"')
    assert page.index('data-lang="ms"') < page.index('data-lang="ta"')
    assert 'data-lang="ms" aria-pressed="false">Bahasa Melayu</button>' in page
    assert translations["ms"]["language"] == "Bahasa · Melayu"


def test_unprovided_personal_or_medicine_names_are_absent(page):
    assert not re.search(r"Lily|Metformin", page)


def test_unknown_address(client):
    response = client.get("/nope")
    assert response.status_code == 404
    assert 'href="/"' in response.get_data(as_text=True)


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_security_headers(client):
    response = client.get("/")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert (
        response.headers["Strict-Transport-Security"]
        == "max-age=31536000; includeSubDomains"
    )


@pytest.mark.parametrize("path", ["/", "/nope"])
def test_pages_only_load_their_own_files(client, path):
    response = client.get(path)
    assert response.headers["Content-Security-Policy"] == (
        "default-src 'self'; object-src 'none'; base-uri 'none'; "
        "form-action 'self'; frame-ancestors 'none'"
    )
    # The rule above blocks styles and scripts written into the page.
    page = response.get_data(as_text=True)
    html = page.split("<script", 1)[0]
    assert not re.search(r"<style|\sstyle=|\son\w+=", html)


@pytest.mark.parametrize(
    "claim",
    [
        "A coordinator will follow up",
        "A place has been held for you",
        "Reminder set for 10 minutes",
        "Access settings opened",
        "Reminder marked as seen",
    ],
)
def test_demo_never_claims_to_have_acted(client, page, claim):
    script = client.get("/static/site.js").get_data(as_text=True)
    assert claim not in page + script


def test_every_demo_button_has_a_notice_in_every_language(page, translations):
    keys = re.findall(r'data-notice="(\w+)"', page)
    assert set(keys) == {"demoBooked", "demoReminder", "demoActivityAccess"}
    for words in translations.values():
        assert all(
            words[key]
            for key in [*keys, "demoSeen", "demoSent", "chooseFirst"]
        )


def test_languages_have_the_same_words(translations):
    assert set(translations) == {"en", "zh", "ms", "ta"}
    assert (
        translations["en"].keys()
        == translations["zh"].keys()
        == translations["ms"].keys()
        == translations["ta"].keys()
    )


def test_display_settings_have_independent_high_contrast_and_dark_mode(
    client, page, translations
):
    display_group = re.search(
        r'<div class="display-options">(.*?)</div>',
        page,
        re.DOTALL,
    )
    assert display_group is not None
    contrast = re.search(r'<button[^>]*id="contrast"[^>]*>', display_group.group(1))
    dark_mode = re.search(r'<button[^>]*id="darkMode"[^>]*>', display_group.group(1))
    assert contrast is not None
    assert dark_mode is not None
    assert display_group.group(1).index('id="contrast"') < display_group.group(1).index(
        'id="darkMode"'
    )
    assert 'aria-pressed="false"' in contrast.group(0)
    assert 'data-i="highContrast"' in contrast.group(0)
    assert 'aria-pressed="false"' in dark_mode.group(0)
    assert 'data-i="darkMode"' in dark_mode.group(0)
    assert all(words["darkMode"] for words in translations.values())

    css = client.get("/static/site.css").get_data(as_text=True)
    assert "body.hc {" in css
    assert "body.dark {" in css
    assert "body.dark.hc {" in css

    toggled = _run_site_js(
        [
            {"action": "clickDarkMode"},
            {"action": "clickContrast"},
            {"action": "clickDarkMode"},
        ]
    )
    assert toggled[0]["bodyClasses"] == ["dark"]
    assert toggled[0]["htmlClasses"] == ["dark"]
    assert toggled[0]["darkModePressed"] == "true"
    assert toggled[0]["contrastPressed"] == "false"
    assert toggled[0]["storage"] == {"silvercare-dark-mode": "true"}

    assert toggled[1]["bodyClasses"] == ["dark", "hc"]
    assert toggled[1]["htmlClasses"] == ["dark"]
    assert toggled[1]["darkModePressed"] == "true"
    assert toggled[1]["contrastPressed"] == "true"
    assert toggled[1]["storage"] == {
        "silvercare-dark-mode": "true",
        "silvercare-high-contrast": "true",
    }

    assert toggled[2]["bodyClasses"] == ["hc"]
    assert toggled[2]["htmlClasses"] == []
    assert toggled[2]["darkModePressed"] == "false"
    assert toggled[2]["contrastPressed"] == "true"
    assert toggled[2]["storage"] == {
        "silvercare-dark-mode": "false",
        "silvercare-high-contrast": "true",
    }

    restored = _run_site_js(
        [{"action": "noop"}],
        initial_storage={
            "silvercare-dark-mode": "true",
            "silvercare-high-contrast": "true",
        },
    )
    assert restored[0]["bodyClasses"] == ["dark", "hc"]
    assert restored[0]["htmlClasses"] == ["dark"]
    assert restored[0]["darkModePressed"] == "true"
    assert restored[0]["contrastPressed"] == "true"


def test_upcoming_date_includes_day_month_and_year(page, translations):
    assert translations["en"]["comingUp"] == "COMING UP · 16 Dec 26"
    assert translations["en"]["wed16"] == "16 Dec 26"
    assert translations["zh"]["wed16"] == "2026年12月16日"
    assert translations["ms"]["wed16"] == "16 Dis 2026"
    assert translations["ta"]["wed16"] == "16 டிசம்பர் 2026"
    assert 'data-i="comingUp"' in page
    assert 'data-i="wed16"' in page


def test_medication_actions_are_translated(page, translations):
    assert 'data-medication-action="taken"' in page
    assert 'data-medication-action="undo"' in page
    for words in translations.values():
        assert all(
            words[key] for key in ["takeMedication", "taken", "takenAt", "undo"]
        )
        assert "{time}" in words["takenAt"]


def test_medication_prompt_is_translated(page, translations):
    assert 'data-i="medicationPrompt"' in page
    assert "This screen helps you remember your schedule." not in page
    assert "Take your afternoon doses with water." in page
    assert "Take your afternoon dose with water." not in page
    assert "scheduled afternoon dose" not in page
    for words in translations.values():
        assert words["medicationPrompt"]


def test_medication_intro_is_aligned_with_medical_plan(page, translations):
    assert 'data-i="medicationTitle">Medical Plan</h1>' in page
    assert "Medication reminders" not in page
    assert translations["en"]["medicationTitle"] == "Medical Plan"
    assert 'data-i="medicationIntro"' in page
    assert translations["en"]["medicationIntro"] == (
        "These reminders are aligned with your medical plan. "
        "This is not a medical advice."
    )
    for words in translations.values():
        assert words["medicationTitle"]
        assert words["medicationIntro"]


def test_medication_list_is_below_reminder_time(page):
    medicine_list = re.search(
        r'<ul class="medication-list-items">(.*?)</ul>',
        page,
        re.DOTALL,
    )
    assert medicine_list is not None
    content = medicine_list.group(0)
    assert "Example medicines" not in content
    assert "medicationStrengthNote" not in content
    assert re.findall(r"<li>(.*?)</li>", content) == [
        "Amlodipine - 2.5mg",
        "Apixaban - 5.0mg",
        "Atorvastatin - 20mg",
    ]
    assert page.index('data-i="medicationTime"') < page.index(content)
    assert page.index(content) < page.index('data-i="medicationPrompt"')


def test_medication_pill_icon_shares_the_time_row(page):
    medication_screen = page.split(
        '<section class="screen" id="screen-medication" hidden>',
        maxsplit=1,
    )[1].split("</section>", maxsplit=1)[0]
    time_row = re.search(
        r'<div class="medication-time">(.*?)</div>',
        medication_screen,
        re.DOTALL,
    )
    assert time_row is not None
    assert 'data-i="medicationTime"' in time_row.group(1)
    assert 'class="art-pill medication-pill-art"' in time_row.group(1)


def test_medication_refill_bar_is_translated_below_reminder(page, translations):
    reminder_index = page.index('data-i="later"')
    refill = re.search(r'<a[^>]*class="medication-refill"[^>]*>.*?</a>', page)
    assert refill is not None
    assert 'data-i="medicationRefill"' in refill.group(0)
    assert "Medication refill" in refill.group(0)
    assert reminder_index < page.index('data-i="medicationRefill"')
    assert 'class="medication-followup"' in page
    for words in translations.values():
        assert words["medicationRefill"]


def test_book_medical_appointments_bar_shares_refill_style_below_it(client, page, translations):
    followup = page.split('<div class="medication-followup">', maxsplit=1)[1].split(
        '<div class="taken-state"', maxsplit=1
    )[0]
    bars = re.findall(r'<a[^>]*class="medication-refill"[^>]*>.*?</a>', followup)
    assert len(bars) == 2
    assert 'data-i="medicationRefill"' in bars[0]
    assert 'data-i="bookMedicalAppointments"' in bars[1]
    assert "Book Medical appointments" in bars[1]
    assert translations["en"]["bookMedicalAppointments"] == "Book Medical appointments"
    for words in translations.values():
        assert words["bookMedicalAppointments"]
    css = client.get("/static/site.css").get_data(as_text=True)
    refill_style = re.search(r"\.medication-refill\s*\{([^}]*)\}", css)
    assert refill_style is not None
    assert re.search(r"\bcursor:\s*pointer\s*;", refill_style.group(1))


def test_medication_controls_share_a_width_group(page):
    controls = re.search(
        r'<div class="medication-followup">(.*?)</div>',
        page,
        re.DOTALL,
    )
    assert controls is not None
    content = controls.group(1)
    assert 'class="send medication-take"' in content
    assert 'class="remind-later"' in content
    assert 'class="medication-refill"' in content


def test_home_medication_card_is_keyboard_operable_and_translated(page, translations):
    assert 'id="homeMedicationCard"' in page
    assert 'role="button"' in page
    assert 'tabindex="0"' in page
    assert 'data-open="medication"' in page
    assert 'id="homeMedicationTakenAt"' in page
    for words in translations.values():
        assert words["todayMedTime"]
        assert words["upcomingMedication"]
        assert "{time}" in words["takenAt"]


def test_kampung_activity_uses_supplied_icon(client, page, translations):
    icons = re.findall(r'<img class="activity-icon"[^>]*>', page)
    assert len(icons) == 3
    assert all('alt=""' in icon for icon in icons)
    assert "chair-yoga-seniors.png" in icons[0]
    assert "chair-yoga-seniors.png" in icons[1]
    assert "kampung-makan.png" in icons[2]
    assert page.count('data-i="yoga"') == 2
    assert page.count('data-i="kampung"') == 1
    assert "Kampung makan session" in page
    assert "Chair Yoga" in page
    assert translations["en"]["kampung"] == "Kampung Makan session"
    assert translations["en"]["yoga"] == "Chair Yoga"
    response = client.get("/static/art/kampung-makan.png")
    assert response.status_code == 200
    assert response.mimetype == "image/png"
    assert len(response.data) < 1_000_000
    assert response.data[25] == 6

    home_section = page.split('id="screen-home"', maxsplit=1)[1].split(
        'id="screen-plans"', maxsplit=1
    )[0]
    plans_section = page.split('id="screen-plans"', maxsplit=1)[1].split(
        'id="screen-activities"', maxsplit=1
    )[0]
    activities_section = page.split('id="screen-activities"', maxsplit=1)[1]
    assert 'data-i="yoga"' in home_section
    assert 'data-i="yoga"' in plans_section
    assert 'data-i="kampung"' in activities_section
    assert 'data-i="eat"' in activities_section
    assert 'data-i="access"' in plans_section
    assert 'data-i="seating"' in activities_section
    assert "kampung-makan.png" not in home_section + plans_section
    assert translations["en"]["eat"] == "Eat"
    assert translations["en"]["seating"] == "Seat available"


def test_activity_cards_show_the_supplied_watercolour_palette(client, page, translations):
    activities = page.split(
        '<section class="screen" id="screen-activities" hidden>',
        maxsplit=1,
    )[1].split("</section>", maxsplit=1)[0]
    palette = re.search(
        r'<img class="activity-icon watercolour-icon"[^>]*>',
        activities,
    )
    assert palette is not None
    assert 'alt=""' in palette.group(0)
    assert 'data-i="painting"' in activities
    assert 'src="/static/art/watercolour-palette.png?v=20261215"' in palette.group(0)
    assert "3:00 pm · Ang Mo Kio Community Club".replace("·", "·") in activities
    assert translations["en"]["paintingTime"] == "3:00 pm · Ang Mo Kio Community Club"
    response = client.get("/static/art/watercolour-palette.png")
    assert response.status_code == 200
    assert response.mimetype == "image/png"
    assert response.data[25] == 6


def test_garden_labels_have_icons(client, page):
    icons = re.findall(r'<img class="garden-icon"[^>]*>', page)
    assert len(icons) == 2
    assert all('alt=""' in icon for icon in icons)
    assert all("sunflower.png" in icon for icon in icons)
    assert page.count('data-i="garden"') == 2
    assert re.findall(
        r'<div class="garden-title">\s*.*?data-i="garden"[^>]*>.*?</h2>\s*'
        r'<img class="garden-icon"',
        page,
        re.DOTALL,
    )
    response = client.get("/static/art/sunflower.png")
    assert response.status_code == 200
    assert response.mimetype == "image/png"


def test_every_label_can_be_translated(page, translations):
    labels = set(re.findall(r'data-(?:i|placeholder)="(\w+)"', page))
    assert labels
    assert labels <= translations["en"].keys()


def test_help_message_has_accessible_name(page):
    textarea = re.search(r"<textarea[^>]*>", page)
    assert textarea is not None
    assert 'aria-label="' in textarea.group(0)


@pytest.mark.parametrize("name", ["site.css", "site.js"])
def test_page_files_load(client, page, name):
    assert f"/static/{name}" in page
    assert client.get(f"/static/{name}").status_code == 200


def test_text_size_buttons_resize_all_text(client):
    # Most text is sized in rem, which follows the html element, not the body.
    css = client.get("/static/site.css").get_data(as_text=True)
    assert re.search(r"html\s*{\s*font-size:\s*calc\(var\(--base\) \* 16 / 22\)", css)


def test_not_found_page_matches_site_language(client):
    page = client.get("/nope").get_data(as_text=True)
    for lang in ["en", "zh", "ta"]:
        assert f'data-lang="{lang}"' in page
    assert 'data-i="notFoundTitle"' in page
    assert "/static/art/logo.svg" in page
    assert "/static/not_found.js" in page


@pytest.mark.parametrize("lang", ["en", "zh", "ta"])
def test_not_found_words_exist(translations, lang):
    for key in ["notFoundTitle", "notFoundBody", "notFoundHome"]:
        assert translations[lang][key]


def test_not_found_script_loads(client):
    assert client.get("/static/not_found.js").status_code == 200
