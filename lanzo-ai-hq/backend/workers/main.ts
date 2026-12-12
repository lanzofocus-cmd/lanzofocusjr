/**
 * Background worker process (Phase 2). Runs outside the web server so tasks continue while
 * every browser is closed. Start: `npm run worker` (scripts/worker.mjs) (on the worker host, with the worker's env).
 *
 * Exits immediately, without contacting Anthropic, unless the execution gate is open.
 * With the local store it must run on the same machine as the web app (shared .data/hq.json);
 * with Supabase (Phase 2) it can run anywhere.
 */
import { executionGate } from "./gate";
import { runOnce, type AgentExecutor } from "./engine";

const workerId = process.env.HQ_WORKER_ID || `worker-${process.pid}`;
const concurrency = Math.min(4, Math.max(1, Number(process.env.HQ_WORKER_CONCURRENCY) || 1));
const leaseMs = Math.max(60, Number(process.env.HQ_WORKER_LEASE_SECONDS) || 900) * 1000;
const IDLE_MS = 5_000;

async function main() {
  const gate = executionGate();
  if (!gate.enabled) {
    console.log(`[worker] not starting: ${gate.reason}`);
    return;
  }
  const { ClaudeExecutor } = await import("./claude-executor");
  const executor: AgentExecutor = new ClaudeExecutor();
  const { getStore } = await import("@/lib/database/store");
  const store = getStore();
  let stopping = false;
  process.on("SIGTERM", () => (stopping = true));
  process.on("SIGINT", () => (stopping = true));
  console.log(`[worker] ${workerId} started, concurrency ${concurrency}`);

  const lane = async (n: number) => {
    while (!stopping) {
      try {
        const r = await runOnce({ store, executor, workerId: `${workerId}#${n}`, executionEnabled: executionGate().enabled, leaseMs });
        if (r.status === "ran") console.log(`[worker] task ${r.taskId}: ${r.outcome}`);
        else await new Promise((res) => setTimeout(res, IDLE_MS));
      } catch (e) {
        console.error("[worker] step failed:", e instanceof Error ? e.message : String(e)); // never log keys or payloads
        await new Promise((res) => setTimeout(res, IDLE_MS));
      }
    }
  };
  await Promise.all(Array.from({ length: concurrency }, (_, i) => lane(i)));
}

main();
