# Architecture

```
Browser (Next.js client)                 Server (Next.js route handlers)          Workers (Phase 2)
─────────────────────────                ──────────────────────────────          ─────────────────
3D office (R3F) + dashboard pages  ──►   /api/*  Zod-validated commands   ──►    Store (Phase 1: .data/hq.json,
  render from one HQ snapshot            backend/orchestration/commands         Phase 2: Supabase Postgres)
  polling /api/state every 4 s           state machine + permission policy              ▲
  (Phase 2: Supabase Realtime)           rate limit, audit events                       │ claim/lease, Claude API,
                                                                                        │ usage logs, deliverables
                                                                               background worker process
```

## Principles

- **The office is a view of data.** Characters, statuses, desk screens, the wall display and
  department signs are computed from stored records. Nothing animates "busy" without a record.
- **One write path.** The UI only changes state through `/api/*` → `backend/orchestration/commands.ts`.
  Commands enforce the task state machine (`backend/execution/task-state.ts`), the tool permission
  policy (`backend/permissions/policy.ts`) and input schemas (`backend/validation/inputs.ts`).
- **Commands never fake work.** Creating a task queues it. Only a worker may move a task to
  `in_progress`, attach results, or change an employee's status to a working state.
- **Demo data is labelled.** Every record has `is_demo`. Employee statuses carry
  `agent_status_source` (`demo` | `worker` | `system`). The UI tags all demo values.
- **Secrets stay on the server.** Only `NEXT_PUBLIC_*` values can reach the browser; Claude and
  Supabase service keys are read in server/worker code (`import "server-only"`).

## Key decisions

| Decision | Why |
|---|---|
| Local JSON store in Phase 1 behind an `HQStore` interface | Runs with zero credentials; same command layer will drive Supabase. Atomic temp-file writes + an in-process lock. |
| Polling instead of Realtime in Phase 1 | No Supabase yet. The client store (`lib/database/client.ts`) is the only place to swap to Realtime subscriptions. |
| Characters built from primitives, text drawn on canvas | No model or font downloads: fast first load, works offline, tiny GPU cost. Swap in glTF models later under `public/models`. |
| drei `CameraControls` | Smooth animated transitions (`setLookAt`) and touch support on mobile. |
| Bloom only on medium/high quality, `PerformanceMonitor` auto-downgrades | Keeps mobile and low-end GPUs responsive. |
| Idempotency key on every task | Double clicks, retries and concurrent requests can never create duplicates (enforced in the command and as a unique DB column). |
| Permission widening goes through approvals | "Changing agent permissions" requires CEO approval per the brief; narrowing applies immediately. |
| Custom orchestration on the Messages API (Phase 2) | The brief asks for custom orchestration with per-agent tools and permission checks, run by our own worker. |
| Server-side CEO sign-in (`proxy.ts` + `handle()`) | Every page and API needs a session, checked on the server twice (proxy and handler). Local provider now, Supabase Auth later behind the same functions. See `docs/security.md`. |
| Reserve-before-call budget | Concurrent AI calls hold their estimated cost first, so the limits can never be overshot. Holds are then settled to actual usage. Raising limits needs the password. |
| Worker engine independent of the model client | `runOnce` takes an executor: tests use a stub, production uses `ClaudeExecutor`. Paid execution needs an explicit `HQ_AI_EXECUTION=enabled`. |
| TypeScript 7 | Next 16 runs the project-local `tsc` CLI, which supports TS 7. |

## Mobile app and notifications
- The same Next.js app is a PWA (`app/manifest.ts`, `public/sw.js`). Desktop, iPad and iPhone share
  one backend and one company account. The service worker never caches `/api`.
- Notifications are derived from state diffs inside the store's atomic write and deduplicated by a
  unique key, then pushed with Web Push (VAPID) after the write. See `docs/pwa-and-notifications.md`.
