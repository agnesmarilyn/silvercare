(function () {
  var f = document.getElementById('assistance-form');
  var tiles = f.querySelectorAll('[data-help-option]');
  var hid = document.getElementById('gh-selected');
  var msg = document.getElementById('gh-message');
  var err = document.getElementById('gh-error');
  function sync() {
    var v = [];
    tiles.forEach(function (t) {
      if (t.getAttribute('aria-pressed') === 'true') v.push(t.getAttribute('data-help-option'));
    });
    hid.value = v.join(', ');
    return v;
  }
  tiles.forEach(function (t) {
    t.addEventListener('click', function () {
      t.setAttribute('aria-pressed', t.getAttribute('aria-pressed') === 'true' ? 'false' : 'true');
      sync(); err.hidden = true;
    });
  });
  f.addEventListener('submit', function (e) {
    if (!sync().length && !msg.value.trim()) { e.preventDefault(); err.hidden = false; }
  });
})();
/* === SilverCare /get-help Light & Dark Mode Toggle + Main Page Sync === */
(function () {
  var DARK_KEY = "silvercare-dark-mode";

  function readDarkPreference() {
    try {
      var val = localStorage.getItem(DARK_KEY);
      if (val === "true") return true;
      if (val === "false") return false;
    } catch (e) {}
    return false;
  }

  function applyDarkState(isDark) {
    document.documentElement.classList.toggle("dark", isDark);
    document.documentElement.setAttribute("data-theme", isDark ? "dark" : "light");
    if (document.body) {
      document.body.classList.toggle("dark", isDark);
    }
    var btn = document.getElementById("gh-theme-toggle");
    if (btn) {
      btn.innerHTML = isDark ? "&#9728;&#65039; Light mode" : "&#127769; Dark mode";
      btn.setAttribute("aria-pressed", String(isDark));
    }
  }

  function setDarkPreference(isDark) {
    try {
      localStorage.setItem(DARK_KEY, String(isDark));
    } catch (e) {}
    applyDarkState(isDark);
  }

  function initThemeSync() {
    applyDarkState(readDarkPreference());
    var btn = document.getElementById("gh-theme-toggle");
    if (btn && !btn.dataset.boundTheme) {
      btn.dataset.boundTheme = "1";
      btn.addEventListener("click", function () {
        setDarkPreference(!readDarkPreference());
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initThemeSync);
  } else {
    initThemeSync();
  }

  window.addEventListener("storage", function (e) {
    if (e.key === DARK_KEY) {
      applyDarkState(e.newValue === "true");
    }
  });
})();
