const translations = JSON.parse(document.getElementById("translations").textContent);
const PAGE_LANGUAGES = { en: "en-SG", zh: "zh-SG", ms: "ms-SG", ta: "ta-SG" };
const STORAGE_LANGUAGE = "silvercare-language";

function setLanguage(language) {
  const words = translations[language];
  if (!words) return;

  document.documentElement.lang = PAGE_LANGUAGES[language];

  document.querySelectorAll("[data-i]").forEach((element) => {
    const value = words[element.dataset.i];
    if (typeof value === "string") {
      element.textContent = value;
    }
  });

  document.title = `${words.databaseWakingTitle} \u00b7 SilverCare SG`;

  document.querySelectorAll("[data-lang]").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.lang === language));
  });

  try {
    window.localStorage.setItem(STORAGE_LANGUAGE, language);
  } catch {
    // The page still works if browser storage is unavailable.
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

setLanguage(savedLanguage && Object.hasOwn(translations, savedLanguage) ? savedLanguage : "en");
