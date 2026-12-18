#!/usr/bin/env bash
# Pushes the website image to our registry, tagged with the commit.
# Usage: push-image.sh [local-image]
#   With a local image (the pipeline passes silvercare:check, which
#   check-image.sh just built and checked), that exact image is pushed.
#   Without one, the image is built here first.
# Runs inside an AzureCLI@2 task, so "az" is already signed in as the pipeline's
# service principal, which holds the AcrPush role on the registry. Changes nothing
# else in Azure: the web app only switches when the approved plan is applied.
set -euo pipefail

local_image="${1:-}"
tag="${BUILD_SOURCEVERSION:?}"
registry=$(az acr list --resource-group rg-gen-capstone --query "[0].name" --output tsv)
[ -n "$registry" ] || { echo "##vso[task.logissue type=error]No container registry found."; exit 1; }
server=$(az acr show --name "$registry" --query loginServer --output tsv)

# Signs Docker in with a short-lived token, never a password.
az acr login --name "$registry"

image="$server/silvercare:$tag"
if [ -n "$local_image" ]; then
  docker image inspect "$local_image" >/dev/null \
    || { echo "##vso[task.logissue type=error]Image $local_image was not built in this job."; exit 1; }
  docker tag "$local_image" "$image"
else
  docker build --tag "$image" "$(dirname "$0")/../app"
fi
docker push "$image"
echo "Pushed $image"
