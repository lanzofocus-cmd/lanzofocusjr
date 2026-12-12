/**
 * Worker engine (Phase 2). One call to `runOnce()` = one heartbeat + at most one task step:
 *
 *   claim (atomic, inside a store mutation) → build the employee's request → the executor runs
 *   the model loop, calling ctx.reserve() BEFORE every API call and ctx.settle() with the real
 *   usage after it → every tool call goes through applyToolCall() (permission + validation) →
 *   finalize the task and write the employee's execution log (AgentRun).
 *
 * The engine never decides that AI work happened: only the executor's real tool calls and
 * output change state. It is executor-agnostic so it can be tested with a stub and run in
 * production with ClaudeExecutor. Paid execution is gated in ./gate.ts and is OFF by default.
 */
import type { HQStore } from "@/lib/database/store";
import type { StoredState } from "@/lib/database/seed";
import type { Agent, AgentRun, Task } from "@/lib/database/schema";
import { dependenciesMet, transition } from "@/backend/execution/task-state";
import { activeHolds, releaseReservation, reserveBudget, settleReservation } from "@/backend/execution/budget";
import { checkTool } from "@/backend/permissions/policy";
import { definitionFor } from "@/agents/registry";
import { COMPANY_RULES } from "@/agents/types";
import { applyToolCall, logEvent, promoteReady, submitDeliverable, type ToolResult } from "@/backend/tools/apply";
import { claudeToolSpecs, INTERNAL_TOOLS, type ClaudeToolSpec } from "@/backend/tools/definitions";
import { newId } from "@/lib/utilities/id";

export type StepUsage = { model: string; input_tokens: number; output_tokens: number; cache_read_tokens: number; cost_usd: number };

export type ExecutionRequest = {
  runId: string;
  agent: Pick<Agent, "id" | "name" | "role" | "model_tier">;
  system: string;
  /** The task brief plus everything the employee needs: handoffs, dependency results, review material. */
  prompt: string;
  tools: ClaudeToolSpec[];
  /** Hard cap for this run (USD), the per-task headroom at claim time. */
  maxRunUsd: number;
};

export type Reservation = { ok: true; id: string } | { ok: false; reason: string };

export interface RunContext {
  /** Hold money for the next API call. Never call the API when this refuses. */
  reserve(estimateUsd: number): Promise<Reservation>;
  /** Replace the hold with the actual usage reported by the API. */
  settle(reservationId: string, usage: StepUsage): Promise<void>;
  /** Give a hold back when the call did not happen. */
  release(reservationId: string): Promise<void>;
  callTool(name: string, input: unknown): Promise<ToolResult>;
  /** False once the task is paused, cancelled or handed off (e.g. submitted for review). */
  shouldContinue(): Promise<boolean>;
}

export type ExecutionResult = { final_text: string; stopped: "end_turn" | "handed_off" | "budget" | "iteration_cap" | "refusal" | "max_tokens" };

export interface AgentExecutor {
  run(req: ExecutionRequest, ctx: RunContext): Promise<ExecutionResult>;
}

export type RunOnceOptions = {
  store: HQStore;
  executor: AgentExecutor;
  workerId: string;
  /** Must be true (see gate.ts). The engine refuses to run otherwise. */
  executionEnabled: boolean;
  leaseMs?: number;
  now?: () => Date;
};

export type RunOnceResult = { status: "disabled" | "idle" | "ran"; taskId?: string; runId?: string; outcome?: AgentRun["status"] };

const PRIORITY = { urgent: 0, high: 1, normal: 2, low: 3 } as const;
const CONTEXT_CHARS = 30_000;

/* ---------------- housekeeping inside the claim mutation ---------------- */

function recoverStaleRuns(s: StoredState, nowMs: number, leaseMs: number, iso: string) {
  for (const r of s.agent_runs) {
    if (r.status !== "running" || nowMs - Date.parse(r.started_at) < leaseMs) continue;
    r.status = "failed";
    r.finished_at = iso;
    r.error = "Worker stopped responding (lease expired)";
    for (const h of s.budget_reservations) if (h.status === "held" && h.task_id === r.task_id) h.status = "released";
    const t = s.tasks.find((x) => x.id === r.task_id);
    if (t && t.status === "in_progress") {
      t.status = transition(t.status, "failed");
      logEvent(s, t, "error", "The worker stopped while running this task. Retry it from the task page.", "system", iso);
    }
    const a = s.agents.find((x) => x.id === r.agent_id);
    if (a && a.current_task_id === r.task_id) setAgent(s, a, "error", null);
  }
}

