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

function setLanguage(newLanguage) {
  document.documentElement.lang = PAGE_LANGUAGES[newLanguage];
  document.querySelectorAll("[data-i]").forEach((element) => {
    element.textContent = translations[newLanguage][element.dataset.i];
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

function toggleDarkMode() {
  const isOn = document.body.classList.toggle("dark");
  darkModeButton.setAttribute("aria-pressed", String(isOn));
  savePreference(STORAGE.darkMode, String(isOn));
}

document.getElementById("openLang").addEventListener("click", () => languagePanel.showModal());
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
