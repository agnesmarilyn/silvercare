# Changelog

Newest date first.

## 2026-12-15

### Added

- The Chair yoga activity is now "Kampung get-together makan session" across
  Home, My plans and Find activities, with the supplied makan illustration.
  - Purpose: match the requested activity and artwork.
  - Behavior: only the activity title and decorative icon change; its existing
    time and venue remain.
- The Medication reminders card now also shows the pill illustration used on
  the Home screen.
  - Purpose: make the medication reminder easier to recognise.
  - Behavior: the decorative pill image appears in the reminder card header.
- Find activities now shows the Chair yoga illustration and the supplied
  watercolour palette beside their activity names.
  - Purpose: help users recognise the activities visually.
  - Behavior: both images are decorative; the text labels remain unchanged.
- The Medication reminders screen now shows the supplied example medicines and
  tablet strengths in a separate list.
  - Purpose: make medication names and strengths visible without implying that
    they are all part of the 2:00 pm reminder.
  - Behavior: lists Atorvastatin Tablet 20mg, Apixaban Tablet 5mg and
    AmLODIPine Tablet 2.5mg, with translated guidance to follow the prescription
    for timing and number of tablets.
  - Constraints: example information only; it does not set or verify a
    medication schedule.
- A full-width Medication refill bar below the medication reminder actions.
  - Purpose: make the refill label visible and easy to find.
  - Behavior: displays translated white text in a green bar.
  - Constraints: informational only; it does not initiate a refill.
- Chair yoga now shows two older Asian women, keeping the blue-and-red and
  yellow-and-brown outfits from the previous illustration.
  - Purpose: match the requested activity artwork and remove the third person.
  - Behavior: both women remain visible together beside the Chair yoga title.
  - Constraints: decorative only; the activity itself is unchanged.
- The supplied illustration of three older adults doing chair yoga, with its white background removed, beside the Chair yoga title on the Home screen.
  - Purpose: make the seated yoga activity easier to recognise at a glance.
  - Behavior: the decorative icon sits right-aligned on the same row as the
    activity title.
  - Constraints: the icon does not change the booked activity or card behavior.
- The attached sunflower artwork is used beside every "Community garden visit"
  label on the home and My plans screens.
  - Purpose: make the garden activity easier to recognise at a glance.
  - Behavior: the icon appears next to the translated garden title and is hidden
    from screen readers because the title already provides the meaning.
  - Constraints: decorative only; it does not add a link or change activity
    behaviour.

### Changed

- The Help screen now says "You don’t have to speak."
  - Purpose: use the requested phrasing.
  - Behavior: wording only; the available help options are unchanged.
- The contact preference now says "Please contact me via text."
  - Purpose: clarify the text-message contact option.
  - Behavior: wording only; the contact preference is unchanged.
- The caregiver copy now says "Cancellation is allowed up to 2 hours before
  the appointment."
  - Purpose: make the cancellation cutoff grammatically clear.
  - Behavior: wording only; the two-hour cutoff is unchanged.
- The caregiver description now says "Access and book activities on behalf."
  - Purpose: align the description with the "Access activities" button.
  - Behavior: copy only; booking permissions and cancellation policy are unchanged.
- The caregiver action button now reads "Access activities", with a matching
  demo notice.
  - Purpose: describe the activity access action clearly.
  - Behavior: the button remains a demo-only action.
- The caregiver card now says "Daughter" and describes booking on behalf,
  with cancellations allowed up to 2 hours before the appointment.
  - Purpose: make the caregiver role and cancellation cutoff clear.
  - Behavior: copy only; booking permissions and actions are unchanged.
- The caregiver action button now reads "Booking", with a demo notice that
  booking is unavailable.
  - Purpose: label the caregiver's booking action clearly.
  - Behavior: the button remains a demo-only action.
- The medication prompt no longer says "scheduled", and the Medication refill
  bar now matches the Remind me in 10 minutes control's width and colors.
  - Purpose: simplify the prompt and visually group the reminder and refill
    options.
  - Behavior: the refill bar shares the reminder control's pale background,
    dark text, height, and width.
  - Constraints: the refill label remains informational only.
