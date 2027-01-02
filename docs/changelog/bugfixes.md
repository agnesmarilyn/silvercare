# Bug fixes

## 2026-12-22: nobody could sign in because the free database allowance ran out

- **Problem:** signing in showed "Internal Server Error" from 2026-12-22 15:27
  Singapore time. The public pages still loaded.
- **Cause:** the database had used its 100,000 free vCore seconds for December, so
  Azure paused it until 2027-01-01. Every error in the log said so; no code change
  caused it. The database uses about 40 vCore seconds for each minute awake and stays awake
  about 17 minutes after each use, and opening the sign-in page was enough to wake it.
- **Fix:** the website moves to a second free database, `silvercare2`, and the sign-in
  page no longer wakes the database when it opens.
- **Verified live:** on 2026-12-22 the earlier data was copied to `silvercare2` from a
  restored backup, every row matched, and the owner signed in on the live site.
- **Regression risk:** medium. `silvercare2` can run out in the same way. Signing in waits longer
  after a quiet spell, which card 50 had improved; the waiting message from card 51 covers it.
  Running out still shows the bare error page, because that message is not treated as a
  waking database.

## 2026-12-22: self-help links used inline styles blocked by the site policy

- **Problem:** internet banking, grocery shopping and medical plan links set
  presentation with inline `style` attributes, which the site's content security
  policy blocks.
- **Cause:** these templates added inline declarations instead of using the
  existing external stylesheet.
- **Fix:** removed the inline attributes and added named styling rules to
  `site.css` for bank logos and medical links/icons. Link and image layout
  remains defined by the stylesheet.
- **Regression risk:** low. The changes preserve the previous values; automated
  validation was not run because Azure CLI is unavailable in this environment.

## 2026-12-18: seeding would have put bus directions in activity titles (PR 97, not released)

- **Problem:** PR 97's CI failed 6 tests. Four were `KeyError: 'Craft hour'` in the
  seed tests: after seeding, no activity had that title.
- **Cause:** the new `INSERT INTO activities` in `seed_demo.py` listed `title`
  before `getting_there, step_free`, but passed the title value last. Each new
  demo activity would have stored its bus directions as its title. The other two
  failures were tests not yet updated for the two new columns.
- **Fix:** the INSERT columns now follow the value order. A new test,
  `test_seed_puts_each_activity_value_in_its_own_column`, checks title, place,
  getting there and step-free after seeding; it fails with the old order. The
  activity-row and schema-count tests now include the new columns.
- **Regression risk:** low. Caught before merge; the live database was never
  seeded with the wrong order.

## 2026-12-18: editing an activity could fail with a database permission error

- **Problem:** saving an edited activity on the admin screen runs
  `UPDATE activities SET title, place, starts_at, capacity, category`, but
  `grants.sql` let the website role `silvercare_app` update only `title, place,
  starts_at, capacity, sort_order`. Since 2026-12-16 the website is only in that
  role, so on the live database the save is expected to be refused.
- **Cause:** PR 87 (activity categories) added `category` to
  `SqlAdminStore.update_activity` in `admin.py` without adding it to the grant.
  The existing test only checked the `users` updates against their grant.
- **Fix:** `category` is added to the activities UPDATE grant. A new test,
  `test_every_update_the_website_runs_is_on_granted_columns`, reads every
  `UPDATE <table> SET` in `silvercare/*.py` and fails if a column is not granted;
  it failed on `admin.py` / `activities.category` before the fix.
- **Verified live:** `grants.sql` was reapplied to the live database on
  2026-12-18 (22 statements; `silvercare_app` may now update `category`), and an
  administrator edited and saved an activity on the live site.
- **Regression risk:** low. The grant is widened by one column the admin screen
  already needed; it gives the website nothing it was not meant to have.

## 2026-12-18: home-page sample dates contradicted the demo window

- **Problem:** after the demo activities moved to 15-27 Feb 2027, the home page
  sample text in `translations.json` still said "COMING UP · 16 Dec 26" and
  "16 Dec 26" in English, Chinese, Malay and Tamil.
- **Cause:** PR 90 changed the activity dates in `demo_data.py` but did not update
  the static sample-date strings in `translations.json`.
- **Fix:** those strings now show February 2027 dates (16 Feb 27 and Wednesday
  17 Feb 27) in all four languages.
- **Regression risk:** none. These are display strings only; the activity dates
  themselves come from `demo_data.py`.

## 2026-12-18: buttons stayed white in dark mode

