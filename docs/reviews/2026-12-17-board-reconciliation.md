# Board and pull request reconciliation, 2026-12-17

Read from Azure DevOps on 2026-12-17 (`main` at `454b762`): all 54 work items
that existed before today's epics, and all 82 pull request numbers. Nothing was
changed by the check itself. The repo rule being checked is in `AGENTS.md`:
every merged pull request should have a Done card with linked commits, branch and
pull request.

## Summary

| | Count |
|---|---|
| Cards before today (all type Issue) | 54 (Done 44, Doing 6, To Do 4 including 2 unassigned bugs) |
| Pull requests completed (before PR 82) | 73, plus PR 82 merged today |
| Pull requests abandoned | 4 (28, 48, 53, 64) |
| Pull requests still open | 1 (78, AgnesT) |
| Cards with at least one linked pull request | 29 of 54 |
| Completed pull requests with no card | 44 of 73 |
| Done cards with a pull request but no branch or commit link | 0 |

The board is accurate for the work from 2026-12-16 onwards, when the card
automation arrived (PR 63): every card from then on links its pull request,
branch and commits. The gaps are almost all earlier work.

## Findings

### 1. Completed pull requests with no card (44)

- **Before the board was used (PRs 1 to 23):** the first site, agent rules,
  README and AI guides, the diagram and infrastructure documents, the content
  security policy. No cards were made; PRs 12 and 24 are linked (cards 40, 41).
- **Stage 2 (PRs 26 to 46, 50):** the schema, SQL Terraform, Key Vault, sign-in,
  audit, database role, retries, activities, bookings and care requests. Cards 3
  to 10 describe this work but carry no pull request links.
- **PRs 67 and 68** (task-card helper) have cards 47 and 48 whose titles name
  them, but the links were never added.
- **PRs 36 and 45** (AgnesT) match cards 19 and 20 by title only.

### 2. Done cards with no pull request link (16)

Matches below are suggestions taken from card and pull request titles; they have
not been checked against the code.

| Card | Owner | Suggested pull request |
|---|---|---|
| 2 Set up Azure with Terraform | ZulhardyR | early Stage 1 (PR 1), unclear |
| 3 Sign-in, accounts and roles | ZulhardyR | 33 |
| 4 Audit trail | ZulhardyR | 35 |
| 5 Tighten database permissions | ZulhardyR | 38 (and 43) |
| 6 Paused-database handling | ZulhardyR | 34, 37, 42 |
| 7 Activities page | ZulhardyR | 44 |
| 8 Bookings | ZulhardyR | 46 |
| 9 Demo data | ZulhardyR | 26 (the seed) |
| 10 Care requests | ZulhardyR | 50 (title already says so) |
| 17 Optional: build packages in the pipeline | ZulhardyR | unclear |
| 26 Check the live database has the latest schema | ZulhardyR | none; a live check |
| 47 Task-card helper works for every group member | ZulhardyR | 67 (title already says so) |
| 48 Fix task-card helper list command 404 | ZulhardyR | 68 (title already says so) |
| 16 Clean-up of `.vscode/settings.json` and an unused icon | AgnesT | unclear |
| 19 Website redesign version 1 | AgnesT | 36 |
| 20 Dark mode and SilverCare favicon | AgnesT | 45 |

### 3. Cards that look stuck

- **Doing, AgnesT:** cards 21 to 24 (links to DBS, UOB, OCBC, NTUC and HealthHub).
  PR 78 ("Feat/my first design change - Updates") is still open and probably
  carries this work; none of the four cards links to it.
- **Doing, ZulhardyR:** card 39, the admin scaling demo page. No pull request is
  linked; the page is simulated and changes nothing in Azure.
- **To Do:** card 27 (give Agnes database access, ZulhardyR), card 52
  (fluent-speaker check of Chinese, Malay and Tamil, AndrewL), and two
  unassigned bugs, 55 (buttons stay light in dark mode) and 56 (activity names
  and care-request options stay in English in other languages).

### 4. Abandoned and open pull requests

- 28 (AgnesT, design), 48 (AndrewL, booking), 53 (ZulhardyR, care-request admin;
  replaced by the reconciled PR 54) and 64 (AndrewL, language controls; replaced
  by PR 71) were abandoned, each replaced by later work.
- 78 (AgnesT) is open and has no card link.

## Done in this check

- Created seven epics (cards 64 to 70), assigned to ZulhardyR, and linked the 31
  cards assigned to ZulhardyR under them:

  | Epic | Children |
  |---|---|
  | 64 Azure hosting, pipeline and board tooling | 2, 17, 47, 48 |
  | 65 Accounts, database and audit trail | 3, 4, 5, 9, 26, 27 |
  | 66 Paused-database experience | 6, 25, 31, 50, 51 |
  | 67 Senior features and admin demo | 7, 8, 10, 39 |
  | 68 Containerize the website | 57 to 63 |
  | 69 Documentation and diagrams | 28, 29, 32 |
  | 70 Website design and sign-in pages | 15, 46 |

## Not done: needs the card owner's agreement

Editing another member's card needs their explicit say-so (`AGENTS.md`), and
adding an epic link or a pull request link edits the card. These were left alone.

| Card owner | Cards | Proposed epic |
|---|---|---|
| AndrewL | 11, 12, 13, 43 | 67 Senior features |
| AndrewL | 14, 40, 49, 52 | 70 Website design |
| AndrewL | 44, 45 | 64 Azure hosting and tooling |
| AndrewL | 18, 41, 42 | 69 Documentation |
| AndrewL | 53 (unused assets and dead CSS) | 70 Website design |
| AgnesT | 16, 19, 20, 21, 22, 23, 24 | 70 Website design |
| unassigned | 55, 56 (the two bugs) | 70 Website design |

The pull request links in section 2 for cards owned by ZulhardyR can be added
once the matches are confirmed.

## Suggested next steps

1. Add the confirmed pull request links to cards 3 to 10, 47 and 48 (mine).
2. Ask AgnesT whether PR 78 belongs to cards 21 to 24, and whether card 16, 19
   and 20 should link PRs 36 and 45.
3. Ask AndrewL to approve the epic links above, and AndrewL or ZulhardyR to move
   or close card 52 after the language check.
4. Decide who owns the two unassigned bugs, 55 and 56.
5. Close card 39 or link it to a pull request once the scaling demo page ships.
6. Repeat this check before the demo with `scripts\azdo-tasks.ps1 reconcile`.
   Each member's agent applies the epic links for that member's own cards with
   `scripts\azdo-tasks.ps1 set-parent <cardId> <epicId>`; the rules are in
   `docs/agent-rules/board-rules.md`.
