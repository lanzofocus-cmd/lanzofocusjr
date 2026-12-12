# Deployment

Phase 1 is meant to run locally: the JSON store needs a persistent disk, which Vercel's
serverless functions do not have. Deploying to Vercel becomes possible once the Supabase store
(Phase 2) replaces it.

Target setup:
- **Web app**: Vercel (Next.js). Env: `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`,
  `SUPABASE_SERVICE_ROLE_KEY` (server only).
- **Database / storage / realtime / queues**: Supabase. Apply `supabase/migrations` with
  `supabase db push`, then add the CEO's user id to `company_members` with role `ceo`.
- **Workers**: a long-running Node process (Fly.io, Railway or Render). Env:
  `SUPABASE_SERVICE_ROLE_KEY`, `NEXT_PUBLIC_SUPABASE_URL`, `ANTHROPIC_API_KEY`.
  Run one or more instances; `claim_next_task` makes them safe to scale.

Never put `ANTHROPIC_API_KEY` or the service role key in a `NEXT_PUBLIC_*` variable.
