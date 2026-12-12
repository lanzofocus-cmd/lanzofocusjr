# Deployment

Phase 1 is meant to run locally: the JSON store needs a persistent disk, which Vercel's
serverless functions do not have. Deploying to Vercel becomes possible once the Supabase store
(Phase 2) replaces it.

Target setup:
- **Web app**: Vercel (Next.js). Env: `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`,
  `SUPABASE_SECRET_KEY` (server only), `HQ_STORE=supabase`, `VAPID_PUBLIC_KEY`,
  `VAPID_PRIVATE_KEY` (server only), `VAPID_SUBJECT`, `HQ_TRUST_PROXY=1`. HTTPS is required for
  installing the app, for push on iPhone/iPad and for the `__Host-` session cookie.
- **Database / storage / realtime / queues**: Supabase. Apply `supabase/migrations` with
  `supabase db push`, then add the CEO's user id to `company_members` with role `ceo`.
- **Workers**: a long-running Node process, `npm run worker` (Railway, Fly.io or Render). Env:
  `SUPABASE_SECRET_KEY`, `NEXT_PUBLIC_SUPABASE_URL`, `ANTHROPIC_API_KEY`, `HQ_AI_EXECUTION`.
  The worker exits without calling Anthropic unless `HQ_AI_EXECUTION=enabled` and a key are both
  set. Run one or more instances: `claim_next_task` and `reserve_budget` make them safe to scale.

Nothing is deployed until the CEO approves. Hosting options and costs: `docs/phase-2-plan.md`.

Never put `ANTHROPIC_API_KEY` or `SUPABASE_SECRET_KEY` in a `NEXT_PUBLIC_*` variable: Next.js copies those into the browser bundle. The app refuses to start if it detects one.
