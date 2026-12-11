# SilverCare SG Hosting Implementation Plan

> **Replaced. Do not build from this.** See `docs/superpowers/specs/2026-12-11-silvercare-poc-design.md`.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Publish the SilverCare SG mockup on Azure, deployed from Azure DevOps with Terraform.

**Architecture:** A static page in `site/` is published to one Free Azure Static Web App. Terraform in `infra/` creates that app; a one-time script the user runs creates the resource group and private state storage. One Azure Pipelines file checks pull requests and, after approval, deploys `main`.

**Tech Stack:** HTML/CSS/SVG, Node built-in test runner, Terraform 1.17.x, azurerm 5.x, Azure Pipelines.

**Spec:** `docs/superpowers/specs/2026-12-11-silvercare-hosting-design.md`

## Global Constraints

- Every Azure resource is in `eastasia`. Resource tags are omitted for now.
- Code is stored only in Azure DevOps Repos. The user is the only deployment approver.
- The agent never runs `terraform apply`, Azure write commands, or a push to `main`. The user does.
- No AI author or co-author on commits. No subscription ID, tenant ID, key or email in any file.
- Existing files under `mockups/` and `mockup/` are never edited.
- Do not commit `mockups.zip` (duplicate archive). List it in `.git/info/exclude`. `AGENTS.md` and `docs/agent-rules/` were added to Git later, without the homelab details.
- Changes are recorded in `docs/changelog/changelog.md`.
- Names: resource group `rg-gen-capstone`, app `swa-gen-capstone`, state container `tfstate`, plan container `tfplans`, service connection `sc-azure-gen-capstone`, environment `production`.

## Review Focus

- Narrow phone (360 px) at the largest text size (30 px): nothing cut off, no sideways scroll. Task 1.
- Switching to Chinese or Tamil: the new art stays and text still changes. Task 1.
- High contrast mode: text over or beside the art stays readable. Task 1.
- Unknown web address: shows the home page, not an Azure error. Task 1.
- A group member edits the pipeline in a pull request: it must not reach Azure. Tasks 3 and 4.

---

### Task 1: Website

**Files:**
- Create: `mockups/mockuphomepage8.html`, `mockups/art/{logo,garden,pill}.svg`
- Create: `site/index.html`, `site/art/*.svg` (byte-identical copies), `site/staticwebapp.config.json`
- Create: `.gitignore`, `docs/changelog/changelog.md`
- Test: `tests/site.test.mjs`

**Interfaces:**
- Produces: `site/`, ready to publish with no build step.

- [ ] **Step 1: Baseline.** Create branch `feat/hosting`; commit the existing mockups and the spec and plan. `.gitignore` covers `.terraform/`, `*.tfstate*`, `*.tfplan`, `*.tfvars`; it must not ignore `.terraform.lock.hcl`.
- [ ] **Step 2: Write the failing tests** (run from the repo root), one per line:
  - `page matches version 8`: `site/index.html` and each `site/art` file equal their `mockups/` counterparts.
  - `art is present and decorative`: the page has `src="art/logo.svg"`, `src="art/garden.svg"`, `src="art/pill.svg"`, each `<img>` with `alt=""`.
  - `no private-looking details`: the page matches none of `/Lily|Metformin|Amlodipine/`.
  - `languages kept`: the page has `data-lang="en"`, `data-lang="zh"`, `data-lang="ta"`.
  - `self-contained`: no `http://` or `https://` in any `src` or `href`.
  - `unknown addresses show home`: config `navigationFallback.rewrite === "/index.html"` and `exclude` contains `/art/*`.
- [ ] **Step 3: Run** `node --test tests/site.test.mjs`. Expected: FAIL, files missing.
- [ ] **Step 4: Build version 8** from `mockuphomepage7.html`, changing only what the art needs. Draw the three SVGs fresh, based on the AI image:
  - `logo.svg`: heart holding two people, maroon `#8a0f2e`, left of "SilverCare".
  - `garden.svg`: wide garden scene with Singapore skyline, palms and gazebo, across the top of the Today panel, with no text over it.
  - `pill.svg`: maroon and white capsule with a tablet, in the reminder card.
  - Copy to `site/`; the config also sets header `X-Content-Type-Options: nosniff`.
- [ ] **Step 5: Run the tests.** Expected: 6 pass.
- [ ] **Step 6: Look at it in the browser** at 1250 px and 360 px wide: three languages, largest text, high contrast. Expected at every setting: `document.documentElement.scrollWidth <= innerWidth`, and no clipped text.
- [ ] **Step 7: Show the user a screenshot, then commit** `feat: add SilverCare site with new art`.

