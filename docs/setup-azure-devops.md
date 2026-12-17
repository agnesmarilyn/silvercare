# Setting up Azure and Azure DevOps (one time)

For the project owner. Takes about 30 minutes. Do the steps in order.

Project: <https://dev.azure.com/ZulhardyR/gen-capstone>

## 1. Check the project

1. **Project settings > Overview**: visibility should be **Private**.
2. **Project settings > Parallel jobs**: **Microsoft-hosted** should show at least
   1. If it shows 0, request the free grant from that page and wait for the email.

## 2. Create the Azure basics

In a PowerShell 7 (`pwsh`) terminal in this folder, with Azure CLI installed.
If you are not signed in to Azure, run `az login --tenant genstudents.org` first.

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
   display name, and save.
6. Still in the portal, open **Subscriptions > Azure for Students > Access control
   (IAM)** and give the same display name the **Reader** role. Azure checks that
   the website's name is free across the whole subscription, so without this the
   first deployment is likely to fail. Reader can look but not change anything.

New roles can take a few minutes to work.

If step 2 says you cannot register applications, or your subscription is not
listed, stop and ask for help: there is another method, a managed identity.

## 5. Add the safety checks

1. **Pipelines > Environments > New environment**: name `production`, resource
   **None**.
2. In it, **Approvals and checks > + > Approvals**: add yourself, and make
   sure **Allow approvers to approve their own runs** is ticked. Section 9 adds
   your group.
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
3. Under the reviewers policy, **When new changes are pushed: Reset all approval
   votes**. Otherwise someone could add code after you have approved it.

## 8. First deployment

1. **Repos > Pull requests > New**: from `feat/website` into `main`.
2. When the checks pass, approve and **Complete** it.
3. In **Pipelines > gen-capstone > Edit > ... > Triggers > YAML > Get sources**,
   change the default branch to `main` and save. Manual runs then use `main`.
4. Open the run that the merge started under **Pipelines**. The first time, it asks permission to use the
   service connection and environment; choose **Permit**.
5. Open the **Plan** step. The first run should say **3 to add, 0 to change, 0 to
   destroy**. If an earlier attempt stopped partway, fewer to add is fine. Stop
   and ask if anything will be changed or destroyed.
6. Choose **Review > Approve**. The last step prints the website address.
7. Open it on a computer and on your own phone.

## 9. Add your group

1. [Organisation users](https://dev.azure.com/ZulhardyR/_settings/users) > **Add
   users**: their school emails, access level **Basic**, project `gen-capstone`,
   group **Project Contributors**.

2. **Pipelines > Environments > production > Approvals and checks > Approvals**:
   add them, and set the minimum number of approvals to **1**. Any one of you can
   then put changes on the live site.

They do not need access to the Azure subscription.

## 10. Container registry (owner, once)

Needed for the container plan (`docs/superpowers/plans/2026-12-17-containerize-website.md`).
The pipeline may only change one resource group, so it cannot do either of these
itself. You need the **Owner** role.

1. **Register the service.** This must happen before the registry is deployed,
   or the deployment stops with `409 MissingSubscriptionRegistration`:

   ```powershell
   az provider register --namespace Microsoft.ContainerRegistry --wait
   az provider show -n Microsoft.ContainerRegistry --query registrationState -o tsv
   ```

   The second command should print `Registered`.

2. **Deploy the registry.** Merge the pull request that adds it, read the Plan
   stage (it should show only the new registry), and approve Deploy.

3. **Give out the two roles, one at a time.** Both are on the registry only, never
   on the whole resource group. Find the three values first:

   ```powershell
   az acr show -n <registry_name> --query id -o tsv
   az webapp identity show -g rg-gen-capstone -n <app_name> --query principalId -o tsv
   az ad sp show --id <client id of sc-azure-gen-capstone> --query id -o tsv
   ```

   (`registry_name` and `app_name` are pipeline outputs. The client id is in
   **Project settings > Service connections > sc-azure-gen-capstone**.) Then:

   ```powershell
   az role assignment create --assignee-object-id <website principalId> --assignee-principal-type ServicePrincipal --role AcrPull --scope <registry id>
   az role assignment create --assignee-object-id <pipeline object id> --assignee-principal-type ServicePrincipal --role AcrPush --scope <registry id>
   ```

   **AcrPull** lets the website download its image; **AcrPush** lets the pipeline
   upload it. Check with
   `az role assignment list --scope <registry id> -o table`: two rows.

Never switch on the registry's admin user: it is a single shared password.

## If something goes wrong

- **"Saved plan is stale"**: start a new run on `main` instead of rerunning the failed one.
  (Rerunning the failed Deploy is fine only when the failed step created nothing,
  as with the registry error in section 10.)
- **`MissingSubscriptionRegistration` (409) on Deploy**: the subscription is not
  registered for that Azure service. Run the registration in section 10, then
  rerun Deploy.
- **Error 403 or "AuthorizationPermissionMismatch"**: a role from section 4 is
  missing or has not taken effect yet. Wait five minutes, then start a new run on
  `main`.
- **A quota or region error**: the student subscription may not allow free hosting
  in East Asia. Stop and ask.
- **The site shows an error right after the container switch**: look at
  `az webapp log tail -g rg-gen-capstone -n <app_name>`. To go back at once,
  repoint the site at an earlier image (the tags are commit hashes, see
  `az acr repository show-tags -n <registry_name> --repository silvercare`):
  `az webapp config container set -g rg-gen-capstone -n <app_name> --container-image-name <registry_login_server>/silvercare:<old tag>`.
  The next pipeline run sets it back to that run's commit, so also revert the
  pull request that broke it.
- **Undo a bad release**: open the pull request that caused it and choose
  **Revert**, then merge the new pull request.
- **The site is slow to open**: the free plan sleeps when nobody visits.
