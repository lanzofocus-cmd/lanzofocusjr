import { describe, expect, it } from "vitest";
import { checkBudget, summarize } from "@/backend/execution/budget";
import { estimateCost, pickModel } from "@/lib/claude/models";
import { buildSeed } from "@/lib/database/seed";
import type { UsageLog } from "@/lib/database/schema";

const now = new Date("2026-12-12T12:00:00Z");
const log = (cost: number, at: string, task = "t1"): UsageLog => ({ id: Math.random().toString(), agent_id: "a", task_id: task, model: "m", input_tokens: 0, output_tokens: 0, cache_read_tokens: 0, cost_usd: cost, verified: false, created_at: at, is_demo: false });

describe("budget", () => {
  const settings = { ...buildSeed().settings, daily_limit_usd: 1, monthly_limit_usd: 5, per_task_limit_usd: 0.5, alert_threshold: 0.8 };
  it("summarises by day and month", () => {
    const s = summarize([log(0.2, "2026-12-12T01:00:00Z"), log(0.3, "2026-12-01T01:00:00Z"), log(9, "2026-11-30T01:00:00Z")], now);
    expect(s.today).toBeCloseTo(0.2);
    expect(s.month).toBeCloseTo(0.5);
  });
  it("blocks when the daily limit would be exceeded", () => {
    expect(checkBudget(settings, [log(0.95, "2026-12-12T01:00:00Z", "x")], { estimatedCost: 0.1, now })).toMatchObject({ allowed: false, reason: "Daily spending limit reached" });
  });
  it("blocks when the per-task limit would be exceeded", () => {
    expect(checkBudget(settings, [log(0.45, "2026-12-12T01:00:00Z")], { taskId: "t1", estimatedCost: 0.1, now })).toMatchObject({ allowed: false, reason: "Per-task spending limit reached" });
  });
  it("blocks everything when suspended", () => {
    expect(checkBudget({ ...settings, spending_suspended: true }, [], { now })).toMatchObject({ allowed: false });
  });
  it("alerts above threshold", () => {
    const r = checkBudget(settings, [log(0.85, "2026-12-12T01:00:00Z", "x")], { now });
    expect(r.allowed).toBe(true);
    expect(r.alerts.length).toBeGreaterThan(0);
  });
  it("estimates cost and picks models", () => {
    expect(estimateCost("claude-opus-5-5", 1_000_000, 0)).toBeCloseTo(4);
    expect(pickModel("balanced", "complex").id).toBe("claude-opus-5-5");
    expect(pickModel("balanced", "simple").id).toBe("claude-haiku-5-5");
  });
});
