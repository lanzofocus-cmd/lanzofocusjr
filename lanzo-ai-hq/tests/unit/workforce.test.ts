import { describe, expect, it, vi } from "vitest";
vi.mock("server-only", () => ({}));
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { buildSeed, type StoredState } from "@/lib/database/seed";
import { createFileStore, type HQStore } from "@/lib/database/store";
import { createTask, taskAction } from "@/backend/orchestration/commands";
import { CreateTaskInput } from "@/backend/validation/inputs";
import { activeHolds, releaseReservation, reserveBudget, settleReservation } from "@/backend/execution/budget";
import { runOnce, type AgentExecutor, type ExecutionRequest, type RunContext } from "@/backend/workers/engine";
import { executionGate } from "@/backend/workers/gate";
import { claudeToolSpecs, INTERNAL_TOOLS } from "@/backend/tools/definitions";
import { costOf } from "@/backend/workers/claude-executor";

const NOW = new Date("2026-12-12T12:00:00Z");

function realState(): StoredState {
  const s = buildSeed(NOW.getTime());
  s.tasks = s.tasks.filter((t) => !t.is_demo);
  s.usage = s.usage.filter((u) => !u.is_demo);
  s.deliverables = s.deliverables.filter((d) => !d.is_demo);
  s.approvals = s.approvals.filter((a) => !a.is_demo);
  s.messages = s.messages.filter((m) => !m.is_demo);
  for (const a of s.agents) {
    a.status = "idle";
    a.current_task_id = null;
  }
  return s;
}

async function makeStore(init?: (s: StoredState) => void): Promise<HQStore> {
  const file = path.join(mkdtempSync(path.join(tmpdir(), "hq-wf-")), "hq.json");
  const store = createFileStore(file);
  await store.mutate((s) => {
    Object.assign(s, realState());
    init?.(s);
  });
  return store;
}

const task = (o: object) => CreateTaskInput.parse({ title: "Make a video about focus", description: "60-second explainer", idempotency_key: `k-${Math.random().toString(36).slice(2)}-xxxx`, ...o });

/** Test executor: scripted per role, spends a fixed amount per "API call". Never calls Anthropic. */
function stub(script: Partial<Record<string, (req: ExecutionRequest, ctx: RunContext) => Promise<string | void>>>, costPerCall = 0.02, estimate = 0.05): AgentExecutor & { calls: ExecutionRequest[] } {
  const calls: ExecutionRequest[] = [];
  return {
    calls,
    async run(req, ctx) {
      calls.push(req);
      const hold = await ctx.reserve(estimate);
      if (!hold.ok) return { final_text: "", stopped: "budget" };
      await ctx.settle(hold.id, { model: "claude-sonnet-5-5", input_tokens: 1000, output_tokens: 500, cache_read_tokens: 0, cost_usd: costPerCall });
      const text = (await script[req.agent.role]?.(req, ctx)) ?? "";
      return { final_text: text, stopped: "end_turn" };
    },
  };
}

const opts = (store: HQStore, executor: AgentExecutor) => ({ store, executor, workerId: "test", executionEnabled: true, now: () => NOW });

