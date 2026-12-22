# Phase 2 plan

Approved so far (December 2026): staging database work and deployment preparation, with AI
execution off. **Not approved yet:** the production migration, any deployment, live AI execution.
Paid AI execution is off (`HQ_AI_EXECUTION` is not `enabled` and no Anthropic key is configured).
Your existing Supabase project has not been touched, and nothing has been deployed.

Staging walkthrough: `docs/staging.md`. Deployment preparation: `docs/deployment.md`. Sign-in
plan: `docs/supabase-auth-migration.md`.

## 1. Checklist

Status: **Done** = implemented and tested here. **Partial** = code exists but something listed is
missing or untested against the real service. **Not started**.

| # | Item | Status | What exists | Depends on | Work left | How to test |
|---|---|---|---|---|---|---|
| 1 | Supabase connection | Done (tested locally) | Server-only Postgres connection `lib/database/pg.ts` (`SUPABASE_DB_URL`, TLS verified with `SUPABASE_DB_CA_CERT`), secret-leak guard extended to database URLs, `/api/health` | You create the staging project (`docs/staging.md`) | Run `npm run staging:check` in the codespace | This sandbox cannot reach `*.supabase.co`; tested on Postgres 16 |
| 2 | Apply migrations | Ready for staging | 5 migrations (ids changed to text to match the app; task trigger allows multi-step saves, never changes finished tasks; new `hq_auth_state`; explicit browser-role privileges, so projects that grant nothing by default behave like older ones). `npm run staging:migrate` applies them, after you type the staging ref, and records them like the Supabase CLI. Refuses the production ref | Staging project | You run `staging:migrate` | Applied to Postgres 16 with Supabase stand-ins; re-running applies nothing |
| 3 | Supabase Auth | Prepared | Server-side sign-in now persists in the database (`hq_auth_state`) when `HQ_STORE=supabase`, shared across servers. Migration plan: `docs/supabase-auth-migration.md` | Staging, your approval | `@supabase/ssr` + TOTP MFA (about 1 day) | Sign-in shared between two connection pools (passing); e2e against the Postgres-backed server (passing) |
| 4 | Persistent storage replaces local store | Done (tested locally) | `PgStore`: one transaction per change, advisory lock, row diff writes; `HQ_STORE=supabase`. Local data untouched (import script not written: needs your approval) | Staging | Run `staging:smoke` and the app on staging; one-time import of local data (approval) | 8 store tests (concurrency, rollback, worker engine), full e2e suite against a Postgres-backed server |
| 5 | Background worker infrastructure | Partial | `backend/workers/engine.ts` (claim, lease recovery, concurrency, pause/cancel checkpoints), `npm run worker`, execution gate | #4 for multi-host; a worker host | Use `claim_next_task` + reservation RPCs when on Supabase; heartbeat table; deploy | Engine tests with a stub executor (passing); staging worker with spend cap $1 |
| 6 | Claude API integration | Partial | `ClaudeExecutor`: strict tools, `tool_choice: auto`, server-side refusal fallbacks, token counting, reserve-before-call, real-usage settlement, web search for Researcher | ANTHROPIC_API_KEY, CEO approval | **One** supervised live run; reconcile against the Anthropic usage report | Compiles and is type-checked; **never called** (no key, gate off) |
| 7 | Seven real AI employees | Partial | Separate prompts, responsibilities, tool ceilings and execution logs (Employee profile > Runs) for Manager, Researcher, Scriptwriter, Producer, QC, Publishing, Analyst | #6 | `organize_assets` (needs Supabase Storage) and `read_analytics` (needs platform API access) are not built; prompt tuning after live runs | Stub tests pass for delegation/review; live evaluation on 3–5 sample briefs |
| 8 | Task delegation + execution | Done (stub-tested) | Manager `delegate_task` with dependencies, structured messages, deliverables → QC review task → approve/revise (max 3 rounds), parent closes when children finish, approvals for publish/delete | #6 for real output | Live validation | `tests/unit/workforce.test.ts` (15 tests) |
| 9 | Company-wide spending limits | Done (estimates) | Reserve-before-call across all workers, settle to actual usage, release on failure, daily/monthly/per-task, suspension, password needed to raise, DB trigger blocks raises from browser sessions, 80/100% alerts daily + monthly | — | Reconcile estimates with Anthropic's cost report (needs an Admin API key) | Unit + PGlite tests (passing) |
| 10 | VAPID config | Done in code | Server-only private key, public key served by `/api/push/config`, guard against `NEXT_PUBLIC_` leaks | CEO generates keys locally | Add keys to `.env.local` / host env | Settings shows "configured"; Send test |
| 11 | Push when the app is closed | Partial | `web-push` sender, service worker push handler (tested via DevTools push), dead-subscription cleanup | #10, HTTPS deployment (#12) | Real delivery check on iPhone (installed PWA, iOS 16.4+), iPad, desktop | Send test with the app closed on each device |
| 12 | Deployment | Prepared, not deployed | `Dockerfile` (web only, non-root, no secrets), `/api/health`, `npm run predeploy:check -- --live` (refuses AI on, Anthropic key, production project, unverified TLS, non-HTTPS), host variable list | Your approval of a host + cost (`docs/deployment.md`) | Deploy staging | Image built and run here: healthy, sign-in persisted to Postgres |

