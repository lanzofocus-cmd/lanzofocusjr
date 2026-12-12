# Background worker (built, paid execution OFF)

The worker runs outside the browser and the web server, so authorised tasks keep running when every
device is closed. Start: `npm run worker`. It exits immediately unless `HQ_AI_EXECUTION=enabled`
and `ANTHROPIC_API_KEY` are both set (`gate.ts`).

- `engine.ts`: `runOnce()` = heartbeat, recover crashed runs (lease), close finished Manager tasks,
  queue tasks whose dependencies are done, claim the next task atomically, run the executor, finalize
  the task and write the employee's run log (`agent_runs`).
- `claude-executor.ts`: the Claude Messages API tool loop. It counts tokens, reserves the estimate,
  calls the API, settles to the actual usage and applies tool calls. Strict tools,
  `tool_choice: auto`, server-side refusal fallbacks for Opus/Sonnet, web search for the Researcher
  only.
- `main.ts`: the process (concurrency from `HQ_WORKER_CONCURRENCY`, graceful SIGTERM).
- Tool execution: `backend/tools/apply.ts` (role ceiling + employee tool list + zod validation;
  publish/delete only open approvals).
- Budget: `backend/execution/budget.ts` (`reserveBudget`, `settleReservation`, `releaseReservation`).

Tests: `tests/unit/workforce.test.ts` runs the whole chain with a stub executor and never calls the
API. Plan and rollout: `docs/phase-2-plan.md`.
