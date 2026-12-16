// The sign-in page. If the free database is paused, asking /health/database makes
// it start waking while the visitor types, so it is usually awake by the time they
// press Sign in. The answer is not needed. Ask again only if the last ask was a
// while ago in this tab, because the database can go back to sleep.
const WAKE_AGAIN_AFTER_MS = 10 * 60 * 1000;
const LAST_WAKE_KEY = "silvercare-database-wake-at";

function lastWake() {
  try {
    return Number(window.sessionStorage.getItem(LAST_WAKE_KEY)) || 0;
  } catch {
    return 0; // Storage can be blocked; asking again is harmless.
  }
}

function rememberWake() {
  try {
    window.sessionStorage.setItem(LAST_WAKE_KEY, String(Date.now()));
  } catch {
    // Nothing to do: the next page load just asks again.
  }
}

if (Date.now() - lastWake() > WAKE_AGAIN_AFTER_MS) {
  rememberWake();
  fetch("/health/database", { cache: "no-store" }).catch(() => {
    // Not awake yet or no network: nothing to show. Sign in handles it.
  });
}
