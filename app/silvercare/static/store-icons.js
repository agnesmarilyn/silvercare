
(function () {
  if (location.pathname.indexOf('/grocery') !== 0) return;
  var STORES = [{"label": "FairPrice", "match": "fairprice", "url": "/static/FP.png"}, {"label": "Cold Storage", "match": "coldstorage", "url": "/static/CS.png"}, {"label": "Sheng Siong", "match": "shengsiong", "url": "/static/SS.png"}], H = 56, MAXW = 120, GAP = 18;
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
