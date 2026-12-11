#!/usr/bin/env bash
# Waits up to 5 minutes for the site, because the free plan starts slowly.
set -euo pipefail
url="${1:?site address required}"

for _ in $(seq 1 30); do
  if curl -fsS --max-time 60 "$url/health" 2>/dev/null | grep -q '"ok"'; then
    echo "SilverCare is live: $url"
    exit 0
  fi
  [ "$SECONDS" -lt 300 ] || break
  sleep 10
done
echo "##vso[task.logissue type=error]The site did not respond: $url/health"
exit 1
