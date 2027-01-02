const WEATHER_ICONS = {
  sun: `<svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="#facc15" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4" fill="#facc15"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>`,
  moon: `<svg viewBox="0 0 24 24" width="28" height="28" fill="#e2e8f0"><path d="M21 12.79A9 9 0 1 1 11.21 3a7 7 0 0 0 9.79 9.79z"/></svg>`,
  cloud: `<svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="#94a3b8" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.5 19H9a5 5 0 1 1 1.2-9.85A4 4 0 0 1 18 11a3 3 0 0 1-.5 8z" fill="#cbd5e1"/></svg>`,
  rain: `<svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.5 19H9a5 5 0 1 1 1.2-9.85A4 4 0 0 1 18 11a3 3 0 0 1-.5 8z" fill="#94a3b8" stroke="#cbd5e1"/><path d="M9 19l-1 3M13 19l-1 3M17 19l-1 3" stroke="#60a5fa"/></svg>`,
  snow: `<svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="#94a3b8" stroke-width="2" stroke-linecap="round"><path d="M17.5 15H9a5 5 0 1 1 1.2-9.85A4 4 0 0 1 18 7a3 3 0 0 1-.5 8z" fill="#cbd5e1" stroke="#94a3b8"/><path d="M8 18v4M6.3 19l3.4 2M9.7 19l-3.4 2M16 18v4M14.3 19l3.4 2M17.7 19l-3.4 2"/></svg>`,
  thunder: `<svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="#64748b" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.5 15H9a5 5 0 1 1 1.2-9.85A4 4 0 0 1 18 7a3 3 0 0 1-.5 8z" fill="#94a3b8" stroke="#64748b"/><path d="m13 14-3 5h3l-1 4 5-7h-3l1-2z" fill="#475569" stroke="#475569"/></svg>`
};

const WEATHER_LABELS = {
  en: {
    clear: "Clear",
    mainlyClear: "Mainly clear",
    partlyCloudy: "Partly cloudy",
    overcast: "Overcast",
    fog: "Fog",
    drizzle: "Drizzle",
    rain: "Rain",
    snow: "Snow",
    showers: "Showers",
    thunder: "Thunderstorm",
    singapore: "Singapore",
  },
  zh: {
    clear: "\u6674\u6717",
    mainlyClear: "\u5927\u90e8\u5206\u6674\u6717",
    partlyCloudy: "\u591a\u4e91",
    overcast: "\u9634\u5929",
    fog: "\u96fe",
    drizzle: "\u6bdb\u6bdb\u96e8",
    rain: "\u96e8",
    snow: "\u96ea",
    showers: "\u9635\u96e8",
    thunder: "\u96f7\u9635\u96e8",
    singapore: "\u65b0\u52a0\u5761",
  },
  ms: {
    clear: "Cerah",
    mainlyClear: "Sebahagian besar cerah",
    partlyCloudy: "Separa mendung",
    overcast: "Mendung",
    fog: "Berkabus",
    drizzle: "Gerimis",
    rain: "Hujan",
    snow: "Salji",
    showers: "Hujan lebat",
    thunder: "Ribut petir",
    singapore: "Singapura",
  },
  ta: {
    clear: "\u0ba4\u0bc6\u0bb3\u0bbf\u0bb5\u0bbe\u0ba9\u0ba4\u0bc1",
    mainlyClear: "\u0baa\u0bc6\u0bb0\u0bc1\u0bae\u0bcd\u0baa\u0bbe\u0bb2\u0bc1\u0bae\u0bcd \u0ba4\u0bc6\u0bb3\u0bbf\u0bb5\u0bbe\u0ba9\u0ba4\u0bc1",
    partlyCloudy: "\u0baa\u0bbe\u0ba4\u0bbf \u0bae\u0bc7\u0b95\u0bae\u0bc2\u0b9f\u0bcd\u0b9f\u0bae\u0bcd",
    overcast: "\u0bae\u0bc7\u0b95\u0bae\u0bc2\u0b9f\u0bcd\u0b9f\u0bae\u0bcd",
    fog: "\u0bae\u0bc2\u0b9f\u0bc1\u0baa\u0ba9\u0bbf",
    drizzle: "\u0ba4\u0bc2\u0bb1\u0bb2\u0bcd",
    rain: "\u0bae\u0bb4\u0bc8",
    snow: "\u0baa\u0ba9\u0bbf",
    showers: "\u0b9a\u0bbe\u0bb0\u0bb2\u0bcd",
    thunder: "\u0b87\u0b9f\u0bbf \u0bae\u0bb4\u0bc8",
    singapore: "\u0b9a\u0bbf\u0b99\u0bcd\u0b95\u0baa\u0bcd\u0baa\u0bc2\u0bb0\u0bcd",
  },
};

const DEFAULT_COORDS = { latitude: 1.3343, longitude: 103.8563, isDefault: true };

function getLangKey() {
  const raw = (document.documentElement.lang || "en-SG").toLowerCase();
  if (raw.startsWith("zh")) return "zh";
  if (raw.startsWith("ms")) return "ms";
  if (raw.startsWith("ta")) return "ta";
  return "en";
}

