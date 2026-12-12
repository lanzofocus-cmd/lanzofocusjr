# Setup

Requirements: Node 22+, npm.

```bash
cd lanzo-ai-hq
npm install
npm run dev          # http://localhost:3000
```

Sign-in is required. For the first sign-in, add the setup password you were given to
`.env.local` as `HQ_BOOTSTRAP_PASSWORD=...`, open `/login`, sign in with it, choose your own
password and save the recovery codes. Then delete the line from `.env.local`. See
`docs/security.md` for recovery (`npm run auth:reset`).

Data is kept in `.data/hq.json` and credentials in `.data/auth.json` (both git-ignored; the store
is created on first request and seeded with the company and labelled DEMO records).

Checks:

```bash
npm run lint         # route typegen + TypeScript
npm test             # unit + integration tests (vitest)
npm run build
# e2e: start a SEPARATE server with a throwaway setup credential and scratch files
rm -f /tmp/hq-e2e-auth.json /tmp/hq-e2e.json
HQ_BOOTSTRAP_PASSWORD=e2e-setup-credential-only HQ_AUTH_FILE=/tmp/hq-e2e-auth.json \
  HQ_DATA_FILE=/tmp/hq-e2e.json npx next start -p 3100 &
HQ_URL=http://localhost:3100 npm run test:e2e
```

The e2e test sets a password, locks sign-in on purpose and resets the store, so never point it at
your real `.data` files.

## Environment variables

Copy `.env.example` to `.env.local` (git-ignored) and fill in values in your editor, not in chat.

| Variable | Where to find it | Exposed to browser? | Needed |
|---|---|---|---|
| `NEXT_PUBLIC_SUPABASE_URL` | Supabase > Project Settings > Data API | yes (public) | Phase 2 |
| `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` | Supabase > Project Settings > API Keys (`sb_publishable_…`) | yes (public, RLS-limited) | Phase 2 |
| `SUPABASE_SECRET_KEY` | Supabase > Project Settings > API Keys (`sb_secret_…`) | **never** | Phase 2 server + workers |
| `ANTHROPIC_API_KEY` | console.anthropic.com > API keys | **never** | Phase 2 worker only (not the web app) |
| `VAPID_PUBLIC_KEY` | `npx web-push generate-vapid-keys` (run locally) | served by `/api/push/config` (public by design) | for push when the app is closed |
| `VAPID_PRIVATE_KEY` | same command | **never** | for push |
| `VAPID_SUBJECT` | `mailto:you@example.com` | no | for push |
| `NEXT_PUBLIC_ENABLE_SW_IN_DEV` | `1` to test the service worker in `npm run dev` | yes | optional |
| `HQ_BOOTSTRAP_PASSWORD` | the setup password you were given | **never** | first sign-in only, then delete |
| `HQ_AUTH_FILE` | path for hashed credentials/sessions (default `.data/auth.json`) | n/a | optional |
| `HQ_TRUST_PROXY` | `1` only behind a proxy that overwrites `X-Forwarded-For` | n/a | when deployed |
| `HQ_AI_EXECUTION` | `enabled` turns on paid AI execution in the worker; anything else keeps it off | n/a | Phase 2, with approval |
| `HQ_WORKER_ID`, `HQ_WORKER_CONCURRENCY`, `HQ_WORKER_LEASE_SECONDS` | worker name, parallel tasks (1–4), crash timeout | n/a | Phase 2 worker |
| `HQ_STORE` | `local` (default) or `supabase` | n/a | optional |
| `HQ_DATA_FILE` | path for the local store | n/a | optional |

Restart `npm run dev` after editing `.env.local`. Settings > Integrations shows which values are set
and whether they have the expected format, without ever showing the values.

### Push notifications
1. In the project folder run `npx web-push generate-vapid-keys`.
2. Paste the two keys into `.env.local` as `VAPID_PUBLIC_KEY` / `VAPID_PRIVATE_KEY` and set
   `VAPID_SUBJECT=mailto:<your email>`. Don't share them in chat or commit them.
3. Restart, open Notification center → **Enable notifications** → **Send test**.

Details: `docs/pwa-and-notifications.md`.

The e2e test uses Playwright's full Chromium build (`channel: "chromium"`), because the headless
shell always reports notification permission as denied.

## Try it from a phone (GitHub Codespaces)

No computer needed: GitHub runs the app in a private cloud machine and gives you an https link.
Personal accounts get free monthly Codespaces hours (a 2-core codespace uses them at 2× the clock time).

1. github.com → Settings → Codespaces → **New secret**: name `HQ_BOOTSTRAP_PASSWORD`, value = your
   setup password, repository access = this repository.
2. Open the repository → switch to the branch → **Code → Codespaces → Create codespace on …**.
   The first start installs and builds the app (a few minutes).
3. In the editor's **Ports** tab, open port 3000 ("LANZO AI HQ"). It is private: only your GitHub
   account can open it. If nothing answers, run `bash lanzo-ai-hq/scripts/codespace-start.sh`
   in the terminal.
4. Stop the codespace when done (github.com/codespaces → … → Stop). Data is kept until you delete it.

`scripts/codespace-start.sh` sets `HQ_PUBLIC_ORIGIN` to the forwarded https address, because the
Codespaces proxy presents every request to the server as `localhost`.

To run the codespace on the **staging Supabase database** instead of the local store, follow
`docs/staging.md`. It uses `bash scripts/codespace-start.sh --staging`, and `--local` switches back.
