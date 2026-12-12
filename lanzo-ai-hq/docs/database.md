# Database

Record shapes: `lib/database/schema.ts` (Zod). Postgres schema: `supabase/migrations/20261212000000_initial_schema.sql`.

Tables: `agents`, `departments`, `tasks`, `task_events`, `agent_messages`, `deliverables`,
`approvals`, `agent_memory`, `usage_logs`, `office_state`, `company_settings`, plus
`company_members` (auth roles), `worker_heartbeats` and `audit_log`.

Safety built into the schema:
- `tasks.idempotency_key` is unique (duplicate prevention).
- A trigger enforces the same task state machine as `backend/execution/task-state.ts`.
- `claim_next_task()` leases tasks with `FOR UPDATE SKIP LOCKED` (no double execution); leases expire.
- `company_settings` forbids turning off publish approval and daily > monthly limits.
- RLS: members can read; only the CEO can write CEO-owned tables; execution tables
  (`usage_logs`, `deliverables`, `task_events`, `agent_memory`) are written only by workers using the service role.
- Realtime publication on the tables the office renders; private `deliverables` storage bucket; `agent_jobs` pgmq queue.

Phase 1 stores the same shapes in `.data/hq.json` (override with `HQ_DATA_FILE`).
