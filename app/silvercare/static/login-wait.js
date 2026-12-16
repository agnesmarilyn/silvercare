// The sign-in form. Before sending it, ask whether the free database is awake. If it
// is asleep, stay on this page with a waiting message and send the form by itself once
// the database is ready, so the visitor never has to type their details again.
// The typed details stay in the form fields; this script never copies or stores them.
// If anything about the check fails, the form is sent as normal and the server decides.
const CHECK_EVERY_MS = 5000;
const GIVE_UP_AFTER_MS = 5 * 60 * 1000;

const form = document.getElementById("login-form");
const wakingMessage = document.getElementById("login-waking");
const slowMessage = document.getElementById("login-waking-slow");
const submitButton = form.querySelector('button[type="submit"]');
let waiting = false;

function pause(milliseconds) {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

// true = awake, false = still waking, null = could not tell (send the form anyway).
async function databaseIsAwake() {
  try {
    const response = await fetch("/health/database", { cache: "no-store" });
    if (!response.ok) return null;
    return (await response.json()).ready === true;
  } catch {
    return null;
  }
}

function showWaiting(isWaiting) {
  waiting = isWaiting;
  submitButton.disabled = isWaiting;
  wakingMessage.hidden = !isWaiting;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (waiting) return;
  slowMessage.hidden = true;
  waiting = true;
  submitButton.disabled = true;
  const started = Date.now();
  for (;;) {
    const awake = await databaseIsAwake();
    if (awake !== false) {
      form.submit();
      return;
    }
    showWaiting(true);
    if (Date.now() - started > GIVE_UP_AFTER_MS) {
      showWaiting(false);
      slowMessage.hidden = false;
      return;
    }
    await pause(CHECK_EVERY_MS);
  }
});

// Coming back with the browser's Back button must not leave the form stuck waiting.
window.addEventListener("pageshow", (event) => {
  if (event.persisted) {
    showWaiting(false);
    slowMessage.hidden = true;
  }
});
