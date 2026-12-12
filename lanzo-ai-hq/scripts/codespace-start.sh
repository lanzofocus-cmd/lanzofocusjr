#!/usr/bin/env bash
# Starts LANZO AI HQ inside GitHub Codespaces on port 3000 (no-op if it is already running).
# Codespaces' port forwarding rewrites the Host header to localhost, so the public https address is
# passed to the app as HQ_PUBLIC_ORIGIN (used for redirects and the same-origin check).
#
#   bash scripts/codespace-start.sh             start with the local store (default)
#   bash scripts/codespace-start.sh --staging   restart it on the STAGING Supabase database
#   bash scripts/codespace-start.sh --local     restart it on the local store again
# --staging uses the Codespaces secrets STAGING_DATABASE_URL / STAGING_PROJECT_REF /
# PRODUCTION_PROJECT_REF (+ optional STAGING_DB_CA_CERT) and refuses the production project.
set -euo pipefail
cd "$(dirname "$0")/.."
MODE="${1:-}"
PIDFILE=/tmp/lanzo-ai-hq.pid

if [ -n "$MODE" ]; then
  if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
    echo "Stopping the running app..."
    kill -- "-$(cat "$PIDFILE")" 2>/dev/null || kill "$(cat "$PIDFILE")"
    sleep 2
  fi
elif curl -s -o /dev/null --max-time 2 http://localhost:3000/login; then
  echo "LANZO AI HQ is already running on port 3000."
  exit 0
fi

if [ "$MODE" = "--staging" ]; then
  node scripts/db/staging.mjs check # refuses unless the URL is the staging project
  export HQ_STORE=supabase SUPABASE_DB_URL="$STAGING_DATABASE_URL" SUPABASE_DB_CA_CERT="${STAGING_DB_CA_CERT:-}"
  echo "Store: staging Supabase database"
else
  unset HQ_STORE SUPABASE_DB_URL
  echo "Store: local file (.data/)"
fi

[ -d .next ] || npm run build
if [ -n "${CODESPACE_NAME:-}" ]; then
  export HQ_PUBLIC_ORIGIN="https://${CODESPACE_NAME}-3000.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-app.github.dev}"
fi
export HQ_TRUST_PROXY=1
unset HQ_AI_EXECUTION ANTHROPIC_API_KEY # the website never runs paid AI
setsid nohup npx next start -p 3000 > /tmp/lanzo-ai-hq.log 2>&1 < /dev/null &
echo $! > "$PIDFILE"
for _ in $(seq 1 60); do
  curl -s -o /dev/null --max-time 2 http://localhost:3000/login && break
  sleep 1
done
echo "LANZO AI HQ is running: ${HQ_PUBLIC_ORIGIN:-http://localhost:3000}"
[ -n "${HQ_BOOTSTRAP_PASSWORD:-}" ] || echo "Note: HQ_BOOTSTRAP_PASSWORD is not set, so the first sign-in is not possible yet (see docs/setup.md)."
