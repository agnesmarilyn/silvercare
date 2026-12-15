# SilverCare Stage 2 on Azure SQL Free, with Dummy Data

> Status: draft for team review, 2026-12-15. No code, dependencies or cloud
> changes have been made. This **replaces the database choice** in
> `2026-12-13-silvercare-stage2-login-database.md` (PostgreSQL on a private
> network, Basic B1). Everything else in that plan still applies.

**Goal:** Get a working proof of concept: sign-in with two roles, backed by the
Azure SQL Database free offer, and filled with believable fictional data, so
the group can log in and see something real. Hosting stays on the free F1 plan.
Cost stays about USD 0.

## Why this changes the earlier plan

| | Earlier plan | This plan |
|---|---|---|
| Database | PostgreSQL Flexible Server B1ms, about USD 21 a month | Azure SQL Database free offer, USD 0 |
| Network | Private network, no public access | Public endpoint, firewall and TLS |
| Hosting | Basic B1, about USD 15 a month (needed for the private network) | Stays on Free F1 |
| Sign-in to database | Managed identity, no password | Same: Microsoft Entra-only, managed identity, no database password (one manual setup step) |

The trade-off is plain: the database is reachable from the internet, protected
by a firewall, TLS and Entra-only sign-in. That is weaker than a private network. It is
acceptable for a fictional-data proof of concept, and the spec and brief must
say so (Task 7).

## Decisions the team must approve first

1. **Database engine.** Azure SQL (T-SQL) instead of PostgreSQL. The spec, brief
   and both diagrams name PostgreSQL and need updating.
2. **Free-offer limits** (checked against Microsoft Learn, page updated
   2026-11-18). Per database, per calendar month: 100,000 vCore-seconds of
   serverless compute, 32 GB of data and 32 GB of backup. Unused seconds do
   not carry over. Set it to **auto-pause until next month** when the
   allowance runs out, so it can never be billed. Choosing "continue for
   charges" cannot be undone. Other facts:
   - The database pauses itself after 15 minutes idle (fixed). Anyone leaving
     SSMS or a query editor connected keeps it awake and uses up the allowance.
   - No SLA. Point-in-time restore is 7 days, backups are local only, and
     there are no elastic pools or failover groups.
   - Up to 10 free databases per subscription. The first one's region
     applies to all later ones.
   - **Checked in the portal on 2026-12-15:** the create page says "Free offer
     applied" on the Azure for Students subscription, with overage billing
     disabled (auto-pause). The server's Location defaulted to East Asia. Not
     yet confirmed: that the database actually creates there, which Task 0
     proves. The docs list no regions.
   - Resume time after a pause is not published. Measure it in Task 0.
3. **Database sign-in: Microsoft Entra-only (decided 2026-12-15).** SQL
   passwords are switched off on the server. The app signs in with its managed
   identity, so there is no database password to leak. The cost is one manual
   step: the owner, signed in as the Entra admin, runs
   `CREATE USER ... FROM EXTERNAL PROVIDER` for the app's identity and grants it
   only the rights it needs (read, write, no schema changes). The pipeline
   cannot do this. The same Entra admin runs the seed script.
4. **Driver.** The Linux App Service image has no ODBC driver, so `pyodbc`
   fails. **`mssql-python` 1.19.0 is proven (Task 0, below)**; `pymssql` is not an
   option because it cannot do managed-identity sign-in. It pulls in
   `azure-identity` and about fifteen other packages (`cryptography`, `msal`,
   `requests` and more), so approve the whole set. No ORM; direct SQL.
5. **Firewall.** The free F1 plan shares outbound addresses that can change, so
   the simplest rule is "allow Azure services". That admits any Azure customer
   to the firewall, which makes Entra-only sign-in and TLS the real protection.
   The alternative is listing the app's outbound IPs in Terraform and
   re-applying when they change.

## Dummy data

All fictional. Names are made up and in the style of Singapore. No real NRIC
numbers, phone numbers, addresses or medical facts.

| Table | Rows | Content |
|---|---|---|
| users | 1 admin + 8 seniors | `admin`, and seniors such as `mei.lim`, `raj.kumar`, `sofia.tan` with display names |
| activities | 10 | Tai chi, tea and chat, phone-skills class, karaoke, walking club, craft hour, and so on; places such as "Community Club, Hall B"; capacity 5 to 20 |
| bookings | about 25 | A mix of Booked and Cancelled; some activities almost full, one full |
| care_requests | about 10 | Each status: Submitted, In progress, Completed, Declined, Cancelled; harmless messages such as "Please call me about the class time" |
| reminders | about 20 | Generic wording ("Morning walk", "Take your pills" with no drug names), some seen |
| audit_events | about 15 | Admin edits and cancellations, to make the log page non-empty |

Rules for the seed:

- **No password in the repository.** `scripts/seed_demo.py` reads
  `DEMO_PASSWORD` and `ADMIN_PASSWORD` from the environment or Key Vault and
  hashes them when it runs. The group is told the demo password in person, or
  reads it from Key Vault.
- **Dates are relative to the run day** (next 1 to 14 days), so "upcoming"
  always has content. Times are stored in UTC and shown in Singapore time.
- **Repeatable.** Rerunning updates rows by their natural key instead of adding
  duplicates. `--reset` deletes only rows the seed created and refuses to run
  unless `SILVERCARE_ENV=demo` is set.
- **Fixed random seed**, so the data is the same each time and tests can rely
  on it.
- Seeding is run by hand or as a one-off pipeline step. It does not run on
  every deployment.

