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
    element.textContent = words[element.dataset.i];
  });
  message.placeholder = words[message.dataset.placeholder];
  message.setAttribute("aria-label", words[message.dataset.placeholder]);
  document.querySelectorAll("[data-lang]").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.lang === language));
  });
  if (medicationTakenAt) {
    updateTakenAt();
  }
  savePreference(STORAGE.language, language);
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
  medicationActions.querySelectorAll("button").forEach((button) => {
    button.hidden = isTaken;
  });
  takenState.hidden = !isTaken;
  homeMedicationSchedule.hidden = isTaken;
  homeMedicationTaken.hidden = !isTaken;
  medicationCard.classList.toggle("is-taken", isTaken);
  if (isTaken) {
    updateTakenAt();
    showNotice("demoSeen");
    undoMedicationButton.focus();
  } else {
    takeMedicationButton.focus();
  }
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

function toggleDarkMode() {
  const isOn = document.body.classList.toggle("dark");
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
onClick("[data-notice]", (button) => showNotice(button.dataset.notice));
onClick("[data-medication-action]", (button) => {
  setMedicationTaken(button.dataset.medicationAction === "taken");
});
onClick(".phrase", selectPhrase);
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
  darkModeButton.setAttribute("aria-pressed", "true");
}
