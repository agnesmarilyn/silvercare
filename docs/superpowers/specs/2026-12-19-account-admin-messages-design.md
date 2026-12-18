# Your account, admin pages and messages: design

Status: approved 2026-12-19

## Intent

Seniors can look after their own account, staff can see what needs doing and who
they are helping, and an event can be cancelled without anyone being left to turn
up to it.

Three gaps drive this:

- A senior can send a "Call me" request, but staff have no number to call.
- A senior who forgets their password has no way back in.
- An event with bookings cannot be deleted, and there is no way to cancel it.

## Goals

- A senior changes their name, password and optional contact details.
- Staff open to an overview, find a senior, and help with a forgotten password.
- Staff cancel an event and every person signed up gets a message in the app.
- Staff can see who has not read that message, so they can call them.

**Not included:** caregiver access, text messages or email, waiting lists,
reports, staff creating reminders, staff editing a senior's details, changing an
administrator's password on the website, messages about care requests, and the
laptop layout (on hold).

**It fails if** one senior can see another's details, if a password or one-time
code ends up in a log, or if a cancelled event can still be booked.

## Changes to the approved 2026-12-11 design

| Earlier rule | Now |
|---|---|
| Only username, name and password are collected | Registration is unchanged. Phone, emergency contact and access needs can be added later, and all are optional |
| No messaging | An inbox inside the app. Still no text messages or email |
| The website cannot change a password | It can, for seniors only |
| An event with bookings cannot be deleted | Unchanged. It can now be cancelled instead |

## Approaches considered

