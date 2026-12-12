#!/usr/bin/env bash
# Starts LANZO AI HQ inside GitHub Codespaces on port 3000 (no-op if it is already running).
# Codespaces' port forwarding rewrites the Host header to localhost, so the public https address is
# passed to the app as HQ_PUBLIC_ORIGIN (used for redirects and the same-origin check).
set -euo pipefail
cd "$(dirname "$0")/.."
if curl -s -o /dev/null --max-time 2 http://localhost:3000/login; then
  echo "LANZO AI HQ is already running on port 3000."
  exit 0
fi
[ -d .next ] || npm run build
if [ -n "${CODESPACE_NAME:-}" ]; then
  export HQ_PUBLIC_ORIGIN="https://${CODESPACE_NAME}-3000.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-app.github.dev}"
fi
export HQ_TRUST_PROXY=1
setsid nohup npx next start -p 3000 > /tmp/lanzo-ai-hq.log 2>&1 < /dev/null &
for _ in $(seq 1 60); do
  curl -s -o /dev/null --max-time 2 http://localhost:3000/login && break
  sleep 1
done
echo "LANZO AI HQ is running: ${HQ_PUBLIC_ORIGIN:-http://localhost:3000}"
[ -n "${HQ_BOOTSTRAP_PASSWORD:-}" ] || echo "Note: HQ_BOOTSTRAP_PASSWORD is not set, so the first sign-in is not possible yet (see docs/setup.md)."
