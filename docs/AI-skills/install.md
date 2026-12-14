# What to install: AI skills

For group members who use an AI coding agent on this project. You do not need
any of these to run or edit the website itself.

A skill is a set of instructions that an AI follows. Read it before you use it.

## First

Install these:

- Your AI agent, such as [Claude Code](https://claude.com/claude-code), Codex,
  Cursor, GitHub Copilot or Gemini CLI
- [Git](https://git-scm.com/downloads)
- [Node.js](https://nodejs.org) 20 or newer

Run the commands below in PowerShell unless a step says otherwise. When you
finish, restart your agent.

## 1. Security check (needed)

`senior-security-engineer` does the final check of the code, as
[security-rules.md](../agent-rules/security-rules.md) asks. It comes with the
[security-mcp](https://github.com/AbrahamOO/security-mcp) package (MIT).

```powershell
npx -y security-mcp@1.3.7 install
```

One command covers Claude Code, Cursor, VS Code with GitHub Copilot, Windsurf
and Codex. It changes the settings of every one of these that it finds on your
computer. For another agent, see the manual setup in the
[package guide](https://github.com/AbrahamOO/security-mcp#readme).

To run it, type `/senior-security-engineer` in Claude Code. In another agent,
ask it to use the `senior-security-engineer` prompt from `security-mcp`.

## 2. Superpowers (needed to follow the plans)

The plans in [docs/superpowers/plans](../superpowers/plans) use this plugin.
Use the row for your agent.

| Agent | How to install |
|---|---|
| Claude Code | Run `claude plugin install superpowers@claude-plugins-official` |
| Codex app | Click **Plugins** in the sidebar, then **+** next to Superpowers |
| Codex CLI | Type `/plugins`, search for `superpowers`, choose **Install Plugin** |
| Cursor | In the agent chat, type `/add-plugin superpowers` |
| GitHub Copilot CLI | Run `copilot plugin marketplace add obra/superpowers-marketplace`, then `copilot plugin install superpowers@superpowers-marketplace` |
| Gemini CLI | Run `gemini extensions install https://github.com/obra/superpowers` |

For other agents, see the
[Superpowers guide](https://github.com/obra/superpowers#readme).

## 3. Diagrams (only if you edit them)

`network-software-mapping` sets the layout of the infrastructure diagram.

In Claude Code:

```powershell
$dir = "$HOME\.claude\skills\network-software-mapping"; New-Item -ItemType Directory -Force $dir; Invoke-WebRequest "https://raw.githubusercontent.com/markus41/claude/f971cbfa27f0d1cd9d885bb9ae0f325dbe90dc27/plugins/drawio-diagramming/skills/network-software-mapping/SKILL.md" -OutFile "$dir\SKILL.md"
```

In another agent, download
[SKILL.md](https://raw.githubusercontent.com/markus41/claude/f971cbfa27f0d1cd9d885bb9ae0f325dbe90dc27/plugins/drawio-diagramming/skills/network-software-mapping/SKILL.md),
save it outside this project, and tell your agent to read it and follow it.

For the optional draw.io skill and how to ask for a diagram update, see
[ai-setup.md](../infra-diagrams/ai-setup.md).

## Check that it worked

Ask your agent: "Which of these can you use: senior-security-engineer,
superpowers, network-software-mapping?"
