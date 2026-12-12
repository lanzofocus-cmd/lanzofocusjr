# Setup

Requirements: Node 22+, npm.

```bash
cd lanzo-ai-hq
npm install
npm run dev          # http://localhost:3000
```

No environment variables are needed for Phase 1. Data is kept in `.data/hq.json`
(created on first request, seeded with the company and labelled DEMO records).

Checks:

```bash
npm run lint         # route typegen + TypeScript
npm test             # unit + integration tests (vitest)
npm run build && npm start &   # then:
npm run test:e2e     # Playwright browser test against http://localhost:3000 (HQ_URL to override)
```

The e2e test resets the local store at start and end. Point `HQ_DATA_FILE` at a scratch file if
you want to keep your own data while testing.

## Environment variables

Copy `.env.example` to `.env.local` (git-ignored) and fill in values in your editor, not in chat.

| Variable | Where to find it | Exposed to browser? | Needed |
|---|---|---|---|
| `NEXT_PUBLIC_SUPABASE_URL` | Supabase > Project Settings > Data API | yes (public) | Phase 2 |
| `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` | Supabase > Project Settings > API Keys (`sb_publishable_…`) | yes (public, RLS-limited) | Phase 2 |
| `SUPABASE_SECRET_KEY` | Supabase > Project Settings > API Keys (`sb_secret_…`) | **never** | Phase 2 server + workers |
| `ANTHROPIC_API_KEY` | Claude Console | **never** | Phase 2 workers |
| `VAPID_PUBLIC_KEY` | `npx web-push generate-vapid-keys` (run locally) | served by `/api/push/config` (public by design) | for push when the app is closed |
| `VAPID_PRIVATE_KEY` | same command | **never** | for push |
| `VAPID_SUBJECT` | `mailto:you@example.com` | no | for push |
| `NEXT_PUBLIC_ENABLE_SW_IN_DEV` | `1` to test the service worker in `npm run dev` | yes | optional |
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
