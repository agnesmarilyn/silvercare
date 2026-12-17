const translations = JSON.parse(document.getElementById("translations").textContent);
const PAGE_LANGUAGES = { en: "en-SG", zh: "zh-SG", ms: "ms-SG", ta: "ta-SG" };
const MIN_TEXT_SIZE = 18;
const MAX_TEXT_SIZE = 30;
const NOTICE_MS = 6000;
const medicationCard = document.getElementById("medicationCard");
const medicationActions = document.getElementById("medicationActions");
const takenState = document.getElementById("takenState");
const takenAt = document.getElementById("takenAt");
const takeMedicationButton = document.querySelector(
  '[data-medication-action="taken"]',
);
const undoMedicationButton = document.querySelector(
  '[data-medication-action="undo"]',
);
const homeMedicationCard = document.getElementById("homeMedicationCard");
const homeMedicationSchedule = document.getElementById(
  "homeMedicationSchedule",
);
const homeMedicationTaken = document.getElementById("homeMedicationTaken");
const homeMedicationTakenAt = document.getElementById(
  "homeMedicationTakenAt",
);
const dayGreeting = document.getElementById("dayGreeting");
const STORAGE = {
  language: "silvercare-language",
  textSize: "silvercare-text-size",
  contrast: "silvercare-high-contrast",
  darkMode: "silvercare-dark-mode",
};

const languagePanel = document.getElementById("panel");
const notice = document.getElementById("status");
const message = document.getElementById("message");
const contrastButton = document.getElementById("contrast");
const darkModeButton = document.getElementById("darkMode");
const phrases = document.querySelectorAll(".phrase");

let language = "en";
let textSize = 22;
let noticeTimer;
let medicationTakenAt = null;

function onClick(selector, handler) {
  document.querySelectorAll(selector).forEach((element) => {
    element.addEventListener("click", () => handler(element));
  });
}

function showNotice(key) {
  clearTimeout(noticeTimer);
  notice.textContent = translations[language][key];
  noticeTimer = setTimeout(() => {
    notice.textContent = "";
  }, NOTICE_MS);
}

function loadPreference(name) {
  try {
    return window.localStorage.getItem(name);
  } catch {
    return null;
  }
}

function savePreference(name, value) {
  try {
    window.localStorage.setItem(name, value);
  } catch {
    // The browser may block saving; the page still works, it just forgets.
  }
}

function setLanguage(newLanguage) {
  language = newLanguage;
  const words = translations[language];
  document.documentElement.lang = PAGE_LANGUAGES[language];
  document.querySelectorAll("[data-i]").forEach((element) => {
    if (element.dataset.i === "caregivers") {
      const icon = element.querySelector("img");
      element.textContent = words[element.dataset.i];
      if (icon) element.prepend(icon);
    } else {
      element.textContent = words[element.dataset.i];
    }
  });
  message.placeholder = words[message.dataset.placeholder];
  message.setAttribute("aria-label", words[message.dataset.placeholder]);
  document.querySelectorAll("[data-lang]").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.lang === language));
  });
  if (medicationTakenAt) {
    updateTakenAt();
  }
  updateDayGreeting();
  savePreference(STORAGE.language, language);
}

function getDayGreetingKey(now = new Date()) {
  const hour = Number(
    new Intl.DateTimeFormat("en-SG", {
      timeZone: "Asia/Singapore",
      hour: "numeric",
      hourCycle: "h23",
    }).format(now),
  );
  if (hour < 12) {
    return "greetingMorning";
  }
  if (hour < 18) {
    return "greetingAfternoon";
  }
  return "greetingEvening";
}

function updateDayGreeting() {
  const key = getDayGreetingKey();
  dayGreeting.dataset.i = key;
  dayGreeting.textContent = translations[language][key];
}

