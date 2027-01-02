const times = { morning: 8 * 60, afternoon: 13 * 60, night: 20 * 60 };
function update() {
  const sg = new Date(Date.now() + 8 * 3600000);
  const day = sg.toISOString().slice(0, 10);
  const test = new URLSearchParams(location.search).get('now');
  let now = sg.getUTCHours() * 60 + sg.getUTCMinutes();
  if (/^\d\d:\d\d$/.test(test)) now = Number(test.slice(0, 2)) * 60 + Number(test.slice(3));
  document.querySelectorAll('.med-slot').forEach((part) => {
    const box = part.querySelector('input');
    const key = ['med', day, part.dataset.slot, part.dataset.ids].join(':');
    let saved = box.checked;
    try { saved = localStorage.getItem(key) === '1'; } catch (e) {}
    box.checked = saved;
    box.onchange = () => {
      try { localStorage.setItem(key, box.checked ? '1' : '0'); } catch (e) {}
      update();
    };
    const due = times[part.dataset.slot];
    const state = saved ? 'Done' : now < due - 120 ? 'Later' : now < due ? 'Soon' : now < due + 120 ? 'Now' : 'Late';
    const next = [...document.querySelectorAll('.med-slot')].some((p) => times[p.dataset.slot] > due && now >= times[p.dataset.slot] - 120);
    part.hidden = state === 'Later' || (state === 'Done' && next);
    part.querySelectorAll('[data-state]').forEach((s) => { s.hidden = s.dataset.state !== state; });
  });
  const parts = [...document.querySelectorAll('.med-slot')];
  const none = document.querySelector('.med-nothing');
  if (none) none.hidden = !parts.length || parts.some((p) => !p.hidden);
}
update();
setInterval(update, 30000);
