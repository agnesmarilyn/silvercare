"use strict";
// MOCKUP ONLY: the language / text size / display panel, shared by the single-page mockups.
(function () {
  var d = document.createElement("dialog");
  d.className = "panel"; d.id = "panel"; d.setAttribute("aria-labelledby", "languageTitle");
  d.innerHTML = '<div class="sheet"><div class="sheethead"><h2 id="languageTitle">Choose language</h2><button class="close" id="closeLang" aria-label="Close">×</button></div>' +
    '<div class="langopts"><button data-lang="en" aria-pressed="true">English</button><button data-lang="zh" aria-pressed="false">中文</button><button data-lang="ms" aria-pressed="false">Bahasa Melayu</button><button data-lang="ta" aria-pressed="false">தமிழ்</button></div>' +
    '<div class="settings"><span>Text size</span><div><button id="smaller" aria-label="Make text smaller">A−</button><button id="larger" aria-label="Make text larger">A+</button></div></div>' +
    '<div class="settings settings-display"><span>Display settings</span><div class="display-options"><button class="contrast" id="contrast" aria-pressed="false">High contrast</button><button class="dark-mode" id="darkMode" aria-pressed="false">Dark mode</button></div></div></div>';
  document.body.appendChild(d);
  var size = 22;
  function label(t) { document.querySelectorAll("[data-open-lang]").forEach(function (b) { b.textContent = "Language · " + t; }); }
  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-open-lang],#closeLang,[data-lang],#smaller,#larger,#contrast,#darkMode");
    if (b) {
      e.preventDefault();
      if (b.hasAttribute("data-open-lang")) d.showModal();
      if (b.id === "closeLang") d.close();
      if (b.dataset.lang) {
        d.querySelectorAll("[data-lang]").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
        label(b.textContent);
      }
      if (b.id === "smaller" || b.id === "larger") { size = Math.max(18, Math.min(34, size + (b.id === "larger" ? 2 : -2))); document.documentElement.style.setProperty("--base", size + "px"); }
      if (b.id === "contrast") b.setAttribute("aria-pressed", String(document.body.classList.toggle("hc")));
      if (b.id === "darkMode") b.setAttribute("aria-pressed", String(document.body.classList.toggle("dark")));
      return;
    }
    if (e.target === d || d.open && !d.querySelector(".sheet").contains(e.target) && d.contains(e.target)) d.close();
  });
  // Tap anywhere outside the panel to close it.
  d.addEventListener("click", function (e) {
    var r = d.querySelector(".sheet").getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) d.close();
  });
})();
