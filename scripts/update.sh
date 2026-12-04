#!/usr/bin/env bash
# Rebuilds the dashboard from a new telemetry zip, pushes to GitHub and deploys to Vercel.
# Usage: scripts/update.sh <telemetry.zip>
# Vercel: uses $VERCEL_TOKEN if set; in a Claude cloud session the network proxy supplies it.
set -euo pipefail
ZIP=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
ROOT=$(cd "$(dirname "$0")/.." && pwd)
TEAM=team_z2LfEnzJAw0WWoREfpyt4RgO
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

unzip -q "$ZIP" -d "$WORK"
TDIR=$(dirname "$(find "$WORK" -name '07_account_meetings.csv' | head -1)")
[ -f "$TDIR/07_account_meetings.csv" ] || { echo "No 07_account_meetings.csv in the zip"; exit 1; }

cd "$ROOT"
python3 -I scripts/build.py "$TDIR"

git add -A
if git diff --cached --quiet; then echo "No changes to commit"; else
  git commit -q -m "Update dashboard with telemetry from $(basename "$ZIP")"
fi
git push -q origin main && echo "GitHub is up to date"

python3 -I - "$ROOT/index.html" "$WORK/deploy.json" <<'EOF'
import base64, json, sys
data = base64.b64encode(open(sys.argv[1], 'rb').read()).decode()
json.dump({'name': 'dhi-dashboard', 'target': 'production',
           'files': [{'file': 'index.html', 'data': data, 'encoding': 'base64'}],
           'projectSettings': {'framework': None, 'buildCommand': None, 'outputDirectory': None}}, open(sys.argv[2], 'w'))
EOF
AUTH=(); [ -n "${VERCEL_TOKEN:-}" ] && AUTH=(-H "Authorization: Bearer $VERCEL_TOKEN")
curl -sS --fail-with-body -X POST "https://api.vercel.com/v13/deployments?teamId=$TEAM" "${AUTH[@]}" \
  -H "Content-Type: application/json" --data @"$WORK/deploy.json" -o "$WORK/resp.json"
python3 -I -c "import json,sys; d=json.load(open(sys.argv[1])); print('Vercel:', d.get('readyState'), d.get('url'))" "$WORK/resp.json"
echo "Live at https://dhi-dashboard-kaarthiksr-4602.vercel.app"