### Task 2: Infrastructure code

**Files:**
- Create: `infra/versions.tf`, `infra/main.tf`, `infra/outputs.tf`, `infra/.terraform.lock.hcl`, `infra/bootstrap.ps1`

**Interfaces:**
- Produces: Terraform outputs `static_web_app_name`, `site_url`; `bootstrap.ps1` prints `TF_STATE_ACCOUNT=<name>`.

- [ ] **Step 1: Write the Terraform.**
  - `versions.tf`: Terraform `~> 1.17`, azurerm `~> 5.16`, `resource_provider_registrations = "none"`, `backend "azurerm"` with container `tfstate`, key `gen-capstone.tfstate`, `use_azuread_auth = true`; the account name is supplied at init.
  - `main.tf`: `data "azurerm_resource_group"` for `rg-gen-capstone`; `azurerm_static_web_app` named `swa-gen-capstone`, `eastasia`, both SKU fields `Free`.
- [ ] **Step 2: Write `bootstrap.ps1`**, for the user. It shows the active subscription name and asks for confirmation, then creates `rg-gen-capstone` and a storage account in `eastasia` (`Standard_LRS`, TLS 1.2, no public blobs, shared keys off, blob versioning on) with both containers. Account name: `stgencap` plus the first 8 hex characters of the SHA-256 of the subscription ID. Safe to rerun; stops on the first failed command.
- [ ] **Step 3: Validate.** In `infra/`: `terraform init -backend=false`, `terraform fmt -check`, `terraform validate`, `tflint`, and Checkov on the folder. Expected: all pass. Skip a Checkov rule only if it needs a paid tier, with the reason inline. Parse `bootstrap.ps1` with the PowerShell parser: no errors. Do not run it.
- [ ] **Step 4: Commit** `feat: add Terraform for Static Web App`.

### Task 3: Pipeline and setup guide

**Files:**
- Create: `azure-pipelines.yml`, `docs/setup-azure-devops.md`

**Interfaces:**
- Consumes: Task 2 outputs; pipeline variable `TF_STATE_ACCOUNT`.

- [ ] **Step 1: Write three stages** on `ubuntu-latest`, triggered by `main`:
  - `Checks`: site tests, Terraform format and validate, TFLint, Checkov. Uses no Azure connection. Tool versions pinned.
  - `Plan`: skipped for pull requests and any branch but `main`. Signs in through the service connection using its OIDC token (`ARM_USE_OIDC`, `ARM_OIDC_TOKEN`, client and tenant from `addSpnToEnvironment`; subscription from `az account show`). Prints the plan and saves it to the `tfplans` container as `$(Build.BuildId).tfplan`. Never a pipeline artifact: it can hold the deployment key.
  - `Deploy`: same condition, environment `production`. Applies that exact saved plan, reads the deployment key into a masked secret variable, publishes `site/` with `AzureStaticWebApp@0` (`skip_app_build: true`), then requires HTTP 200 and the text `SilverCare` from `site_url`.
- [ ] **Step 2: Write the setup guide** covering Task 4 in order, for someone new to Azure DevOps.
- [ ] **Step 3: Check** that the YAML parses, only `Plan` and `Deploy` name the service connection, and both carry the `main` condition. Update the changelog.
- [ ] **Step 4: Commit** `feat: add Azure DevOps pipeline`.

### Task 4: Setup and first deployment (user, guided)

- [ ] **Step 1:** Confirm the project is private and Microsoft-hosted parallel jobs is at least 1.
- [ ] **Step 2:** Run `infra/bootstrap.ps1`.
- [ ] **Step 3:** Create service connection `sc-azure-gen-capstone` (Azure Resource Manager, automatic workload identity federation, scoped to `rg-gen-capstone`). Grant its identity **Storage Blob Data Contributor** on the state storage account only.
- [ ] **Step 4:** Push the existing README commit as `main` while the repo is still empty, then push `feat/hosting`. Pushing is the user's go-ahead.
- [ ] **Step 5:** Create environment `production` with the user as sole approver. On the service connection, add a branch control check allowing only `refs/heads/main`.
- [ ] **Step 6:** Create the pipeline from `feat/hosting`, with variable `TF_STATE_ACCOUNT`.
- [ ] **Step 7:** Protect `main`: pull request and passing `Checks` required, the user a required reviewer who may approve their own changes.
- [ ] **Step 8:** Open the pull request. The user merges, reads the plan (expected: 1 to add, 0 to change, 0 to destroy) and approves.
- [ ] **Step 9:** Open `site_url`, check the page and an unknown address, then add the two group members as Basic users and Contributors.
