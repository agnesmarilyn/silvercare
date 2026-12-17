#!/usr/bin/env bash
# Builds the website image and checks it: the SQL driver loads, the site runs as
# an ordinary user, and the health page answers. Needs Docker; changes nothing in Azure.
# Usage: check-image.sh [app-folder]   (default: app)
set -euo pipefail

folder="${1:-app}"
image="silvercare:check"
name="silvercare-check-$$"

cleanup() { docker rm -f "$name" >/dev/null 2>&1 || true; }
trap cleanup EXIT

docker build -t "$image" "$folder"

echo "Checking the SQL driver loads."
docker run --rm "$image" python -c "import mssql_python"

echo "Checking the site does not run as root."
user_id=$(docker run --rm "$image" id -u)
if [ "$user_id" = "0" ]; then
  echo "##vso[task.logissue type=error]The image runs as root."
  exit 1
fi

echo "Checking the health page."
docker run -d --name "$name" -p 127.0.0.1:8000:8000 "$image" >/dev/null
for _ in $(seq 1 20); do
  if curl -fsS --max-time 5 http://127.0.0.1:8000/health | grep -F '"ok"' >/dev/null; then
    echo "The image works."
    exit 0
  fi
  sleep 2
done
docker logs "$name" || true
echo "##vso[task.logissue type=error]The health page did not answer inside the container."
exit 1
