#!/usr/bin/env bash
# Waits up to 5 minutes for the site, because the free plan starts slowly.
set -euo pipefail
url="${1:?site address required}"

page_contains() { # path, expected text
  curl -fsS --max-time 60 "$url$1" | grep -F "$2" >/dev/null
}

for _ in $(seq 1 30); do
  if page_contains /health '"ok"' && page_contains / 'SilverCare'; then
    echo "SilverCare is live: $url"
    exit 0
  fi
  echo "Not ready yet."
  [ "$SECONDS" -lt 300 ] || break
  sleep 10
done
echo "##vso[task.logissue type=error]The health page or home page did not respond correctly: $url"
exit 1
