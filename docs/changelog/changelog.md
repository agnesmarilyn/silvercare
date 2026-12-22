# Changelog

Newest date first.

## 2026-12-22

### Added

- A second free database, `silvercare2`, on the same server.
  - Purpose: `silvercare` used up its December free allowance on 2026-12-22 and is
    paused until 2027-01-01, so nobody could sign in. Each free database has its own
    allowance.
  - Behavior: the website uses `silvercare2`. `silvercare` is kept unchanged.
  - Constraints: it also pauses at its free limit, so it is never billed, and it can run
    out in the same way.
  - Data: all 408 rows in `silvercare` were copied to it on 2026-12-22 from a restored
    backup, with their original ID numbers, and every row was compared. AndrewL and AgnesT are
    database owners, as before. See `docs/stage2-database-setup.md`, section 8. (This entry
    first said the data would not be copied.)

### Changed

- The database now wakes only when someone presses Sign in, not when the sign-in page
  opens. This reverses card 50 (2026-12-17) to save the allowance: each wake-up costs
  about 17 minutes of it. Signing in after a quiet spell can take about a minute; the page
  shows "The system is waking up" and signs the visitor in by itself, as before (card 51).

### Removed

- `static/wake.js`, which woke the database when the sign-in page opened.

## 2026-12-19 (part 3)

### Added

- Cancel an event and Messages (card 96, part 3 of the account, admin and messages
  design). Staff see **Cancel event** next to Edit on any event that has not started.
  They pick one of four reasons (room not available, bad weather, instructor unwell, not
  enough people signed up), see how many people will be told, and confirm; it cannot be
  undone. In one step the event is marked cancelled, every active booking is cancelled
  (the attendance mark cleared) and each person gets one message. The event's row is
  locked the way booking locks it, so nobody can book during the change, and a second
  cancel finds it already done. A cancelled event stays in the Activities list marked
  Cancelled and cannot be edited; its page lists everyone told, whether they have read it
  and their phone number, with "Please call anyone who has not read it." Cancelled events
  drop out of the Overview, Find activities and the booking button.
- Messages for seniors. A **Messages** button, with the number unread, joins the buttons
  at the top of every senior page. Home shows up to two unread messages at the top, newest
  first, each with the event, when it was, the reason, "Please do not travel", **I've read
  this** and **Find another activity**, and a link to the rest; a message leaves Home once
  the event's day has passed. The Messages page keeps every message. Only **I've read
  this** marks one as read; opening a page does not. A senior can only reach their own
  messages. Messages and reasons are in all four languages (the Chinese, Malay and Tamil
  wording needs a fluent speaker). The activity log records "cancelled an event" with the
  event only, never the reason or any name. The unread number is one more column on the
  account lookup every page already makes, so no page opens an extra database connection.
- `seed_demo.py` reopens cancelled demo events and removes their messages when run again;
  `--reset` removes messages before the rows they point to.

  **Before this deploys, apply `schema.sql`, then `grants.sql`, to the live database**
  (`docs/stage2-database-setup.md`, section 7). They add `activities.cancelled_at` and
  `cancel_reason`, the `messages` table, and let the website change the two cancel columns
  and `messages.read_at` only (no delete). Without them every page breaks, because the
  account lookup counts messages.

## 2026-12-19 (part 2)

### Added

- Admin pages and password help (card 95, part 2 of the account, admin and messages
  design). Every admin page has the same tabs across the top: Overview, Seniors,
  Activities, Bookings, Care requests and Activity log, in the same look as the senior
  pages and in English only. `/admin` is now the Overview (counts, oldest new care
  requests, today's activities or the next three, and activities that are full or have
  one or two places left). Seniors can be searched and opened to read their details,
  care requests and upcoming bookings; staff cannot edit them. Bookings are grouped by
  activity, and from the day of the activity staff can mark each person Came or Did not
  come, and correct it; cancelling a booking clears the mark. Care request cards show the
  senior's phone and access needs. Deleting an activity asks "Are you sure?" first. The
  Activity log shows the newest 200 entries in plain words, hides sign-ins and sign-outs
  until asked, and shows an unrecognised action as stored.
- Forgot your password. The sign-in page has a "Forgot your password?" link. Staff open a
  senior's page, check who they are speaking to and press Give a one-time code. The code
  has eight digits, is shown once on that page, works once, ends after 15 minutes or five
  wrong tries, and only a slow hash of it is stored. Using it sets the new password,
  clears any lock and signs out every device. An unknown username, a wrong code and an
  expired code get the same answer. Codes are for seniors only. The activity log records
  who gave a code and when it was used or failed, never the code. Staff could use a code
  to get into a senior's account; that is the accepted limit in the design, and the log
  is the check on it.

  **Before this deploys, apply `schema.sql`, then `grants.sql`, to the live database.**
  They add `users.reset_code_hash`, `reset_code_expires_at` and `reset_code_tries`, and
  `bookings.attended`, and let the website change them. Without them sign-in breaks,
  because every page reads the account.

### Changed

- The old plain Administration page and the two links at the foot of each page are
  replaced by the tab row. The booking list moved from the Activities page code to the
  Bookings tab.
- The wording of the new "Forgot your password?" link is in all four languages; the
  Chinese, Malay and Tamil text needs a fluent speaker. The code page itself is English
  only for now.

## 2026-12-19

### Added

- Your account (card 94). A signed-in senior can see and change their name, phone
  number, what helps them (wheelchair access, walking support, hearing help, large
  print) and one emergency contact, and can change their password. Everything but the
  name is optional. The pages and their messages are in all four languages; the
  Chinese, Malay and Tamil wording is a first draft and needs a fluent speaker.
  Changing the password signs out the person's other devices, and five wrong current
  passwords lock the account for 15 minutes, as at sign-in. The activity log notes
  that something changed, never the value. All 489 tests pass. Four demo seniors get made-up details the
  next time `seed_demo.py` runs.

  **Before this deploys, apply `schema.sql`, then `grants.sql`, to the live database**
  (`docs/stage2-database-setup.md`, section 7). They add the `senior_details` table
  and the `users.session_version` column. Without them nobody can sign in.

