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
      if (element.dataset.i === "databaseWakingTitle") {
        const lineBreaks = {
          en: ["The system", "is starting up"],
          ms: ["Sistem sedang", "dimulakan"],
          ta: ["\u0b95\u0ba3\u0bbf\u0ba9\u0bbf", "\u0ba4\u0bca\u0b9f\u0b99\u0bcd\u0b95\u0bc1\u0b95\u0bbf\u0bb1\u0ba4\u0bc1"]
        };

        const lines = lineBreaks[language];

        if (lines) {
          element.replaceChildren(
            document.createTextNode(lines[0]),
            document.createElement("br"),
            document.createTextNode(lines[1])
          );
        } else {
          element.textContent = value;
        }
      } else {
        element.textContent = value;
      }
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
