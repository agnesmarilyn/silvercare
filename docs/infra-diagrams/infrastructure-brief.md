# SilverCare infrastructure brief

Current state on 2026-12-18, `main` at `318cbed`. The resources in the resource
group were rechecked against live Azure on 2026-12-17: the web app and its plan,
the storage account, the SQL server with the `silvercare` database, the Key Vault
and the Container Registry.
The reasons below come from the
[approved design](../superpowers/specs/2026-12-11-silvercare-poc-design.md), the
Terraform in `infra/` and the pipeline file.

![SilverCare current infrastructure](infrastructure.png)

## Summary

SilverCare is a website for seniors, built with Flask and hosted on free Azure
App Service in East Asia. Since 2026-12-17 the site runs as a container image
that the pipeline builds and keeps in our own Azure Container Registry. Terraform creates the hosting, and Azure DevOps tests
and deploys every change after a group member approves it. Stage 2 is built: the
site has sign-in, activities, bookings, care requests and admin screens, backed
by a free Azure SQL database and a Key Vault that holds the session key. Stage 3
(monitoring) is not built yet.

## How to read the diagram

The picture shows only what runs in Azure for the website, left to right.

1. Visitors open the site over HTTPS. The site runs from a container image that
   App Service pulls from the Container Registry when it starts, using its own
   managed identity (the `AcrPull` role, no password). It reads and writes its
   data in the Azure SQL database, signing in as that same identity, and reads
   the session key from Key Vault when it starts. The image holds only the
   website code; the database, the vault and the secrets stay outside it.
2. Everything sits in one resource group, `rg-gen-capstone`, in East Asia. The
   storage account holds Terraform's state and saved plans, not site data.

## How changes reach Azure (not drawn)

Azure DevOps holds the code and runs the delivery pipeline; it is left out of
the picture on purpose.

1. A group member pushes a branch and opens a pull request. The pipeline runs the
   checks, and `main` accepts changes only through pull requests.
2. After a merge, the pipeline builds the website image, tags it with the commit
   and pushes it to the registry. It then shows the Terraform plan, which points
   the web app at that tag, and saves the plan in private storage.
3. A group member approves. The pipeline applies that exact plan, so the site
   restarts on the new image, and checks that it responds.
4. The pipeline signs in to Azure with a short-lived token, so no password is
   stored. It can change only this resource group, use the storage containers, read the
   subscription and push images to the registry (the `AcrPush` role).

## Why these services

| Service | Why we use it | Alternative and why not |
|---|---|---|
| App Service (Linux), running a container | Runs the Flask app from a container image, with HTTPS included, and matches the group's slides. The same image runs on a laptop and in Azure, and a release can be rolled back by choosing an earlier image tag. | Static Web Apps with a separate API would split login and data across two parts. Container Apps scales further but is more to build and explain. |
| Container Registry (Basic) | Stores the website image. App Service pulls it with its managed identity and the pipeline pushes with its own, through two Azure roles made once by the owner; the admin user (a shared password) is off. About $5 a month. | A public image on another registry would avoid the cost but expose the code and add an outside account. Deleted after the demo ends (from 1 March 2027). |
| App Service plan, F1 Free | The database is reached over its normal endpoint, so no private network is needed and hosting costs about nothing. It runs the container image too (tested 2026-12-17). | The paid Basic B1 plan was only needed for a private network, which Azure SQL does not require. |
| Azure SQL Database (serverless, free offer) | Holds accounts, activities, bookings, care requests and reminders at no cost. Only Entra sign-in is allowed (no SQL passwords), the firewall allows Azure services only, and the website's role can do only what `grants.sql` gives it. | A paid tier would cost money. The free database pauses soon after the site goes quiet (the setting reads 60 minutes, but in practice it pauses after minutes, not an hour), so the first request wakes it and the site shows a "waking up" page that checks by itself. |
| Key Vault | Keeps the session key out of the code and the Terraform state. The website can only read; the owner can manage it. | Storing the key in app settings would put it in plain text. |
| East Asia region | The student subscription blocks Southeast Asia. | Southeast Asia is nearer to Singapore, but not available to us. |
| Storage account | Keeps Terraform's state and saved plans private and shared by the pipeline. Shared keys and public access are off, and old plans are deleted after 30 days. | State on one person's computer could not be used by the pipeline. |
| Terraform | Creates the same hosting every time, and shows changes before they happen. | Setting up by hand in the portal cannot be reviewed or repeated. |
| Azure Repos and Pipelines | Code, checks and approvals in one place, meeting the capstone's CI/CD requirement. The group decided to keep the code only in Azure DevOps. | GitHub with Actions, named in the earlier slides, was replaced by this choice. |
| Workload identity federation | The pipeline signs in without a stored secret. It can change only this resource group and read the subscription. | A client secret would have to be stored and renewed. |
| Managed identity on the web app | Lets the app sign in to the database and read Key Vault without a password. | A database password would have to be stored. |

## Monitoring

No monitoring is provisioned. The Application Insights resource, Log Analytics
workspace and action group that had been created outside Terraform were deleted
on 2026-12-14.

- Turning monitoring on in the portal does not last: the next deployment removes
  the setting from the web app, because Terraform manages the app's settings.
- The design plans Application Insights with a daily limit, a health page and a
  server-error alert, created by Terraform in stage 3.

## Planned next, not built yet (stage 3)

| Stage | Adds |
|---|---|
| 3. Monitoring | Application Insights with a daily limit, a health page and a server-error alert, created by Terraform. |

Costs are US list-price estimates from the design, checked on 2026-12-11.

## Current limits

- The free plan sleeps when nobody visits, so the first page load is slow, and
  after a sleep App Service pulls and starts the container again.
- The free database pauses soon after the site goes quiet and takes about a
  minute to wake. The Azure setting reads 60 minutes, but the billing history
  shows it pausing 17 to 37 minutes after it woke today, so expect a pause after
  only a few minutes without visits. The site shows a waking page and moves on by itself.
- The free database allows about 42 hours awake a month. The first one ran out on
  2026-12-22, so the website uses a second free database, `silvercare2`; the first is
  kept, paused until 2027-01-01.
- Group members other than the Entra administrator are database owners inside
  the database (created by hand, not in Terraform); the firewall has only the
  Azure services rule, and the owner opens a temporary rule for anything else.
- It runs one copy of the site in one region, with no redundancy.
- To scale, move to larger or more App Service instances.
