#!/usr/bin/env bash
# Applies the plan that was approved, and nothing else.
set -euo pipefail
source "$(dirname "$0")/terraform-init.sh"

az storage blob download --auth-mode login --account-name "$TF_STATE_ACCOUNT" \
  --container-name tfplans --name "$BUILD_BUILDID.tfplan" --file release.tfplan \
  --only-show-errors --output none
terraform apply -input=false -no-color release.tfplan

app_name=$(terraform output -raw app_name)
site_url=$(terraform output -raw site_url)
echo "##vso[task.setvariable variable=appName]$app_name"
echo "##vso[task.setvariable variable=siteUrl]$site_url"
