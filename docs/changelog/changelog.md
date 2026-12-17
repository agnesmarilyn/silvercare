# Changelog

Newest date first.

## 2026-12-16

### Added

- A "Book medical appointments" tab below "Medication refill" on the Medical
  plans screen, matching its colour and width and translated across all four
  supported languages.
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

- The help screen no longer says "You don't have to speak" and shows eight
  choices in the requested two-column order on the web view, including Public
  Transport and Grab Food. All choices share the same style and show a hand
  cursor on hover.
- The How can we help? page heading now uses bold Arial with Noto Sans and
  sans-serif fallbacks.
- The My Caregivers page heading now uses bold Arial with Noto Sans and
  sans-serif fallbacks.
- The My Plan page heading now uses bold Arial with Noto Sans and sans-serif
  fallbacks.
- The Find Activities page heading now uses bold Arial with Noto Sans and
  sans-serif fallbacks.
- The time-based greeting heading is now bold.
- Home navigation labels now read "Medical Plan", "My Plan", "Find Activities",
  and "My Caregivers". The greeting heading uses Arial with Noto Sans and
  sans-serif fallbacks.
- The Medical Plan heading is now bold.
- The English Medical plans heading is now "Medical Plan" and uses Arial with
  Noto Sans and sans-serif fallbacks.
- The medication list is now ordered as AmLODIPine, Apixaban, and Atorvastatin;
  Apixaban is displayed as 5.0mg.
- The home page replaces "Activities" with a greeting based on Singapore time:
  Good Morning before noon, Good Afternoon from noon to 5:59 pm, and Good
  Evening from 6 pm. It also shows "Your day at a glance" (`2.25rem` / 36 px at
  the default size); the greeting updates as the day changes, all four supported
  languages have translations, and the Activities feature and navigation stay
  intact.
  - Purpose: greet seniors warmly for the time of day while keeping the
    activities screen easy to open and the subtitle clearly readable for older
    adults.
  - Behavior: uses Singapore time (`Asia/Singapore`), updates automatically
    while the page stays open, and translates across English, Chinese, Malay,
    and Tamil.
  - Constraints: browser-side time formatting relies on the visitor's device
    clock and `Intl.DateTimeFormat`; initial server HTML renders "Good
    Morning" before `site.js` updates it.
- The medication screen heading now reads "Medical plans" instead of
  "Medication reminders" across English, Chinese, Malay, and Tamil.
  - Constraints: the new Chinese, Malay, and Tamil wording should be checked by
    fluent speakers.

### Removed

- Unused `app/silvercare/static/art/garden-icon.svg` (confirmed unreferenced;
  garden items use `sunflower.png`) and workspace `.vscode/settings.json`.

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
  on accounts is table-wide because SQL Server has no column list for INSERT.
  See `docs/changelog/bugfixes.md`.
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

### Fixed

- A damaged saved language setting no longer blanks every label.

### Removed

- The Application Insights resource, Log Analytics workspace and action group
  that were created outside Terraform, deleted in the Azure portal. The diagram
  and brief now say no monitoring is provisioned.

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

- The "Get Help" message box now has an accessible name, so screen readers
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