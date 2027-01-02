#!/usr/bin/env bash
# Shows what would change in Azure and saves that exact plan privately.
set -euo pipefail
source "$(dirname "$0")/terraform-init.sh"

# The image the Checks stage pushed for this commit (scripts/push-image.sh).
export TF_VAR_image_tag="${BUILD_SOURCEVERSION:?}"

terraform plan -input=false -no-color -out=release.tfplan
az storage blob upload --auth-mode login --account-name "$TF_STATE_ACCOUNT" \
  --container-name tfplans --name "$BUILD_BUILDID.tfplan" --file release.tfplan \
  --overwrite --only-show-errors --output none