/** Manager tasks wait while their sub-tasks run; close them when every sub-task finished. */
function closeFinishedParents(s: StoredState, iso: string) {
  for (const p of s.tasks) {
    if (p.status !== "waiting" || p.paused) continue;
    const kids = s.tasks.filter((t) => t.parent_task_id === p.id && !t.idempotency_key.startsWith("review:"));
    if (!kids.length) continue;
    const done = kids.every((k) => k.status === "completed");
    const dead = kids.some((k) => k.status === "failed" || k.status === "cancelled");
    if (done) {
      p.status = transition(p.status, "in_progress");
      p.status = transition(p.status, "completed");
      p.completed_at = iso;
      p.result = kids.map((k) => `- ${k.title}: ${k.result ?? "done"}`).join("\n").slice(0, 50000);
      logEvent(s, p, "status_changed", `All ${kids.length} sub-tasks completed`, "system", iso);
    } else if (dead && kids.every((k) => ["completed", "failed", "cancelled"].includes(k.status))) {
      p.status = transition(p.status, "failed");
      logEvent(s, p, "error", "One or more sub-tasks failed or were cancelled. Review and retry.", "system", iso);
    }
  }
}

function setAgent(s: StoredState, a: Agent, status: Agent["status"], taskId: string | null) {
  a.status = status;
  a.current_task_id = taskId;
  a.updated_at = new Date().toISOString();
  s.agent_status_source[a.id] = "worker";
}

function claimable(s: StoredState): Task | undefined {
  const statusOf = (id: string) => s.tasks.find((x) => x.id === id)?.status;
  const busy = new Set(s.agent_runs.filter((r) => r.status === "running").map((r) => r.agent_id));
  return s.tasks
    .filter((t) => {
      if (t.status !== "queued" || t.paused || t.is_demo || !t.assigned_agent_id) return false;
      const a = s.agents.find((x) => x.id === t.assigned_agent_id);
      return !!a && a.enabled && !busy.has(a.id) && dependenciesMet(t.dependencies, statusOf);
    })
    .sort((a, b) => PRIORITY[a.priority] - PRIORITY[b.priority] || a.created_at.localeCompare(b.created_at))[0];
}

/* ---------------- request building ---------------- */

function buildPrompt(s: StoredState, task: Task, agent: Agent): string {
  const parts: string[] = [`# Task ${task.id}: ${task.title}`, `Priority: ${task.priority}${task.deadline ? ` · Deadline: ${task.deadline}` : ""}`, "", task.description || task.title];
  const inbox = s.messages.filter((m) => m.to === agent.id && m.task_id === task.id && m.from !== "ceo" && m.kind !== "instruction").slice(-10);
  if (inbox.length) parts.push("", "## Messages for this task", ...inbox.map((m) => `- [${m.kind}] from ${s.agents.find((a) => a.id === m.from)?.name ?? m.from}: ${m.subject}\n${m.body}`));
  for (const depId of task.dependencies) {
    const dep = s.tasks.find((t) => t.id === depId);
    const d = s.deliverables.filter((x) => x.task_id === depId && x.status === "approved").at(-1);
    if (dep) parts.push("", `## Input from finished task "${dep.title}"`, d ? `${d.title}\n${d.content}` : dep.result ?? "(no stored result)");
  }
  const previous = s.deliverables.filter((x) => x.task_id === task.id && x.status === "revision_requested").at(-1);
  if (previous) parts.push("", `## Your previous version (v${previous.version}) was sent back`, `Reviewer notes: ${previous.review_notes}`, "", previous.content);
  if (agent.role === "quality_control" && task.parent_task_id) {
    const d = s.deliverables.filter((x) => x.task_id === task.parent_task_id && x.status === "under_review").at(-1);
    if (d) parts.push("", `## Deliverable to review: ${d.id} (${d.type}, v${d.version})`, `Title: ${d.title}`, "", d.content, "", "Call review_deliverable exactly once with your decision.");
  }
  if (agent.role === "manager") {
    const kids = s.tasks.filter((t) => t.parent_task_id === task.id);
    parts.push("", kids.length ? `## Existing sub-tasks\n${kids.map((k) => `- ${k.id} ${k.status}: ${k.title}`).join("\n")}` : "Plan the work, then delegate each sub-task with delegate_task. Use depends_on_task_ids for ordering.");
  } else if (agent.role !== "quality_control") {
    parts.push("", "When the work is ready, submit it with your deliverable tool. Quality Control reviews it.");
  }
  const mem = s.memory.filter((m) => m.agent_id === agent.id && !m.is_demo).sort((a, b) => b.importance - a.importance).slice(0, 8);
  if (mem.length) parts.push("", "## Your notes", ...mem.map((m) => `- ${m.key}: ${m.content}`));
  return parts.join("\n").slice(0, CONTEXT_CHARS);
}