### Changed

- Everyone has to sign in again once after this deploys, because the sign-in cookie
  now carries the account's session number. Administrators keep their old account page.
- A name's 100-character limit, on registration too, now counts the way the database
  does, where an emoji or a rare Chinese character takes two places. A longer name is
  refused with a message instead of failing when it is saved. Registration also accepts
  the invisible joining marks that some scripts need.

## 2026-12-18

### Added

- Activities show how to get there (bus or MRT) and whether the entrance is
  step-free, on Find Activities (card 88, PR 97). Two new columns on
  `activities`, `getting_there` (up to 200 characters) and `step_free`, are
  added by `schema.sql` and granted for update in `grants.sql`; administrators
  can edit both on the activity form, and the ten demo activities have travel
  notes. Before this deploys, run `seed_demo.py` (adds the columns and fills the
  demo notes) and reapply `grants.sql` on the live database. The travel text is
  English only for now.

- Activity titles and places now translate in the browser. The database still
  stores English; the pages tag each title and place (`data-db`), and `page.js`
  looks them up in `translations.json` (keys `act:<title>` and `plc:<place>`,
  Chinese, Malay and Tamil). An activity with no entry keeps its English text, so
  a newly added activity needs an entry added to all four languages. Applies to
  Home, Find Activities and My Plan. The wording is a first draft and needs a
  native-speaker review. All 354 tests pass.

### Changed

- Faster pipeline (card 92). The tests now use a one-round password hash
  (`app/tests/conftest.py`) instead of scrypt for their fake users. That was
  about 70 s of every run, and the suite now takes about 5 s locally instead of
  about 50 s. The website still stores scrypt hashes, and a new test,
  `test_the_site_stores_slow_scrypt_hashes`, guards that. On `main` the Checks
  job now pushes the image it just built and checked (`push-image.sh
  silvercare:check`, after every check has passed), and Plan no longer builds it
  again. The image deployed is the one tested. Pull request runs leave that step
  out at compile time, so they never use the service connection. Commits that
  only change `docs/` or Markdown files no longer start a run on `main`.

- The ten demo activities in `app/silvercare/demo_data.py` now have fixed dates in
  the 3rd and 4th weeks of February 2027 (15 to 27 Feb) instead of dates counted
  from the day the seed runs. Re-run `seed_demo.py` to update the live database.
  All 354 tests pass.

### Fixed

- `grants.sql` now lets the website update `activities.category` (card 91). The
  admin's "edit activity" save has written `category` since PR 87, but the
  column was not granted, so the save could fail on the live database. A new test
  checks every `UPDATE` in `silvercare/` against the granted columns. The SQL
  admin must reapply `grants.sql` to the live database after merge.

- Refined the first-draft activity and place translations (card 84): Chinese
  "园艺早晨" for Gardening morning is now "晨间园艺", "手工时间" for Craft hour is
  now "手工课", and community club rooms read "2号房" and "1号房" instead of
  "2号室" and "1号室".
- The home-page sample dates in `translations.json` ("COMING UP" and the "16 Dec"
  date) now show February 2027 dates so they match the demo activities moved to
  15-27 Feb 2027 (card 85).

- Buttons that stayed white in dark mode (Sign out, Book, Cancel, the top-of-page
  links, and the language buttons on the not-found page) now follow the theme.
  Full activity cards, error messages and the cancel confirmation also have dark
  mode colours (card 76).
- Corrected translated wording in `app/silvercare/translations.json` for the
  signed-in page review (card 52). Malay "tempat tinggal" (residence) now reads
  "tempat berbaki" for places left, "Anda telah ditempah" now reads "Anda telah
  menempah tempat", and "untuk disertai" now reads "untuk menyertai". Chinese
  place names use the standard Mandarin forms (碧山 for Bishan, 宏茂桥 for Ang
  Mo Kio), the medication prompt reads more naturally, and the empty-plans label
  matches the navigation. All 354 tests and ruff pass.

### Added

- Activity categories. Find Activities opens on four big cards (Exercise, Learning,
  Social & Food, Arts & Music) with the number of activities in each and a badge
  for the ones the person booked. A card opens only that category's list
  (`/activities?category=<key>`). Administrators choose a category on the activity
  form. New `category` column on `activities` (added by `schema.sql` to existing
  databases, default `social`); the demo data assigns each activity a category.
- Cancel on the Find Activities card of a booked activity, with a "Cancel this
  booking?" step (Yes, cancel / No, keep it) that works without JavaScript.
- A Home button at the top of every signed-in page, next to Need help?.
- Text for the new labels in English, Chinese, Malay and Tamil.
- `app/categorize_activities.py`, a one-off script for the owner: it sorts the existing
  activities into categories from words in their titles. It shows the changes by
  default and writes only with `--apply`, and never overwrites a category an
  administrator chose.

### Changed

- Every signed-in page now has the home page layout: the banner picture on top of
  the page's card, then the page, then the five home tiles (the current page's tile
  is outlined), then Language and Your account. The row of buttons at the top is gone
  (administrators get their Administration links at the bottom).
- Booking or cancelling from Find Activities now keeps the person on that page and
  category instead of opening My bookings. Booked activities no longer show places
  left.

## 2026-12-17

### Fixed

- Restored the working site after PR 78 and kept its design (card 74). The signed-in
  home page and Find Activities are the server-rendered pages again: the home page
  shows the person's own name, next bookings and reminder, and Find Activities has
  the Book button, "You are booked" and "Full" tags. Language switching and Singapore
  times work again on them.

### Changed

- From PR 78, kept on the working pages: the Arial/Noto Sans headings, capitalised
  labels, tile icons on the home page, a Light mode button beside Dark mode in the
  display panel, and the Medication refill and Book medical appointments links on
  the Medical Plan (Reminders) page.
