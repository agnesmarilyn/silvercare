"use strict";
// MOCKUP ONLY. All data below is made up; state lives in memory and resets on reload.
var root = document.getElementById("root");
var statusBox = document.getElementById("status");
var A = "../../../app/silvercare/static/art/";

function fresh() {
  return {
    user: null, // {role, name, username}
    message: "",
    activities: [
      { id: 1, title: "Chair yoga", when: "Wed 16 Dec, 10:00 am", place: "Ang Mo Kio Community Club", left: 3, booked: true, icon: "chair-yoga-seniors.svg", day: "today" },
      { id: 2, title: "Community garden visit", when: "Thu 17 Dec, 2:00 pm", place: "Bishan Community Garden", left: 5, booked: true, icon: "sunflower.png", day: "Thu 17 Dec" },
      { id: 3, title: "Kampung makan lunch", when: "Fri 18 Dec, 12:00 pm", place: "Toa Payoh Community Club", left: 0, booked: false, icon: "kampung-makan.png", day: "Fri 18 Dec" },
      { id: 4, title: "Watercolour painting", when: "Sat 19 Dec, 10:00 am", place: "Bishan Library", left: 8, booked: false, icon: "watercolour-palette.png", day: "Sat 19 Dec" }
    ],
    reminders: [
      { id: 1, title: "Take your afternoon medication", when: "Today, 2:00 pm", seen: false },
      { id: 2, title: "Doctor visit at Ang Mo Kio Polyclinic", when: "Mon 21 Dec, 9:30 am", seen: false },
      { id: 3, title: "Chair yoga starts at 10:00 am", when: "Today, 8:00 am", seen: true }
    ],
    care: [
      { id: 1, type: "Ride", message: "A ride to the polyclinic on Monday morning.", when: "15 Dec, 4:10 pm", status: "Submitted", senior: "Kumar Pillay" },
      { id: 2, type: "Help at home", message: "Please help change a light bulb.", when: "12 Dec, 9:00 am", status: "Done", senior: "Kumar Pillay" },
      { id: 3, type: "Help with booking", message: "Book the painting class for me.", when: "16 Dec, 8:45 am", status: "Submitted", senior: "Mei Lin Tan" }
    ]
  };
}
var S = fresh();

function esc(t) { var d = document.createElement("div"); d.textContent = t; return d.innerHTML; }
function toast(t) { statusBox.textContent = t; statusBox.classList.add("show"); clearTimeout(toast.t); toast.t = setTimeout(function () { statusBox.classList.remove("show"); }, 2500); }
function go(h) { location.hash = h; }

function nav(route) {
  var u = S.user, links = [["home", "Home"], ["activities", "Activities"]];
  if (u.role === "Senior") links.push(["bookings", "My bookings"], ["care", "Ask for help"], ["reminders", "Reminders"]);
  else links.push(["admin", "Admin"], ["admin/care", "Care requests"]);
  links.push(["account", "Your account"]);
  return '<nav class="page-nav" aria-label="Main">' + links.map(function (l) {
    return '<a href="#' + l[0] + '"' + (l[0] === route ? ' class="on"' : "") + ">" + l[1] + "</a>";
  }).join("") + "</nav>";
}
function plainPage(route, body) {
  return '<header class="top"><a class="brand" href="#home" style="color:inherit;text-decoration:none"><img class="art-logo" alt="" src="' + A + 'logo.svg"><span>SilverCare</span></a>' + nav(route) + '</header><main class="page">' +
    (S.message ? '<p class="page-message" role="status">' + esc(S.message) + "</p>" : "") + body + "</main>";
}
function card(a, extra, tag) {
  return '<article class="today-event' + (a.full ? " is-full" : "") + '"><div>' + (tag ? '<span class="tag">' + tag + "</span>" : "") +
    "<h2>" + esc(a.title) + "</h2><p>" + esc(a.when) + "<br>" + esc(a.place) + "</p></div>" + (extra || "") + "</article>";
}