## Tasks

- **Task 0, feasibility spike.** First, in the Azure portal, start creating a
  free Azure SQL database in `eastasia` on the student subscription and see
  whether the free offer is offered; stop and report if not. Then, in a
  throwaway branch, connect from the F1 App Service to an empty free database
  with `mssql-python`, then `pymssql` if that fails. Done when one query
  succeeds on the live site over TLS using the app's managed identity, and the wake-up time after a pause is
  written down. This decides Task 1.
- **Task 1, connection and schema.** Connection helper with a short retry for
  the auto-pause wake-up. `schema.sql` creates the six tables (UTC timestamps,
  constraints, a unique key on activity plus senior for bookings).
- **Task 2, seed script and data.** `scripts/seed_demo.py` as described above.
  Tests check row counts, one full activity, and that rerunning adds nothing.
- **Task 3, accounts.** Register, sign in, sign out; password hashing, lockout
  after five failures for 15 minutes, HTTPS-only cookie, CSRF on every form.
  The seeded accounts must be able to sign in.
- **Task 4, roles and access.** `login_required` and `admin_required` on every
  protected route. Another senior's record returns "not found". Admin pages in
  English only.
- **Task 5, Azure and Terraform.** Add the SQL server and the free-offer
  database (`useFreeLimit = true`, `freeLimitExhaustionBehavior = "AutoPause"`,
  `GP_S_Gen5` with 2 vCores, 32 GB, local backup). Microsoft's Terraform example
  uses the AzAPI provider (`azapi_resource`), so that provider is a new
  dependency to approve; check whether the current `azurerm` provider exposes
  the free-offer fields before choosing. Also add the firewall rule, Entra-only
  authentication with the owner as Entra admin (`azuread_authentication_only`),
  the app's system-assigned managed identity, and Key Vault for the session key
  and the demo passwords. There is no database password. The App
  Service plan stays F1. Terraform only plans and validates; the owner approves
  and deploys.
- **Task 6, tests and pipeline.** Pull request tests run against a SQL Server
  container (`mcr.microsoft.com/mssql/server`) as a service in the Azure
  DevOps pipeline instead of PostgreSQL. Cover sign-in, role isolation,
  lockout, and the seed.
- **Task 7, documents.** Update the spec, brief, both diagrams, the stage 2
  plan's status line, and `docs/changelog/`. Record the public endpoint and the
  weaker network protection openly.

## Task 0 results (run by the owner on 2026-12-15)

| Question | Result |
|---|---|
| Free offer in `eastasia` on Azure for Students? | **Yes.** Created `GP_S_Gen5_2`, 32 GB, `useFreeLimit: true`, `freeLimitExhaustionBehavior: AutoPause`. |
| Entra-only server? | **Yes.** Created with `--enable-ad-only-auth`; no SQL password exists. |
| Managed identity on the Free F1 plan? | **Yes.** `az webapp identity assign` worked. |
| Driver installs on App Service? | **Yes.** `mssql-python` 1.19.0 installed on Python 3.13.18 (Linux) with its own ODBC driver and no missing libraries. |
| Managed-identity sign-in from App Service? | **Yes.** `Authentication=ActiveDirectoryMSI` connected and ran a query in 2.0 seconds. |
| Database user for the app? | **Yes.** `CREATE USER ... FROM EXTERNAL PROVIDER WITH OBJECT_ID='<identity id>'` from the owner's `az login` worked, so no directory permissions were needed. |
| Wake-up time after a pause | **Not measured.** The database pauses after **60 minutes** idle (`autoPauseDelay: 60`, not the 15 in the docs summary). Measure it on the real database. |

Things Task 0 changed:

- The driver takes the login timeout as `timeout=` on `connect()`, not in the
  connection string (`Connection Timeout` is rejected).
- `mssql-python` has its own connection retry policy (`retry_policy`). `db.py`
  keeps its own wake-up retry for now, and now waits up to about two minutes.
- The throwaway server, database, firewall rules and the app's manual identity
  were all deleted afterwards, so Terraform starts clean.

## Order and checkpoints

Task 0 first. If no driver works on F1, stop and bring it back to the group:
the fallback is Basic B1 with PostgreSQL as in the earlier plan. After Task 0,
Tasks 1 and 2 are the first visible result: the database exists and holds the
dummy data. Tasks 3 and 4 make it usable. Task 5 can be written alongside but
is applied last.

## Done when

On the live site: a senior and the administrator sign in with the demo
accounts; the senior sees only their own bookings and reminders; the senior
cannot reach admin pages or another senior's records; the data survives an app
restart and a database auto-pause; and the monthly cost shown in Azure is
USD 0.

## Deferred to Stage 3

Activities, bookings, care requests and admin screens that use this data stay in
Stage 3. Stage 2 only makes accounts and the database real, and fills the
tables so Stage 3 has something to show. The scaling demo still needs a paid
plan with two instances, so it is a later cost decision, not part of this plan.

## Risks

- Free allowance runs out mid-month: the database pauses until the next month.
  Check usage before the presentation.
- First request after a pause is slow: warm the site before the demo.
- Free offer unavailable in `eastasia`: stop and report; do not change region
  without approval.
- Broad grants: the app's database user gets read and write on every table
  (`db_datareader`, `db_datawriter`), so a compromised app could edit or delete
  audit rows and read every password hash. Before stage 3 goes live, replace
  these with per-table grants and make `audit_events` insert-only.
- Public endpoint: never put real personal data in it. The sign-in page already
  says so.
