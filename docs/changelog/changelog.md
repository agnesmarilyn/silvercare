# Changelog

Newest date first.
## 2027-01-02

### Changed

- Wake-up messages: centred or justified text on the sign-in and starting-up screens.


## 2026-12-26

### Changed

- Update five February 2027 demo activity locations to Ang Mo Kio Community Club
  (card 104): Craft hour, Tea and chat, Karaoke afternoon, Board games and
  Gardening morning. The English, Chinese, Malay and Tamil location translations
  are updated, including the existing location keys used by activity records
  already stored in the database. Demo seed data is also updated for future
  seeding. No live database rows, event dates, times, accessibility details,
  travel directions or booking status were changed.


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

- Moved inline styles on the internet banking, grocery shopping and medical plan
  links into `site.css`, so these pages follow the site's external stylesheet
  policy.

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
  wording needs a fluent speaker). The activity log records "cancelled an event" with
  the event only, never the reason or any name. The unread number is one more column on
  the account lookup every page already makes, so no page opens an extra database connection.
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
  plus `registry_name` and `registry_login_server` outputs. The website itself
  is unchanged and keeps its Python runtime. Access will use two Azure role
  assignments made once by the owner (`AcrPull` for the website, `AcrPush` for
  the pipeline); no registry password exists. Cost is about $5 a month.
- A container image for the website (card 58, step 1 of the container plan). New
  `app/Dockerfile` and `app/.dockerignore` package only the website; it runs as
  an ordinary user and reads its database and key settings when it starts. The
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
  5 seconds, and sends the