var views = {
  login: function () {
    return '<header class="top"><span class="brand"><img class="art-logo" alt="" src="' + A + 'logo.svg"><span>SilverCare</span></span><a class="help" href="#care-help">Need help?</a></header>' +
      '<main><section class="card"><h1>Welcome to SilverCare</h1>' +
      '<a class="btn" href="#singpass">Log in with Singpass<small>(mockup)</small></a><p class="or">or use your SilverCare username</p>' +
      '<form id="loginForm"><label class="field">Username<input id="u" value="kumar.pillay" autocomplete="off"></label>' +
      '<label class="field">Password<input id="p" type="password" value="mockup-password" autocomplete="off"></label>' +
      '<button class="btn alt" type="submit">Sign in</button></form>' +
      '<p class="small">Mockup tip: any password works. Use <b>admin1</b> as the username to see the administrator side.</p></section></main>';
  },
  singpass: function () {
    return '<main><div class="sp"><div class="notice-sp">MOCKUP: this is not the real Singpass</div><h2>Singpass</h2><div style="color:#666">SilverCare is asking you to log in</div>' +
      '<div class="qr"><span>QR CODE (MOCKUP)</span></div><div style="font-size:.9rem;color:#555">Open the Singpass app on your phone and scan this code</div>' +
      '<button class="btn" id="spSim" type="button">Pretend I scanned it</button><a class="btn alt" href="#login">Cancel and go back to SilverCare</a></div></main>';
  },
  home: function () {
    var u = S.user;
    if (u.role !== "Senior") return views.admin();
    var mine = S.activities.filter(function (a) { return a.booked; });
    var cards = mine.slice(0, 2).map(function (a, i) {
      return '<article class="today-event"><div><span class="tag">' + (a.day === "today" ? "TODAY · BOOKED" : "COMING UP · " + esc(a.day)) + '</span><div class="activity-title"><h2>' + esc(a.title) +
        '</h2><img class="activity-icon" alt="" src="' + A + a.icon + '"></div><p>' + esc(a.when.split(", ")[1]) + " · " + esc(a.place) + "</p></div></article>";
    }).join("");
    if (!mine.length) cards = '<article class="today-event"><div><h2>No plans yet</h2><p>Tap "Find activities" to join something.</p></div></article>';
    var med = S.reminders[0];
    var medCard = '<article class="today-event today-medication" role="button" tabindex="0" data-go="reminders"><div class="today-medication-copy"><span class="tag">UPCOMING MEDICATION</span><h2>Medication reminder</h2>' +
      '<p class="today-medication-schedule"><span class="time-icon" aria-hidden="true">☀</span> <span>' + (med.seen ? "Seen · " : "") + "Today · 2:00 pm · Afternoon</span></p></div>" +
      '<span class="art-pill-wrap" aria-hidden="true"><img class="art-pill" alt="" src="' + A + 'pill.svg"></span><span class="home-medication-chevron" aria-hidden="true">›</span></article>';
    return '<header class="top"><a class="brand" href="#home" style="color:inherit;text-decoration:none"><img class="art-logo" alt="" src="' + A + 'logo.svg"><span>SilverCare</span></a><a class="help" href="#care">Need help?</a></header>' +
      '<main><section class="home"><section class="today"><img class="art-garden" alt="" src="' + A + 'silvercare-banner.jpeg"><h1>Hello, ' + esc(u.name) + '</h1><div class="today-list">' + cards + medCard + "</div></section>" +
      '<div class="tiles"><a class="tile" href="#bookings">My plans</a><a class="tile" href="#activities">Find activities</a>' +
      '<span class="tile tile-soon" aria-disabled="true">My caregivers<small>Coming soon</small></span><a class="tile" href="#reminders">Medication plan</a><a class="tile" href="#care">Get help</a></div>' +
      '<div class="links"><a class="language" href="#account">Your account</a></div></section></main>';
  },
  activities: function () {
    var senior = S.user.role === "Senior";
    var list = S.activities.map(function (a) {
      var places = a.left === 0 ? "Full" : a.left + " places left";
      var extra = "";
      if (senior) {
        if (a.booked) extra = '<span class="tag">You are booked</span>';
        else if (a.left > 0) extra = '<button class="page-button" data-book="' + a.id + '">Book<span class="visually-hidden"> ' + esc(a.title) + "</span></button>";
      }
      return card({ title: a.title, when: a.when, place: a.place, full: a.left === 0 }, extra, places);
    }).join("");
    return plainPage("activities", '<section class="today"><h1>Find activities</h1><div class="today-list">' + list + "</div></section>");
  },
  bookings: function () {
    var mine = S.activities.filter(function (a) { return a.booked; });
    var body = mine.length ? '<div class="today-list">' + mine.map(function (a) {
      return card(a, '<button class="page-button" data-cancel="' + a.id + '">Cancel<span class="visually-hidden"> ' + esc(a.title) + "</span></button>");
    }).join("") + "</div>" : '<p>You have no bookings yet. <a href="#activities">Find an activity</a> to join.</p>';
    return plainPage("bookings", '<section class="today"><h1>My bookings</h1>' + body + "</section>");
  },
  care: function () {
    var mine = S.care.filter(function (c) { return c.senior === "Kumar Pillay"; });
    var types = ["Ride", "Help with booking", "Help at home", "Send a text"];
    var list = mine.length ? '<div class="today-list">' + mine.map(function (c) {
      return '<article class="today-event"><div><span class="tag">' + c.status + "</span><h3>" + esc(c.type) + "</h3><p>" + esc(c.message) + "</p><p>Sent " + c.when + "</p></div>" +
        (c.status === "Submitted" ? '<button class="page-button" data-ccancel="' + c.id + '">Cancel<span class="visually-hidden"> ' + esc(c.type) + " request</span></button>" : "") + "</article>";
    }).join("") + "</div>" : "<p>You have not asked for help yet.</p>";
    return plainPage("care", '<section class="today"><h1>Ask for help</h1><form class="care-form" id="careForm"><fieldset><legend>What kind of help do you need?</legend>' +
      types.map(function (t, i) { return '<label class="care-choice"><input type="radio" name="type" value="' + t + '"' + (i === 0 ? " checked" : "") + "> " + t + "</label>"; }).join("") +
      '</fieldset><label for="message">Tell us a little about what you need</label><textarea id="message" rows="4" required></textarea><button class="page-button" type="submit">Send request</button></form>' +
      '<h2 class="care-heading">Your requests</h2>' + list + "</section>");
  },
  reminders: function () {
    return plainPage("reminders", '<section class="today"><h1>Reminders</h1><div class="today-list">' + S.reminders.map(function (r) {
      return '<article class="today-event' + (r.seen ? " is-full" : "") + '"><div><span class="tag">' + (r.seen ? "Seen" : "New") + "</span><h2>" + esc(r.title) + "</h2><p>" + r.when + "</p></div>" +
        (r.seen ? "" : '<button class="page-button" data-seen="' + r.id + '">Mark as seen<span class="visually-hidden"> ' + esc(r.title) + "</span></button>") + "</article>";
    }).join("") + "</div></section>");
  },
  account: function () {
    return plainPage("account", '<section class="today"><h1>Hello, ' + esc(S.user.name) + "</h1><p>You are signed in as " + esc(S.user.username) + '.</p><button class="page-button" id="signout" type="button">Sign out</button></section>');
  },
  admin: function () {
    return plainPage("admin", '<section class="today"><h1>Administration</h1><p>Signed in as ' + esc(S.user.name) + '. Administrator pages are in English only.</p><ul><li><a href="#activities">Manage activities</a></li><li><a href="#admin/care">Care requests</a></li></ul></section>');
  },
  "admin/care": function () {
    function item(c) {
      var open = c.status === "Submitted" || c.status === "In progress";
      var btns = c.status === "Submitted" ? '<button class="page-button" data-cs="' + c.id + ':In progress">Start</button>' : "";
      if (open) btns += '<button class="page-button" data-cs="' + c.id + ':Done">Mark done</button>';
      return '<article class="today-event"><div><span class="tag">' + c.status + "</span><h3>" + esc(c.type) + " · " + esc(c.senior) + "</h3><p>" + esc(c.message) + "</p><p>Sent " + c.when + "</p></div>" + (btns ? '<div class="admin-actions">' + btns + "</div>" : "") + "</article>";
    }
    var o = S.care.filter(function (c) { return c.status === "Submitted" || c.status === "In progress"; });
    var d = S.care.filter(function (c) { return o.indexOf(c) < 0; });
    return plainPage("admin/care", '<section class="today"><h1>Care requests</h1><h2 class="care-heading">Open (' + o.length + ')</h2><div class="today-list">' + (o.map(item).join("") || "<p>No open requests.</p>") +
      '</div><h2 class="care-heading">Finished</h2><div class="today-list">' + (d.map(item).join("") || "<p>No finished requests yet.</p>") + "</div></section>");
  }
};
views["care-help"] = function () { return '<main><section class="card"><h1>Need help?</h1><p>When signed out, this could show a phone number or a short guide. (Open question.)</p><a class="btn alt" href="#login">Back</a></section></main>'; };