## 2. Current architecture

```
Browser / installed PWA (desktop, iPad, iPhone)
  │  HttpOnly session cookie
  ▼
Next.js 16 app ── proxy.ts (auth gate for every page + API) ── API routes (handle(): session, origin, rate limit, zod)
  │                                                               │
  │                                                     backend/orchestration (CEO commands)
  ▼                                                               ▼
HQStore (local JSON today → Supabase in Phase 2) ◄── NotifyingStore (derives notifications) ──► web-push
  ▲
  │ same store
Worker process (npm run worker, gated) ── engine.runOnce ── reserve budget ── ClaudeExecutor ── Anthropic API
                                              └── applyToolCall (permission ceiling + employee tools + zod)
```

With the local store, the worker must run on the same machine as the web app. With Supabase, the
web app and the workers can run anywhere and every device sees the same company in real time.

## 3. Credentials required

| Credential | Used by | Where it goes | Who creates it |
|---|---|---|---|
| Supabase project URL | web, worker | `NEXT_PUBLIC_SUPABASE_URL` | Supabase dashboard |
| Supabase publishable key | web (browser-safe) | `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` | Supabase dashboard |
| Supabase secret key | web server, worker | `SUPABASE_SECRET_KEY` (**server only**) | Supabase dashboard |
| Anthropic API key | worker only | `ANTHROPIC_API_KEY` (**server only**) | console.anthropic.com |
| Anthropic Admin key (optional, for cost reconciliation) | worker/cron | `ANTHROPIC_ADMIN_KEY` (**server only**) | Console > Admin keys |
| VAPID public / private / subject | web server | `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY` (**server only**), `VAPID_SUBJECT` | `npx web-push generate-vapid-keys` on your machine |
| Setup password | web server, first sign-in only | `HQ_BOOTSTRAP_PASSWORD` (**server only**) | given to you; remove after first sign-in |

Put them in `.env.local` locally and in the host's encrypted environment settings in production.
Never paste them into chat, commit them, or prefix a secret with `NEXT_PUBLIC_`.

## 4. Environment setup

Local (`.env.local`, see `.env.example` for every variable with comments):

```
HQ_BOOTSTRAP_PASSWORD=<setup password>     # remove after you set your own password
HQ_AI_EXECUTION=disabled                   # stays disabled until you approve paid execution
VAPID_PUBLIC_KEY=... VAPID_PRIVATE_KEY=... VAPID_SUBJECT=mailto:you@example.com
NEXT_PUBLIC_SUPABASE_URL=... NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=... SUPABASE_SECRET_KEY=...
```

| Group | Variables | Web app | Worker |
|---|---|---|---|
| Supabase | URL, publishable key | yes | URL only |
| Supabase | secret key | yes (server) | yes |
| Auth | `HQ_BOOTSTRAP_PASSWORD`, `HQ_AUTH_FILE`, `HQ_TRUST_PROXY` | yes | no |
| Claude | `ANTHROPIC_API_KEY` | **no** | yes |
| Worker | `HQ_AI_EXECUTION`, `HQ_WORKER_ID`, `HQ_WORKER_CONCURRENCY`, `HQ_WORKER_LEASE_SECONDS` | no | yes |
| Push | `VAPID_*` | yes | yes (when workers send push directly) |
| Store | `HQ_STORE`, `HQ_DATA_FILE` | yes | yes |

## 5. Database migration plan

1. You create a **staging** Supabase project and add its connection string as a Codespaces
   secret (`docs/staging.md`).
2. `npm run staging:migrate` applies the 5 migrations to staging only. `npm run staging:test`
   then runs the 42 RLS and permission checks. They cover: anonymous visitors see nothing; a
   signed-in non-member sees nothing; the CEO reads everything but cannot write server-only tables
   or call budget functions; viewers are read-only; raising limits or resuming spending from a
   browser session is refused; finished tasks never change.
3. `npm run staging:smoke`, then `bash scripts/codespace-start.sh --staging` runs the app on staging.
4. **With your approval:** import local `.data/hq.json` (real records only, demo data excluded).
   App ids are kept as they are, because the schema uses text ids.
5. **With your approval:** apply the same migrations to production. Before that, check what
   already exists in your existing project, because it may already hold tables. Then create the
   CEO user and the `company_members` row, and enable MFA.