describe("budget reservations", () => {
  const base = () => {
    const s = realState();
    s.settings.daily_limit_usd = 1;
    s.settings.monthly_limit_usd = 10;
    s.settings.per_task_limit_usd = 0.5;
    s.tasks.push(...["t1", "t2", "t3"].map((id) => ({ ...createTask(buildSeed(), task({})).task, id })));
    return s;
  };

  it("concurrent holds can never exceed the daily limit", () => {
    const s = base();
    let granted = 0;
    for (let i = 0; i < 50; i++) if (reserveBudget(s, { taskId: ["t1", "t2", "t3"][i % 3], agentId: "agent-researcher", amountUsd: 0.07, now: NOW }).ok) granted++;
    const held = activeHolds(s.budget_reservations, NOW).reduce((a, r) => a + r.amount_usd, 0);
    expect(held).toBeLessThanOrEqual(1);
    expect(granted).toBe(14); // 14 × 0.07 = 0.98; the 15th would pass $1
  });

  it("enforces the per-task limit including holds", () => {
    const s = base();
    expect(reserveBudget(s, { taskId: "t1", agentId: "a", amountUsd: 0.3, now: NOW }).ok).toBe(true);
    const r = reserveBudget(s, { taskId: "t1", agentId: "a", amountUsd: 0.3, now: NOW });
    expect(r).toEqual({ ok: false, reason: "Per-task spending limit reached" });
    expect(reserveBudget(s, { taskId: "t2", agentId: "a", amountUsd: 0.3, now: NOW }).ok).toBe(true);
  });

  it("settles to the actual cost and frees the difference", () => {
    const s = base();
    const r = reserveBudget(s, { taskId: "t1", agentId: "a", amountUsd: 0.45, now: NOW });
    if (!r.ok) throw new Error(r.reason);
    const log = settleReservation(s, r.reservation.id, { model: "claude-haiku-5-5", input_tokens: 10, output_tokens: 10, cache_read_tokens: 0, cost_usd: 0.01, now: NOW });
    expect(log.verified).toBe(false);
    expect(log.is_demo).toBe(false);
    expect(s.budget_reservations[0].status).toBe("settled");
    expect(reserveBudget(s, { taskId: "t1", agentId: "a", amountUsd: 0.45, now: NOW }).ok).toBe(true); // 0.01 + 0.45 ≤ 0.5
    expect(() => settleReservation(s, r.reservation.id, { model: "x", input_tokens: 0, output_tokens: 0, cache_read_tokens: 0, cost_usd: 0 })).toThrow(/already settled/);
  });

  it("released and expired holds stop counting; suspension refuses everything", () => {
    const s = base();
    const a = reserveBudget(s, { taskId: "t1", agentId: "a", amountUsd: 0.5, now: NOW });
    if (!a.ok) throw new Error();
    releaseReservation(s, a.reservation.id);
    const b = reserveBudget(s, { taskId: "t1", agentId: "a", amountUsd: 0.5, now: NOW, leaseMs: 1000 });
    expect(b.ok).toBe(true);
    expect(reserveBudget(s, { taskId: "t1", agentId: "a", amountUsd: 0.5, now: new Date(NOW.getTime() + 2000) }).ok).toBe(true);
    s.settings.spending_suspended = true;
    expect(reserveBudget(s, { taskId: "t2", agentId: "a", amountUsd: 0.01, now: NOW })).toEqual({ ok: false, reason: "Spending is suspended in Settings" });
    expect(s.settings.daily_limit_usd).toBe(1); // never raised automatically
  });

  it("ignores demo usage and rejects non-positive estimates", () => {
    const s = base();
    s.usage.push({ id: "u", agent_id: "a", task_id: "t1", model: "m", input_tokens: 0, output_tokens: 0, cache_read_tokens: 0, cost_usd: 999, verified: false, created_at: NOW.toISOString(), is_demo: true });
    expect(reserveBudget(s, { taskId: "t1", agentId: "a", amountUsd: 0.1, now: NOW }).ok).toBe(true);
    expect(reserveBudget(s, { taskId: "t1", agentId: "a", amountUsd: 0, now: NOW }).ok).toBe(false);
  });
});

describe("execution gate", () => {
  it("is off unless explicitly enabled AND a key exists", () => {
    expect(executionGate({}).enabled).toBe(false);
    expect(executionGate({ ANTHROPIC_API_KEY: "x" }).enabled).toBe(false);
    expect(executionGate({ HQ_AI_EXECUTION: "enabled" }).enabled).toBe(false);
    expect(executionGate({ HQ_AI_EXECUTION: "true", ANTHROPIC_API_KEY: "x" }).enabled).toBe(false);
    expect(executionGate({ HQ_AI_EXECUTION: "enabled", ANTHROPIC_API_KEY: "x" }).enabled).toBe(true);
  });
  it("the engine refuses to run when disabled and changes nothing", async () => {
    const store = await makeStore((s) => void createTask(s, task({ assigned_agent_id: "agent-researcher" })));
    const before = JSON.stringify(await store.read());
    const ex = stub({});
    expect(await runOnce({ ...opts(store, ex), executionEnabled: false })).toEqual({ status: "disabled" });
    expect(ex.calls.length).toBe(0);
    expect(JSON.stringify(await store.read())).toBe(before);
  });
});

