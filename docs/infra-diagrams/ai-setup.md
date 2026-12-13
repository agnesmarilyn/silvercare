# Set up your AI to draw these diagrams

For group members who want their own AI to update the diagram and brief in this
folder.

## What was used

| Item | What it does | Needed? |
|---|---|---|
| [network-software-mapping](https://github.com/markus41/claude/tree/f971cbfa27f0d1cd9d885bb9ae0f325dbe90dc27/plugins/drawio-diagramming/skills/network-software-mapping) skill (MIT) | Layout, trust zones, line styles and legend. The current diagram follows it. | Yes |
| [claude-drawio-plugin](https://github.com/rockyco/claude-drawio-plugin/tree/3d3aaeda0e8714f9ab9ef4828b57d7c360281601) (MIT) | General rules for tidy draw.io files. Read for the first draft only. It is aimed at hardware (FPGA) diagrams. | Optional |
| [draw.io](https://app.diagrams.net/) | Opens, edits and exports the diagram. The Azure icons are built in. | Yes, in the browser or the desktop app |
| Azure CLI, with access to the subscription | Compares the diagram with what is really in Azure. | No. Group members do not need Azure access. |

A skill is a text file of instructions for an AI. Read it before you install it.

## Install in Claude Code

Run these in PowerShell, then start a new Claude Code session.

The main skill:

```powershell
$dir = "$HOME\.claude\skills\network-software-mapping"
New-Item -ItemType Directory -Force $dir
Invoke-WebRequest "https://raw.githubusercontent.com/markus41/claude/f971cbfa27f0d1cd9d885bb9ae0f325dbe90dc27/plugins/drawio-diagramming/skills/network-software-mapping/SKILL.md" -OutFile "$dir\SKILL.md"
```

The optional draw.io skill. Run it from a folder outside this project:

```powershell
git clone https://github.com/rockyco/claude-drawio-plugin.git
git -C claude-drawio-plugin checkout 3d3aaeda0e8714f9ab9ef4828b57d7c360281601
New-Item -ItemType Directory -Force "$HOME\.claude\skills"
Copy-Item -Recurse claude-drawio-plugin\skills\drawio "$HOME\.claude\skills\drawio"
```

## Use it with another AI

If your AI has no skills feature, download the `SKILL.md` file from the link in
the table, attach it or save it outside this project, and tell your AI to read it
and follow it.

## Ask for an update

Paste this into your AI, with the project folder open:

```text
Read AGENTS.md, then use the network-software-mapping skill to update
docs/infra-diagrams/infrastructure.drawio and infrastructure-brief.md so they
match infra/, azure-pipelines.yml and the design documents. Keep the Azure icons
already in the file (img/lib/azure2). Do not change anything in Azure. Tell me
what you could not check.
```

## Export the picture

1. Open `infrastructure.drawio` in [draw.io](https://app.diagrams.net/).
2. Choose **File > Export as > PNG**.
3. Save it over `infrastructure.png`.

## Good to know

- The skill lists an older set of Azure shapes (`mxgraph.azure`). The diagram
  uses the newer icons.
- Without Azure access, your AI can only check the code. Ask the project owner to
  confirm what is live, including the monitoring resources that are not in
  Terraform.
