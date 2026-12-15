#!/usr/bin/env bash
# Sourced by the plan and apply scripts, inside an AzureCLI@2 task with
# addSpnToEnvironment. Signs Terraform in with the short-lived token.
: "${TF_STATE_ACCOUNT:?Add the pipeline variable TF_STATE_ACCOUNT (printed by infra/bootstrap.ps1)}"
: "${BUILD_BUILDID:?}" "${servicePrincipalId:?}" "${tenantId:?}" "${idToken:?}"

# Who administers the SQL database. Kept out of the repository because it names
# a person; add both as pipeline variables (docs/stage2-database-setup.md).
: "${SQL_ADMIN_LOGIN:?Add the pipeline variable SQL_ADMIN_LOGIN}"
: "${SQL_ADMIN_OBJECT_ID:?Add the pipeline variable SQL_ADMIN_OBJECT_ID}"
export TF_VAR_sql_admin_login="$SQL_ADMIN_LOGIN"
export TF_VAR_sql_admin_object_id="$SQL_ADMIN_OBJECT_ID"

export ARM_USE_OIDC=true
export ARM_CLIENT_ID="$servicePrincipalId"
export ARM_TENANT_ID="$tenantId"
export ARM_OIDC_TOKEN="$idToken"
ARM_SUBSCRIPTION_ID=$(az account show --query id --output tsv)
export ARM_SUBSCRIPTION_ID

cd "$(dirname "${BASH_SOURCE[0]}")/../infra" || return 1
terraform init -input=false -no-color -backend-config="storage_account_name=$TF_STATE_ACCOUNT"