describe("tool definitions", () => {
  it("are strict and closed for every internal tool", () => {
    const specs = claudeToolSpecs(INTERNAL_TOOLS);
    expect(specs.length).toBe(INTERNAL_TOOLS.length);
    for (const t of specs) {
      expect(t.strict).toBe(true);
      expect(t.input_schema.type).toBe("object");
      expect(t.input_schema.additionalProperties).toBe(false);
      expect(JSON.stringify(t.input_schema)).not.toMatch(/maxLength|\$schema/);
    }
  });
  it("prices unknown (fallback) models conservatively", () => {
    expect(costOf("claude-haiku-5-5", { input_tokens: 1e6, output_tokens: 0 })).toBe(0.1);
    expect(costOf("some-fallback-model", { input_tokens: 1e6, output_tokens: 0 })).toBe(10);
    expect(costOf("claude-sonnet-5-5", { input_tokens: 0, output_tokens: 0, server_tool_use: { web_search_requests: 2 } })).toBe(0.02);
  });
});

describe("workforce engine (stub executor, no API)", () => {
  it("runs a full delegation → research → script → QC review chain with real state changes", async () => {
    let researchId = "";
    let scriptReviews = 0;
    const ex = stub({
      manager: async (req, ctx) => {
        const r1 = await ctx.callTool("delegate_task", { role: "researcher", title: "Research focus science", description: "Find 3 facts", priority: "normal", depends_on_task_ids: [] });
        researchId = JSON.parse(r1.content).task_id;
        const r2 = await ctx.callTool("delegate_task", { role: "scriptwriter", title: "Write the script", description: "Use the research", priority: "normal", depends_on_task_ids: [researchId] });
        expect(r2.ok).toBe(true);
      },
      researcher: async (_req, ctx) => void (await ctx.callTool("save_research", { title: "Focus facts", content: "Fact 1. Fact 2. Fact 3." })),
      scriptwriter: async (req, ctx) => {
        expect(req.prompt).toContain("Fact 1. Fact 2. Fact 3."); // structured handoff of the approved research
        await ctx.callTool("write_script", { title: "Focus script", content: req.prompt.includes("was sent back") ? "Hook v2" : "Hook v1" });
      },
      quality_control: async (req, ctx) => {
        const id = /Deliverable to review: (\S+)/.exec(req.prompt)![1];
        const isScript = req.prompt.includes("Focus script");
        const decision = isScript && scriptReviews++ === 0 ? "request_revision" : "approve";
        const r = await ctx.callTool("review_deliverable", { deliverable_id: id, decision, notes: decision === "approve" ? "Good" : "Stronger hook" });
        expect(r.ok).toBe(true);
      },
    });
    const store = await makeStore((s) => void createTask(s, task({ delegate_via_manager: true })));

    for (let i = 0; i < 20; i++) if ((await runOnce(opts(store, ex))).status === "idle") break;
    const s = await store.read();
    const parent = s.tasks.find((t) => t.delegated_via_manager && !t.parent_task_id)!;
    expect(parent.status).toBe("completed");
    expect(parent.result).toContain("Approved deliverable");
    expect(s.tasks.find((t) => t.id === researchId)!.status).toBe("completed");
    const script = s.deliverables.filter((d) => d.type === "script");
    expect(script.map((d) => [d.version, d.status])).toEqual([[1, "revision_requested"], [2, "approved"]]);
    expect(script[1].content).toBe("Hook v2");
    expect(s.messages.some((m) => m.kind === "feedback" && m.body === "Stronger hook")).toBe(true);
    // Every call is logged per employee and paid for from a settled reservation.
    const roles = new Set(s.agent_runs.map((r) => s.agents.find((a) => a.id === r.agent_id)!.role));
    expect([...roles].sort()).toEqual(["manager", "quality_control", "researcher", "scriptwriter"]);
    expect(s.agent_runs.every((r) => r.status === "succeeded" && r.cost_usd === 0.02)).toBe(true);
    expect(s.usage.length).toBe(s.agent_runs.length);
    expect(s.budget_reservations.every((r) => r.status === "settled")).toBe(true);
    expect(s.agents.every((a) => a.current_task_id === null)).toBe(true);
  });

  it("enforces permissions: a Researcher cannot delegate; publishing only opens an approval", async () => {
    const results: { ok: boolean; content: string }[] = [];
    const ex = stub({
      researcher: async (_r, ctx) => void results.push(await ctx.callTool("delegate_task", { role: "analyst", title: "x", description: "y", priority: "low", depends_on_task_ids: [] })),
      publishing: async (_r, ctx) => void results.push(await ctx.callTool("publish_external", { platform: "tiktok", deliverable_id: "dlv-x", details: "post it" })),
    });
    const store = await makeStore((s) => {
      createTask(s, task({ assigned_agent_id: "agent-researcher" }));
      createTask(s, task({ assigned_agent_id: "agent-publishing" }));
    });
    await runOnce(opts(store, ex));
    await runOnce(opts(store, ex));
    expect(results[0]).toEqual({ ok: false, content: 'Role "researcher" may not use "delegate_task"' });
    expect(results[1].ok).toBe(true);
    expect(results[1].content).toMatch(/NOT been performed/);
    const s = await store.read();
    expect(s.approvals.filter((a) => a.status === "pending" && a.kind === "external_publish").length).toBe(1);
    expect(s.tasks.filter((t) => t.parent_task_id).every((t) => t.title.startsWith("Review:"))).toBe(true);
  });

  it("stops at the spending limit: task waits, nothing is billed, limit unchanged", async () => {
    const ex = stub({}, 0.02, 0.5);
    const store = await makeStore((s) => {
      s.settings.daily_limit_usd = 0.4;
      createTask(s, task({ assigned_agent_id: "agent-researcher" }));
    });
    const r = await runOnce(opts(store, ex));
    expect(r.outcome).toBe("blocked");
    const s = await store.read();
    expect(s.tasks[0].status).toBe("waiting");
    expect(s.usage.length).toBe(0);
    expect(s.settings.daily_limit_usd).toBe(0.4);
    expect(s.task_events.some((e) => e.type === "error" && /spending controls/.test(e.message))).toBe(true);
  });

  it("an executor error fails the task, releases holds and logs the error", async () => {
    const ex: AgentExecutor = {
      async run(_req, ctx) {
        const h = await ctx.reserve(0.1);
        expect(h.ok).toBe(true);
        throw new Error("network down");
      },
    };
    const store = await makeStore((s) => void createTask(s, task({ assigned_agent_id: "agent-analyst" })));
    expect((await runOnce(opts(store, ex))).outcome).toBe("failed");
    const s = await store.read();
    expect(s.tasks[0].status).toBe("failed");
    expect(s.budget_reservations[0].status).toBe("released");
    expect(s.agent_runs[0].error).toBe("network down");
    expect(s.agents.find((a) => a.id === "agent-analyst")!.status).toBe("error");
  });

  it("respects a CEO pause mid-run", async () => {
    let tool: { ok: boolean; content: string } | null = null;
    let store!: HQStore;
    const ex = stub({
      analyst: async (_r, ctx) => {
        const id = (await store.read()).tasks[0].id;
        await store.mutate((s) => void taskAction(s, id, { action: "pause" }));
        expect(await ctx.shouldContinue()).toBe(false);
        tool = await ctx.callTool("write_report", { title: "r", content: "c" });
      },
    });
    store = await makeStore((s) => void createTask(s, task({ assigned_agent_id: "agent-analyst" })));
    await runOnce(opts(store, ex));
    expect(tool!.ok).toBe(false);
    const s = await store.read();
    expect(s.tasks[0].paused).toBe(true);
    expect(s.deliverables.length).toBe(0);
  });

  it("recovers a task left running by a crashed worker", async () => {
    const store = await makeStore((s) => void createTask(s, task({ assigned_agent_id: "agent-analyst" })));
    const hang: AgentExecutor = { run: () => new Promise(() => {}) };
    void runOnce({ ...opts(store, hang), now: () => NOW });
    await new Promise((r) => setTimeout(r, 50));
    const later = new Date(NOW.getTime() + 20 * 60_000);
    const r = await runOnce({ ...opts(store, stub({})), now: () => later });
    expect(r.status).toBe("idle");
    const s = await store.read();
    expect(s.agent_runs[0].status).toBe("failed");
    expect(s.tasks[0].status).toBe("failed");
  });
});