- **Problem:** with Dark mode on, buttons such as Sign out stayed white, with pale
  text that was hard to read.
- **Cause:** `page.css` and `not_found.css` set `background: white` on buttons
  instead of the theme colour `var(--surface)`, so dark mode could not change it.
  A few cards and messages also had fixed light colours.
- **Fix:** those backgrounds use `var(--surface)`, the badge text uses the theme,
  and dark colours were added for the remaining fixed ones. A test now fails if
  either stylesheet sets a fixed white background.
- **Regression risk:** new styles must use the theme variables (`--surface`,
  `--ink`, `--green`), not fixed colours. The bank logo cards stay white on purpose,
  because the logos need a white background.

## 2026-12-17: PR 78 replaced working pages with a fixed demo

- **Problem:** after PR 78 the signed-in home page showed a fixed demo (no name, no
  real bookings or reminder) and Find Activities lost its Book button. The tests
  had been rewritten to match, so the pipeline still passed.
- **Cause:** the design work was built as a standalone page and replaced
  `home.html` and `activities/list.html` instead of restyling them. The activity
  picture `chair-yoga-seniors.svg` was also swapped for a PNG while `home.py` still
  named the SVG.
- **Fix:** the earlier templates and tests are back; the design was re-applied on
  top (see changelog). `home.py` names the PNG, and a test now checks that every
  activity picture exists. New tests cover the tile icons, the Light mode button,
  the self-help pages and that they need a sign-in.
- **Regression risk:** a new look must not replace a page's data. Do not weaken a
  test to make a change pass; the home and activities tests check real bookings,
  names and the Book form.

## 2026-12-17: deleting an activity with a cancelled booking gave a server error

- **Problem:** an administrator deleting an activity that someone had booked and
  then cancelled got a server error page instead of a message.
- **Cause:** the delete only counted bookings with status `Booked`. A cancelled
  booking stays as a row (the website may not delete it), and its foreign key
  to the activity makes the database refuse the delete, which the code did not
  handle. Found in a code review of `main`.
- **Fix:** `SqlAdminStore.delete_activity` now deletes only when no booking row of
  any status exists, in one statement, and reports `booked` otherwise. Tests in
  `app/tests/test_admin.py` cover a cancelled-only activity, an unbooked one and a
  missing one.
- **Regression risk:** low. An activity with any booking history now cannot be
  deleted; edit it instead.

## 2026-12-17: one gunicorn worker let a waking database stall the whole site

- **Problem:** the container ran gunicorn's default of one worker, so one request
  waiting for a paused database (up to about 19 seconds) blocked every other
  request, including `/health`, and could fail the container health check.
- **Fix:** the Dockerfile now sets `--workers=2 --threads=4 --timeout=30`.
- **Regression risk:** low. Not yet verified in a running container; the next
  image check and deploy will show it. Memory use rises with a second worker.

## 2026-12-17: deploying the container registry failed with MissingSubscriptionRegistration

- **Problem:** after the registry pull request was merged, the Deploy stage
  (main build 145) stopped at "Apply the approved plan" with
  `409 MissingSubscriptionRegistration: the subscription is not registered to use
  namespace 'Microsoft.ContainerRegistry'`. Nothing was created and the live
  site was unaffected (the publish step was skipped).
- **Cause:** a subscription must be registered for each Azure service before it
  can create resources of that type. The pipeline cannot do this: Terraform is
  set to `resource_provider_registrations = "none"` and the pipeline may only
  change one resource group. The service had never been used here.
- **Fix:** the owner ran `az provider register --namespace
  Microsoft.ContainerRegistry --wait`, then reran the failed Deploy stage
  (build 146 succeeded). The registry exists and the live site stayed healthy.
- **Regression risk:** low. It happens once per new Azure service type. The
  steps are now in `docs/setup-azure-devops.md` section 10 and the troubleshooting
  list, so register a service before merging a pull request that first uses it.

## 2026-12-17: choosing a language left the signed-in pages in English

- **Problem:** choosing Chinese, Malay or Tamil translated the home page, but
  the signed-in pages (Find activities, My bookings, Ask for help, Reminders,
  Your account) kept English navigation, headings, buttons and dates.
- **Cause:** only the home page's text was linked to translation keys
  (`data-i`), and dates were built in English on the server. The signed-in
  templates used plain text, so `page.js` had nothing to swap.