- The self-help links (Public Transport, Grab Food, Grocery Shopping, Internet
  Banking, meWatch, YouTube) now sit on Ask for help (`/care`). `/internet-banking`
  and `/grocery-shopping` are their own pages in `app/silvercare/selfhelp.py`. They
  need a sign-in and only link to the companies' own sites. Their text is in all four
  languages. The "You don't have to speak" sentence is back in the help hint.

### Removed

- From PR 78: the fixed demo home page and its script `site.js`, the `/get-help`
  page (its form sent nothing to the care team), about 90 backup files, log files,
  one-off helper scripts and large loose pictures. Their inline styles and scripts
  were also blocked by the site's security policy.
### Added

- Board epics and reconciliation (card 71). `scripts/azdo-tasks.ps1` gains
  `new-epic`, `set-parent` (refuses a card that is not assigned to the signed-in
  person) and `reconcile` (read-only: completed pull requests with no card, Done
  cards with no pull request, cards in Doing, your cards with no epic). The new
  `docs/agent-rules/board-rules.md`, linked from `AGENTS.md`, tells every member's
  agent to give each card an epic and to run the reconciliation on its own cards
  only. The first report is `docs/reviews/2026-12-17-board-reconciliation.md`.
  Seven epics (cards 64 to 70) group ZulhardyR's cards; the proposed epics for
  AndrewL's and AgnesT's cards are in the report for each of them to apply.
- Setup guide section 10 (card 60): the owner's one-off steps for the container
  registry (register `Microsoft.ContainerRegistry`, then the `AcrPull` and
  `AcrPush` role assignments), plus a troubleshooting note for the 409
  `MissingSubscriptionRegistration` deploy error. The error is recorded in
  `bugfixes.md`.
- An Azure Container Registry for the website image (card 59, step 2 of the
  container plan): `infra/registry.tf`, Basic plan in eastasia, admin user off,
  plus `registry_name` and `registry_login_server` outputs. The website itself is
  unchanged and keeps its Python runtime. Access will use two Azure role
  assignments made once by the owner (`AcrPull` for the website, `AcrPush` for
  the pipeline); no registry password exists. Cost is about $5 a month.
- A container image for the website (card 58, step 1 of the container plan). New
  `app/Dockerfile` and `app/.dockerignore` package only the website; it runs as an
  ordinary user and reads its database and key settings when it starts. The
  pipeline's Checks stage now builds the image (`scripts/check-image.sh`), checks
  the SQL driver loads, that it is not root, and that `/health` answers. The live
  site still runs the same way: nothing is pushed or deployed.
- Draft plan for running the website as a container
  (`docs/superpowers/plans/2026-12-17-containerize-website.md`, card 57). Nothing
  is built or deployed. It records the steps, the cost to 28 February 2027 (about
  $12 for a Basic registry), and that the free F1 plan was tested and can run a
  custom container.
- Capstone documents for card 18: a write-up
  (`docs/capstone/write-up.md`) and a live demo script
  (`docs/capstone/demo-script.md`). The write-up covers the purpose, features,
  architecture, security, delivery and how the project meets each capstone
  requirement, and reuses the current architecture diagram in
  `docs/infra-diagrams/`. The demo script runs through the visitor,
  administrator and senior flows in order, using the fictional seed accounts.

### Changed

- The container now starts gunicorn with two workers of four threads each and an
  explicit 30 second timeout (it used one worker). A request waiting for a paused
  database no longer holds up `/health` and other visitors, so the container's
  health check is less likely to fail while the database wakes.
- The capstone write-up and demo script now describe the container setup (card
  63): the image in the Container Registry pulled with a managed identity, the
  pipeline building and pushing it, rollback by image tag, and the cost of about
  USD 5 a month (it said "about USD 0"). The demo script adds showing the image
  in the registry and the web app's Deployment Center, and its slide 8 note now
  says the site does use Docker.
- The infrastructure diagram and brief now show the container setup (card 62):
  the new Container Registry, the web app running an image it pulls with its
  managed identity, and the pipeline building and pushing that image. The diagram
  is redrawn with more space between the parts and checked against live Azure on
  2026-12-17.