// The language / text size / display button is on every page, signed in or not.
Object.keys(views).forEach(function (k) {
  var f = views[k];
  views[k] = function () {
    var h = f();
    if (h.indexOf('id="openLang"') >= 0) return h;
    return h + '<div class="links lang-row"><button class="language" type="button" id="openLang">Language · ' + lang + "</button></div>";
  };
});
var lang = "English";

function render() {
  var route = location.hash.slice(1) || "login";
  var open = ["login", "singpass", "care-help"];
  if (!S.user && open.indexOf(route) < 0) { route = "login"; }
  if (S.user && (route === "login" || route === "singpass")) { route = "home"; }
  if (S.user && S.user.role === "Senior" && route.indexOf("admin") === 0) { route = "home"; }
  if (S.user && S.user.role !== "Senior" && ["bookings", "care", "reminders"].indexOf(route) >= 0) { route = "home"; }
  var v = views[route] || views.home;
  root.innerHTML = v();
  S.message = "";
  window.scrollTo(0, 0);
}
function signIn(username) {
  S.user = username === "admin1" ? { role: "Administrator", name: "Admin One", username: "admin1" } : { role: "Senior", name: "Kumar Pillay", username: "kumar.pillay" };
  go("home"); render();
}

root.addEventListener("submit", function (e) {
  e.preventDefault();
  if (e.target.id === "loginForm") { signIn(document.getElementById("u").value.trim().toLowerCase()); }
  if (e.target.id === "careForm") {
    var t = e.target.querySelector("input:checked").value, m = document.getElementById("message").value.trim();
    S.care.unshift({ id: Date.now(), type: t, message: m, when: "16 Dec, now", status: "Submitted", senior: "Kumar Pillay" });
    S.message = "Your request was sent."; root.innerHTML = views.care(); S.message = "";
  }
});
root.addEventListener("click", function (e) {
  var el = e.target.closest("[data-book],[data-cancel],[data-ccancel],[data-seen],[data-cs],[data-go],#signout,#spSim");
  if (!el) return;
  var d = el.dataset, id;
  if (el.id === "spSim") return signIn("kumar.pillay");
  if (el.id === "signout") { S.user = null; go("login"); return render(); }
  if (d.go) { go(d.go); return; }
  if (d.book) { id = +d.book; S.activities.forEach(function (a) { if (a.id === id) { a.booked = true; a.left--; S.message = "You are booked for " + a.title + "."; } }); root.innerHTML = views.activities(); }
  if (d.cancel) { id = +d.cancel; S.activities.forEach(function (a) { if (a.id === id) { a.booked = false; a.left++; S.message = "Your booking for " + a.title + " was cancelled."; } }); root.innerHTML = views.bookings(); }
  if (d.ccancel) { id = +d.ccancel; S.care.forEach(function (c) { if (c.id === id) { c.status = "Cancelled"; S.message = "Your request was cancelled."; } }); root.innerHTML = views.care(); }
  if (d.seen) { id = +d.seen; S.reminders.forEach(function (r) { if (r.id === id) { r.seen = true; S.message = "Marked as seen."; } }); root.innerHTML = views.reminders(); }
  if (d.cs) { var p = d.cs.split(":"); S.care.forEach(function (c) { if (c.id === +p[0]) { c.status = p[1]; S.message = "Status changed to " + p[1] + "."; } }); root.innerHTML = views["admin/care"](); }
  S.message = "";
});
root.addEventListener("keydown", function (e) { if ((e.key === "Enter" || e.key === " ") && e.target.dataset && e.target.dataset.go) { e.preventDefault(); go(e.target.dataset.go); } });
document.getElementById("restart").addEventListener("click", function () { S = fresh(); lang = "English"; go("login"); render(); });
window.addEventListener("hashchange", render);
render();