function scheduleDayGreetingUpdate() {
  const now = new Date();
  const delay = 60_000 - now.getSeconds() * 1000 - now.getMilliseconds();
  window.setTimeout(() => {
    updateDayGreeting();
    scheduleDayGreetingUpdate();
  }, delay);
}

function updateTakenAt() {
  const formattedTime = new Intl.DateTimeFormat(PAGE_LANGUAGES[language], {
    hour: "numeric",
    minute: "2-digit",
  }).format(medicationTakenAt);
  takenAt.textContent = translations[language].takenAt.replace(
    "{time}",
    formattedTime,
  );
  homeMedicationTakenAt.textContent = translations[language].takenAt.replace(
    "{time}",
    formattedTime,
  );
}

function setMedicationTaken(isTaken) {
  medicationTakenAt = isTaken ? new Date() : null;
  if (takenState) takenState.hidden = true;
  if (homeMedicationSchedule) homeMedicationSchedule.hidden = false;
  if (homeMedicationTaken) homeMedicationTaken.hidden = true;
  if (medicationCard) medicationCard.classList.remove("is-taken");
}

function showScreen(name) {
  document.querySelectorAll("main > section").forEach((section) => {
    section.hidden = section.id !== `screen-${name}`;
  });
  const screen = document.getElementById(`screen-${name}`);
  if (screen) {
    const heading = screen.querySelector("h1");
    if (heading) {
      // Titles are not tab stops, but moving focus here helps screen readers.
      heading.setAttribute("tabindex", "-1");
      heading.focus({ preventScroll: true });
    }
  }
  window.scrollTo(0, 0);
}

function changeTextSize(change) {
  textSize = Math.min(MAX_TEXT_SIZE, Math.max(MIN_TEXT_SIZE, textSize + change));
  document.documentElement.style.setProperty("--base", `${textSize}px`);
  savePreference(STORAGE.textSize, String(textSize));
}

function selectPhrase(selected) {
  if (selected && selected.dataset && selected.dataset.i === "publicTransport") {
    window.location.assign("https://www.sbstransit.com.sg/service/sbs-transit-app");
    return;
  }

  if (selected && selected.dataset && selected.dataset.i === "ride") {
    window.location.assign("https://www.grab.com/sg/");
    return;
  }


  phrases.forEach((phrase) => {
    phrase.setAttribute("aria-pressed", String(phrase === selected));
  });
}

function sendRequest() {
  const hasPhrase = document.querySelector('.phrase[aria-pressed="true"]');
  showNotice(hasPhrase || message.value.trim() ? "demoSent" : "chooseFirst");
}

function toggleContrast() {
  const isOn = document.body.classList.toggle("hc");
  contrastButton.setAttribute("aria-pressed", String(isOn));
  savePreference(STORAGE.contrast, String(isOn));
}

function toggleDarkMode() {
  const isOn = document.body.classList.toggle("dark");
  document.documentElement.classList.toggle("dark", isOn);
  darkModeButton.setAttribute("aria-pressed", String(isOn));
  savePreference(STORAGE.darkMode, String(isOn));
}

onClick("[data-open]", (button) => showScreen(button.dataset.open));
homeMedicationCard.addEventListener("keydown", (event) => {
  if (event.key === "Enter" || event.key === " ") {
    event.preventDefault();
    showScreen(homeMedicationCard.dataset.open);
  }
});
onClick("[data-lang]", (button) => setLanguage(button.dataset.lang));
onClick("[data-notice]", (button) => { if (!button.closest(".remind-later, .medication-take")) showNotice(button.dataset.notice); });
onClick("[data-medication-action]", (button) => {
  setMedicationTaken(button.dataset.medicationAction === "taken");
});
document.querySelectorAll(".phrase").forEach((element) => {
  if (element.dataset.i !== "grabFood" && element.dataset.i !== "groceryShopping" && element.dataset.i !== "internetBanking") {
    element.addEventListener("click", () => selectPhrase(element));
  }
});
onClick("#send", sendRequest);
onClick("#larger", () => changeTextSize(2));
onClick("#smaller", () => changeTextSize(-2));
onClick("#contrast", toggleContrast);
onClick("#darkMode", toggleDarkMode);
onClick("#openLang", () => languagePanel.showModal());
onClick("#closeLang", () => languagePanel.close());
languagePanel.addEventListener("click", (event) => {
  // The panel fills the screen, so a click on it and not the sheet is outside.
  if (event.target === languagePanel) {
    languagePanel.close();
  }
});