function updateDateTime() {
  const dateEl = document.getElementById("weather-date");
  const timeEl = document.getElementById("weather-time");
  if (!dateEl || !timeEl) return;

  const lang = document.documentElement.lang || "en-SG";
  const now = new Date();

  dateEl.textContent = new Intl.DateTimeFormat(lang, {
    timeZone: "Asia/Singapore",
    weekday: lang.startsWith("zh") ? "long" : "short",
    day: "numeric",
    month: "short",
    year: "numeric"
  }).format(now);

  timeEl.textContent = new Intl.DateTimeFormat(lang, {
    timeZone: "Asia/Singapore",
    hour: "numeric",
    minute: "2-digit",
    hour12: true
  }).format(now);
}

function getCurrentCoords() {
  return new Promise((resolve) => {
    if (!navigator.geolocation) {
      resolve(DEFAULT_COORDS);
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => resolve({
        latitude: pos.coords.latitude,
        longitude: pos.coords.longitude,
        isDefault: false
      }),
      () => resolve(DEFAULT_COORDS),
      { enableHighAccuracy: false, timeout: 6000, maximumAge: 15 * 60 * 1000 }
    );
  });
}

async function getCountryName(coords, langKey) {
  const fallback = WEATHER_LABELS[langKey].singapore;
  if (coords.isDefault) return fallback;
  try {
    const url = `https://api.bigdatacloud.net/data/reverse-geocode-client?latitude=${encodeURIComponent(coords.latitude)}&longitude=${encodeURIComponent(coords.longitude)}&localityLanguage=${encodeURIComponent(langKey)}`;
    const res = await fetch(url);
    if (!res.ok) return fallback;
    const data = await res.json();
    return data.countryName || fallback;
  } catch {
    return fallback;
  }
}

async function updateWeather() {
  const infoEl = document.getElementById("weather-info");
  const sepEl = document.getElementById("weather-sep-2");
  const iconEl = document.getElementById("weather-icon");
  if (!infoEl || !iconEl) return;

  const langKey = getLangKey();
  const labels = WEATHER_LABELS[langKey];
  const coords = await getCurrentCoords();
  const country = await getCountryName(coords, langKey);

  const weatherUrl = `https://api.open-meteo.com/v1/forecast?latitude=${encodeURIComponent(coords.latitude)}&longitude=${encodeURIComponent(coords.longitude)}&current=temperature_2m,weather_code,is_day&timezone=auto`;

  fetch(weatherUrl)
    .then((r) => r.json())
    .then((data) => {
      const c = data.current;
      const code = c.weather_code;
      const temp = Math.round(c.temperature_2m);
      const isDay = c.is_day === 1;

      if (code >= 95 && code <= 99) {
        iconEl.innerHTML = WEATHER_ICONS.thunder;
      } else if (
        (code >= 71 && code <= 77) ||
        (code >= 85 && code <= 86)
      ) {
        iconEl.innerHTML = WEATHER_ICONS.snow;
      } else if (
        (code >= 51 && code <= 67) ||
        (code >= 80 && code <= 82)
      ) {
        iconEl.innerHTML = WEATHER_ICONS.rain;
      } else if (code === 2 || code === 3 || code === 45 || code === 48) {
        iconEl.innerHTML = WEATHER_ICONS.cloud;
      } else {
        iconEl.innerHTML = isDay ? WEATHER_ICONS.sun : WEATHER_ICONS.moon;
      }

      let label;

      if (code === 0) label = labels.clear;
      else if (code === 1) label = labels.mainlyClear;
      else if (code === 2) label = labels.partlyCloudy;
      else if (code === 3) label = labels.overcast;
      else if (code === 45 || code === 48) label = labels.fog;
      else if (code >= 51 && code <= 57) label = labels.drizzle;
      else if (code >= 61 && code <= 67) label = labels.rain;
      else if (code >= 71 && code <= 77) label = labels.snow;
      else if (code >= 80 && code <= 82) label = labels.showers;
      else if (code >= 85 && code <= 86) label = labels.snow;
      else if (code >= 95) label = labels.thunder;
      else label = labels.clear;

      infoEl.textContent = `${temp}\u00b0C \u00b7 ${label} \u00b7 ${country}`;
      sepEl.hidden = false;
    })
    .catch(() => {
      sepEl.hidden = true;
    });
}

function refreshAll() {
  updateDateTime();
  updateWeather();
}

refreshAll();
setInterval(updateDateTime, 60 * 1000);
setInterval(updateWeather, 15 * 60 * 1000);

new MutationObserver(refreshAll).observe(document.documentElement, {
  attributes: true,
  attributeFilter: ["lang"]
});

// Keep the weather text at 18px and wrap when the bar is too narrow.
(function () {
  const strip = document.getElementById("today-weather");
  if (!strip) return;

  function fit() {
    const content = strip.querySelector(".weather-content");
    if (!content) return;

    strip.classList.remove("weather-wrap");
    if (content.scrollWidth > content.clientWidth) {
      strip.classList.add("weather-wrap");
    }
  }

  new MutationObserver(fit).observe(strip, {
    childList: true,
    subtree: true,
    characterData: true
  });

  window.addEventListener("resize", fit);
  if (document.fonts) document.fonts.ready.then(fit);
  fit();
})();

