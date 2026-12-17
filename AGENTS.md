# Agent Instructions — gen-capstone

This file is the entry point for AI agents working in this
repository. Shared, repo-agnostic standards live in
`docs/agent-rules/` and apply in full; this file holds only what is
specific to the `gen-capstone` repository.

## Shared standards

Read these first — they are not restated below.

| File | Covers |
|---|---|
| [`docs/agent-rules/coding-rules.md`](docs/agent-rules/coding-rules.md) | Engineering principles: correctness, simplicity, surgical changes, testing, error handling, code review |
| [`docs/agent-rules/security-rules.md`](docs/agent-rules/security-rules.md) | Secrets, credentials, authentication, input validation, least privilege, logging |
| [`docs/agent-rules/repository-rules.md`](docs/agent-rules/repository-rules.md) | Git workflow, PR process, commit authorship, CI/CD change approval |
| [`docs/agent-rules/azure-terraform-rules.md`](docs/agent-rules/azure-terraform-rules.md) | Terraform/Azure operating mode, restrictions, region/tags, cost controls, PR requirements for infra changes |
| [`docs/agent-rules/project-knowledge.md`](docs/agent-rules/project-knowledge.md) | Preserve project knowledge and reduce regressions when making changes. |
| [`docs/agent-rules/board-rules.md`](docs/agent-rules/board-rules.md) | Board epics (every card gets one) and the read-only pull request reconciliation; agents change only the signed-in member's own cards |

## Purpose

Rules for gen-capstone project. Repo lives in https://dev.azure.com/ZulhardyR/gen-capstone

## Change Tracking

All significant repository changes must be dated and recorded in:

- `docs/changelog/changelog.md`
- `docs/changelog/bugfixes.md`

When making changes:
- New features go to "Added"
- Behavior changes go to "Changed"
- Defects go to "Fixed"
- Removed functionality goes to "Removed"

Bug investigations and remediations should also be recorded in `bugfixes.md`.

## Azure DevOps task-card management (automatic)

Every engineering task must be tracked on the project board. This is part of
every task's definition of done, and it happens automatically in every session.

- Project: `gen-capstone` · Organization: `https://dev.azure.com/ZulhardyR` ·
  Team: `gen-capstone Team` · Process: Basic (`Issue` states are `To Do`,
  `Doing`, `Done`).
- The agent works as whichever group member is signed in to the Azure CLI
  (ZulhardyR, AndrewL or AgnesT; all three are equal owners with full access).
  New cards are assigned to that signed-in person; pass `-AssignedTo <sign-in>`
  only when the person who asked wants it on someone else. Never create, edit,
  move or delete another member's work items without their explicit
  authorization.
- Authentication uses the signed-in Azure CLI identity, never a stored PAT.
  Verify it first:
  `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\azdo-tasks.ps1 auth-check`
  and confirm `az account show --query user.name -o tsv` is the person you are
  working for.

Epics and the pull request reconciliation are covered in
[`docs/agent-rules/board-rules.md`](docs/agent-rules/board-rules.md); read it
before changing the board.

Workflow, in order:

1. Before starting a new task, check the board for an existing relevant card
   (`scripts\azdo-tasks.ps1 list`). Reuse a matching card; never duplicate it.
2. If no card exists, create one assigned to the signed-in person, starting in `To Do`:
   `scripts\azdo-tasks.ps1 new "<title>" -Description "<concise>" -AcceptanceCriteria "<measurable>"`.
   Then group it under an epic: `scripts\azdo-tasks.ps1 set-parent <id> <epicId>`.
3. When implementation begins, move it to `Doing`:
   `scripts\azdo-tasks.ps1 set-state <id> Doing`.
4. Link the evidence to the card as it is produced:
   - pull request: `scripts\azdo-tasks.ps1 link-pr <id> <pullRequestId>`
   - branch: `scripts\azdo-tasks.ps1 link-branch <id> refs/heads/<branch>`
   - commit: `scripts\azdo-tasks.ps1 link-commit <id> <full-sha>`
5. Update the card with meaningful progress and verification results:
   `scripts\azdo-tasks.ps1 update -Id <id> -Description "<...>" -AcceptanceCriteria "<...>"`.
6. Move to `Done` only after the pull request is merged, required tests pass,
   the deployment succeeds and the functionality is verified:
   `scripts\azdo-tasks.ps1 set-state <id> Done`.
7. If deployment fails, keep the card in `Doing` and write the blocker into the
   description. Never mark it `Done` to hide a failure.

Housekeeping and reconciliation:

- Azure DevOps requires fixed link names: pull requests use `Pull Request`,
  commits use `Fixed in Commit`, and branches use `Branch`. The helper handles
  these names and URI formats.
- Delete only the signed-in person's own junk cards with
  `az boards work-item delete --id <id> -y` (contributors cannot `--destroy`;
  the soft delete goes to the recycle bin).
- Keep the board healthy: periodically reconcile merged pull requests
  (`az repos pr list`) and successful pipeline runs against the board, and make
  sure each merged pull request has a Done card with acceptance criteria and
  linked commits, branch and pull request. This is how the board stays an
  accurate, auditable record of what was actually built and deployed.
