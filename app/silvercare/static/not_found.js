const translations = JSON.parse(document.getElementById("translations").textContent);
const PAGE_LANGUAGES = { en: "en-SG", zh: "zh-SG", ta: "ta-SG" };
const STORAGE_LANGUAGE = "silvercare-language";

function setLanguage(language) {
  const words = translations[language];
  document.documentElement.lang = PAGE_LANGUAGES[language];
  document.querySelectorAll("[data-i]").forEach((element) => {
    element.textContent = words[element.dataset.i];
  });
  document.querySelectorAll("[data-lang]").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.lang === language));
  });
  try {
    window.localStorage.setItem(STORAGE_LANGUAGE, language);
  } catch {
    // The browser may block saving; the page still works, it just forgets.
  }
}

document.querySelectorAll("[data-lang]").forEach((button) => {
  button.addEventListener("click", () => setLanguage(button.dataset.lang));
});

let savedLanguage = null;
try {
  savedLanguage = window.localStorage.getItem(STORAGE_LANGUAGE);
} catch {
  savedLanguage = null;
}
if (savedLanguage && Object.hasOwn(translations, savedLanguage)) {
  setLanguage(savedLanguage);
}
