# Database

Record shapes: `lib/database/schema.ts` (Zod). Postgres schema: `supabase/migrations/20261212000000_initial_schema.sql`.

Tables: `agents`, `departments`, `tasks`, `task_events`, `agent_messages`, `deliverables`,
`approvals`, `agent_memory`, `usage_logs`, `office_state`, `company_settings`, plus
`company_members` (auth roles), `worker_heartbeats` and `audit_log`.

Safety built into the schema:
- `tasks.idempotency_key` is unique (duplicate prevention).
- Ids are `text` (the app's own ids such as `task-…`, or a generated UUID string). Only the
  references to Supabase Auth users are `uuid`.
- A trigger enforces the same task state machine as `backend/execution/task-state.ts`. A write may
  record several valid steps at once (for example queued → completed when a worker finishes inside
  one save), but completed, failed and cancelled tasks never change.
- `claim_next_task()` leases tasks with `FOR UPDATE SKIP LOCKED` (no double execution); leases expire.
- `company_settings` forbids turning off publish approval and daily > monthly limits.
- RLS: members can read; only the CEO can write CEO-owned tables; execution tables
  (`usage_logs`, `deliverables`, `task_events`, `agent_memory`) are written only by workers using the service role.
- Realtime publication on the tables the office renders; private `deliverables` storage bucket; `agent_jobs` pgmq queue.

Stores:
- `HQ_STORE=local` (default): `.data/hq.json` (override with `HQ_DATA_FILE`).
- `HQ_STORE=supabase`: `lib/database/pg-store.ts` on `SUPABASE_DB_URL`. Each change runs in one
  transaction under an advisory lock, loads the company, applies the change and writes only the
  rows that changed. Sign-in state goes to `hq_auth_state`, which no API role can read.

Tests:
- `npm test` includes in-memory Postgres (PGlite) migration tests.
- `HQ_TEST_PG_URL=postgres://… npm run test:db` runs the migrations, the 37 security checks and
  the Postgres store tests against a real Postgres. It creates and drops its own `hq_test_*`
  database and refuses Supabase URLs.
- Staging: `docs/staging.md`.
