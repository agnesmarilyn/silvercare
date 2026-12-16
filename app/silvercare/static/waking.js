// The page shown while the free database wakes up. Ask the site every few seconds
// whether it is awake yet, and go to the sign-in page as soon as it is.
const CHECK_EVERY_MS = 5000;
const GIVE_UP_AFTER_MS = 5 * 60 * 1000;
const started = Date.now();
const status = document.getElementById("waking-status");

async function check() {
  try {
    const response = await fetch("/health/database", { cache: "no-store" });
    if (response.ok && (await response.json()).ready) {
      window.location.replace("/login");
      return;
    }
  } catch {
    // A network blip is not an answer; try again.
  }
  if (Date.now() - started > GIVE_UP_AFTER_MS) {
    status.textContent = "It is taking longer than usual. Please try again in a few minutes.";
    return;
  }
  setTimeout(check, CHECK_EVERY_MS);
}

check();