/* ---------------- main step ---------------- */

export async function runOnce(opts: RunOnceOptions): Promise<RunOnceResult> {
  if (!opts.executionEnabled) return { status: "disabled" };
  const clock = opts.now ?? (() => new Date());
  const leaseMs = opts.leaseMs ?? 15 * 60_000;

  const claim = await opts.store.mutate((s) => {
    const now = clock();
    const iso = now.toISOString();
    s.worker_last_seen = iso;
    recoverStaleRuns(s, now.getTime(), leaseMs, iso);
    closeFinishedParents(s, iso);
    promoteReady(s, iso);
    for (const r of s.budget_reservations) if (r.status === "held" && Date.parse(r.expires_at) <= now.getTime()) r.status = "released";
    const task = claimable(s);
    if (!task) return null;
    const agent = s.agents.find((a) => a.id === task.assigned_agent_id)!;
    const def = definitionFor(agent.role);
    task.status = transition(task.status, "in_progress");
    task.started_at ??= iso;
    logEvent(s, task, "status_changed", `${agent.name} started work (worker ${opts.workerId})`, "system", iso);
    setAgent(s, agent, agent.role === "quality_control" ? "reviewing" : "working", task.id);
    const allowed = INTERNAL_TOOLS.filter((t) => checkTool(agent.role, agent.tools, t).allowed);
    const spent = s.usage.filter((u) => !u.is_demo && u.task_id === task.id).reduce((a, u) => a + u.cost_usd, 0);
    const held = activeHolds(s.budget_reservations, now).filter((r) => r.task_id === task.id).reduce((a, r) => a + r.amount_usd, 0);
    const run: AgentRun = { id: newId("run"), agent_id: agent.id, task_id: task.id, worker_id: opts.workerId, model: "", status: "running", started_at: iso, finished_at: null, reserved_usd: 0, cost_usd: 0, input_tokens: 0, output_tokens: 0, tool_calls: [], summary: null, error: null };
    s.agent_runs.push(run);
    const req: ExecutionRequest = {
      runId: run.id,
      agent: { id: agent.id, name: agent.name, role: agent.role, model_tier: agent.model_tier },
      system: `${def?.systemPrompt ?? `You are ${agent.name}, ${agent.title}.`}\n\nYour name is ${agent.name}. Personality: ${agent.personality}\n\n${COMPANY_RULES}`,
      prompt: buildPrompt(s, task, agent),
      tools: claudeToolSpecs(allowed),
      maxRunUsd: Math.max(0, (task.budget_usd ?? s.settings.per_task_limit_usd) - spent - held),
    };
    return { req, taskId: task.id, agentId: agent.id, role: agent.role };
  });
  if (!claim) return { status: "idle" };

  const { req, taskId, agentId } = claim;
  let blockedReason: string | null = null;
  const open = new Set<string>();
  const iso = () => clock().toISOString();
  const withRun = (s: StoredState) => s.agent_runs.find((r) => r.id === req.runId)!;

  const ctx: RunContext = {
    reserve: async (estimateUsd) => {
      const r = await opts.store.mutate((s) => {
        const res = reserveBudget(s, { taskId, agentId, amountUsd: estimateUsd, leaseMs, now: clock() });
        if (res.ok) withRun(s).reserved_usd = Math.round((withRun(s).reserved_usd + res.reservation.amount_usd) * 1e6) / 1e6;
        return res;
      });
      if (!r.ok) {
        blockedReason = r.reason;
        return r;
      }
      open.add(r.reservation.id);
      return { ok: true, id: r.reservation.id };
    },
    settle: async (id, usage) => {
      await opts.store.mutate((s) => {
        settleReservation(s, id, { ...usage, now: clock() });
        const run = withRun(s);
        run.model = usage.model;
        run.cost_usd = Math.round((run.cost_usd + usage.cost_usd) * 1e6) / 1e6;
        run.input_tokens += usage.input_tokens;
        run.output_tokens += usage.output_tokens;
      });
      open.delete(id);
    },
    release: async (id) => {
      await opts.store.mutate((s) => releaseReservation(s, id));
      open.delete(id);
    },
    callTool: async (name, input) =>
      opts.store.mutate((s) => {
        const out = applyToolCall(s, { agentId, taskId, now: iso() }, name, input);
        const run = withRun(s);
        if (run.tool_calls.length < 100) run.tool_calls.push({ name: name.slice(0, 60), ok: out.ok, note: out.content.slice(0, 500) });
        return out;
      }),
    shouldContinue: async () => {
      const s = await opts.store.read();
      const t = s.tasks.find((x) => x.id === taskId);
      return !!t && t.status === "in_progress" && !t.paused;
    },
  };

  let result: ExecutionResult | null = null;
  let failure: string | null = null;
  try {
    result = await opts.executor.run(req, ctx);
  } catch (e) {
    failure = e instanceof Error ? e.message : String(e);
  }

  const outcome = await opts.store.mutate((s) => {
    const now = iso();
    for (const id of open) releaseReservation(s, id); // a call that never reported usage
    const run = withRun(s);
    const task = s.tasks.find((t) => t.id === taskId);
    const agent = s.agents.find((a) => a.id === agentId);
    run.finished_at = now;
    if (!task || !agent) {
      run.status = "failed";
      run.error = "Task or employee was removed during the run";
      return run.status;
    }
    if (failure) {
      run.status = "failed";
      run.error = failure.slice(0, 2000);
      if (task.status === "in_progress") task.status = transition(task.status, "failed");
      logEvent(s, task, "error", `${agent.name} hit an error: ${failure}`.slice(0, 4000), agent.id, now);
      setAgent(s, agent, "error", null);
      return run.status;
    }
    run.summary = (result?.final_text || "").slice(0, 2000) || null;
    if (blockedReason || result?.stopped === "budget") {
      run.status = "blocked";
      run.error = blockedReason ?? "Stopped by the run's budget cap";
      if (task.status === "in_progress") {
        task.status = transition(task.status, "waiting");
        logEvent(s, task, "error", `Paused by spending controls: ${run.error}. Nothing further will run until the CEO raises the limit or retries.`, "system", now);
      }
      setAgent(s, agent, "waiting", null);
      return run.status;
    }
    if (task.status === "in_progress" && !task.paused) {
      const kids = s.tasks.filter((t) => t.parent_task_id === task.id);
      if (agent.role === "manager" && kids.length) {
        task.status = transition(task.status, "waiting");
        logEvent(s, task, "status_changed", `Waiting for ${kids.length} delegated sub-task(s)`, "system", now);
      } else if (agent.role === "quality_control") {
        if (task.result) {
          task.status = transition(task.status, "completed");
          task.completed_at = now;
        } else {
          task.status = transition(task.status, "failed");
          logEvent(s, task, "error", "Quality Control ended without recording a review", "system", now);
        }
      } else if (result?.final_text.trim() && agent.role !== "manager") {
        submitDeliverable(s, agent, task, "other", task.title, result.final_text, now);
      } else {
        task.status = transition(task.status, "failed");
        logEvent(s, task, "error", `${agent.name} finished without producing any output (${result?.stopped ?? "no result"})`, "system", now);
      }
    }
    run.status = task.status === "failed" ? "failed" : "succeeded";
    if (run.status === "failed") run.error ??= `Ended: ${result?.stopped ?? "unknown"}`;
    setAgent(s, agent, run.status === "failed" ? "error" : "idle", null);
    return run.status;
  });

  return { status: "ran", taskId, runId: req.runId, outcome };
}
