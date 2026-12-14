# SilverCare infrastructure brief

Current state on 2026-12-13, `main` at `f3470d3`, checked against live Azure.
The reasons below come from the
[approved design](../superpowers/specs/2026-12-11-silvercare-poc-design.md), the
Terraform in `infra/` and the pipeline file.

![SilverCare current infrastructure](infrastructure.png)

## Summary

SilverCare is a website for seniors, built with Flask and hosted on free Azure
App Service in East Asia. Terraform creates the hosting, and Azure DevOps tests
and deploys every change after a group member approves it. This is stage 1 of
three: the website only, with no login and no database yet.

## How to read the diagram

1. Visitors open the site over HTTPS.
2. A group member pushes a branch and opens a pull request. The pipeline runs the
   checks, and `main` accepts changes only through pull requests.
3. After a merge, the pipeline shows the Terraform plan and saves it in private
   storage.
4. A group member approves. The pipeline applies that exact plan, publishes the
   site and checks that it responds.
5. The pipeline signs in to Azure with a short-lived token, so no password is
   stored.

## Why these services

| Service | Why we use it | Alternative and why not |
|---|---|---|
| App Service (Linux) | Runs the Flask app as it is, with HTTPS included, and matches the group's slides. One app to build and explain. | Static Web Apps with a separate API would split login and data across two parts. Container Apps with Docker scales well but is more to build and explain. |
| App Service plan, F1 Free | Stage 1 needs no database or private network, so hosting costs about nothing. | Basic B1, about US$15 a month, is planned from stage 2 because the private network needs it. |
| East Asia region | The student subscription blocks Southeast Asia. | Southeast Asia is nearer to Singapore, but not available to us. |
| Storage account | Keeps Terraform's state and saved plans private and shared by the pipeline. Shared keys and public access are off, and old plans are deleted after 30 days. | State on one person's computer could not be used by the pipeline. |
| Terraform | Creates the same hosting every time, and shows changes before they happen. | Setting up by hand in the portal cannot be reviewed or repeated. |
| Azure Repos and Pipelines | Code, checks and approvals in one place, meeting the capstone's CI/CD requirement. The group decided to keep the code only in Azure DevOps. | GitHub with Actions, named in the earlier slides, was replaced by this choice. |
| Workload identity federation | The pipeline signs in without a stored secret. It can change only this resource group and read the subscription. | A client secret would have to be stored and renewed. |
| Managed identity on the web app | Lets the app sign in to other Azure services without a password. Nothing uses it yet; the database will in stage 2. | A database password would have to be stored. |

## Monitoring

No monitoring is provisioned by Terraform, so the diagram only says so in a note
at the bottom. Application Insights, Log Analytics and an action group do exist
in Azure:

- The design plans Application Insights with a daily limit, a health page and a
  server-error alert, to show the site can be watched.
- Log Analytics is where Application Insights keeps its data.
- The "Smart Detection" action group is normally added by Azure itself together
  with Application Insights.
- The web app has no connection setting for Application Insights, so no app
  telemetry is configured. No alert rules were found.

The group still needs to decide whether to keep these and add them to Terraform.

## Planned next, not built yet

| Stage | Adds |
|---|---|
| 2. Login and database | PostgreSQL Flexible Server on a private network, Key Vault, two user roles, hosting on B1. About US$36 a month plus storage. |
| 3. Demo features | Activities, bookings, care requests, admin screens and monitoring. |

Costs are US list-price estimates from the design, checked on 2026-12-11.

## Current limits

- The free plan sleeps when nobody visits, so the first page load is slow.
- It runs one copy of the site in one region, with no redundancy.
- To scale, move to larger or more App Service instances.