- **Fix:** the signed-in templates now use `data-i` labels, with new keys in
  `translations.json` in all four languages, and carry each date's UTC instant
  (`data-datetime`, `data-date`, `data-time`). `page.js` formats those instants
  in Singapore time with the browser's locale data and fills the `{n}` and
  `{username}` placeholders. Activity titles and places stay as stored
  (translating them is a pending group decision); care-request types and
  statuses and typed messages are unchanged.
- **Regression risk:** low to medium. The English text shown before the script
  runs is unchanged and 302 tests pass. New static text must be linked with
  `data-i` and added to all four languages, or the key-parity and
  label-coverage tests fail. The new Chinese, Malay and Tamil wording needs a
  fluent speaker's check.

## 2026-12-17: signing in while the database was paused sent the visitor back to a blank sign-in page

- **Problem:** pressing Sign in with the database paused showed the "waking up"
  page, which then opened a new sign-in page. The visitor had to type their
  username and password again.
- **Cause:** the form was sent first and the database was only found asleep
  afterwards, which replaced the whole page.
- **Fix:** `login-wait.js` checks `/health/database` before sending the form. If the
  database is asleep it shows a waiting message on the same page, keeps the typed
  details in the form, and sends the form when the database is ready. If the
  check fails, the form is sent anyway so the server decides (fail safe).
- **Regression risk:** low to medium, because it changes how the sign-in form
  is sent. Tests cover the page, the script and the translations. Checked by hand in
  a browser with a fake database that wakes after 12 seconds: the page waited,
  checked every 5 seconds, then signed in with a single `POST /login`. Not yet
  checked against the real paused database.

## 2026-12-17: the database only started waking after the visitor pressed Sign in

- **Problem:** a visitor who opened the site while the database was paused had to
  wait on the "waking up" page after pressing Sign in, then sign in again.
- **Cause:** opening the sign-in page never touched the database, so nothing woke
  it until the form was sent.
- **Fix:** the sign-in page runs `wake.js`, which asks `/health/database` once on
  load (and again only after 10 minutes). That connection attempt makes Azure
  resume the database while the visitor types. The answer is ignored.
- **Regression risk:** low. Only the sign-in pages load the script. Not covered:
  a visitor who signs in before the database finishes waking still sees the
  waking page (card 51 keeps them on the sign-in page instead).

## 2026-12-17: `azdo-tasks.ps1 list` failed with 404

- **Problem:** `scripts\azdo-tasks.ps1 list` stopped with "404 (Not Found)".
- **Cause:** it requested work items 2 to 999 in one call. Azure DevOps accepts
  about 200 ids per call, and one missing id also fails the call.
- **Fix:** `list` runs a WIQL query for the project's card ids, then reads them
  in batches of 200. `Invoke-AdoRest` gained a `-ContentType` parameter because
  WIQL takes plain JSON, not the JSON-patch format.
- **Regression risk:** low. Checked against the live board: 39 cards listed.

## 2026-12-16: sign-in showed "Internal Server Error" while the database woke

- **Problem:** `POST /login` returned a bare "Internal Server Error" after the
  database had been paused.
- **Cause:** the log showed `WORKER TIMEOUT`. The SQL driver's connect call hung
  past the 8-second login timeout (`TCP Provider: Error code 0x2714`), so
  gunicorn killed the worker at 30 seconds before the friendly page could show.
- **Fix:** `db.opener` runs each attempt in a thread with a hard deadline
  (login timeout plus 2 seconds). A hung attempt raises `ConnectTimeout`, which
  counts as a waking database, so `connect` retries and then shows the waking
  page. A late connection is closed. Worst case for one request is about 23
  seconds. The same applies to `/health/database`.
- **Regression risk:** low. Tests cover a connection that never returns, a real
  driver error passing through, and a normal fast connection.

## 2026-12-16: visitors had to guess when the paused database was awake

- **Problem:** the waking page said "wait about a minute, then try again", so
  visitors reloaded by hand and often hit the page again.
- **Cause:** the page did nothing after it loaded.
- **Fix:** the page asks `/health/database` every 5 seconds and goes to sign-in
  when it answers ready. The check uses one 8-second connection try, so it stays
  inside gunicorn's 30-second limit.
- **Regression risk:** low. Tests cover the ready and not-ready answers and that
  the page loads the script. Each check opens one database connection, only while
  a visitor is on the waking page.

## 2026-12-16: browser tab showed a default globe for SilverCare

- **Problem:** the browser tab beside "SilverCare SG" showed its generic globe
  icon instead of the app's branding.
