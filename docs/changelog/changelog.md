# Changelog

Newest date first.

## 2026-12-15

### Added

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

- The stage 2 database is changing from PostgreSQL Flexible Server to the free
  Azure SQL Database offer. The design and infrastructure brief now say Azure
  SQL, and the site can stay on the free App Service plan because Azure SQL does
  not need the private network that PostgreSQL did.
- Approved on 2026-12-15: the stage-2 driver `mssql-python` may be added to
  `requirements.txt`, and the Terraform may use the `azapi` provider with the
  `SQL_ADMIN_LOGIN` and `SQL_ADMIN_OBJECT_ID` pipeline variables.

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
