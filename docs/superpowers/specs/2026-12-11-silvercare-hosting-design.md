# SilverCare SG hosting: short design

Status: replaced by 2026-12-11-silvercare-poc-design.md. Do not build from this.

## Intent

Host the SilverCare SG mockup for a capstone as a simple public website on
Azure. Terraform creates the infrastructure and Azure DevOps deploys it. It
should be able to show dummy data from Postgres later without moving the site.

## Decided by the user

- Green prototype, plus some of the art from the AI-generated image.
- Simple website now; Postgres dummy data later.
- All deployments in East Asia. This overrides the `southeastasia` default in
  the repo rules; the subscription also blocks Southeast Asia.
- Code is stored only in Azure DevOps Repos, shared with two group members.
  The user is the only deployment approver.
- Required tags can be ignored for now.

## Approaches considered

| Approach | Trade-off |
|---|---|
| **Azure Static Web Apps, Free (chosen)** | Free, HTTPS, can add an API; uses a deployment key |
| Storage static website | No deployment key; needs a separate service for an API |
| App Service Free | Can run a server; needs one now, with tight daily limits |

## Design

**Site.** Start from `mockups/mockuphomepage7.html` and save the revision as
`mockups/mockuphomepage8.html`; earlier versions stay untouched. Publish a copy
as `site/index.html`. Keep the green palette, large buttons and languages. Bring
over the garden scene, heart logo and pill illustration, cropped or redrawn so
they stay sharp. Do not bring over the nine tiles, the name or the medicine doses.

**Infrastructure.** `infra/` holds the Terraform for one Free Static Web App in
`eastasia`. A one-time setup, run by the user, creates the resource group and a
private storage account for Terraform state, both in `eastasia`.

**Pipeline.** `azure-pipelines.yml` runs from Azure Repos.

- Pull request: Terraform format and validate, TFLint and Checkov, required
  by a branch policy on `main`.
- Merge to `main`: plan, wait for the user's approval, apply, publish the site.

**Access.** Azure DevOps signs in with workload identity federation, so no
password is stored. Group members need no Azure subscription access. It gets access only to this resource group and its state
storage. The deployment key is fetched at deploy time; it also exists in
Terraform state, which only the pipeline and the subscription owner can read.

## Not included

Postgres, an API, user sign-in, a custom domain, a separate test environment.

## Done when

The public HTTPS address shows the mockup, and a merge to `main` updates it
after the user's approval.

## Open risk

A new Azure DevOps organisation may have no free build agent until requested.