const savedLanguage = loadPreference(STORAGE.language);
if (savedLanguage && Object.hasOwn(translations, savedLanguage)) {
  setLanguage(savedLanguage);
}

updateDayGreeting();
scheduleDayGreetingUpdate();

const savedTextSize = Number(loadPreference(STORAGE.textSize));
if (
  Number.isInteger(savedTextSize) &&
  savedTextSize >= MIN_TEXT_SIZE &&
  savedTextSize <= MAX_TEXT_SIZE
) {
  textSize = savedTextSize;
  document.documentElement.style.setProperty("--base", `${textSize}px`);
}

if (loadPreference(STORAGE.contrast) === "true") {
  document.body.classList.add("hc");
  contrastButton.setAttribute("aria-pressed", "true");
}

if (loadPreference(STORAGE.darkMode) === "true") {
  document.body.classList.add("dark");
  document.documentElement.classList.add("dark");
  darkModeButton.setAttribute("aria-pressed", "true");
}


// Auto-open help screen when navigated from subpages via /?open=help or /#help
window.addEventListener("DOMContentLoaded", () => {
  const params = new URLSearchParams(window.location.search);
  if (params.get("open") === "help" || window.location.hash === "#help") {
    const btn = document.querySelector('[data-open="help"]');
    if (btn) btn.click();
  }
});


document.addEventListener("click", (e) => {
  const link = e.target.closest('a[href="https://www.healthhub.sg/"]');
  if (link) {
    e.stopImmediatePropagation();
  }
}, true);


// Force Medication refill & Book Medical appointments to open HealthHub (Singpass)
(function () {
  const TARGET_URL = "https://www.healthhub.sg/";
  const LABELS = ["medication refill", "book medical appointments"];

  function bindHealthHubButtons() {
    document.querySelectorAll("button, a").forEach((el) => {
      const txt = (el.textContent || "").trim().toLowerCase();
      if (LABELS.includes(txt)) {
        if (el.tagName === "A") {
          el.href = TARGET_URL;
          el.target = "_blank";
          el.rel = "noopener noreferrer";
          el.style.textDecoration = "none";
        }
        el.dataset.healthhubLink = TARGET_URL;
      }
    });
  }

  window.addEventListener("DOMContentLoaded", bindHealthHubButtons);

  document.addEventListener("click", (e) => {
    const el = e.target.closest("button, a");
    if (!el) return;
    const txt = (el.textContent || "").trim().toLowerCase();
    if (LABELS.includes(txt) || el.dataset.healthhubLink) {
      e.preventDefault();
      e.stopImmediatePropagation();
      window.open(TARGET_URL, "_blank", "noopener,noreferrer");
    }
  }, true);
})();


// Disable toast notices for Remind me in 10 minutes and medication actions
document.addEventListener("click", (e) => {
  const btn = e.target.closest(".remind-later, .medication-take, [data-medication-action]");
  if (!btn) return;
  const noticeEl = document.querySelector(".notice, [role='status'], #notice");
  if (noticeEl) {
    noticeEl.hidden = true;
    noticeEl.style.display = "none";
  }
}, true);






