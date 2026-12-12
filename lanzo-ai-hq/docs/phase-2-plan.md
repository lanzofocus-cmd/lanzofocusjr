# Phase 2 plan (awaiting CEO approval)

Nothing in this plan has been switched on. Paid AI execution is off (`HQ_AI_EXECUTION` is not
`enabled` and no Anthropic key is configured). No Supabase project has been modified, and nothing
has been deployed.

## 1. Checklist

Status: **Done** = implemented and tested here. **Partial** = code exists but something listed is
missing or untested against the real service. **Not started**.

| # | Item | Status | What exists | Depends on | Work left | How to test |
|---|---|---|---|---|---|---|
| 1 | Supabase connection | Partial | Env config + shape checks (`lib/supabase/config.ts`), secret-leak guard, Settings > Integrations status | CEO adds URL + keys to `.env.local` | Supabase client for server/worker; connection health check | Health check against a **staging** project; this sandbox cannot reach `*.supabase.co` |
| 2 | Apply migrations | Partial | 3 migrations: schema, notifications, workforce (reservations, run log, limit guard). Applied and exercised in an in-memory Postgres (`tests/integration/migrations.test.ts`). Fixed a type bug in the notifications migration. | #1, CEO approval | Apply to staging with `supabase db push`, then production | `supabase db push` on staging, run the integration test against it, RLS checks as anon/CEO |
| 3 | Supabase Auth | Not started (local auth done) | Full server-side CEO sign-in (scrypt, sessions, lockout, recovery codes) behind `lib/auth/service.ts`, see `docs/security.md` | #1, #4 | Supabase user + `company_members` row, `@supabase/ssr` sessions, MFA (TOTP/passkey), email reset | Sign-in/lockout e2e (already written) re-run against Supabase Auth |
| 4 | Persistent storage replaces local store | Partial | `HQStore` interface; local JSON store with atomic writes; Supabase schema | #1, #2 | `SupabaseStore` implementing `HQStore` (reads + RPC-based atomic mutations), UUID ids (local ids are `task-xxxx`), one-time import of local data, Realtime instead of polling | Unit tests with PGlite, e2e against staging, two devices see the same change |
| 5 | Background worker infrastructure | Partial | `backend/workers/engine.ts` (claim, lease recovery, concurrency, pause/cancel checkpoints), `npm run worker`, execution gate | #4 for multi-host; a worker host | Use `claim_next_task` + reservation RPCs when on Supabase; heartbeat table; deploy | Engine tests with a stub executor (passing); staging worker with spend cap $1 |
| 6 | Claude API integration | Partial | `ClaudeExecutor`: strict tools, `tool_choice: auto`, server-side refusal fallbacks, token counting, reserve-before-call, real-usage settlement, web search for Researcher | ANTHROPIC_API_KEY, CEO approval | **One** supervised live run; reconcile against the Anthropic usage report | Compiles and is type-checked; **never called** (no key, gate off) |
| 7 | Seven real AI employees | Partial | Separate prompts, responsibilities, tool ceilings and execution logs (Employee profile > Runs) for Manager, Researcher, Scriptwriter, Producer, QC, Publishing, Analyst | #6 | `organize_assets` (needs Supabase Storage) and `read_analytics` (needs platform API access) are not built; prompt tuning after live runs | Stub tests pass for delegation/review; live evaluation on 3–5 sample briefs |
| 8 | Task delegation + execution | Done (stub-tested) | Manager `delegate_task` with dependencies, structured messages, deliverables → QC review task → approve/revise (max 3 rounds), parent closes when children finish, approvals for publish/delete | #6 for real output | Live validation | `tests/unit/workforce.test.ts` (15 tests) |
| 9 | Company-wide spending limits | Done (estimates) | Reserve-before-call across all workers, settle to actual usage, release on failure, daily/monthly/per-task, suspension, password needed to raise, DB trigger blocks raises from browser sessions, 80/100% alerts daily + monthly | — | Reconcile estimates with Anthropic's cost report (needs an Admin API key) | Unit + PGlite tests (passing) |
| 10 | VAPID config | Done in code | Server-only private key, public key served by `/api/push/config`, guard against `NEXT_PUBLIC_` leaks | CEO generates keys locally | Add keys to `.env.local` / host env | Settings shows "configured"; Send test |
| 11 | Push when the app is closed | Partial | `web-push` sender, service worker push handler (tested via DevTools push), dead-subscription cleanup | #10, HTTPS deployment (#12) | Real delivery check on iPhone (installed PWA, iOS 16.4+), iPad, desktop | Send test with the app closed on each device |
| 12 | Deployment | Not started | Docs | #4, a host, a domain/HTTPS | Choose hosting, set env vars, deploy (only after approval) | Smoke e2e against the deployed URL |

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

1. Create a **staging** Supabase project, add its keys to a separate env file.
2. `supabase link` + `supabase db push` (3 migrations). Run `tests/integration/migrations.test.ts`
   checks against it, plus RLS checks: anon sees nothing; the CEO reads all and can only write CEO
   tables; raising limits from a browser session is refused.
3. Build and test `SupabaseStore` against staging. Switch the app with `HQ_STORE=supabase`.
4. Export the local `.data/hq.json` (real records only, demo excluded) and import it with a
   one-off script that maps ids to UUIDs.
5. With your approval: apply the same migrations to production, create the CEO user, insert the
   `company_members` row, enable MFA.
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
3. Create a staging Supabase project. Apply migrations to staging (#1, #2).
4. Build `SupabaseStore` + id migration and switch staging to it (#4).
5. Move sign-in to Supabase Auth with MFA (#3).
6. Deploy web app + worker to staging with `HQ_AI_EXECUTION=disabled` (#5, #12).
7. **With your approval**: add the Anthropic key, set limits to $1/day and run one supervised task (#6–#9).
8. Tune the prompts, add cost reconciliation, then raise to the default limits with your approval.
9. **With your approval**: apply to production, deploy, and install on iPhone, iPad and desktop.
