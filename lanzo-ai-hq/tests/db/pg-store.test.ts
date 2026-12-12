import { afterAll, beforeAll, describe, expect, it, vi } from "vitest";
vi.mock("server-only", () => ({}));
import pg from "pg";
import { createTestDb, TEST_PG_URL } from "./harness";
import { poolConfig } from "@/lib/database/pg";
import { createPgStore, toSnapshot, type HQStore } from "@/lib/database/store";
import { buildSeed } from "@/lib/database/seed";
import { HQSnapshot } from "@/lib/database/schema";
import { createTask, taskAction, decideApproval, updateSettings, clearDemoData } from "@/backend/orchestration/commands";
import { CreateTaskInput } from "@/backend/validation/inputs";
import { reserveBudget, activeHolds } from "@/backend/execution/budget";
import { runOnce, type AgentExecutor } from "@/backend/workers/engine";
import { PgAuthStore } from "@/lib/auth/store";
import { login, changePassword, validateSession } from "@/lib/auth/service";

/** Same records regardless of row order (the database returns rows by time, then id). */
const canon = (s: unknown) => {
  const o = JSON.parse(JSON.stringify(s));
  for (const k of Object.keys(o)) if (Array.isArray(o[k])) o[k].sort((a: { id: string }, b: { id: string }) => String(a.id).localeCompare(String(b.id)));
  return o;
};
const input = (o: object = {}) => CreateTaskInput.parse({ title: "PG task", idempotency_key: `pg-${Math.random().toString(36).slice(2)}-key`, assigned_agent_id: "agent-researcher", ...o });