- The Chair yoga illustration now shows one older Asian man and one older
  Asian woman seated side by side. The woman remains in blue and red, and the
  man wears yellow and brown.
- The Home banner now uses the supplied SilverCare banner image, replacing the
  original illustrated garden and separate gardening-group overlay.
- The Home banner now uses the user's SC.jpeg image and preserves its full
  aspect ratio so the older people remain visible at different screen sizes.
- Draft plan for stage 2 on the free Azure SQL Database, with fictional demo data
  (`docs/superpowers/plans/2026-12-15-silvercare-stage2-azure-sql-free.md`).
  - Purpose: avoid the paid Basic B1 plan and PostgreSQL server, and give the
    group a working demo with believable data.
  - Behavior: documents only; the app and Azure are unchanged.
  - Constraints: not yet approved by the group. The database would be reachable
    from the internet instead of a private network.

### Changed

- Find activities now says "Seat available" for the kampung makan session.
- Watercolour afternoon now starts at 3:00 pm at Ang Mo Kio Community Club.
- The Find activities category for the kampung makan session now says "Eat".
- Only Find activities now uses "Kampung get-together makan session" and its
  supplied icon; Home and My plans retain Chair yoga and its icon.
- The Home banner is now displayed smaller to reduce the sky and cloud area
  while preserving the full image without cropping.
- The Home banner is full-width again and shifted slightly upward, with its
  natural aspect ratio preserved.
- Parentheses have been removed from the Home medication time label in English,
  Chinese and Tamil.
- The Medication reminders pill icon now shares the afternoon reminder time row.
- My plans now shows the Chair yoga illustration beside the activity name,
  matching the Home screen.
- The English activity detail now says "Seat available".
- The medication instruction now refers to afternoon "doses" rather than a
  single dose.
- The medication disclaimer now reads "This is not a medical advice."
- The medication names beneath the afternoon reminder now use slightly smaller
  text while continuing to scale with the text-size setting.
- The three medication names and strengths now appear directly beneath the
  2:00 pm afternoon reminder time.
  - Purpose: show which medicines are associated with that reminder.
  - Behavior: lists Atorvastatin - 20mg, Apixaban - 5mg and AmLODIPine - 2.5mg.
- The medication list no longer shows the "Example medicines" heading or the
  explanatory tablet-strength note.
  - Purpose: remove the requested heading and note.
  - Behavior: the medication entries remain visible on the Medication screen.
- The medication intro now says reminders are aligned with the user's medical
  plan, while retaining the medical-advice disclaimer.
  - Purpose: use the requested wording.
- The green medication action now matches the width of the light-green reminder
  and refill bars below it.
  - Purpose: align the medication controls for easier scanning and tapping.
  - Behavior: all three controls share the same width-controlled vertical group.
- Upcoming activity dates now show the full date "16 Dec 26" in English, with
  localized full dates in Chinese and Tamil.
  - Purpose: remove ambiguity from the previous weekday-and-day-only label.
  - Behavior: both Home and My plans use a day, month and year.
- The English Medication tile now uses sentence case: "Medication plan".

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
- The caregiver screen now says Lina can view and book activities on behalf
  of her parents, and appointments can be amended at any time.
- The Home navigation tile now says "Medication Plan" in all three languages;
  its styling, layout and route are unchanged.
- The Home navigation tile and its screen are now labelled "My caregivers"
  in all three languages; the existing route and tile layout are unchanged.
- The Home medication reminder now opens the medication screen, shows a
  translated afternoon time, and reflects the taken time from that screen.
  Its pill art sits directly on the card, with an upcoming-medication badge
  and a visible chevron.
- The medication reminder card now uses a short, translated water prompt
  instead of repeating the medical disclaimer already shown above it.
- The medication reminder now has a translated "I took my medication" action,
  a localized taken-time state with Undo, and clearer time and reminder controls.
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
  - Behavior: the title receives focus but stays out of the Tab order, and the
  page remains at the top.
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