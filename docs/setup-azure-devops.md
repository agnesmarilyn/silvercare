# Setting up Azure and Azure DevOps (one time)

For the project owner. Takes about 30 minutes. Do the steps in order.

Project: <https://dev.azure.com/ZulhardyR/gen-capstone>

## 1. Check the project

1. **Project settings > Overview**: visibility should be **Private**.
2. **Project settings > Parallel jobs**: **Microsoft-hosted** should show at least
   1. If it shows 0, request the free grant from that page and wait for the email.

## 2. Create the Azure basics

In a terminal in this folder:

```powershell
./infra/bootstrap.ps1
```

Type `yes` when asked. Copy the last line (`TF_STATE_ACCOUNT=...`) for step 6.

## 3. Upload the code

```powershell
git push -u origin main
```

```powershell
git push -u origin feat/website
```

Sign in with your school account if a window opens.

## 4. Let Azure DevOps sign in to Azure

1. **Project settings > Service connections > New service connection >
   Azure Resource Manager**.
2. Identity type **App registration (automatic)**, credential **Workload identity
   federation**, scope **Subscription**. Choose **Azure for Students** and
   resource group **rg-gen-capstone**.
3. Name it exactly `sc-azure-gen-capstone`. Leave **Grant access permission to all
   pipelines** unticked. Save.
4. Open the new connection and choose **Manage App registration**. Note the
   **Display name**.
5. In the [Azure portal](https://portal.azure.com), open the storage account from
   step 2, then **Access control (IAM) > Add role assignment**. Choose
   **Storage Blob Data Contributor**, then **Select members**, search for that
   display name, and save. It can take a few minutes to work.

## 5. Add the safety checks

1. **Pipelines > Environments > New environment**: name `production`, resource
   **None**.
2. In it, **Approvals and checks > + > Approvals**: add only yourself, and make
   sure **Allow approvers to approve their own runs** is ticked.
3. Back in the service connection, **Approvals and checks > + > Branch control**:
   allowed branches `refs/heads/main`. This stops unreviewed code reaching Azure.

## 6. Create the pipeline

1. **Pipelines > New pipeline > Azure Repos Git > gen-capstone > Existing Azure
   Pipelines YAML file**. Branch `feat/website`, path `/azure-pipelines.yml`.
2. **Variables > New variable**: name `TF_STATE_ACCOUNT`, value from step 2.
3. Use the arrow beside **Run** to choose **Save**.

## 7. Protect main

**Repos > Branches > main > ... > Branch policies**:

1. **Require a minimum number of reviewers**: 1, with **Allow requestors to
   approve their own changes** ticked.
2. **Build validation > +**: choose the pipeline, **Required**.
3. **Automatically included reviewers > +**: yourself, **Required**, with
   **Allow requestors to approve their own changes** ticked.

## 8. First deployment

1. **Repos > Pull requests > New**: from `feat/website` into `main`.
2. When the checks pass, approve and **Complete** it.
3. Open the run under **Pipelines**. The first time, it asks permission to use the
   service connection and environment; choose **Permit**.
4. Open the **Plan** step. The first run should say **3 to add, 0 to change, 0 to
   destroy**. Stop and ask if it says anything else.
5. Choose **Review > Approve**. The last step prints the website address.
6. Open it on a computer and on your own phone.

## 9. Add your group

1. [Organisation users](https://dev.azure.com/ZulhardyR/_settings/users) > **Add
   users**: their school emails, access level **Basic**, project `gen-capstone`,
   group **Project Contributors**.

They do not need access to the Azure subscription.

## If something goes wrong

- **"Saved plan is stale"**: start a new run instead of rerunning the failed one.
- **Error 403 or "AuthorizationPermissionMismatch"**: the role in step 4.5 is
  missing or has not taken effect yet. Wait five minutes and start a new run.
- **Undo a bad release**: open the pull request that caused it and choose
  **Revert**, then merge the new pull request.
- **The site is slow to open**: the free plan sleeps when nobody visits.
