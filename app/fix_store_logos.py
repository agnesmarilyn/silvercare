import importlib
import json
import re
import shutil
import sys
import time
from pathlib import Path

APP = Path.cwd()
STATIC = APP / "silvercare" / "static"
ROUTE = "/grocery-shopping"
STAMP = time.strftime("%Y%m%d-%H%M%S")
STORES = [("FairPrice", "FP.png", "fairprice"), ("Cold Storage", "CS.png", "coldstorage"), ("Sheng Siong", "SS.png", "shengsiong")]

JS = r"""
(function () {
  if (location.pathname.indexOf('/grocery') !== 0) return;
  var STORES = __STORES__, H = 56, MAXW = 120, GAP = 18;
  function norm(s) { return (s || '').replace(/[\s_\-]/g, '').toLowerCase(); }
  function imp(el, p) { Object.keys(p).forEach(function (k) { el.style.setProperty(k, p[k], 'important'); }); }
  function findHost(st) {
    var best = null;
    document.querySelectorAll('body *').forEach(function (el) {
      if (/^(IMG|SCRIPT|STYLE)$/.test(el.tagName) || el.closest('header, nav, .topbar')) return;
      var t = norm(el.textContent);
      if (t.indexOf(st.match) === -1 || t.length > st.match.length + 25) return;
      var deeper = Array.prototype.some.call(el.children, function (c) { return norm(c.textContent).indexOf(st.match) !== -1; });
      if (!deeper) best = el;
    });
    return best ? (best.closest('a, button, [role="button"], li, article, .card, .tile') || best.parentElement) : null;
  }
  function apply() {
    STORES.forEach(function (st) {
      var host = findHost(st);
      if (!host) { console.warn('[store-icons] no tile found for', st.label); return; }
      if (host.querySelector('img[data-store-icon]')) return;
      var img = document.createElement('img');
      img.setAttribute('data-store-icon', st.label);
      img.alt = '';
      img.onload = function () { console.log('[store-icons] loaded', st.url); };
      img.onerror = function () { console.warn('[store-icons] FAILED to load', img.src); };
      img.src = st.url;
      imp(img, { 'height': H + 'px', 'width': 'auto', 'max-width': MAXW + 'px', 'object-fit': 'contain', 'flex': '0 0 auto', 'margin': '0', 'display': 'block' });
      imp(host, { 'display': 'flex', 'flex-direction': 'row', 'align-items': 'center', 'justify-content': 'flex-start', 'gap': GAP + 'px' });
      host.insertBefore(img, host.firstChild);
      console.log('[store-icons] added', st.label);
    });
  }
  function start() {
    console.log('[store-icons] script running');
    apply();
    new MutationObserver(function () { apply(); }).observe(document.body, { childList: true, subtree: true });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
"""

cfg = []
print("STEP 1: logos")
for label, fname, match in STORES:
    p = next((x for x in STATIC.iterdir() if x.name.lower() == fname.lower()), None)
    print("  ", label, "->", p.name if p else "NOT FOUND")
    if p:
        cfg.append({"label": label, "match": match, "url": "/static/" + p.name})
if not cfg:
    sys.exit(1)
(STATIC / "store-icons.js").write_text(JS.replace("__STORES__", json.dumps(cfg)), encoding="utf-8")
print("STEP 2: wrote static/store-icons.js")

sys.path.insert(0, str(APP))
mod = importlib.import_module("silvercare")
app = getattr(mod, "app", None) or (mod.create_app() if hasattr(mod, "create_app") else None)
from flask import template_rendered

rendered = []
template_rendered.connect(lambda s, template, context, **k: rendered.append(template.name), app)
r = app.test_client().get(ROUTE)
print("STEP 3: GET", ROUTE, r.status_code, "templates:", rendered)

env = app.jinja_env
def source(name):
    try:
        src, fn, _ = env.loader.get_source(env, name)
        return src, Path(fn)
    except Exception:  # noqa: BLE001
        return None, None

chain, queue = [], list(dict.fromkeys(rendered))
while queue:
    n = queue.pop(0)
    if n in chain:
        continue
    chain.append(n)
    src, _ = source(n)
    for m in re.finditer(r"{%-?\s*(?:extends|include)\s+['\"]([^'\"]+)['\"]", src or ""):
        queue.append(m.group(1))
print("   chain:", chain)

target = None
for n in chain:
    src, p = source(n)
    if src and "</body>" in src:
        target = (n, p, src)
if not target:
    print("No </body> found in chain - send me the grocery template.")
    sys.exit(1)

n, p, src = target
Path("_backups").mkdir(exist_ok=True)
shutil.copy2(p, Path("_backups") / (p.name + ".bak-" + STAMP))
tag = "<script src=\"{{ url_for('static', filename='store-icons.js') }}?v=" + STAMP + "\" defer></script>"
src = re.sub(r"[ \t]*<script[^>]*store-icons\.js[^>]*></script>\r?\n?", "", src)
i = src.rfind("</body>")
p.write_text(src[:i] + "  " + tag + "\n" + src[i:], encoding="utf-8", newline="")
print("   tag added to", n, "(backup in _backups)")

app2 = getattr(mod, "app", None) or mod.create_app()
app2.jinja_env.cache = {}
html = app2.test_client().get(ROUTE).get_data(as_text=True)
print("STEP 4: page has store-icons.js tag:", "store-icons.js" in html)
for c in cfg + [{"url": "/static/store-icons.js"}]:
    print("   GET", c["url"], app2.test_client().get(c["url"]).status_code)