describe.skipIf(!TEST_PG_URL)("Postgres store (Supabase schema)", () => {
  let db: Awaited<ReturnType<typeof createTestDb>>;
  let pool: pg.Pool, pool2: pg.Pool;
  let store: HQStore;
  beforeAll(async () => {
    db = await createTestDb();
    pool = new pg.Pool(poolConfig(db.url));
    pool2 = new pg.Pool(poolConfig(db.url)); // a second "server"
    store = createPgStore(pool);
  }, 60_000);
  afterAll(async () => {
    await pool?.end();
    await pool2?.end();
    await db?.drop();
  });

  it("seeds an empty company once and round-trips it exactly", async () => {
    const seed = buildSeed();
    const s = await store.read();
    expect(s.agents.length).toBe(seed.agents.length);
    expect(s.tasks.map((t) => t.id).sort()).toEqual(seed.tasks.map((t) => t.id).sort());
    expect(() => HQSnapshot.parse(toSnapshot(s))).not.toThrow();
    // Second read returns the same data (no re-seed), field for field.
    const again = await store.read();
    expect(canon(again)).toEqual(canon(s));
    expect(s.settings).toMatchObject({ daily_limit_usd: 5, monthly_limit_usd: 50, per_task_limit_usd: 1, alert_threshold: 0.8 });
    expect(s.usage.find((u) => u.id === "demo-u1")!.cost_usd).toBe(0.0348);
    expect(s.agent_status_source["agent-manager"]).toBe(seed.agent_status_source["agent-manager"]);
  });

  it("stores exactly what a mutation changed (deep equality after reload)", async () => {
    const after = await store.mutate((s) => {
      const { task } = createTask(s, input({ dependencies: ["demo-t5"], budget_usd: 0.25, deadline: "2026-12-31T10:00:00.000Z" }));
      return structuredClone(s);
    });
    const loaded = await store.read();
    expect(canon(loaded)).toEqual(canon(after));
  });

  it("runs CEO commands, derives notifications and persists them", async () => {
    const id = await store.mutate((s) => createTask(s, input()).task.id);
    await store.mutate((s) => void taskAction(s, id, { action: "pause" }));
    await store.mutate((s) => void taskAction(s, id, { action: "cancel" }));
    await store.mutate((s) => void decideApproval(s, "demo-a1", { decision: "rejected" }));
    await store.mutate((s) => void updateSettings(s, { daily_limit_usd: 4 }));
    const s = await store.read();
    expect(s.tasks.find((t) => t.id === id)!.status).toBe("cancelled");
    expect(s.approvals.find((a) => a.id === "demo-a1")!.status).toBe("rejected");
    expect(s.settings.daily_limit_usd).toBe(4);
    expect(s.task_events.filter((e) => e.task_id === id).length).toBeGreaterThanOrEqual(3);
  });

  it("a failing mutation writes nothing", async () => {
    const before = JSON.stringify(await store.read());
    await expect(store.mutate((s) => {
      createTask(s, input());
      throw new Error("abort");
    })).rejects.toThrow("abort");
    expect(JSON.stringify(await store.read())).toBe(before);
  });

  it("parallel writers on two servers never duplicate a task or overshoot a limit", async () => {
    const other = createPgStore(pool2);
    const key = `same-key-${Date.now()}`;
    await Promise.all(Array.from({ length: 12 }, (_, i) => (i % 2 ? store : other).mutate((s) => createTask(s, input({ idempotency_key: key })))));
    expect((await store.read()).tasks.filter((t) => t.idempotency_key === key).length).toBe(1);

    const taskIds = await store.mutate((s) => {
      s.settings.daily_limit_usd = 1;
      return [0, 1, 2, 3].map(() => createTask(s, input()).task.id);
    });
    const now = new Date();
    const results = await Promise.all(Array.from({ length: 40 }, (_, i) => (i % 2 ? store : other).mutate((s) => reserveBudget(s, { taskId: taskIds[i % 4], agentId: "agent-researcher", amountUsd: 0.07, now }).ok)));
    const s = await store.read();
    const held = activeHolds(s.budget_reservations, now).reduce((a, r) => a + r.amount_usd, 0);
    const spentToday = s.usage.filter((u) => !u.is_demo && u.created_at.slice(0, 10) === now.toISOString().slice(0, 10)).reduce((a, u) => a + u.cost_usd, 0);
    expect(spentToday + held).toBeLessThanOrEqual(1);
    expect(results.filter(Boolean).length).toBe(Math.floor((1 - spentToday) / 0.07 + 1e-9));
  });

  it("runs the worker engine against Postgres (stub executor, no API)", async () => {
    const id = await store.mutate((s) => {
      s.settings.daily_limit_usd = 5;
      s.budget_reservations = [];
      return createTask(s, input({ assigned_agent_id: "agent-analyst" })).task.id;
    });
    const ex: AgentExecutor = {
      async run(_req, ctx) {
        const h = await ctx.reserve(0.05);
        if (!h.ok) return { final_text: "", stopped: "budget" };
        await ctx.settle(h.id, { model: "claude-sonnet-5-5", input_tokens: 10, output_tokens: 10, cache_read_tokens: 0, cost_usd: 0.01 });
        await ctx.callTool("save_memory", { key: "k", content: "first", importance: 0.5 });
        await ctx.callTool("save_memory", { key: "k", content: "second", importance: 0.6 });
        await ctx.callTool("write_report", { title: "Report", content: "Body" });
        return { final_text: "", stopped: "end_turn" };
      },
    };
    let r;
    for (let i = 0; i < 20; i++) {
      r = await runOnce({ store, executor: ex, workerId: "pg-test", executionEnabled: true });
      const t = (await store.read()).tasks.find((x) => x.id === id)!;
      if (t.status === "under_review") break;
    }
    const s = await store.read();
    expect(s.tasks.find((t) => t.id === id)!.status).toBe("under_review");
    expect(s.deliverables.some((d) => d.task_id === id && d.title === "Report")).toBe(true);
    expect(s.memory.filter((m) => m.agent_id === "agent-analyst" && m.key === "k").map((m) => m.content)).toEqual(["second"]);
    expect(s.agent_runs.some((x) => x.task_id === id && x.status === "succeeded" && x.cost_usd === 0.01)).toBe(true);
    expect(s.worker_last_seen).not.toBeNull();
    void r;
  });

  it("clears demo data and resets the company", async () => {
    await store.mutate((s) => clearDemoData(s));
    let s = await store.read();
    expect(s.tasks.some((t) => t.is_demo)).toBe(false);
    expect(s.usage.some((u) => u.is_demo)).toBe(false);
    await store.reset();
    s = await store.read();
    expect(s.tasks.map((t) => t.id).sort()).toEqual(buildSeed().tasks.map((t) => t.id).sort());
  });

  it("keeps CEO sign-in state in the database (hashed only), shared by both servers", async () => {
    const a = new PgAuthStore(pool), b = new PgAuthStore(pool2);
    const ctx = (store: PgAuthStore) => ({ store, bootstrap: "pg-setup-credential", ip: "9.9.9.9", userAgent: "vitest" });
    const first = await login("pg-setup-credential", false, ctx(a));
    const done = await changePassword(first.token, { new_password: "Postgres-pass-123" }, ctx(a));
    const s2 = await login("Postgres-pass-123", true, ctx(b));
    expect((await validateSession(s2.token, { store: a }))?.stage).toBe("full");
    const raw = JSON.stringify((await pool.query("select state from public.hq_auth_state")).rows[0].state);
    expect(raw).not.toContain("Postgres-pass-123");
    expect(raw).not.toContain(s2.token);
    expect(raw).not.toContain("pg-setup-credential");
    void done;
  });
});