- **Cause:** the pages did not declare a favicon.
- **Fix:** the home, not-found and sign-in page templates now use the existing
  SilverCare logo SVG as the favicon.
- **Regression risk:** low. A test checks the favicon link on all three page
  types, and the existing logo asset is already served as SVG.

## 2026-12-16: the database permissions file was rejected by Azure SQL

- **Problem:** running `db.apply_grants` (section 6, step 2) failed with
  "Sub-entity lists (such as column or security expressions) cannot be specified
  for entity-level permissions". Nothing was applied.
- **Cause:** `grants.sql` had `GRANT INSERT ON dbo.users (username, ...)`. SQL
  Server accepts a column list only for SELECT, UPDATE and REFERENCES. The tests
  read the file as text, so they could not see this.
- **Fix:** INSERT on `dbo.users` is now table-wide. The role was never made safer
  by the column list alone: the code fixes the role to 'Senior', and a test now
  checks that. UPDATE is still limited to the two lockout columns, DELETE is
  still denied, and the audit trail is unchanged.
- **Verified live:** the corrected file was applied to the live database on
  2026-12-16 (section 6). Sign-in as the administrator and a wrong-password try
  both worked after the website joined `silvercare_app` and again after it left
  `db_datareader` and `db_datawriter`.
- **Regression risk:** low. A new test fails if INSERT or DELETE ever gets a
  column list again. The limit: the database itself no longer stops the website
  from inserting a row with another role; only the code does.

## 2026-12-16: sign-in showed a raw server error when the first database try timed out

- **Problem:** the first admin sign-in after the container restarted and the
  database was paused ended in "Internal Server Error" after about 8 seconds.
  gunicorn did not kill the request (no worker timeout in the log).
- **Cause:** the 8 second login timeout added the day before makes the driver
  report `TCP Provider: Timeout error [258]` while the database wakes. The
  wake-up check only knew error codes and two phrases, not this message, so the
  first try re-raised it instead of retrying.
- **Fix:** the wake-up check also recognises `Timeout error [258]`, so the
  request retries and then shows the "waking up" page. Two tests use the real
  driver message.
- **Regression risk:** low. A real network problem (blocked firewall, wrong
  server name) also times out, so it now shows the "waking up" page after about
  19 seconds instead of a server error. The cause is still logged. No gunicorn
  change was needed.

## 2026-12-15: Malay did not have all shared interface translations

- **Problem:** some interface messages were missing when the app used Malay.
- **Cause:** the Malay translations did not include the access-settings notice
  or the not-found page strings.
- **Fix:** added Malay translations for those four messages.
- **Regression risk:** low. The locale key parity test checks that all languages
  contain the same keys.

## 2026-12-15: signing in could still show a raw server error while the database woke up

- **Problem:** after the earlier retry fix, the first sign-in after a pause still
  sometimes ended in "Internal Server Error".
- **Cause:** a paused database can hold a connection open until it wakes instead
  of refusing it. The driver waited up to 60 seconds, but gunicorn stops a
  request after 30, so the request was killed before the friendly page could
  show.
- **Fix:** a web request now gives up on each connection try after 8 seconds and
  tries twice (at most 19 seconds), then shows the "waking up" page. The
  database keeps waking in the meantime. The seed script still waits 60 seconds
  per try.
- **Regression risk:** low. A test checks the worst case stays under 25 seconds.
  If the database often needs more than one retry, raise gunicorn's timeout in
  the start command instead of lengthening this.

## 2026-12-15: signing in after the database paused showed a raw server error

- **Problem:** the first sign-in after the free database paused showed "Internal
  Server Error". A second try a minute later worked.
- **Cause:** the retry code looked for Azure error numbers (such as `40613`) in
  the driver's message, but the real message has only words ("is not currently
  available"), so it never retried. The error also had no friendly page, and a
  web request cannot wait the two minutes the seed script waits (gunicorn stops
  a request after 30 seconds).
- **Fix:** the retry also recognises those words. Web pages try three times,
  five seconds apart, then show a "the system is waking up, try again in a
  minute" page (HTTP 503, with `Retry-After`). The seed script still waits up to
  two minutes.
- **Regression risk:** low. Tests use the real message text. If the driver is
  upgraded, check that the paused-database message still contains those words.

## 2026-12-15: the website went down after a cancelled deployment

- **Problem:** after a deployment hung for about 10 minutes, the run was
  cancelled and the site returned HTTP 503 until the next deployment finished.