6. Back-ups: Supabase Pro has daily back-ups. On the Free plan, take a `pg_dump` before each
   migration.

## 6. Worker plan

- One Node process (`npm run worker`) on an always-on host, concurrency 1 to start.
- Each step: claim a task, reserve the estimated cost (input tokens counted + max output at list
  price), call Claude, settle to actual usage, apply tool calls through the permission policy,
  write the employee's run log, then finalize the task.
- Safety stops: the paid-execution gate; daily, monthly and per-task limits including in-flight
  holds; 8 model calls per run; 3 revision rounds per deliverable; 12 sub-tasks per Manager task;
  lease expiry for crashed workers; CEO pause/cancel checked before every call and tool.
- Rollout:
  1. Staging with `HQ_AI_EXECUTION=enabled`, limits $1/day, one hand-written brief, watched live.
  2. Compare the run log's estimated cost with the Anthropic console.
  3. Raise to the default $5/day, $50/month, $1/task only when you approve.
- Alternative: Claude Managed Agents (Anthropic hosts the loop and sandbox; beta, billed for
  session runtime on top of tokens). Not chosen, because a self-hosted loop lets every call pass
  the company's own budget and permission checks.

## 7. Security considerations

- Sign-in protects every page and API. The details and the PIN discussion are in `docs/security.md`.
- Secrets are only server-side. The app refuses to start if a secret-looking value is in
  `NEXT_PUBLIC_*`.
- AI employees cannot publish, delete or change permissions. Those tools only open CEO approvals.
  Each employee is limited to its role's tool ceiling and its own tool list. Tool inputs are
  validated before anything runs.
- Prompt injection: employees may read web content (Researcher). Their tools are internal-only and
  sensitive actions need approval, so injected text cannot spend outside the limits or publish.
- Spending is enforced in three places: the worker's reservation check, the per-run cap and, on
  Supabase, the database (`reserve_budget` locks the settings row; the trigger blocks raises from
  browser sessions).
- Deployment needs HTTPS. Set `HQ_TRUST_PROXY=1` only behind a proxy that overwrites
  `X-Forwarded-For`.
- Before production, add Supabase MFA for the CEO and turn on Supabase leaked-password protection.

## 8. Estimated monthly cost (USD)

Prices checked December 2026 on supabase.com/pricing, vercel.com/pricing and
docs.railway.com/pricing. They change, so re-check before you buy.

**Free services**
| Service | Cost | Limits that matter |
|---|---|---|
| Supabase Free | $0 | Pauses after 1 week without activity, 500 MB database, 1 GB storage, no back-ups |
| Web Push (VAPID; Apple/Google/Mozilla push services) | $0 | — |
| GitHub | $0 | — |
| Vercel Hobby | $0 | **Non-commercial use only**, so not suitable for a business |

**Paid services (fixed)**
| Service | Cost | Why |
|---|---|---|
| Supabase Pro | $25 | No pausing, daily back-ups, 8 GB database. Includes $10 compute credit (covers the smallest instance) |
| Railway Hobby (web app + worker) | $5 subscription, includes $5 of usage | Always-on worker. Alternative: Vercel Pro $20/user for the web app |
| Domain (optional) | about $1 (about $10–15/year) | HTTPS address for installing the app |

**Usage-based**
| Item | Estimate | Cap |
|---|---|---|
| Anthropic API | About $0.10–0.50 per video project (Manager on Opus, others on Sonnet, short outputs). Web search adds $0.01 per search | Hard limit: your monthly limit, default **$50** |
| Railway usage beyond the included $5 | about $0–10 for a small web app + one idle-most-of-the-time worker | Railway usage limits |
| Supabase overages | $0 at this scale | Spend cap is on by default on Pro |

**Totals**
- Minimum while testing: Supabase Free + Railway Hobby + API kept at a $1/day test limit = **about $5 plus API (≤ $30)**.
- Recommended production: Supabase Pro $25 + Railway $5–15 + API up to the $50 limit = **about $30–40 fixed + up to $50 usage = up to about $90/month**.

## 9. Recommended order

1. You review this plan and the sign-in. Set your own password with the setup credential.
2. Generate the VAPID keys and add them. Test push on each device once deployed (#10, #11).
3. Create a staging Supabase project. Apply migrations to staging and run the checks (#1, #2). **Code ready.**
4. Run the app on the staging database (#4). **Code ready.**
5. Move sign-in to Supabase Auth with MFA (#3). **Plan ready.**
6. Deploy the web app to staging with AI execution off (#12). **Prepared; waiting for your approval of host and cost.**
7. **With your approval**: add the Anthropic key, set limits to $1/day and run one supervised task (#6–#9).
8. Tune the prompts, add cost reconciliation, then raise to the default limits with your approval.
9. **With your approval**: apply to production, deploy, and install on iPhone, iPad and desktop.
