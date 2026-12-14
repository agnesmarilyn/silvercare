const translations = JSON.parse(document.getElementById("translations").textContent);
const PAGE_LANGUAGES = { en: "en-SG", zh: "zh-SG", ta: "ta-SG" };
const MIN_TEXT_SIZE = 18;
const MAX_TEXT_SIZE = 30;
const NOTICE_MS = 6000;
const STORAGE = {
  language: "silvercare-language",
  textSize: "silvercare-text-size",
  contrast: "silvercare-high-contrast",
};

const languagePanel = document.getElementById("panel");
const notice = document.getElementById("status");
const message = document.getElementById("message");
const contrastButton = document.getElementById("contrast");
const phrases = document.querySelectorAll(".phrase");

let language = "en";
let textSize = 22;
let noticeTimer;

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
    element.textContent = words[element.dataset.i];
  });
  message.placeholder = words[message.dataset.placeholder];
  message.setAttribute("aria-label", words[message.dataset.placeholder]);
  document.querySelectorAll("[data-lang]").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.lang === language));
  });
  savePreference(STORAGE.language, language);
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

onClick("[data-open]", (button) => showScreen(button.dataset.open));
onClick("[data-lang]", (button) => setLanguage(button.dataset.lang));
onClick("[data-notice]", (button) => showNotice(button.dataset.notice));
onClick(".phrase", selectPhrase);
onClick("#send", sendRequest);
onClick("#larger", () => changeTextSize(2));
onClick("#smaller", () => changeTextSize(-2));
onClick("#contrast", toggleContrast);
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
