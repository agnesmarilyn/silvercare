# SilverCare Stage 1 (Website) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Put the green SilverCare page, with its new art, live on Azure through Azure DevOps.

**Architecture:** A small Flask app in `app/` serves the page. Terraform in `infra/` creates a free Linux App Service; a one-time script the user runs creates the resource group and private state storage. One pipeline checks pull requests and, after approval, deploys `main`.

**Tech Stack:** Python 3.13, Flask 3.1, gunicorn 27, pytest 9, Terraform 1.17, azurerm 5.16, Azure Pipelines.

**Spec:** `docs/superpowers/specs/2026-12-11-silvercare-poc-design.md`, stage 1 only. No database, login, Key Vault or private network yet.

## Global Constraints

- Every Azure resource is in `eastasia`. Resource tags are omitted for now.
- Code is stored only in Azure DevOps Repos. The user is the only deployment approver.
- The agent never runs `terraform apply`, Azure write commands, or a push to `main`. The user does.
- No AI author or co-author on commits. No subscription ID, tenant ID, key or email in any file.
- `mockup/`, `mockups/` and `capstone requirements/` stay out of Git, and existing mockups are never edited. No test may read them. `AGENTS.md` and `docs/agent-rules/` were added to Git later.
- Changes are recorded in `docs/changelog/changelog.md`.
- Names: resource group `rg-gen-capstone`, plan `asp-gen-capstone`, app `app-silvercare-<6 random characters>`, state container `tfstate`, plan container `tfplans`, service connection `sc-azure-gen-capstone`, environment `production`.

## Review Focus

- Narrow phone (360 px) at the largest text size (30 px): nothing cut off, no sideways scroll. Task 1.
- Switching to Chinese or Tamil, or high contrast: the art stays and all text stays readable. Task 1.
- Unknown web address: a friendly page with a way home, status 404. Task 1.
- A group member edits the pipeline in a pull request: it must not reach Azure. Tasks 3 and 4.
- Free hosting sleeps when idle: the post-deployment check waits for a slow start. Task 3.

---

### Task 1: Website

**Files:**
- Create: `app/silvercare/__init__.py`, `app/silvercare/templates/{home,not_found}.html`, `app/silvercare/static/art/{logo,garden,pill}.svg`
- Create: `app/requirements.txt`, `app/requirements-dev.txt` (versions pinned), `.gitignore`, `docs/changelog/changelog.md`
- Test: `app/tests/test_site.py`

**Interfaces:**
- Produces: `create_app() -> Flask` in package `silvercare`. Start command, from `app/`: `gunicorn --bind=0.0.0.0:8000 "silvercare:create_app()"`. `GET /health` returns 200 and `{"status": "ok"}`.

- [ ] **Step 1: Baseline.** Create branch `feat/website` and commit the specs and plans. `.gitignore` covers `.venv/`, `__pycache__/`, `.pytest_cache/`, `.terraform/`, `*.tfstate*`, `*.tfplan`, `*.tfvars`, but not `.terraform.lock.hcl`. Create a Python 3.13 environment in `.venv` with `uv` (add `--system-certs`, because of Norton).
- [ ] **Step 2: Write the failing tests:**
  - `test_home_page`: `GET /` is 200 and contains `SilverCare`.
  - `test_art_loads`: the page references `logo.svg`, `garden.svg` and `pill.svg` under `/static/art/`, each in an `<img>` with `alt=""`; each address returns 200 and type `image/svg+xml`.
  - `test_languages_kept`: page contains `data-lang="en"`, `data-lang="zh"`, `data-lang="ta"`.
  - `test_no_personal_or_medicine_names`: page matches none of `Lily|Metformin|Amlodipine`.
  - `test_unknown_address`: `GET /nope` is 404 and contains `href="/"`.
  - `test_health`: as in Interfaces.
  - `test_security_header`: `GET /` has `X-Content-Type-Options: nosniff`.
- [ ] **Step 3: Run** `python -m pytest` in `app/`. Expected: FAIL, no module `silvercare`.
- [ ] **Step 4: Build it.** `home.html` is `mockups/mockuphomepage8.html` once the user accepts it, with its embedded pictures replaced by the files from `mockups/art/`:
  - `logo.svg`: heart holding two people, maroon `#8a0f2e`, left of "SilverCare".
  - `garden.svg`: wide garden with Singapore skyline, palms and gazebo, across the top of the Today panel, no text over it.
  - `pill.svg`: maroon and white capsule with a tablet, in the reminder card.
- [ ] **Step 5: Run the tests.** Expected: 7 pass.
- [ ] **Step 6: Look at it in the browser** at 1250 px and 360 px: three languages, largest text, high contrast. Expected each time: `document.documentElement.scrollWidth <= innerWidth`, no clipped text.
- [ ] **Step 7: Show the user a screenshot and commit** `feat: add SilverCare website`.

