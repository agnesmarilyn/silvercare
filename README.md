# SilverCare SG

A senior care website for our group capstone. It runs on Azure and is designed
to be easy for seniors: large buttons, plain words, and three languages
(English, Chinese and Tamil).

**Live site:** <https://app-silvercare-6u6bnx.azurewebsites.net>
(the free plan sleeps when idle, so the first visit can be slow)

> This is a demo with sample content. Nothing is saved or sent. It does not give
> medical advice and is not an emergency service. In an emergency, call 995.

## Progress

| Stage | What it adds | Status |
|---|---|---|
| 1 | Website, Azure hosting and automatic deployment | Done |
| 2 | Login, two roles (senior and administrator) and a database | Not started |
| 3 | Activities, bookings, care requests, admin screens and monitoring | Not started |

## What it uses

| Part | Tool |
|---|---|
| Website | Python 3.13 and Flask |
| Hosting | Azure App Service, free plan, in East Asia |
| Azure setup | Terraform |
| Tests and deployment | Azure DevOps Pipelines |

## Run it on your computer

You need [Python 3.13](https://www.python.org/downloads/). In PowerShell, from this folder:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r app\requirements-dev.txt
cd app
..\.venv\Scripts\python -m flask --app silvercare:create_app run
```

Then open <http://127.0.0.1:5000>. Press Ctrl+C to stop.

## Test it

From the `app` folder:

```powershell
..\.venv\Scripts\python -m ruff check .
..\.venv\Scripts\python -m pytest
```

## Make a change

1. Create a branch from `main`, named `feat/...`, `fix/...` or `chore/...`.
2. Make the change, test it, and add a line to the [changelog](docs/changelog/changelog.md).
   Record bug fixes in [bugfixes](docs/changelog/bugfixes.md) too.
3. Push the branch and open a pull request into `main`. The checks run automatically.
4. After it is merged, the project owner approves the deployment in Azure DevOps.

Nobody pushes directly to `main`.

## Where things are

| Path | Contents |
|---|---|
| `app/silvercare/` | The website |
| `app/silvercare/translations.json` | Wording in all three languages |
| `app/tests/` | Tests |
| `infra/` | Terraform, and the one-time Azure setup script |
| `scripts/` | Scripts the pipeline runs |
| `azure-pipelines.yml` | The pipeline |
| `docs/` | Guides, designs and change history |

## More information

- [Setting up Azure and Azure DevOps](docs/setup-azure-devops.md), including fixes for common problems
- [Design](docs/superpowers/specs/2026-12-11-silvercare-poc-design.md)
- [Rules for AI agents](AGENTS.md)
