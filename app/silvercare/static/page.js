const translations = JSON.parse(document.getElementById("translations").textContent);
const PAGE_LANGUAGES = { en: "en-SG", zh: "zh-SG", ms: "ms-SG", ta: "ta-SG" };
const MIN_TEXT_SIZE = 18;
const MAX_TEXT_SIZE = 30;
const STORAGE = {
  language: "silvercare-language",
  textSize: "silvercare-text-size",
  contrast: "silvercare-high-contrast",
  darkMode: "silvercare-dark-mode",
};

const languagePanel = document.getElementById("panel");
const contrastButton = document.getElementById("contrast");
const darkModeButton = document.getElementById("darkMode");
const lightModeButton = document.getElementById("lightMode");

let textSize = 22;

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

function fillTemplate(text, element) {
  return text.replace(/\{(\w+)\}/g, (match, name) =>
    element.dataset[name] === undefined ? match : element.dataset[name]
  );
}

function formatDateTime(value, options) {
  const locale = document.documentElement.lang || "en-SG";
  try {
    const formatter = new Intl.DateTimeFormat(locale, {
      timeZone: "Asia/Singapore",
      ...options,
    });

    const date = new Date(value);

    if (locale.toLowerCase().startsWith("zh") && options.month) {
      const chineseMonths = [
        "\u4e00\u6708", "\u4e8c\u6708", "\u4e09\u6708", "\u56db\u6708",
        "\u4e94\u6708", "\u516d\u6708", "\u4e03\u6708", "\u516b\u6708",
        "\u4e5d\u6708", "\u5341\u6708", "\u5341\u4e00\u6708", "\u5341\u4e8c\u6708",
      ];

      const monthNumber = Number(
        new Intl.DateTimeFormat("en-US", {
          timeZone: "Asia/Singapore",
          month: "numeric",
        }).format(date)
      );

      return formatter.formatToParts(date)
        .map((part) => {
          if (part.type === "month") {
            return chineseMonths[monthNumber - 1].slice(0, -1);
          }
          return part.value;
        })
        .join("");
    }

    return formatter.format(date);
  } catch {
    return value;
  }
}

function setLanguage(newLanguage) {
  const dict = translations[newLanguage];
  if (!dict) return;

  document.documentElement.lang = PAGE_LANGUAGES[newLanguage] || newLanguage;
  document.querySelectorAll("[data-i]").forEach((element) => {
    const key = element.dataset.i;
    let value = Object.hasOwn(dict, key) ? dict[key] : undefined;
    if (value === undefined) {
      return;
    }
    if (element.dataset.n !== undefined) {
      const singular = `${key}One`;
      if (element.dataset.n === "1" && Object.hasOwn(dict, singular)) {
        value = dict[singular];
      }
    }
    element.textContent = fillTemplate(value, element);
  });
  // Titles and places come from the database in English. Look each one up in the
  // language file; if there is no entry (for example a new activity), keep the
  // text the server sent.
  document.querySelectorAll("[data-db]").forEach((element) => {
    if (element.dataset.original === undefined) {
      element.dataset.original = element.textContent;
    }
    const original = element.dataset.original;
    const key = element.dataset.db;
    const hasVal = Object.hasOwn(dict, key) && dict[key] !== undefined && dict[key] !== "";
    const leadingSpace = original.match(/^\s*/)[0];
    element.textContent = hasVal ? leadingSpace + dict[key] : original;
  });
  document.querySelectorAll("[data-getting-there]").forEach((element) => {
    const target = element.querySelector(".getting-there-text");
    if (!target) return;
    if (element.dataset.originalGt === undefined) {
      element.dataset.originalGt = target.textContent;
    }
    const key = "gt:" + element.dataset.gettingThere;
    const hasVal = Object.hasOwn(dict, key) && dict[key] !== undefined && dict[key] !== "";
        const instruction = String(
      hasVal ? dict[key] : element.dataset.originalGt
    ).trim();

    const fullStop = newLanguage === "zh" ? "\u3002" : ".";

    target.textContent = instruction
      ? instruction.replace(/[.\u3002]+$/, "") + fullStop
      : "";
  });
  document.querySelectorAll("[data-datetime]").forEach((element) => {
    element.textContent = formatDateTime(element.dataset.datetime, {
      weekday: "long",
      day: "numeric",
      month: "short",
      year: "numeric",
      hour: "numeric",
      minute: "2-digit",
    });
  });
  document.querySelectorAll("[data-date]").forEach((element) => {
    element.textContent = formatDateTime(element.dataset.date, {
      weekday: "long",
      day: "numeric",
      month: "short",
      year: "numeric",
    });
  });
  document.querySelectorAll("[data-time]").forEach((element) => {
    element.textContent = formatDateTime(element.dataset.time, {
      hour: "numeric",
      minute: "2-digit",
    });
  });
  document.querySelectorAll("[data-lang]").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.lang === newLanguage));
  });
  savePreference(STORAGE.language, newLanguage);
}

function changeTextSize(change) {
  textSize = Math.min(MAX_TEXT_SIZE, Math.max(MIN_TEXT_SIZE, textSize + change));
  document.documentElement.style.setProperty("--base", `${textSize}px`);
  savePreference(STORAGE.textSize, String(textSize));
}

function toggleContrast() {
  const isOn = document.body.classList.toggle("hc");
  contrastButton.setAttribute("aria-pressed", String(isOn));
  savePreference(STORAGE.contrast, String(isOn));
}

function setDarkMode(isOn) {
  document.body.classList.toggle("dark", isOn);
  document.documentElement.classList.toggle("dark", isOn);
  darkModeButton.setAttribute("aria-pressed", String(isOn));
  lightModeButton.setAttribute("aria-pressed", String(!isOn));
  savePreference(STORAGE.darkMode, String(isOn));
}

function toggleDarkMode() {
  setDarkMode(!document.body.classList.contains("dark"));
}

document.getElementById("openLang").addEventListener("click", () => languagePanel.showModal());
document.querySelectorAll("[data-open-language]").forEach((button) => {
  button.addEventListener("click", () => languagePanel.showModal());
});

// A second tap on Save is ignored while the first is on its way. On the password form
// it would carry the old session number, and sign the person out.
document.querySelectorAll("form[data-send-once]").forEach((form) => {
  let sent = false;
  form.addEventListener("submit", (event) => {
    if (sent) event.preventDefault();
    sent = true;
  });
  // Coming back with the Back button must not leave the form stuck.
  window.addEventListener("pageshow", (event) => {
    if (event.persisted) sent = false;
  });
});

document.getElementById("closeLang").addEventListener("click", () => languagePanel.close());
languagePanel.addEventListener("click", (event) => {
  if (event.target === languagePanel) {
    languagePanel.close();
  }
});
document.querySelectorAll("[data-lang]").forEach((button) => {
  button.addEventListener("click", () => setLanguage(button.dataset.lang));
});
document.getElementById("larger").addEventListener("click", () => changeTextSize(2));
document.getElementById("smaller").addEventListener("click", () => changeTextSize(-2));
contrastButton.addEventListener("click", toggleContrast);
darkModeButton.addEventListener("click", toggleDarkMode);
lightModeButton.addEventListener("click", () => setDarkMode(false));

const savedLanguage = loadPreference(STORAGE.language);
if (savedLanguage && Object.hasOwn(translations, savedLanguage)) {
  setLanguage(savedLanguage);
}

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
  setDarkMode(true);
}
