import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

APP = Path.cwd()
STATIC = APP / "silvercare" / "static"
BACKUP = STATIC / "_logo_backup"
BACKUP.mkdir(exist_ok=True)
SEARCH = [STATIC, Path.home() / "Downloads", Path.home() / "Desktop"]
BANKS = [("DBS", "DBS.png", "dbs"), ("UOB", "UOB.png", "uob"), ("OCBC", "OCBC.png", "ocbc")]

def find(fname):
    for folder in SEARCH:
        if folder.exists():
            hits = [p for p in folder.iterdir() if p.is_file() and p.name.lower() == fname.lower()]
            if hits:
                return max(hits, key=lambda p: p.stat().st_mtime)
    return None

def remove_bg(im):
    im = im.convert("RGBA")
    if im.split()[3].getextrema()[0] < 250:
        return im
    rgb = im.convert("RGB")
    marker = (255, 0, 254)
    w, h = rgb.size
    for pt in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        if rgb.getpixel(pt) != marker:
            ImageDraw.floodfill(rgb, pt, marker, thresh=40)
    out = im.copy()
    px, src = out.load(), rgb.load()
    for y in range(h):
        for x in range(w):
            if src[x, y] == marker:
                px[x, y] = (0, 0, 0, 0)
    return out

cfg = []
print("STEP 1: bank logos")
for label, fname, key in BANKS:
    src = find(fname)
    if not src:
        print("  %-5s %s  NOT FOUND" % (label, fname))
        continue
    bk = BACKUP / ("bank_" + fname.lower())
    if not bk.exists():
        shutil.copy2(src, bk)
    im = remove_bg(Image.open(bk))
    bbox = im.split()[3].point(lambda v: 255 if v > 10 else 0).getbbox()
    if bbox:
        im = im.crop(bbox)
    pad = max(2, im.width // 40)
    canvas = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    canvas.paste(im, (pad, pad))
    if canvas.width > 600:
        canvas = canvas.resize((600, round(canvas.height * 600 / canvas.width)), Image.LANCZOS)
    dest = STATIC / src.name if src.parent == STATIC else STATIC / fname
    canvas.save(dest, format="PNG")
    print("  %-5s found %s (in %s) -> static\\%s  %dx%d transparent" % (label, src.name, src.parent.name, dest.name, canvas.width, canvas.height))
    cfg.append({"label": label, "match": key, "url": "/static/" + dest.name})

if not cfg:
    print("\nNo bank logos found. Files in static that look like banks:")
    for p in STATIC.iterdir():
        if p.is_file() and any(k in p.name.lower() for k in ("dbs", "uob", "ocbc")):
            print("   ", p.name)
    raise SystemExit(1)

JS = r"""
(function () {
  if (location.pathname.indexOf('/internet-banking') !== 0) return;
  var BANKS = __BANKS__, H = 48, MAXW = 110, GAP = 18;
  function norm(s) { return (s || '').replace(/[\s_\-]/g, '').toLowerCase(); }
  function imp(el, p) { Object.keys(p).forEach(function (k) { el.style.setProperty(k, p[k], 'important'); }); }
  function findHost(b) {
    var best = null;
    document.querySelectorAll('body *').forEach(function (el) {
      if (/^(IMG|SCRIPT|STYLE)$/.test(el.tagName) || el.closest('header, nav, .topbar')) return;
      if (norm(el.textContent) !== b.match) return;
      var deeper = Array.prototype.some.call(el.children, function (c) { return norm(c.textContent) === b.match; });
      if (!deeper) best = el;
    });
    return best ? (best.closest('a, button, [role="button"], li, article, .card, .tile') || best.parentElement) : null;
  }
  function apply() {
    BANKS.forEach(function (b) {
      var host = findHost(b);
      if (!host) { console.warn('[bank-icons] no tile found for', b.label); return; }
      if (host.querySelector('img[data-bank-icon]')) return;
      var img = document.createElement('img');
      img.setAttribute('data-bank-icon', b.label);
      img.alt = '';
      img.onload = function () { console.log('[bank-icons] loaded', b.url); };
      img.onerror = function () { console.warn('[bank-icons] FAILED to load', img.src); };
      img.src = b.url;
      imp(img, { 'height': H + 'px', 'width': 'auto', 'max-width': MAXW + 'px', 'object-fit': 'contain', 'flex': '0 0 auto', 'margin': '0', 'display': 'block' });
      imp(host, { 'display': 'flex', 'flex-direction': 'row', 'align-items': 'center', 'justify-content': 'flex-start', 'gap': GAP + 'px' });
      host.insertBefore(img, host.firstChild);
      console.log('[bank-icons] added', b.label);
    });
  }
  function start() {
    console.log('[bank-icons] script running');
    apply();
    new MutationObserver(function () { apply(); }).observe(document.body, { childList: true, subtree: true });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
"""
(STATIC / "bank-icons.js").write_text(JS.replace("__BANKS__", json.dumps(cfg)), encoding="utf-8")
print("STEP 2: wrote static/bank-icons.js")