// Language, text size and display panel (as on the sample page).
var panel = document.getElementById("panel"), size = 22;
document.addEventListener("click", function (e) {
  var b = e.target.closest("#openLang,#closeLang,[data-lang],#smaller,#larger,#contrast,#darkMode");
  if (!b) return;
  if (b.id === "openLang") panel.showModal();
  if (b.id === "closeLang") panel.close();
  if (b.dataset.lang) {
    lang = b.textContent; panel.querySelectorAll("[data-lang]").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
    var ol = document.getElementById("openLang"); if (ol) ol.textContent = "Language · " + lang;
    if (b.dataset.lang !== "en") toast("Mockup: the words on the page are not translated in this prototype.");
  }
  if (b.id === "smaller" || b.id === "larger") { size = Math.max(18, Math.min(34, size + (b.id === "larger" ? 2 : -2))); document.documentElement.style.setProperty("--base", size + "px"); }
  if (b.id === "contrast") b.setAttribute("aria-pressed", String(document.body.classList.toggle("hc")));
  if (b.id === "darkMode") b.setAttribute("aria-pressed", String(document.body.classList.toggle("dark")));
});

// Tap anywhere outside the panel to close it (the X still works, and so does Esc).
panel.addEventListener("click", function (e) {
  var r = panel.querySelector(".sheet").getBoundingClientRect();
  var inside = e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
  if (!inside) panel.close();
});
