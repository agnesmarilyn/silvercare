# Plan (DRAFT): run the website as a container

Date: 2026-12-17 · Status: draft for the group's decision, nothing built yet.

## Goal

Package only the Flask website (`app/silvercare`) as a Docker image and run it
on App Service for Containers until the demo ends (end of February 2027). SQL,
Key Vault, the managed identity and Terraform state stay as they are.

## Why

Same environment on a laptop and in Azure, pinned dependencies, rollback by
image tag, and a clear story for the capstone and the scaling demo.

## Cost (East Asia retail prices, checked 2026-12-17)

**F1 can run a custom container (verified 2026-12-17).** A throwaway free Linux
plan in eastasia ran a web app from `mcr.microsoft.com/appsvc/staticsite:latest`
and answered HTTP 200. The plan therefore stays on F1 and costs nothing extra.

| Item | Per month | 17 Dec to 28 Feb (73 days) |
|---|---|---|
| Plan F1 (stays) | $0 | $0 |
| Container Registry Basic | about $5 | about $12 |
| **Added** | about $5 | **about $12** |

A public image on another registry would cost $0 but adds an outside account.
Plan B1 (about $13-15 a month) is only needed for Always On or for scaling out
to 2 instances in the scaling demo. F1 keeps its limits: a daily CPU-minute
quota, 1 GB memory, no Always On, no scale-out.

Spend so far this year is about $0.02. The remaining credit and its expiry date
are only visible in the portal (Cost Management + Billing > Credits): confirm the
credit lasts past 28 February 2027 before starting. Set a budget alert at $60.
Delete the registry on 1 March 2027 (it bills continuously).

## Decisions and checks before any code

1. **Registry access: decided 2026-12-17, option A (role assignments).** The
   pipeline cannot create role assignments (see the comment at the top of
   `infra/keyvault.tf`), so Terraform cannot grant them. The owner makes two
   role assignments by hand, once, documented like the existing manual steps in
   `docs/setup-azure-devops.md`:
   - `AcrPull` on the registry for the website's managed identity;
   - `AcrPush` on the registry for the pipeline's service principal.

   Chosen because it needs no passwords or tokens, each identity can do one thing
   on one registry, and it matches how the site already reaches SQL and Key Vault.
   Never enable the registry admin user (shared password). Options not chosen:
   `az acr build` from the pipeline (ACR Tasks may be blocked on a student
   subscription) and a public image on another registry (exposes the source code
   and adds an outside account and a stored token).
2. **The real app on F1:** the test used a tiny public image. Confirm the SilverCare
   image starts within F1's limits (memory, startup time) before cut-over.

## Steps

Each step is its own PR. Docs-only PRs get `[skip ci]` in the title.

1. **Dockerfile and tests (no Azure change).**
   - `app/Dockerfile`: `python:3.13-slim`, install `requirements.txt`, copy
     `silvercare/`, non-root user, `EXPOSE 8000`, run
     `gunicorn --bind=0.0.0.0:8000 "silvercare:create_app()"`.
   - `app/.dockerignore`: tests, `__pycache__`, `seed_demo.py`, dev files.
   - Install whatever system libraries `mssql-python` needs on slim Debian; this is
     the main technical risk.
   - Docker is not installed on this machine, so build in the pipeline's Checks
     stage (new step: build the image and call `/health` in it) or install Docker
     Desktop first.
2. **Infrastructure (Terraform, one PR).**
   - Registry in `eastasia`, Basic SKU, admin user disabled.
   - Web app: swap `application_stack { python_version }` for
     `docker_image_name` and `docker_registry_url`, set
     `WEBSITES_PORT = 8000`, drop `SCM_DO_BUILD_DURING_DEPLOYMENT` and
     `app_command_line`, use the managed identity to pull from the registry.
   - Plan stays on F1 (verified). Always On stays off.
   - Validation before review: fmt, validate, tflint, checkov, plan. The plan must
     show no destroy of SQL, Key Vault, the managed identity or role assignments.
3. **Owner's one-off role assignments** (option A above), then confirm the
   registry accepts a push.
4. **Pipeline.** Checks stays. Deploy becomes: apply Terraform, build and push the
   image tagged with the commit SHA (never `latest`), point the web app at that
   tag, run `scripts/check-site.sh`. Remove the zip packaging steps.
5. **Cut over and verify.** Deploy through the existing approval gate; check the
   sign-in, a booking, `/health` and `/health/database` (including the paused
   database page).
6. **Docs.** Update `docs/changelog/changelog.md` ("Changed"), `bugfixes.md` if
   anything breaks, and the setup guide.
7. **After the demo (1 March 2027).** Delete the registry.

## Rollback

Set the web app back to an earlier image tag (one setting). If the container
approach fails outright, revert the infrastructure PR; the zip deployment still
works because the app code is unchanged.

## Out of scope

SQL, Key Vault, authentication, the app's features, and any Terraform apply by
the agent (the pipeline applies, after human approval).

## Board

One card for this plan, then one per step above as work begins, each linked to
its PR, branch and commits.
