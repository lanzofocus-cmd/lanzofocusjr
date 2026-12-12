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
| `HQ_STORE` | `local` (default) or `supabase` | n/a | optional |
| `HQ_DATA_FILE` | path for the local store | n/a | optional |

Restart `npm run dev` after editing `.env.local`. Settings > Integrations shows which values are set
and whether they have the expected format, without ever showing the values.
