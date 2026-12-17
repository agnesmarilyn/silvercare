# SilverCare SG — capstone write-up

Status: draft for review, 2026-12-17. The live site is
<https://app-silvercare-6u6bnx.azurewebsites.net>. The architecture diagram is in
[`docs/infra-diagrams/`](../infra-diagrams/infrastructure-brief.md), and the
approved design is
[`docs/superpowers/specs/2026-12-11-silvercare-poc-design.md`](../superpowers/specs/2026-12-11-silvercare-poc-design.md).

## What it is

SilverCare is a website for seniors, built as our group capstone proof of
concept. A senior can sign in, browse activities, book a place, ask the care
centre for help, and follow their medication reminders. An administrator manages
the activities and handles the care requests. Everything is hosted on Azure and
delivered through a reviewed, approved pipeline, with no secrets in the code.

The interface is deliberately simple: large text and buttons, a text-size
control, high contrast and dark mode, and four languages (English, Chinese,
Malay, Tamil). All names, places and messages are fictional; it does not give
medical advice and is not an emergency service.

## What is built

| | Senior | Administrator |
|---|---|---|
| Account | Registers and signs in | Created at setup; signs in |
| Activities | Browses upcoming activities | Creates, edits, reorders and deletes them |
| Bookings | Books, views and cancels own bookings | Views the booking list |
| Care requests | Submits, views and cancels own requests while they are still Submitted | Views all requests and moves them through In progress, Completed or Declined |
| Reminders | Views own reminders and marks them seen | No reminder screens |

Details worth explaining:

- **No overbooking.** Booking one place runs in a single transaction that locks
  the activity's row first, then counts the places and writes the booking, so
  two seniors cannot both take the last place. The table's unique key also
  stops one senior booking the same activity twice.
- **One senior's records are private.** Every request takes the signed-in person
  from the session, and someone else's record returns "not found".
- **Audit trail.** Sign-ins, wrong passwords, lockouts, bookings, cancellations,
  care-request changes and admin edits are written to an audit table with who
  and what, never a password or a typed message.
- **Paused-database handling.** The free database pauses when the site is quiet.
  The sign-in page wakes it while the visitor types, and if it is still waking,
  the page checks by itself every few seconds and carries on when ready.
- **Accessibility and safety.** Forms carry CSRF tokens, session cookies are
  HTTPS-only, passwords are hashed, five failed sign-ins lock an account for 15
  minutes, and every page sends security headers.

## Architecture

![SilverCare current infrastructure](../infra-diagrams/infrastructure.png)

The site is a single Flask application on Azure App Service (Linux, Free F1) in
East Asia, behind HTTPS. It stores its data in the Azure SQL Database free offer
(serverless), signing in as its own managed identity — there is no database
password. It reads the session-signing key from Key Vault at startup.

Terraform creates all of that the same way every time. Azure DevOps holds the
code and runs the pipeline: a pull request runs the checks, a merge to `main`
shows the Terraform plan, and a group member must approve before that exact plan
is applied and the site is published. The pipeline signs in with workload
identity federation, so no stored secret is needed.

The full service-by-service reasoning is in the
[infrastructure brief](../infra-diagrams/infrastructure-brief.md).

## Data and security

| Table | Holds |
|---|---|
| users | username, display name, password hash, role |
| activities | title, place, start time, capacity, display order |
| bookings | senior, activity, status |
| care_requests | senior, type, message, status |
| reminders | senior, title, time, seen |
| audit_events | who, action, record, when |

Times are stored in UTC and shown in Singapore time. The website's database role
is limited by `grants.sql`: it can read accounts, add a Senior, update only the
lockout counters, and read and add audit events. It cannot delete accounts,
change passwords or roles, or alter audit events.

## Delivery and operations

- **Pull requests** run the Python tests, Terraform format and validate, TFLint
  and Checkov. `main` accepts changes only through pull requests.
- **Merges** are planned first, shown to a group member, and applied only after
  approval, using the exact saved plan.
- **Rollback** is redeploying the previous version.
- **Costs** are about USD 0 a month within the free App Service and free SQL
  database limits. The database pauses when idle and costs nothing outside the
  free allowance.

## How it meets the capstone requirements

| Requirement | Where it is met |
|---|---|
| Works on desktop and mobile | Responsive pages, tested at small widths |
| Registration, login, two roles | Senior and Administrator, with lockout and CSRF |
| SQL database, data persists | Azure SQL Database free offer |
| Create, read, update, delete | Activities; also bookings and care requests |
| Azure hosting and managed services | App Service, Azure SQL, Key Vault, Storage |
| CI/CD | Azure DevOps Pipelines with checks and approvals |
| Scalability and growth | Larger or more App Service instances; larger database |
| Redundancy | Daily backups; one region only, stated as a limit |

## What is verified

- Over 300 automated tests pass, covering sign-in, roles, the SQL each store
  sends, the forms, the language files and the page content.
- `ruff check app/silvercare` passes.
- On the live site (2026-12-16): booking, cancelling and rebooking worked, and
  two seniors clicking Book on the last place at the same time produced one
  booking and one "this activity is full".

Not yet verified live: the full care-request flow end to end against the real
database, and the Chinese, Malay and Tamil wording, which still needs a check by
fluent speakers.

## Known limits

- The free plan sleeps when nobody visits, so the first page load is slow.
- The free database pauses soon after the site goes quiet and takes about a
  minute to wake; the site shows a friendly waking page.
- It runs one copy of the site in one region, with no redundancy.
- Monitoring is planned for stage 3 but not built; no Application Insights or
  alerts are provisioned.
- Activity titles and places are stored in the organiser's words; translating
  stored data would need per-language fields.
