document.addEventListener('click', function (e) {
  var el = e.target.closest('button, a, [data-open]');
  if (!el) return;
  var open = (el.getAttribute('data-open') || '').toLowerCase();
  var text = (el.textContent || '').trim().toLowerCase();
  if (open.indexOf('help') !== -1 || text === 'need help?' || text === 'get help') {
    e.preventDefault();
    e.stopImmediatePropagation();
    window.location.href = '/get-help';
  }
}, true);
