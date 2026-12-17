#!/usr/bin/env bash
# Builds the website image and pushes it to our registry, tagged with the commit.
# Runs inside an AzureCLI@2 task, so "az" is already signed in as the pipeline's
# service principal, which holds the AcrPush role on the registry. Changes nothing
# else in Azure: the web app only switches when the approved plan is applied.
set -euo pipefail

tag="${BUILD_SOURCEVERSION:?}"
registry=$(az acr list --resource-group rg-gen-capstone --query "[0].name" --output tsv)
[ -n "$registry" ] || { echo "##vso[task.logissue type=error]No container registry found."; exit 1; }
server=$(az acr show --name "$registry" --query loginServer --output tsv)

# Signs Docker in with a short-lived token, never a password.
az acr login --name "$registry"

image="$server/silvercare:$tag"
docker build --tag "$image" "$(dirname "$0")/../app"
docker push "$image"
echo "Pushed $image"