- The website now runs from a container image (card 61, step 3 of the container
  plan). On a merge to `main` the Plan stage builds the image and pushes it to
  the registry tagged with the commit (`scripts/push-image.sh`); Terraform then
  points the web app at that tag (new `image_tag` variable, pulled with the
  website's managed identity, `WEBSITES_PORT=8000`, still on the free plan).
  The zip packaging and publish steps and the Python runtime settings are
  removed. The sign-in, database and Key Vault settings are unchanged. Setup
  guide troubleshooting now explains how to repoint the site at an earlier image.
- The draft container plan now records the decision (card 57): the website pulls
  its image from the registry with a role assignment (`AcrPull`) and the pipeline
  pushes with another (`AcrPush`), both made once by the owner. No registry
  password is used.
- The sign-in page now stays put while a paused database wakes (card 51).
  Pressing Sign in first checks `/health/database`. If the database is asleep,
  the page shows "The system is waking up" (in all four languages), checks every
  5 seconds, and sends the form by itself once the database is ready, so nobody
  has to sign in twice. The typed details stay in the form fields and are never
  copied or stored. After 5 minutes it stops and asks the visitor to try again.
  If the check itself fails, or JavaScript is off, the form is sent as before.
  New `static/login-wait.js`. The Malay and Tamil wording needs a check by a
  native speaker.
- The sign-in page now wakes a paused database as soon as it opens (card 50),
  so it is usually awake by the time the visitor has typed their details. The
  page asks `/health/database` once, at most once every 10 minutes per browser
  tab, using the new `static/wake.js`. Before, the database only started waking
  when someone pressed Sign in.
- The task-card helper `scripts/azdo-tasks.ps1` no longer assumes AndrewL. New
  cards are assigned to whoever is signed in to the Azure CLI (ZulhardyR,
  AndrewL or AgnesT), and `-AssignedTo` still overrides it. The board section of
  `AGENTS.md` is reworded to match.

### Fixed

- Deleting an activity that only had cancelled bookings no longer gives a server
  error. The delete now checks for any booking row (a cancelled booking stays as
  a row and its foreign key blocks the delete) and checks and deletes in one
  statement. The administrator sees "That activity has bookings, so it cannot be
  deleted." Found in a code review of `main`; recorded in `bugfixes.md`.
- `scripts/azdo-tasks.ps1 list` works again. It asked for ids 2 to 999 in one
  call and got a 404; it now asks the board which cards exist and fetches them
  in batches of 200.
- The language choice now translates the signed-in pages, not just the home
  page (card 49). The navigation, headings, buttons and dates on Find
  activities, My bookings, Ask for help, Reminders and Your account follow the
  chosen language in all four languages. Dates are formatted in the visitor's
  browser in Singapore time from the stored UTC instant. Activity titles and
  places stay as the organiser typed them, and care-request types, statuses and
  typed messages are unchanged. See `docs/changelog/bugfixes.md`.

## 2026-12-16

### Added

- The main address now shows the login page, and a signed-in senior sees their
  own home page there (cards 15 and 46). The login page has a banner picture, a
  "Log in with Singpass (mockup)" button, and the username and password fields.
  `/singpass` is a clearly marked MOCKUP page that signs nobody in, and `/help`
  is a short help page for visitors who are signed out.
  - The signed-in home page keeps the sample home page's look (banner, cards,
    tiles). Its cards show the senior's own next two bookings and next unseen
    reminder. The tiles go to My bookings, Activities, Reminders and Ask for help;
    "My caregivers" is marked "Coming soon". Administrators are sent to `/admin`.
  - The language, text-size and display panel is on every page, including the
    login page, and closes when tapping outside it (card 14, from AndrewL's
    `feat/signed-in-display-controls`, now shared as `_display_panel.html`).
  - Sign-in and registration now end on the home page instead of `/account`.
  - New words are translated into all four languages in `translations.json`.
  - Without a session key the front page says sign-in is unavailable (503), like
    `/login`; `/health` and `/help` still work.

- Mockups for the signed-in home page, the main-site login page with a Singpass
  stand-in, and a clickable prototype of the whole site, in
  `docs/mockups/signed-in-home/` and `docs/mockups/prototype/`. They are marked
  MOCKUP, use sample data and change nothing in the application. They show the
  sample home page layout for signed-in seniors, "My caregivers" marked
  "Coming soon", and the language, text size and display panel on every page
  (closes when tapping outside it). For board cards 15 and 46; not yet approved.

