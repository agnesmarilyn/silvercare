#!/usr/bin/env bash
# Installs pinned build tools and checks they arrived intact.
# Usage: install-tools.sh terraform [tflint]
set -euo pipefail

TERRAFORM_VERSION=1.17.3
TFLINT_VERSION=0.66.0

work=$(mktemp -d)
bin="$HOME/.local/bin"
mkdir -p "$bin"

fetch() { # base address, file, checksum file, program
  curl -fsSL --retry 3 -o "$work/$2" "$1/$2"
  curl -fsSL --retry 3 -o "$work/sums" "$1/$3"
  (cd "$work" && grep " $2\$" sums | sha256sum --check --strict -)
  unzip -qo "$work/$2" "$4" -d "$bin"
}

for tool in "$@"; do
  case "$tool" in
    terraform)
      fetch "https://releases.hashicorp.com/terraform/$TERRAFORM_VERSION" \
        "terraform_${TERRAFORM_VERSION}_linux_amd64.zip" \
        "terraform_${TERRAFORM_VERSION}_SHA256SUMS" terraform ;;
    tflint)
      fetch "https://github.com/terraform-linters/tflint/releases/download/v$TFLINT_VERSION" \
        "tflint_linux_amd64.zip" checksums.txt tflint ;;
    *) echo "Unknown tool: $tool" >&2; exit 1 ;;
  esac
done

echo "##vso[task.prependpath]$bin"
