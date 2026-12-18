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
medical advice and is not an emergency service. The ten demo activities used in
the live demonstration are dated 15-27 Feb 2027.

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

The site is a single Flask application, packaged as a container image and run on
Azure App Service (Linux, Free F1) in East Asia, behind HTTPS. The image is kept
in our own Azure Container Registry, and App Service pulls it with its managed
identity (the `AcrPull` role), so there is no registry password. The image holds
only the website code: the database, the vault and the secrets stay outside it.
The site stores its data in the Azure SQL Database free offer (serverless),
signing in as that same managed identity — there is no database password. It
reads the session-signing key from Key Vault at startup.

Terraform creates all of that the same way every time. Azure DevOps holds the
code and runs the pipeline: a pull request runs the checks and builds the image
as a test, a merge to `main` builds the image again and pushes it to the registry
tagged with the commit, then shows the Terraform plan, and a group member must
approve before that exact plan is applied and the site restarts on the new image.
The pipeline signs in with workload identity federation, so no stored secret is
needed; it pushes images through the `AcrPush` role.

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
  and Checkov, and build the website image and check it (the SQL driver loads,
  it runs as an ordinary user, and the health page answers). `main` accepts
  changes only through pull requests.
- **Merges** build and push the image tagged with the commit, then are planned,
  shown to a group member, and applied only after approval, using the exact saved
  plan.
- **Rollback** is pointing the site at an earlier image tag (they are commit
  hashes) with one command, then reverting the pull request that broke it.
- **Costs** are about USD 5 a month. The free App Service and free SQL database
  limits cost nothing, and the database pauses when idle and costs nothing outside
  the free allowance; the Container Registry (Basic plan) is the only paid
  resource, and is planned to be deleted after the demo ends.

## How it meets the capstone requirements

| Requirement | Where it is met |
|---|---|
| Works on desktop and mobile | Responsive pages, tested at small widths |
| Registration, login, two roles | Senior and Administrator, with lockout and CSRF |
| SQL database, data persists | Azure SQL Database free offer |
| Create, read, update, delete | Activities; also bookings and care requests |
| Azure hosting and managed services | App Service (running a container), Container Registry, Azure SQL, Key Vault, Storage |
| CI/CD | Azure DevOps Pipelines with checks and approvals |
| Scalability and growth | The same container image can run on larger or more App Service instances (not on the free plan); larger database |
| Redundancy | Daily backups; one region only, stated as a limit |

## What is verified

- Over 300 automated tests pass, covering sign-in, roles, the SQL each store
  sends, the forms, the language files and the page content.
- `ruff check app/silvercare` passes.
- On the live site (2026-12-16): booking, cancelling and rebooking worked, and
  two seniors clicking Book on the last place at the same time produced one
  booking and one "this activity is full".

- On the live site (2026-12-17): the site now runs from the container image
  `silvercare:<commit>` pulled from the registry. The pipeline's build, push,
  approved plan and health check passed, the database login from the container
  worked, and the owner signed in.

Not yet verified live: the full care-request flow end to end against the real
database, and the Chinese, Malay and Tamil wording, which still needs a check by
fluent speakers.

## Known limits

- The free plan sleeps when nobody visits, so the first page load is slow, and
  after a sleep App Service starts the container again.
- The free database pauses soon after the site goes quiet and takes about a
  minute to wake; the site shows a friendly waking page.
- It runs one copy of the site in one region, with no redundancy.
- Monitoring is planned for stage 3 but not built; no Application Insights or
  alerts are provisioned.
- Activity titles and places are stored in the organiser's words; translating
  stored data would need per-language fields.
