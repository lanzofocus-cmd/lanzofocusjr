# Deployment (prepared, not deployed)

Nothing is deployed. A deployment needs your approval, and the first one will be **staging only,
with paid AI execution off**.

## What is ready

- **`Dockerfile`**: builds the website (`npm run build`, then `npm start` on `$PORT`). It contains
  no secrets and runs as a non-root user. Its health check is `/api/health`. The image never starts
  the worker, so no AI runs. Railway, Render and Fly.io can all deploy it directly.
- **`/api/health`**: public, returns only `{ ok, database, ai_execution }`. It returns 503 if the
  database does not answer, with no error details.
- **`npm run predeploy:check -- --live`**: the gate. Run it with exactly the variables the host
  will use. It **fails** if:
  - `HQ_AI_EXECUTION=enabled` or an `ANTHROPIC_API_KEY` is present (paid AI must stay off);
  - a secret sits in a `NEXT_PUBLIC_` variable;
  - `HQ_STORE` is not `supabase`;
  - `SUPABASE_DB_URL` is missing, points at the production project, or points at any project other
    than `STAGING_PROJECT_REF`;
  - `SUPABASE_DB_CA_CERT` is missing (TLS to the database must be verified);
  - `HQ_PUBLIC_ORIGIN` is not `https://…`, or `HQ_TRUST_PROXY` is not `1`;
  - with `--live`: a table is missing or any of the 42 database security checks fails.

  It **warns** until the owner password is set. The first sign-in with the setup credential sets
  it, so sign in immediately after the first deploy.

## Host variables (staging)

| Variable | Value |
|---|---|
| `HQ_STORE` | `supabase` |
| `SUPABASE_DB_URL` | staging Session pooler connection string (**secret**) |
| `SUPABASE_DB_CA_CERT` | staging SSL certificate text |
| `HQ_PUBLIC_ORIGIN` | the site's `https://` address |
| `HQ_TRUST_PROXY` | `1` |
| `HQ_BOOTSTRAP_PASSWORD` | setup credential (**secret**). Delete it after your first sign-in |
| `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY` (**secret**), `VAPID_SUBJECT` | optional, for phone push |
| `HQ_CRON_TOKEN` | optional (**secret**, 24+ random characters): lets a free scheduler such as cron-job.org call `POST /api/brief/tick` with header `x-cron-token` every 15 minutes, so the morning brief arrives (and the free host wakes up) even when the app is closed |
| `STAGING_PROJECT_REF`, `PRODUCTION_PROJECT_REF` | only where you run the pre-deploy check |

Never set on the web host: `ANTHROPIC_API_KEY`, `HQ_AI_EXECUTION`. The web app does not need
`NEXT_PUBLIC_SUPABASE_*` or `SUPABASE_SECRET_KEY` either, because it reaches the database only
through `SUPABASE_DB_URL`.

## Cost: needs your approval before anything is bought

Prices as listed by the providers in December 2026. They change, so check them on the sign-up page.

| Option | Monthly | Notes |
|---|---|---|
| Railway Hobby | $5, which includes $5 of usage | Runs this Dockerfile. A small always-on web app usually stays within the included usage. Add the worker later |
| Render | Free tier, or Starter $7 | The free tier sleeps when idle, so the first visit is slow |
| Vercel Hobby | $0 | **Non-commercial use only**. Needs no Dockerfile |
| Supabase staging project | $0 on Free (2-project limit), or about $10 on Pro | See `docs/staging.md` step 1 |

**Chosen by the owner (December 2026): Render Free ($0) + Supabase Free ($0) = $0/month**, with no AI
spend because AI execution stays off. Trade-offs accepted: the site sleeps after about 15 minutes
without visitors (the next visit takes up to a minute to wake it), and the free database pauses
after about a week without use and has no automatic backups.

Render settings: New → Web Service → this repository, branch `claude/dreamy-goodall-usbjzx`,
root directory `lanzo-ai-hq`, language Docker, instance type Free, health check path `/api/health`.

## Deploy steps (only after you approve the host and its cost)

0. Apply new migrations to staging first: `npm run staging:migrate` in the codespace (the content
   studio added `20261222000000_content_studio.sql`: videos, channel stats, morning brief).

1. Create the service from this repository's `lanzo-ai-hq` folder. The host detects the Dockerfile.
2. Add the variables above in the host's settings (encrypted variables, never in the repository).
3. In the codespace, with the same values exported, run
   `npm run predeploy:check -- --live`. Deploy only when it shows no FAIL.
4. Deploy. Open `https://…/api/health`. It should show `"database":"ok","ai_execution":"disabled"`.
5. Sign in at once with the setup credential, set your password, save the recovery codes, then
   delete `HQ_BOOTSTRAP_PASSWORD` from the host.
6. Run the end-to-end test against the URL (`HQ_URL=https://… npm run test:e2e`) with a throwaway
   staging database, or try the main pages by hand on iPhone, iPad and desktop.

Production (your existing Supabase project, real data, live AI) is a separate approval.
`predeploy:check` refuses the production project until then.

Never put `ANTHROPIC_API_KEY`, `SUPABASE_DB_URL` or any other secret in a `NEXT_PUBLIC_*`
variable. Next.js copies those into the browser bundle, so the app refuses to start if it finds
one.