| Choice | Options | Picked |
|---|---|---|
| Telling seniors | **Inbox in the app**: free, no outside service, only seen when they open the app. Text or email: reaches them anywhere, needs an outside service and real contact details. Both: safest, most work | Inbox, approved 2026-12-19. Staff call anyone who has not read it |
| Contact details | **A separate table**: personal details are read only where needed. More columns on `users`: simpler, but loaded on every page view | Separate table (builder's call) |
| Delivery | **Three parts, each shipped alone**: easy to review and undo. One large change: fewer steps, harder to review | Three parts |

## Part 1: Your account

**Page.** Four cards in the existing look, each with its own Change button that
opens one short form: Your details, Emergency contact, Password, Language and
text size. Sign out is at the bottom.

| Field | Rule |
|---|---|
| Name | Required, up to 100 characters, as at registration |
| Phone | Optional. Eight digits starting 3, 6, 8 or 9. Spaces and +65 are accepted and removed |
| What helps you | Optional tick boxes: wheelchair access, walking support, hearing help, large print. No free text, so medical details do not end up here |
| Emergency contact | Optional. Name, phone, and one of: son, daughter, husband or wife, friend or neighbour, other. If any part is given, all three are needed |

- Clearing a field and saving removes the stored value.
- The page says "Only you and care centre staff can see these details", asks the
  senior to check with their contact first, and says to use made-up details
  because this is a demo.
- NRIC, medical conditions, home address and date of birth are never asked for.
- **Language and text size** opens the existing panel. As today, the choice is
  remembered on that device, not in the account.
- An administrator opening this page sees what they see today.

**Changing a password.** The senior types the current password, then the new one
twice. The existing rules apply (12 to 128 characters, not the username). Wrong
current passwords count towards the existing five-try lock, and the form refuses
changes while the account is locked. Afterwards every other device is signed out and
this one stays signed in.

To do that, each account gets a session number, which is copied into the sign-in
cookie and goes up when the password changes. A cookie with a missing or old number
is signed out, so **everyone signs in again once** when part 1 goes live.

## Part 2: Admin pages

English only, with the same tabs across the top of every admin page: Overview,
Seniors, Activities, Bookings, Care requests, Activity log. `/admin` becomes the
Overview.

- **Overview.** Counts of new care requests, activities today and seniors; the
  oldest new requests; today's activities; upcoming activities that are full or
  have one or two places left. With nothing on today it shows the next three
  activities, because the demo activities are all in February 2027.
- **Seniors.** Search by name or username, 50 to a page. Opening one shows their
  details, care requests and upcoming bookings. Staff cannot edit the details.
- **Bookings.** Grouped by activity: upcoming first, then the last 30 days. Each
  person can be marked Came or Did not come from the day of the activity onwards,
  and it can be corrected. If the booking or the event is cancelled, the mark is
  cleared.
- **Care requests.** As now, plus the senior's phone and access needs on each card.
- **Activities.** As now, plus an "Are you sure?" step before deleting.
- **Activity log.** Read-only, newest 200, in plain words. Sign-ins and sign-outs
  are hidden until staff choose to show them. An action it does not recognise is
  shown as stored, because the demo data uses some older action names.

**Password help**

1. The sign-in page gets a "Forgot your password?" link. It says to call or visit
   the care centre, and has a form for username, code and new password.
2. On the senior's page, staff are reminded to check who they are speaking to,
   then press Give a one-time code.
3. The code is eight digits, shown once, works once and ends after 15 minutes. A
   new code replaces the old one. Five wrong tries end it.
4. Using the code sets the new password, clears any lock and signs out every
   device. The senior then signs in as normal.

- Codes can be given for seniors only, never administrators.
- Only a hash of the code is stored. It must be shown directly on the page, not
  through the site's short notices, because those are kept in a readable cookie.
- The form gives the same answer for an unknown username, a wrong code and an
  expired code.
- **Accepted limit:** staff could use a code to get into a senior's account. The
  log records who gave each code and when it was used.

## Part 3: Cancel an event, and Messages

**Staff.** Cancel event appears beside Edit for any event that has not started.
They pick a reason (the room is not available, bad weather, the instructor is
unwell, not enough people signed up), see how many people will be told, and
confirm. It cannot be undone; they create a new event instead.

A cancelled event stays in the admin list, marked Cancelled, and cannot be edited.
Its page lists everyone who was told, whether they have read it, and their phone
number, with "Please call anyone who has not read it."

**Everything happens together or not at all:** the event is marked cancelled, each
active booking becomes Cancelled, and each of those seniors gets one message. It
locks the event the same way booking does, so nobody can book during the change and
miss the message.

**Seniors**

- The event disappears from Find Activities, its category count and their plans.
- Unread messages sit at the top of Home, newest first, at most two, with a link to
  the rest. Each says what was cancelled, when it was, the reason and "Please do not
  travel", with I've read this and Find another activity.
- Once the event's date has passed, it no longer shows on Home.
- **Messages** joins the buttons at the top of every senior page, with the number
  unread. It keeps every message. Only I've read this marks one as read; opening
  the page does not.
- The message and reasons appear in all four languages. A new event's own title
  stays in English, as it does today.

**Delete** keeps its current rule: only an event with no booking rows at all.

## Data

All times are UTC. Every change adds to the database; nothing is removed.

| Part | Table | Change |
|---|---|---|
| 1 | `users` | `session_version` |
| 1 | `senior_details` (new) | One row per senior: phone, four access-need flags, contact name, contact relationship, contact phone |
| 2 | `users` | `reset_code_hash`, `reset_code_expires_at`, `reset_code_tries` |
| 2 | `bookings` | `attended` (empty, yes or no) |
| 3 | `activities` | `cancelled_at`, `cancel_reason` |
| 3 | `messages` (new) | senior, kind, activity, created, read. One per senior, activity and kind |

**What the website may do**

- `users`: may also change `display_name`, `password_hash`, `session_version` and
  the three code columns. Never `role`, `username` or `is_demo`, and no deleting.
- `senior_details`: read, add and change. No deleting.
- `messages`: read and add; change only the read time. No deleting.
- `bookings`: may also change `attended`.
- `activities`: may also change the two cancel columns.

The database cannot limit password changes to seniors, so the code does: every such
update also requires the role to be Senior, and a test checks it. The tests in
`test_grants.py` that list the allowed tables and columns are updated on purpose, in
the same pull request as each new permission.

**Demo data.** The seed script adds made-up details for some seniors and leaves
others empty. Running it again restores the demo: passwords reset, cancelled demo
events reopen and their messages are removed. `--reset` removes rows in the new
tables before the rows they point to.

## Security

- Every admin page checks the role on the server; a senior gets "not found".
- A senior's details and messages are always looked up by the signed-in person,
  never by a number in the address.
- The activity log records that something changed, never the old or new value.
- New log entries: details changed, contact changed, password changed, code given,
  code used, code failed, attendance marked, event cancelled.
- The site blocks inline scripts, so confirm steps are ordinary pages, like the
  existing "Cancel this booking?" step.

## Going live

Each part is its own pull request, in order. Merging deploys the site, and the new
code needs the new columns, so **for each part the database owner applies
`schema.sql` and then `grants.sql` before merging**. The current site keeps working
in between. Missing this step for part 1 would stop sign-in, because every page
reads the account.

Each part updates `changelog.md` and gets the security check that the security rules
ask for before its pull request. New wording needs a check by a fluent speaker of
Chinese, Malay and Tamil. AndrewL built the current admin screens (cards 11 and 12)
and has translation work open (card 84), so tell AndrewL before parts 2 and 3 start.

## Done when

- **Part 1:** a senior adds a phone number, changes their password, and is signed
  out on a second device.
- **Part 2:** staff find that senior, see the number, and give a code; it works
  once and fails the second time.
- **Part 3:** staff cancel an event with two people signed up; both see the message
  on Home; one reads it; the staff list shows one read and one not read.
- Tests show a senior cannot reach another senior's details or messages or any
  admin page, and that a cancelled event cannot be booked.

## Left to the builder

File layout, exact wording, page addresses, and how the unread number is fetched,
as long as it does not open an extra database connection on every page.