// Mutual exclusion with .is-locked: once one button is pressed, the other cannot show press/active changes
document.addEventListener("pointerdown", (e) => {
  const btn = e.target.closest(".medication-take, .remind-later");
  if (!btn) return;
  const container = btn.closest(".medication-actions, .medication-followup, .card") || document;
  const alreadyPressed = container.querySelector(".medication-take.is-pressed, .remind-later.is-pressed");
  if (alreadyPressed && alreadyPressed !== btn) {
    btn.classList.add("is-locked");
    e.preventDefault();
  }
}, true);

document.addEventListener("click", (e) => {
  const btn = e.target.closest(".medication-take, .remind-later");
  if (!btn) return;
  const container = btn.closest(".medication-actions, .medication-followup, .card") || document;
  const alreadyPressed = container.querySelector(".medication-take.is-pressed, .remind-later.is-pressed");
  if (alreadyPressed) {
    if (alreadyPressed !== btn) {
      btn.classList.add("is-locked");
      btn.blur();
    }
    return;
  }
  btn.classList.add("is-pressed");
  container.querySelectorAll(".medication-take, .remind-later").forEach((other) => {
    if (other !== btn) {
      other.classList.add("is-locked");
    }
  });
});


/* === SilverCare Light & Dark Mode Button Sync === */
(function () {
  function syncThemeButtons(isDark) {
    var lightBtn = document.getElementById("lightMode");
    var darkBtn = document.getElementById("darkMode");
    if (lightBtn) {
      lightBtn.setAttribute("aria-pressed", String(!isDark));
    }
    if (darkBtn) {
      darkBtn.setAttribute("aria-pressed", String(isDark));
    }
  }

  function setDarkMode(isDark) {
    document.body.classList.toggle("dark", isDark);
    document.documentElement.classList.toggle("dark", isDark);
    try {
      window.localStorage.setItem("silvercare-dark-mode", String(isDark));
    } catch (e) {}
    syncThemeButtons(isDark);
  }

  document.addEventListener("DOMContentLoaded", function () {
    var isDark = document.body.classList.contains("dark") ||
      window.localStorage.getItem("silvercare-dark-mode") === "true";
    syncThemeButtons(isDark);

    var lightBtn = document.getElementById("lightMode");
    var darkBtn = document.getElementById("darkMode");
    if (lightBtn) {
      lightBtn.addEventListener("click", function () {
        setDarkMode(false);
      });
    }
    if (darkBtn) {
      darkBtn.addEventListener("click", function () {
        setDarkMode(true);
      });
    }
  });
})();

