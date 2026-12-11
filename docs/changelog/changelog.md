# Changelog

## Unreleased

### Added

- SilverCare website (Flask) with the green design, new artwork and a friendly "page not found" page.
- Terraform for free Azure App Service hosting in East Asia, with a one-time setup script.
- Azure DevOps pipeline: checks on pull requests, and an approved deployment from `main`.
- Setup guide for Azure and Azure DevOps.
- Agent instructions (`AGENTS.md`) and the shared rules in `docs/agent-rules/`.

### Changed

- Demo buttons now say that nothing was sent, booked or set.
- The home page is split into a template, a stylesheet, a script and one file of translations. It looks and works the same, apart from the fixes below.
- A missing translation now fails the tests instead of being skipped silently.
- The agent rules now use East Asia (`eastasia`) as the default Azure region, because the student subscription blocks `southeastasia`.

### Fixed

- The text size buttons now resize all the main text, not just some of it.
- Tamil text and the language panel no longer run off small phone screens.
- "Access settings" and "I have seen this reminder" no longer claim to have done something.
- A second message now stays on screen for its full 6 seconds.
- "Wed 16" on My plans is now translated.
- The language panel closes with Escape and keeps keyboard focus inside it.
- Screen readers are told which phrase is selected and whether high contrast is on.