- Automatic Azure DevOps task-card management for this project.
  - Purpose: every engineering task now has one card on the shared board, so
    work, progress, blockers and verification are visible to all three group
    members and can be audited against commits, pull requests and pipeline runs.
  - Behavior: a helper (`scripts/azdo-tasks.ps1`) and a workflow in `AGENTS.md`
    make each session check the board first, create and assign AndrewL's missing
    cards, move cards through `To Do` → `Doing` → `Done`, and link the relevant
    pull request, branch and commits. A card moves to `Done` only after the pull
    request is merged, required tests pass, deployment succeeds and the feature
    is verified. A failed deployment keeps the card in `Doing` with the blocker
    recorded.
  - Reconciliation performed: AndrewL's three existing cards (Admin: manage
    activities #11, Admin: handle care requests #12, Reminders #13) now have
    acceptance criteria and links. Five missing cards were created and completed
    from real history: accessibility/security headers and stage 2 plan (#40,
    PR 12), trilingual not-found page and Azure SQL docs (#41, PR 24), remove
    superseded docs (#42, PR 47), booking errors as warnings (#43, PR 49), and
    serialize main pipeline runs (#44, PR 57). Each cites the successful pull
    request and main pipeline builds as deployment evidence.


- Language, text-size, high-contrast and dark-mode controls on every signed-in
  page. The home page already had this panel; the signed-in pages now share it
  through `site_page.html` with a small `static/page.js`, and all four choices
  are remembered in the visitor's browser under the same keys, so a senior's
  settings follow them between the home page and signed-in pages.
  - Behavior: the language choice updates the panel labels and the page's
    language attribute and is remembered site-wide. Signed-in page copy is not
    translated yet, so the page text itself stays English until those pages are
    translated in a later task.

- The "The system is waking up" page now checks by itself every 5 seconds
  (new `GET /health/database`, which makes one quick connection try, and
  `static/waking.js`) and opens the sign-in page as soon as the database is
  awake. It stops after 5 minutes and asks the visitor to try again later.

- Drag-to-reorder activities. On `/admin/activities` an Administrator drags the
  activity cards into the order seniors should see them, and the senior
  `/activities` page shows that order. The order is saved to the new
  `activities.sort_order` column and the change is written to the audit trail
  (`activities.reorder`).
  - Constraints: the live database needs the new column, so the administrator
    runs `db.apply_schema` once, and re-runs `db.apply_grants` for the added
    `sort_order` permission, before this deploys.

- Administrator screens for activities and bookings. At `/admin/activities` an
  Administrator lists every activity with its booked count, creates one, edits
  its title, place, time and capacity, and deletes one that has no active
  bookings. At `/admin/bookings` they read the whole booking list. The `/admin`
  page links to both. Create, change and delete are written to the audit trail.
  - Constraints: grants `INSERT`, `UPDATE (title, place, starts_at, capacity)`
    and `DELETE` on `activities`. Apply `grants.sql` with `db.apply_grants`
    before this deploys, or the pages show a database error.

- Admin care requests. An Administrator sees every care request at
  `/admin/care` (menu: Care requests) with the senior's name, the type, the
  message, the status and the Singapore time sent, open ones first and the
  finished ones below. Buttons move a request along: Start (Submitted to In
  progress), Complete (In progress to Completed), and Decline (from Submitted or
  In progress).
  - Behavior: staff cannot set Cancelled (that is the senior's choice) and
    cannot change a request that is Completed, Declined or Cancelled. The old
    status is part of the same SQL statement as the change, so a stale click or
    two staff clicking at once cannot reopen or overwrite a finished request; the
    page then says nothing was done. A senior's page shows the new status.
    Each change is written to the audit trail (`care_request.start`,
    `care_request.complete`, `care_request.decline`). The page shows the newest
    200 requests.
  - Security: Administrator only (a senior or visitor gets "not found" or the
    sign-in page), the form token is required, and names and messages are escaped.
  - Constraints: no new database permission. It uses the existing `SELECT` on
    `care_requests` and `users` and `UPDATE` of `status` and `updated_at`, so
    nothing has to be applied live before this deploys. A test checks that.

- Reminders. A Senior can see their own reminders at `/reminders` (menu:
  Reminders), soonest first, with the Singapore time, and mark one as seen. A
  seen reminder stays listed and is marked "Seen"; an Administrator gets "not
  found" on these pages.
  - Constraints: grants `SELECT` on `reminders` and `UPDATE` of the `seen`
    column only, and denies `DELETE`. Apply `grants.sql` with `db.apply_grants`
    before this deploys, or the page shows a database error.

- Care requests. A Senior can ask the care centre for help at `/care` (menu: Ask
  for help): choose Call me, Ride, Home help or Other, write a short message and
  send it. The page also lists their own requests, newest first, with the status
  and the Singapore time they were sent.
  - Behavior: a request starts as Submitted. A senior can cancel their own
    request only while it is still Submitted (not once staff have started on it).
    A senior sees only their own requests; an Administrator gets "not found" on
    these pages (staff handling comes with the admin screens). A bad form keeps
    what was typed and says what to fix. A senior can have at most 5 open
    requests (Submitted or In progress), so one person cannot flood the staff.
    Sending and cancelling are written to the audit trail
    (`care_request.create`, `care_request.cancel`); the message text is never put
    in the audit trail.
  - Security: sign-in and the form token are required; the owner of a request
    always comes from the session; the message is limited to 1000 characters and
    is escaped when shown. The limit check and the insert are one SQL statement.
  - Constraints: grants `SELECT` and `INSERT` on `care_requests`, `UPDATE` of
    `status` and `updated_at` only, and denies `DELETE`. Apply `grants.sql` with
    `db.apply_grants` before this deploys (`docs/stage2-database-setup.md`,
    section 7), or the page shows a database error. INSERT cannot take a column
    list, so only the code keeps the status at 'Submitted' (a test checks it).

- Bookings. A Senior can book an activity from the activities page, see their
  upcoming bookings at `/bookings` (menu: My bookings) and cancel one.
  - Behavior: only Seniors can book (an Administrator sees the list of
    activities without Book buttons and gets "not found" on the booking pages).
    You cannot book twice, book a full activity, or book one that has started.
    Cancelling frees the place; booking again after cancelling reuses the same
    row. Booking and cancelling are written to the audit trail
    (`booking.create`, `booking.cancel`).
  - No overbooking: booking runs in one transaction that first locks the
    activity's row, then counts the places, then writes, so two people taking
    the last place at the same moment cannot both get it. The table's unique
    key also stops a double booking.
  - Security: booking pages need the sign-in and the form token (the check is
    now shared as `auth.require_csrf`). A senior can only cancel their own
    booking; who is booking always comes from the session.
  - Constraints: grants `INSERT` on `bookings` and `UPDATE (status)` only, and
    denies `DELETE`. Apply `grants.sql` with `db.apply_grants` before this
    deploys (`docs/stage2-database-setup.md`, section 7), or booking shows a
    database error. The tests use stand-ins, so the locking itself could only be
    proven on the live site.
  - Verified live on 2026-12-16: the owner booked, cancelled and booked again,
    and two seniors clicking Book on the last place at the same moment gave one
    booking and one "Sorry, this activity is full."
- A dark-mode toggle beside high contrast in the display settings. Each
  preference is saved separately in the visitor's browser and remains selected
  between visits.
- The SilverCare logo is now the browser-tab icon on the home page, not-found
  page and sign-in pages, replacing the browser's default globe.
- An activities page (`/activities`) for signed-in people: upcoming activities
  with place, Singapore time and how many places are left. It is the worked
  example for the other stage 3 features (store class with parameterised SQL,
  blueprint, template, grants, tests).
  - Behavior: read only. A visitor who is not signed in is sent to sign-in; a
    Senior and an Administrator both see it. Past activities are hidden. The
    account page links to it. Booking is not built yet, so there is no Book
    button.
  - Look: it uses the home page's style (`site.css`: logo, green panel, white
    cards). A shared template `site_page.html` with `page.css` gives signed-in
    pages the same header and a Home, Activities, Your account menu; the account
    page now uses it too. Sign-in and register keep their plain look. These pages
    do not yet have the language and text size buttons.
  - Constraints: the website's role gets `SELECT` on `activities` and
    `bookings` (`grants.sql`). Apply it with `db.apply_grants` before this
    deploys, or the page shows a database error. See
    `docs/stage2-database-setup.md`, section 7.

### Changed

- The docs and diagram no longer say the free database pauses after 60 minutes
  idle. The Azure setting reads 60, but the billing history showed the database
  pausing 17 to 37 minutes after it woke, and the owner saw it pause within
  minutes. They now say it pauses soon after the site goes quiet.
- The current infrastructure diagram is redrawn to read left to right, with
  straight arrows. Azure DevOps and the pipeline are no longer drawn; the picture
  shows only the application in Azure: visitors, the App Service and its plan,
  the SQL server and database, the Key Vault and the storage account, all inside
  the resource group `rg-gen-capstone`. The brief now explains how changes reach
  Azure in its own section.
- The current infrastructure diagram and brief now show stage 2: the Azure SQL
  database (serverless, free offer, Entra sign-in only), the Key Vault with the
  session key, and the website's managed identity reaching both. The old text
  saying there was no database or login was removed. The `.png` was exported
  again from the `.drawio` file.
- `docs/stage2-database-setup.md` section 4 now says what to do when the
  `CREATE USER ... WITH OBJECT_ID` line is refused: create the user by name
  only, which worked for Andrew on this server.
- The changelog now has one "Added", "Changed", "Fixed" and "Removed" heading
  per date instead of repeating them. Only headings were merged; no entry was
  changed or removed.

- The Azure DevOps pipeline now serializes `main` runs (`batch: true`). Before
  this, two merges could each run the Plan stage at the same time, and when the
  first approved deployment applied, the second run's saved Terraform plan
  became stale and its deployment failed with "Terraform saved plan is stale".
  Now a new merge waits until the previous run has fully finished, so each plan
  is made from the current state and applied exactly as the person approved it.

- Booking pages now show a message that something could not be done (the
  activity is full, already booked, closed, or the cancel failed) in a distinct
  warning style, announced to screen readers, so it cannot be mistaken for a
  success.

### Fixed

- Signing in while the free database was waking could show a bare "Internal
  Server Error". Each website connection attempt now has a hard deadline (8
  seconds plus 2) and turns a hung attempt into the friendly waking page.

### Removed

- Removed superseded and unneeded working files at the group member's request:
  the four completed stage plans (`docs/superpowers/plans/`), the AI-skills
  install guide (`docs/AI-skills/install.md`), the not-yet-approved scaling
  demo design (`docs/planned/`), and the VSCode workspace settings
  (`.vscode/settings.json`). The approved design spec
  (`docs/superpowers/specs/2026-12-11-silvercare-poc-design.md`) is kept.

- The sample home page (its demo screens for plans, medication, caregivers and
  help, and `static/site.js`) and the tests that checked it. Its look lives on
  in the signed-in home page.

## 2026-12-15

### Added

- A narrow database role for the website (`app/silvercare/grants.sql`), the
  steps to apply it (`docs/stage2-database-setup.md`, section 6), and tests
  (`app/tests/test_grants.py`).
  - Purpose: the website's database user could read and write every table,
    including changing or deleting audit events. Narrowing it was planned before
    stage 3.
  - Behavior: nothing changes on the live site until the administrator runs the
    steps. Afterwards the website can read accounts, add a Senior, update only
    the lockout counters, and read and add audit events. It cannot delete
    accounts, change passwords or roles, or change or delete audit events.
  - Constraints: only the two tables in use are covered; each new feature adds
    its own grants. The tests read the file as text, so they cannot prove how
    Azure SQL behaves; check sign-in after each step.

- Malay is available as a fully translated app language, between Chinese and
  Tamil.

- Audit events for sign-in, and an 8-hour limit on every session.
  - Purpose: close two gaps from the security review of the sign-in code.
  - Behavior: sign-ins, wrong passwords, lockouts, registrations and sign-outs
    are written to `audit_events` as who and what (`users/<id>`), never a
    password or anything typed in. A wrong password for a name that does not
    exist cannot be stored (the table needs a real account), so it goes to the
    app log without the name. Tries on an already locked account add nothing,
    so the table cannot be flooded. A session now ends 8 hours after sign-in
    however often it is used, on top of the 2-hour idle limit.
  - Constraints: everyone who was signed in when this deploys has to sign in
    once more, because old sessions have no start time. Reading the audit events
    is not built yet; use the Query editor.

- Sign-in for the website: register, sign in and sign out, plus an account page
  and an administrator page (`app/silvercare/auth.py`, `accounts.py`, templates
  under `templates/auth/`).
  - Purpose: stage 2 tasks 3 and 4, so seniors and administrators can have
    their own accounts and the pages that follow can be protected.
  - Behavior: passwords are hashed (never stored or logged). Five wrong
    passwords lock the account for 15 minutes. Every form carries a CSRF token.
    The session cookie is HTTPS-only, hidden from scripts and not sent across
    sites, and has a 2-hour idle timeout. Whoever the cookie names is looked
    up again on every protected page. Anyone can register, always as a Senior;
    only the seed script makes administrators. A senior who opens `/admin`
    gets "not found".
  - Constraints: needs the session key from Key Vault; without a usable key the
    sign-in pages answer 503 and the rest of the site works. Nothing on the home
    page links to sign-in yet. The SQL has only been tested against a stand-in
    database, so check it on the live site after deployment.

- Terraform for a Key Vault (`infra/keyvault.tf`) that holds the key signing the
  website's sign-in sessions, and a setting that points the website at it.
  - Purpose: keep the session key out of the Terraform records, the repository
    and the pipeline logs.
  - Behavior: the website's own identity may read secrets; the owner may store
    and rotate them. Terraform creates the vault but never the key. The owner
    stores it once (`docs/stage2-database-setup.md`, section 5).
  - Constraints: needs `Microsoft.KeyVault` registered first by the owner. Uses
    access policies, because the pipeline cannot create role assignments. Purge
    protection is off so the name can be reused; soft delete keeps deleted
    secrets for 7 days. The vault accepts public requests because the free web
    plan has no fixed address.

- A section in `docs/stage2-database-setup.md` for adding the other group
  members as database owners (`db_owner`).
  - Purpose: Azure SQL allows one server administrator, and the school Entra
    tenant cannot make groups, so the others join as database owners.
  - Behavior: documents only; the administrator runs a short SQL command per
    person. They can create tables and change data, but not server settings.
  - Constraints: the users live in the database, not in Terraform, and each
    person needs a temporary firewall rule for their own address.
- Terraform for the stage 2 database (`infra/sql.tf`): a free Azure SQL server
  and database in East Asia, with Microsoft Entra-only sign-in and no SQL
  password. The website gets three settings that point at it.
  - Purpose: give the website a database at no cost, without the paid plan.
  - Behavior: the database pauses when the monthly free allowance runs out
    instead of billing. The website's own identity signs in. Nothing in the site
    uses the database yet.
  - Constraints: needs two pipeline variables (`SQL_ADMIN_LOGIN`,
    `SQL_ADMIN_OBJECT_ID`) before merging, a one-time database user for the
    website (`docs/stage2-database-setup.md`), and a new provider, AzAPI,
    because the azurerm provider cannot create the free-offer database. The
    database is reachable from the internet (firewall rule for Azure services),
    not a private network.
- Step-by-step instructions for the owner to run stage 2 Task 0
  (`docs/superpowers/plans/2026-12-15-stage2-task0-steps.md`): create a
  throwaway free Azure SQL database, test the driver and managed identity on App
  Service, measure the wake-up time, then delete it.
  - Result: the owner ran it on 2026-12-15. The free database, Entra-only
    sign-in, the app's managed identity on the Free plan and `mssql-python` all
    worked on App Service. The wake-up time was not measured. Everything made
    for the test was deleted.
- Stage 2 database files for the free Azure SQL database: the six-table schema
  (`app/silvercare/schema.sql`), a connection helper (`app/silvercare/db.py`),
  fictional demo data (`app/silvercare/demo_data.py`) and a seed script
  (`app/seed_demo.py`).
  - Purpose: give the group believable data to log in and look at once the
    database exists.
  - Behavior: nothing in the website uses them yet, so the live site is
    unchanged. The seed script is run by hand, adds one administrator and eight
    seniors, and can be run again without making copies. `--reset` deletes only
    demo rows and needs `SILVERCARE_ENV=demo`.
  - Constraints: not yet run against Azure SQL. The tests use an in-memory
    SQLite copy, so they check the seed's logic, not that Azure SQL accepts it.
    Passwords come from the environment and are never stored.

- Draft plan for stage 2 on the free Azure SQL Database, with fictional demo data
  (`docs/superpowers/plans/2026-12-15-silvercare-stage2-azure-sql-free.md`).
  - Purpose: avoid the paid Basic B1 plan and PostgreSQL server, and give the
    group a working demo with believable data.
  - Behavior: documents only; the app and Azure are unchanged.
  - Constraints: not yet approved by the group. The database would be reachable
    from the internet instead of a private network.
- The "page not found" screen now shows SilverCare's logo and name, and the
  heading, explanation and "go home" link follow the same three languages as the
  rest of the site.
  - Purpose: a senior who types a wrong address still meets the familiar,
    trilingual SilverCare page instead of an English-only one.
  - Behavior: the page loads the same translation file, applies the visitor's
    saved language from their own browser, and offers the three language buttons.
  - Constraints: saved only on the visitor's device; the new Chinese and Tamil
    wording needs a check by a fluent speaker, as before.

### Changed

- The Find activities title is now "Kampung makan session".
- The kampung makan and watercolour icons now have transparent backgrounds.
  The kampung icon is optimized to less than 1 MB.
- The kampung makan illustration has been replaced with the latest supplied
  image, retaining its transparent background and sub-1 MB size.

- `docs/stage2-database-setup.md` section 5 (Key Vault) now has the step that
  makes Azure look the session key up again, and a check that it resolved.
  - Purpose: a restart alone does not clear Azure's remembered failure.
  - Behavior: documents only; nothing in the site or Terraform changes.
  - Constraints: use a file for the setting, because the parentheses in the
    value break `az` on Windows.

- `app/requirements.txt` now lists `mssql-python==1.19.0`, the SQL driver the
  website needs to reach the database.
  - Purpose: let the website open a database connection with its own identity.
  - Behavior: the next deployment installs the driver. Nothing in the site calls
    the database yet.
  - Constraints: the driver already worked on App Service in the throwaway
    test, but check the site still starts after the deployment.
- `docs/stage2-database-setup.md` uses the firewall rule name `owner-laptop`
  throughout, matching the commands the owner actually ran.

- The stage 2 database is changing from PostgreSQL Flexible Server to the free
  Azure SQL Database offer. The design and infrastructure brief now say Azure
  SQL, and the site can stay on the free App Service plan because Azure SQL does
  not need the private network that PostgreSQL did.
- Approved on 2026-12-15: the stage-2 driver `mssql-python` may be added to
  `requirements.txt`, and the Terraform may use the `azapi` provider with the
  `SQL_ADMIN_LOGIN` and `SQL_ADMIN_OBJECT_ID` pipeline variables.

- `infra/bootstrap.ps1` now also registers the `Microsoft.Sql` service, and
  `scripts/terraform-init.sh` now requires the pipeline variables
  `SQL_ADMIN_LOGIN` and `SQL_ADMIN_OBJECT_ID`.

### Fixed

- The database permissions file (`grants.sql`) is accepted by Azure SQL: INSERT
  on accounts is table-wide because SQL Server has no column list for INSERT. See
  `docs/changelog/bugfixes.md`.
- A sign-in whose first database try times out while the free database wakes
  up now retries and shows the "waking up" page instead of a raw server error.
  See `docs/changelog/bugfixes.md`.
- A web request no longer waits so long for a paused database that gunicorn
  kills it. See `docs/changelog/bugfixes.md`.
- A paused free database no longer produces a raw server error on sign-in. See
  `docs/changelog/bugfixes.md`.

### Removed

- The two superseded hosting documents that were marked "replaced, do not build
  from this": `docs/superpowers/specs/2026-12-11-silvercare-hosting-design.md`
  and `docs/superpowers/plans/2026-12-11-silvercare-hosting.md`. The approved
  design and its plan replace them.

## 2026-12-14

### Added

- A Content-Security-Policy header on every answer from the website.
  - Purpose: if unwanted code ever gets into a page, the browser refuses to run
    it.
  - Behavior: pages may only load this site's own files. The "page not found"
    styles moved into `static/not_found.css`; pages look the same.
  - Constraints: styles and scripts written inside a page are blocked, so put
    new ones in `static/`.
- `docs/AI-skills/install.md`, which tells group members what to install to use
  the project's AI skills.

### Changed

- Rewrote `docs/AI-skills/install.md`. It now starts with a table of the skills
  and links the MCP Market pages for the security check and the architecture
  diagram skill. The install commands are the same.
- The planned infrastructure diagram in `docs/planned/` now shows scaling out
  only. The scale-up labels and the Azure DevOps box are gone, and an Azure
  box surrounds the resource group.
- Both infrastructure diagrams are laid out more compactly, with solid box
  outlines.
- The subscription box in the current infrastructure diagram is now labelled
  just "Azure".
- Both infrastructure diagrams now name things the same way: matching titles,
  zones and legend words, and resource type followed by its real name.
- The current infrastructure diagram no longer draws the monitoring resources
  that are outside Terraform. A note at the bottom says none is provisioned by
  Terraform, and the brief still lists what exists in Azure.

### Fixed

- A damaged saved language setting no longer blanks every label.

### Removed

- The Application Insights resource, Log Analytics workspace and action group
  that were created outside Terraform, deleted in the Azure portal. The diagram
  and brief now say no monitoring is provisioned.

## 2026-12-13

### Added

- Draft design for an administrator scaling demo page
  (`docs/planned/scaling-demo-design.md`) and a
  diagram of the planned final infrastructure in `docs/planned/`.
  - Purpose: let the group agree how to show autoscaling live in the
    presentation, and where the site is heading.
  - Behavior: documents only; the app and Azure are unchanged.
  - Constraints: not yet approved by the group, and needs stage 2 first.
- Infrastructure diagram and brief in `docs/infra-diagrams/` (editable draw.io
  file, PNG, why each service was chosen, and how to set up an AI to update
  them).
  - Purpose: show the group how the site is hosted and deployed.
  - Behavior: shows what was live in Azure on this date, and marks the
    monitoring resources that are not in Terraform.
  - Constraints: drawn by hand, so update it when the infrastructure changes.
- Stronger safety headers on every page.
  - Purpose: stop other sites from putting SilverCare in a hidden frame, stop
    the page from leaking the address it came from, and make browsers always
    use HTTPS.
  - Behavior: every answer now carries `X-Frame-Options`, `Referrer-Policy`
    and `Strict-Transport-Security`, next to the existing `nosniff` header.
  - Constraints: browsers ignore the HTTPS rule on a local, plain-HTTP copy,
    so testing on your own computer still works.
- The website now remembers the chosen language, text size and high contrast
  setting between visits.
  - Purpose: seniors keep their chosen look and language instead of resetting
    them every time the page loads.
  - Behavior: the choices are saved in the visitor's own browser and applied
    again on the next visit.
  - Constraints: saved only on the visitor's device; nothing is sent to the
    server. If the browser blocks saving, the page still works as before.
- Opening a screen now moves the keyboard focus to that screen's title.
  - Purpose: screen-reader and keyboard users land at the start of the new
    screen instead of losing their place.
  - Behavior: the title receives focus but stays out of the Tab order, and
    the page remains at the top.
  - Constraints: only the main screens; the language panel already manages
    its own focus.

### Fixed

- The "Get help" message box now has an accessible name, so screen readers
  announce what it is for instead of just "edit text".
- The infrastructure diagram is now readable when draw.io uses its dark theme.

## 2026-12-11

### Added

- SilverCare website (Flask) with the green design, new artwork and a friendly "page not found" page.
  - Purpose: give seniors one simple page for activities, reminders and help.
  - Behavior: large buttons, adjustable text size, high contrast, and English, Chinese or Tamil.
  - Constraints: a demo with sample content; nothing is saved or sent, and it is not an emergency service.
- Terraform for free Azure App Service hosting in East Asia, with a one-time setup script.
  - Purpose: create the hosting the same way every time, at no cost.
  - Behavior: the owner runs the setup script once; the pipeline manages everything after that.
  - Constraints: the free plan sleeps when idle and runs one copy of the site.
- Azure DevOps pipeline: checks on pull requests, and an approved deployment from `main`.
  - Purpose: stop untested or unapproved changes reaching the live site.
  - Behavior: `main` is planned first, then deployed once approved, using that exact plan.
  - Constraints: only `main` can reach Azure, and no password is stored.
- Setup guide for Azure and Azure DevOps.
- Pull requests now also check Python, JavaScript and shell code, and Azure-specific Terraform mistakes.
  - Purpose: catch mistakes before they are merged.
  - Behavior: a failed check fails the pipeline.
  - Constraints: JavaScript is checked for syntax errors only.
- README for the project.
  - Purpose: help group members work on the project with their own AI.
  - Behavior: covers getting a copy, connecting an AI, publishing work, and undoing it.
  - Constraints: needs an AI app that can open a folder; an ordinary web chat cannot.
- Saved Terraform plans are deleted after 30 days.
  - Purpose: plans can hold sensitive values, so they should not be kept forever.
  - Behavior: Azure deletes them automatically, including earlier versions.
  - Constraints: starts only after the owner runs `infra/bootstrap.ps1` again.
- Agent instructions (`AGENTS.md`) and the shared rules in `docs/agent-rules/`.

### Changed

- Demo buttons now say that nothing was sent, booked or set.
- The home page is split into a template, a stylesheet, a script and one file of translations. It looks and works the same, apart from the fixes below.
- A missing translation now fails the tests instead of being skipped silently.
- The agent rules now use East Asia (`eastasia`) as the default Azure region, because the student subscription blocks `southeastasia`.
- The agent rules now record that resource tags are waived for now.
- The setup script now says that it keeps anything that already exists.
- Website code and drawings squeezed onto single lines are now spread out, so they are easier to read and change.
- Any one of the three group members can now approve pull requests and deployments. Before, only the owner could.
- The agent rules now require every recorded change to be dated. Entries already here now have dates.

### Fixed

- The text size buttons now resize all the main text, not just some of it.
- Tamil text and the language panel no longer run off small phone screens.
- "Access settings" and "I have seen this reminder" no longer claim to have done something.
- A second message now stays on screen for its full 6 seconds.
- "Wed 16" on My plans is now translated.
- The language panel closes with Escape and keeps keyboard focus inside it.
- Screen readers are told which phrase is selected and whether high contrast is on.
- The check after a deployment now also tests the home page and shows why it failed.
