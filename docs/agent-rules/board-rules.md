# Board rules: epics and reconciliation

Applies to every member's AI agent. It adds to the card workflow in
`AGENTS.md` (card per task, To Do, Doing, Done, linked evidence). Everything here
uses `scripts\azdo-tasks.ps1`, signed in with the Azure CLI as the member the
agent is working for.

## The one rule

An agent changes **only cards assigned to the signed-in member**. For anything
else it reports what it found and leaves the change to that card's owner. This
covers epic links and pull request links too: both edit the card.

The helper enforces this for `set-parent`. It refuses a card that is not assigned
to the signed-in person.

## Epics

An epic groups cards that belong to one piece of work. The group's current epics
are on the board (type Epic); list them with `scripts\azdo-tasks.ps1 reconcile`
(last section).

- **Reuse an existing epic** before making a new one. Make a new one only when
  no epic fits: `scripts\azdo-tasks.ps1 new-epic "<title>" -Description "<what
  it covers>"`. It is assigned to the signed-in member.
- **Every card gets an epic.** When an agent creates a card, it groups it in the
  same step: `scripts\azdo-tasks.ps1 set-parent <cardId> <epicId>`. A card can
  have one parent.
- **Standing permission for epics already on the board:** the group agreed (by
  merging this rule) that any member's agent may link that member's own cards
  under an existing epic, even when another member owns the epic. Nothing else on
  the epic is changed.
- **Epic state follows its cards:** To Do while every card is To Do, Doing once
  any card is Doing or some are Done, Done only when every card is Done. Only the
  epic's owner's agent changes the epic's state. Any other agent that finishes the
  first or last card of an epic says so in its report.
- Epics are never deleted to hide work. Delete only your own mistakes, as for
  cards.

## Reconciliation

The board is the audit trail, so it has to match what was built.

Run `scripts\azdo-tasks.ps1 reconcile`. It is read-only and lists:

1. completed pull requests that no card links;
2. Done cards with no pull request;
3. cards in Doing;
4. the signed-in member's cards that have no epic;
5. the epics.

When to run it: at the start of a work session that will create cards, before
any demo or hand-in, and whenever asked.

What the agent does with the result:

- **Own cards:** group them under an epic. Add a pull request link
  (`link-pr <cardId> <prId>`) only when the pull request clearly delivers that
  card, and confirm with the member first when the match rests on titles alone.
  Never invent a link to make the lists shorter. Work done before the board was
  used (early pull requests with no card) is recorded as a gap in the report; it
  is not given a fake card.
- **Other members' cards and pull requests:** list them in the report with the
  epic or link the agent would propose. Do not edit them. Tell the member so
  their own agent can do it.
- **Stuck cards:** a card in Doing for a long time is raised with its owner. It
  is not moved by another member's agent.

### The written report

When the check finds gaps worth recording, save a dated report as
`docs/reviews/<date>-board-reconciliation.md` (Summary, Findings, Done in this
check, Not done and why, Next steps) in a docs-only pull request with `[skip ci]`.
The first one is `docs/reviews/2026-12-17-board-reconciliation.md`; it also lists
the epics proposed for AndrewL's and AgnesT's cards.

## First run for a member who has not done this yet

1. `az account show --query user.name -o tsv`: confirm it is you.
2. `scripts\azdo-tasks.ps1 reconcile`.
3. For each of your own cards under "no epic", pick the epic from the list (the
   2026-12-17 report proposes one per card) and run `set-parent`.
4. For each of your Done cards with no pull request, find the pull request with
   `az repos pr list --status completed` or the report, check it, then `link-pr`.
5. Tell the other members about cards of theirs that need attention.

## Notes for agents on Windows

- `az rest --uri` with `$` or `&` in the address is cut off by the shell. Use
  the helper script, or pass parameters with `--uri-parameters`.
- Pull request links on a card use the link name `Pull Request`; the helper adds
  it with the right format.
