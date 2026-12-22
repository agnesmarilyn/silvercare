const WEATHER_ICONS = {
  sun: `<svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="#facc15" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4" fill="#facc15"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>`,
  moon: `<svg viewBox="0 0 24 24" width="28" height="28" fill="#e2e8f0"><path d="M21 12.79A9 9 0 1 1 11.21 3a7 7 0 0 0 9.79 9.79z"/></svg>`,
  cloud: `<svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="#94a3b8" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.5 19H9a5 5 0 1 1 1.2-9.85A4 4 0 0 1 18 11a3 3 0 0 1-.5 8z" fill="#cbd5e1"/></svg>`,
  rain: `<svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.5 19H9a5 5 0 1 1 1.2-9.85A4 4 0 0 1 18 11a3 3 0 0 1-.5 8z" fill="#94a3b8" stroke="#cbd5e1"/><path d="M9 19l-1 3M13 19l-1 3M17 19l-1 3" stroke="#60a5fa"/></svg>`
};

const WEATHER_LABELS = {
  en: { rainy: "Rainy", cloudy: "Partly Cloudy", partlySunny: "Partly Sunny", sunny: "Sunny", clear: "Clear", singapore: "Singapore" },
  zh: { rainy: "??", cloudy: "??", partlySunny: "????", sunny: "??", clear: "??", singapore: "???" },
  ms: { rainy: "Hujan", cloudy: "Sebahagian Mendung", partlySunny: "Sebahagian Cerah", sunny: "Cerah", clear: "Cerah", singapore: "Singapura" },
  ta: { rainy: "???", cloudy: "????? ??????????", partlySunny: "????? ??????", sunny: "??????", clear: "??????? ?????", singapore: "???????????" }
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
    weekday: "long",
    day: "numeric",
    month: "long",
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
      const isRain = code >= 51;
      const isCloudy = !isRain && code >= 3;
      const isPartlySunny = !isRain && code === 2;
      const isDay = c.is_day === 1;

      if (isRain) {
        iconEl.innerHTML = WEATHER_ICONS.rain;
      } else if (isCloudy) {
        iconEl.innerHTML = WEATHER_ICONS.cloud;
      } else {
        iconEl.innerHTML = isDay ? WEATHER_ICONS.sun : WEATHER_ICONS.moon;
      }

      const label = isRain
        ? labels.rainy
        : isCloudy
          ? labels.cloudy
          : isPartlySunny
            ? labels.partlySunny
            : isDay
              ? labels.sunny
              : labels.clear;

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