/* >>> tile-icons start */
(function () {
  'use strict';
  if (location.pathname !== '/') return;
  var ICONS = [{"file":"My Plan.png","selectors":["[data-i=\"plans\"]"],"text":["my plan"]},{"file":"Glass.png","selectors":["[data-i=\"activities\"]"],"text":["find activities","my activities"]},{"file":"Caregivers.png","selectors":["[data-i=\"caregivers\"]","[data-i=\"caregiver\"]"],"text":["my caregivers"]},{"file":"Medical Plan.png","selectors":["[data-i=\"medicationTab\"]","[data-i=\"medical\"]","[data-i=\"medicalPlan\"]"],"text":["medical plan"]},{"file":"Float.png","selectors":["[data-i=\"help\"]","[data-i=\"getHelp\"]","[data-open=\"help\"]"],"text":["get help"]}];
  var SIZE = 48;

  function inHeader(el) { return !!el.closest('header, nav, .topbar'); }
  function hostOf(el) { return el.closest('a, button') || el; }

  function apply() {
    ICONS.forEach(function (def) {
      var hosts = [];
      def.selectors.forEach(function (s) {
        document.querySelectorAll(s).forEach(function (el) { hosts.push(hostOf(el)); });
      });
      hosts = hosts.filter(function (h) { return !inHeader(h); });
      if (!hosts.length) {
        document.querySelectorAll('a, button').forEach(function (el) {
          var t = (el.textContent || '').trim().toLowerCase();
          if (def.text.indexOf(t) !== -1 && !inHeader(el)) hosts.push(el);
        });
      }
      hosts = hosts.filter(function (h, i) { return hosts.indexOf(h) === i; });

      hosts.forEach(function (host) {
        if (host.querySelector('img[data-tile-icon]')) return;
        var existing = Array.prototype.some.call(host.querySelectorAll('img'), function (im) {
          try { return decodeURIComponent(im.getAttribute('src') || '').indexOf(def.file) !== -1; }
          catch (e) { return false; }
        });
        if (existing) return;

        var img = document.createElement('img');
        img.setAttribute('data-tile-icon', def.file);
        img.alt = '';
        img.setAttribute('aria-hidden', 'true');
        img.src = '/static/' + encodeURIComponent(def.file);
        img.style.cssText = 'width:' + SIZE + 'px;height:' + SIZE + 'px;object-fit:contain;' +
          'background:transparent;mix-blend-mode:multiply;flex-shrink:0;';
        img.onerror = function () { console.warn('[tile-icons] failed to load', img.src); };

        host.style.display = 'flex';
        host.style.flexDirection = 'row';
        host.style.alignItems = 'center';
        host.style.justifyContent = 'center';
        host.style.gap = '14px';
        host.insertBefore(img, host.firstChild);
        console.log('[tile-icons] added', def.file);
      });
    });
  }

  var queued = false;
  function schedule() {
    if (queued) return;
    queued = true;
    requestAnimationFrame(function () {
      queued = false;
      try { apply(); } catch (e) { console.error('[tile-icons]', e); }
    });
  }

  function start() {
    apply();
    new MutationObserver(schedule).observe(document.body,
      { childList: true, subtree: true, characterData: true });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
/* <<< tile-icons end */

/* >>> tile-icons-fix start */
(function () {
  'use strict';
  if (location.pathname !== '/') return;
  var SIZE = 48, GAP = 14;
  var KEY = /(my[%\s_-]*20?plan|glass|caregivers|medical[%\s_-]*20?plan|medicalplan|float)/i;

  function imp(el, props) {
    Object.keys(props).forEach(function (k) { el.style.setProperty(k, props[k], 'important'); });
  }

  function apply() {
    var seen = [];
    document.querySelectorAll('img').forEach(function (img) {
      var src = img.getAttribute('src') || '';
      if (!KEY.test(src)) return;
      var host = img.closest('a, button');
      if (!host || host.closest('header, nav, .topbar')) return;

      // remove duplicate icons inside the same tile
      var key = (src.match(KEY) || [''])[0].toLowerCase();
      var id = key + '|' + (host.getAttribute('data-i') || host.textContent.trim());
      if (seen.indexOf(id) !== -1) { img.remove(); return; }
      seen.push(id);

      imp(img, {
        'width': SIZE + 'px', 'height': SIZE + 'px',
        'min-width': SIZE + 'px', 'max-width': SIZE + 'px',
        'min-height': SIZE + 'px', 'max-height': SIZE + 'px',
        'margin': '0', 'padding': '0', 'position': 'static',
        'transform': 'none', 'object-fit': 'contain',
        'flex': '0 0 auto', 'display': 'block'
      });

      // wrapper around the image (if any) must not add width or spacing
      var node = img;
      var wrap = img.parentElement;
      if (wrap && wrap !== host && wrap.textContent.trim() === '') {
        imp(wrap, { 'width': SIZE + 'px', 'height': SIZE + 'px', 'min-width': SIZE + 'px',
                    'margin': '0', 'padding': '0', 'flex': '0 0 auto',
                    'display': 'flex', 'align-items': 'center', 'justify-content': 'center' });
        node = wrap;
      }

      imp(host, { 'display': 'flex', 'flex-direction': 'row', 'align-items': 'center',
                  'justify-content': 'center', 'gap': GAP + 'px' });

      // the label must not add its own left margin
      Array.prototype.forEach.call(host.children, function (c) {
        if (c !== node && c.textContent.trim() !== '') imp(c, { 'margin-left': '0', 'margin-right': '0' });
      });

      if (host.firstElementChild !== node) host.insertBefore(node, host.firstChild);
    });
  }

  function debug() {
    document.querySelectorAll('img[src*="aregivers"]').forEach(function (img) {
      console.group('[tile-icons-fix] Caregivers image');
      console.log('computed size:', getComputedStyle(img).width, 'x', getComputedStyle(img).height);
      Array.prototype.forEach.call(document.styleSheets, function (sh) {
        var rules; try { rules = sh.cssRules; } catch (e) { return; }
        Array.prototype.forEach.call(rules, function (r) {
          try {
            if (r.selectorText && img.matches(r.selectorText) && (r.style.width || r.style.height || r.style.margin))
              console.log('rule affecting size:', r.selectorText, '{ width:', r.style.width, 'height:', r.style.height, 'margin:', r.style.margin, '}');
          } catch (e) {}
        });
      });
      console.groupEnd();
    });
  }

  var queued = false;
  function schedule() {
    if (queued) return;
    queued = true;
    requestAnimationFrame(function () { queued = false; try { apply(); } catch (e) { console.error(e); } });
  }

  function start() {
    apply();
    setTimeout(debug, 500);
    new MutationObserver(schedule).observe(document.body, { childList: true, subtree: true, characterData: true });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
/* <<< tile-icons-fix end */

/* >>> store-icons start */
(function () {
  'use strict';
  if (location.pathname.indexOf('/grocery-shopping') !== 0) return;
  var STORES = [{"label":"FairPrice","match":"fairprice","url":"/static/FP.png"},{"label":"Cold Storage","match":"coldstorage","url":"/static/CS.png"},{"label":"Sheng Siong","match":"shengsiong","url":"/static/SS.png"}];
  var H = 56, MAXW = 120, GAP = 18;

  function norm(s) { return (s || '').replace(/[\s_\-]/g, '').toLowerCase(); }
  function imp(el, props) {
    Object.keys(props).forEach(function (k) { el.style.setProperty(k, props[k], 'important'); });
  }

  function apply() {
    var tiles = Array.prototype.filter.call(
      document.querySelectorAll('main a, main button, a.tile, button.tile, .card a, .card button'),
      function (el) { return !el.closest('header, nav, .topbar') && !el.querySelector('a, button'); }
    );
    STORES.forEach(function (st) {
      var hits = tiles.filter(function (el) { return norm(el.textContent).indexOf(st.match) !== -1; });
      if (!hits.length) { console.warn('[store-icons] no tile found for', st.label); return; }
      hits.forEach(function (host) {
        if (host.querySelector('img[data-store-icon]')) return;
        var img = document.createElement('img');
        img.setAttribute('data-store-icon', st.label);
        img.alt = '';
        img.setAttribute('aria-hidden', 'true');
        img.src = st.url;
        img.onerror = function () { console.warn('[store-icons] failed to load', img.src); };
        imp(img, { 'height': H + 'px', 'width': 'auto', 'max-width': MAXW + 'px',
                   'object-fit': 'contain', 'flex': '0 0 auto', 'margin': '0', 'display': 'block' });
        imp(host, { 'display': 'flex', 'flex-direction': 'row', 'align-items': 'center',
                    'justify-content': 'flex-start', 'gap': GAP + 'px' });
        host.insertBefore(img, host.firstChild);
        console.log('[store-icons] added', st.label, '->', st.url);
      });
    });
  }

  var queued = false;
  function schedule() {
    if (queued) return;
    queued = true;
    requestAnimationFrame(function () { queued = false; try { apply(); } catch (e) { console.error('[store-icons]', e); } });
  }
  function start() {
    console.log('[store-icons] running on', location.pathname);
    apply();
    new MutationObserver(schedule).observe(document.body, { childList: true, subtree: true, characterData: true });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
/* <<< store-icons end */