### Task 2: Azure infrastructure code

**Files:**
- Create: `infra/versions.tf`, `infra/main.tf`, `infra/outputs.tf`, `infra/.terraform.lock.hcl`, `infra/bootstrap.ps1`

**Interfaces:**
- Consumes: Task 1's start command.
- Produces: outputs `app_name`, `site_url`; `bootstrap.ps1` prints `TF_STATE_ACCOUNT=<name>`.

- [ ] **Step 1: Write the Terraform.**
  - `versions.tf`: Terraform `~> 1.17`, azurerm `~> 5.16`, random `~> 3.0`; `resource_provider_registrations = "none"`; `backend "azurerm"` with container `tfstate`, key `gen-capstone.tfstate`, `use_azuread_auth = true`, account name supplied at init.
  - `main.tf`: existing resource group as a data source; Linux service plan `F1`; Linux web app with Python 3.13, Task 1's start command, `always_on = false`, HTTPS only, TLS 1.2 minimum, FTP and publishing passwords off, `SCM_DO_BUILD_DURING_DEPLOYMENT = "true"`.
- [ ] **Step 2: Write `bootstrap.ps1`** for the user. It shows the active subscription and asks for confirmation, then creates `rg-gen-capstone` and a storage account in `eastasia` (`Standard_LRS`, TLS 1.2, no public blobs, shared keys off, versioning on) with both containers. Account name: `stgencap` plus the first 8 hex characters of the SHA-256 of the subscription ID. Safe to rerun; stops on the first failed command.
- [ ] **Step 3: Validate** in `infra/`: `terraform init -backend=false`, `fmt -check`, `validate`, `tflint`, Checkov. Expected: all pass. Skip a Checkov rule only when it needs a paid tier or a later stage, with the reason inline. Parse `bootstrap.ps1` with the PowerShell parser: no errors. Do not run it.
- [ ] **Step 4: Commit** `feat: add App Service infrastructure`.

### Task 3: Pipeline and setup guide

**Files:**
- Create: `azure-pipelines.yml`, `docs/setup-azure-devops.md`

**Interfaces:**
- Consumes: Tasks 1 and 2; pipeline variable `TF_STATE_ACCOUNT`.

- [ ] **Step 1: Write three stages** on `ubuntu-latest`, triggered by `main`, tool versions pinned:
  - `Checks`: pytest, Terraform format and validate, TFLint, Checkov. No Azure connection.
  - `Plan`: only on `main`, never for pull requests. Signs in through the service connection with its OIDC token (`ARM_USE_OIDC`, `ARM_OIDC_TOKEN`; client and tenant from `addSpnToEnvironment`; subscription from `az account show`). Prints the plan and saves it to `tfplans` as `$(Build.BuildId).tfplan`, not as a pipeline artifact, because later plans may hold sensitive values.
  - `Deploy`: same condition, environment `production`. Applies that saved plan, publishes `app/` (without tests) with `AzureWebApp@1`, then checks `site_url/health` for up to 5 minutes.
- [ ] **Step 2: Write the setup guide** covering Task 4 in order, for someone new to Azure DevOps.
- [ ] **Step 3: Check** the YAML parses, only `Plan` and `Deploy` name the service connection, and both carry the `main` condition. Update the changelog.
- [ ] **Step 4: Commit** `feat: add Azure DevOps pipeline`.

### Task 4: Setup and first deployment (user, guided)

- [ ] **Step 1:** Confirm the project is private and Microsoft-hosted parallel jobs is at least 1.
- [ ] **Step 2:** Run `infra/bootstrap.ps1`.
- [ ] **Step 3:** Create service connection `sc-azure-gen-capstone` (Azure Resource Manager, automatic workload identity federation, scoped to `rg-gen-capstone`). Grant its identity **Storage Blob Data Contributor** on the state storage account only.
- [ ] **Step 4:** Push the existing README commit as `main` while the repo is empty, then push `feat/website`.
- [ ] **Step 5:** Create environment `production` with the user as sole approver. On the service connection, add a branch control check allowing only `refs/heads/main`.
- [ ] **Step 6:** Create the pipeline from `feat/website`, with variable `TF_STATE_ACCOUNT`.
- [ ] **Step 7:** Protect `main`: pull request and passing pipeline required; the user is a required reviewer and may approve their own changes.
- [ ] **Step 8:** Open the pull request. The user merges, reads the plan (expected: 3 to add, 0 to change, 0 to destroy) and approves.
- [ ] **Step 9:** Open `site_url` on a computer and a phone, then add the two group members as Basic users and Contributors.