- **Cause:** the build that runs on the server (`SCM_DO_BUILD_DURING_DEPLOYMENT`)
  stalled with no output. Cancelling it left the site's folder with
  `requirements.txt` and a half-written archive but no app code, so the web
  server failed with `No module named 'silvercare'`. Restarting did not help.
  Why the build stalled is not known; it did not happen on the next run.
- **Fix:** a fresh pipeline run redeployed the code. Nothing in the repository
  changed.
- **Regression risk:** medium. Do not cancel a deployment mid-build if it can be
  avoided; if you must, start a new run straight away. Building the packages in
  the pipeline instead of on the server would remove this risk (not done yet).

## 2026-12-15: the website could not read the session key from Key Vault

- **Problem:** after the key was stored, the setting still showed
  `AccessToKeyVaultDenied`, and a restart did not change it.
- **Cause:** Terraform saved the website's settings before the vault's access
  policy existed (the policy needs the website's identity, so it comes second).
  Azure tried the lookup once, was denied, and kept that result.
- **Fix:** re-saving the same setting made Azure look again, and it showed
  `Resolved`. `docs/stage2-database-setup.md` section 5 now includes this step.
- **Regression risk:** low. It repeats if the vault is ever recreated, so do the
  same re-save after it.

## 2026-12-14: a damaged saved language blanked every label

- **Problem:** if the browser's saved language was a word such as `constructor`,
  all translated text disappeared.
- **Cause:** the check also accepted names that every JavaScript object has.
- **Fix:** only the languages in the translations file are accepted.
- **Regression risk:** low. No automated test runs the browser script.

## 2026-12-13: diagram unreadable in draw.io's dark theme

- **Problem:** the title and some labels turned pale on a white page, and the zones turned dark.
- **Cause:** draw.io changes a diagram's colours to suit a dark theme, and on some setups the page stays white.
- **Fix:** the file now sets a white page and turns colour adapting off (`adaptiveColors="none"`).
- **Regression risk:** medium. A newly drawn or rebuilt file would lose the setting, so check it in dark mode.

## 2026-12-11: text size buttons had little effect

- **Problem:** on the home page, most text stayed the same size.
- **Cause:** most sizes are in `rem`, which follows the `html` element, but the buttons changed only the body.
- **Fix:** the `html` size now follows the same setting.
- **Regression risk:** low. A fixed size on `html` would break it again; a test checks this.

## 2026-12-11: text running off small phone screens

- **Problem:** Tamil text was wider than a 360 px screen, and the language panel was taller than a 320 x 568 px screen, hiding its close button.
- **Cause:** large headings could not wrap, and the panel had no maximum height.
- **Fix:** long words now wrap, Tamil headings are smaller, and the panel scrolls.
- **Regression risk:** medium. No automated test covers it, so check new text at 360 px in Tamil.

## 2026-12-11: demo buttons still claimed to have acted

- **Problem:** "Access settings" said the settings had opened, and "I have seen this reminder" said it was marked as seen. Neither happened.
- **Cause:** an earlier change reworded the other demo messages but missed these two, and no test covered them.
- **Fix:** both now say "Demo only". A test checks every demo button in all three languages.
- **Regression risk:** low. The new Chinese and Tamil wording needs a fluent speaker's check.

## 2026-12-11: messages disappeared early

- **Problem:** pressing a second button soon after the first hid the second message too early.
- **Cause:** the first message's timer kept running.
- **Fix:** a new message now cancels the earlier timer.
- **Regression risk:** low.

## 2026-12-11: language panel and buttons did not work fully with keyboards and screen readers

- **Problem:** Escape did not close the panel, Tab could reach the page behind it, and selected phrases and high contrast were not announced.
- **Cause:** the panel only looked like a dialog, and those buttons had no pressed state.
- **Fix:** the panel is now a native dialog, and the buttons report whether they are pressed.
- **Regression risk:** low. A pressed high contrast button now also turns green.

## 2026-12-11: "Wed 16" was not translated

- **Problem:** the date label on My plans stayed in English in Chinese and Tamil.
- **Cause:** the label was not linked to a translation.
- **Fix:** it now uses the translations file.
- **Regression risk:** low. New text must be linked the same way; tests cannot spot plain English text.

## 2026-12-11: deployment check could pass with a broken home page

- **Problem:** a deployment passed if the health page worked, even if the home page did not. Connection errors were hidden.
- **Cause:** the check opened only `/health` and discarded error messages.
- **Fix:** it now opens the home page too and shows errors.
- **Regression risk:** low. It expects the word "SilverCare" on the home page.