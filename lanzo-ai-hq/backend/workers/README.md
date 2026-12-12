# Background workers (Phase 2, not running yet)

Workers run outside the browser and the web server (e.g. a small Node process on Fly.io,
Railway or Render), so authorised tasks keep running when the CEO closes the site.

Loop, per worker:

1. Write a heartbeat to `worker_heartbeats` every 15 s (the UI shows "AI worker online").
2. `claim_next_task(worker_id)`: atomic lease; skips paused tasks and unmet dependencies.
3. `checkBudget()` (backend/execution/budget.ts) before every Claude call. If it refuses,
   move the task to `waiting` with the reason and stop.
4. Build the agent's request from its definition (agents/<role>), task, recent memory and
   handoff messages. Expose only tools allowed by `checkTool()` (backend/permissions/policy.ts).
   Tools marked `requiresApproval` create an `approvals` row instead of running.
5. Record a `usage_logs` row from `response.usage` for every call (estimated cost).
6. Record every tool call and state change as `task_events`; set the agent's status
   (`status_source = 'worker'`) so the 3D office reflects real work.
7. Before each step, re-read the task: if paused or cancelled, stop at that checkpoint.
8. Submit outputs as `deliverables`. Only Quality Control can approve a deliverable;
   the Manager cannot approve its own work.

Nothing in this folder executes in Phase 1.
