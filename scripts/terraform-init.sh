#!/usr/bin/env bash
# Sourced by the plan and apply scripts, inside an AzureCLI@2 task with
# addSpnToEnvironment. Signs Terraform in with the short-lived token.
: "${TF_STATE_ACCOUNT:?Add the pipeline variable TF_STATE_ACCOUNT (printed by infra/bootstrap.ps1)}"
: "${BUILD_BUILDID:?}" "${servicePrincipalId:?}" "${tenantId:?}" "${idToken:?}"

export ARM_USE_OIDC=true
export ARM_CLIENT_ID="$servicePrincipalId"
export ARM_TENANT_ID="$tenantId"
export ARM_OIDC_TOKEN="$idToken"
ARM_SUBSCRIPTION_ID=$(az account show --query id --output tsv)
export ARM_SUBSCRIPTION_ID

cd "$(dirname "${BASH_SOURCE[0]}")/../infra" || return 1
terraform init -input=false -no-color -backend-config="storage_account_name=$TF_STATE_ACCOUNT"
