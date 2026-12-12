/**
 * Spending controls. Workers MUST call `checkBudget()` before every Claude API call and
 * refuse to proceed when it returns allowed=false. Costs are estimates from token counts
 * and the price table in lib/claude/models.ts until reconciled (UsageLog.verified).
 */
import type { BudgetReservation, CompanySettings, UsageLog } from "@/lib/database/schema";
import { newId } from "@/lib/utilities/id";

export type SpendSummary = {
  today: number;
  month: number;
  byTask: Record<string, number>;
  byAgent: Record<string, number>;
};

export function summarize(usage: UsageLog[], now = new Date()): SpendSummary {
  const day = now.toISOString().slice(0, 10);
  const month = now.toISOString().slice(0, 7);
  const s: SpendSummary = { today: 0, month: 0, byTask: {}, byAgent: {} };
  for (const u of usage) {
    if (u.created_at.slice(0, 10) === day) s.today += u.cost_usd;
    if (u.created_at.slice(0, 7) === month) s.month += u.cost_usd;
    if (u.task_id) s.byTask[u.task_id] = (s.byTask[u.task_id] ?? 0) + u.cost_usd;
    s.byAgent[u.agent_id] = (s.byAgent[u.agent_id] ?? 0) + u.cost_usd;
  }
  return s;
}

export type BudgetCheck =
  | { allowed: true; alerts: string[] }
  | { allowed: false; reason: string; alerts: string[] };

export function checkBudget(
  settings: CompanySettings,
  usage: UsageLog[],
  opts: { taskId?: string; taskLimit?: number | null; estimatedCost?: number; now?: Date } = {},
): BudgetCheck {
  const s = summarize(usage, opts.now);
  const est = opts.estimatedCost ?? 0;
  const alerts: string[] = [];
  const pct = (v: number, lim: number) => (lim > 0 ? v / lim : 1);

  if (settings.spending_suspended) return { allowed: false, reason: "Spending is suspended in Settings", alerts };
  if (s.today + est > settings.daily_limit_usd) return { allowed: false, reason: "Daily spending limit reached", alerts };
  if (s.month + est > settings.monthly_limit_usd) return { allowed: false, reason: "Monthly spending limit reached", alerts };
  if (opts.taskId) {
    const lim = opts.taskLimit ?? settings.per_task_limit_usd;
    if ((s.byTask[opts.taskId] ?? 0) + est > lim) return { allowed: false, reason: "Per-task spending limit reached", alerts };
  }
  if (pct(s.today, settings.daily_limit_usd) >= settings.alert_threshold) alerts.push("Daily spend above alert threshold");
  if (pct(s.month, settings.monthly_limit_usd) >= settings.alert_threshold) alerts.push("Monthly spend above alert threshold");
  return { allowed: true, alerts };
}

/* ---------- Reservations (Phase 2 worker) ---------- */


/** Reservations still holding money: held and not expired. */
export function activeHolds(reservations: BudgetReservation[], now = new Date()) {
  return reservations.filter((r) => r.status === "held" && Date.parse(r.expires_at) > now.getTime());
}

type ReserveState = { settings: CompanySettings; usage: UsageLog[]; budget_reservations: BudgetReservation[]; tasks: { id: string; budget_usd: number | null }[] };

/**
 * Atomically set money aside before an AI call. Call inside a store mutation, so two workers
 * can never both pass the check with the same headroom. Counts real spend PLUS every active
 * hold against the daily, monthly and per-task limits. Demo usage never counts. Never raises a
 * limit: when it refuses, only the CEO can change Settings (with password re-confirmation).
 */
export function reserveBudget(
  s: ReserveState,
  input: { taskId: string; agentId: string; amountUsd: number; leaseMs?: number; now?: Date },
): { ok: true; reservation: BudgetReservation } | { ok: false; reason: string } {
  const now = input.now ?? new Date();
  if (!(input.amountUsd > 0)) return { ok: false, reason: "A positive cost estimate is required" };
  const real = s.usage.filter((u) => !u.is_demo);
  const holds = activeHolds(s.budget_reservations, now);
  const day = now.toISOString().slice(0, 10);
  const month = now.toISOString().slice(0, 7);
  const sum = (rs: BudgetReservation[]) => rs.reduce((a, r) => a + r.amount_usd, 0);
  // Holds count against the period they were created in (a call in flight at midnight is charged
  // to the day it started, which is conservative).
  const heldDay = sum(holds.filter((r) => r.created_at.slice(0, 10) === day));
  const heldMonth = sum(holds.filter((r) => r.created_at.slice(0, 7) === month));
  const heldTask = sum(holds.filter((r) => r.task_id === input.taskId));
  const task = s.tasks.find((t) => t.id === input.taskId);
  const spent = summarize(real, now);
  if (s.settings.spending_suspended) return { ok: false, reason: "Spending is suspended in Settings" };
  if (spent.today + heldDay + input.amountUsd > s.settings.daily_limit_usd) return { ok: false, reason: "Daily spending limit reached" };
  if (spent.month + heldMonth + input.amountUsd > s.settings.monthly_limit_usd) return { ok: false, reason: "Monthly spending limit reached" };
  const taskLimit = task?.budget_usd ?? s.settings.per_task_limit_usd;
  if ((spent.byTask[input.taskId] ?? 0) + heldTask + input.amountUsd > taskLimit) return { ok: false, reason: "Per-task spending limit reached" };
  const reservation: BudgetReservation = {
    id: newId("rsv"),
    task_id: input.taskId,
    agent_id: input.agentId,
    amount_usd: round6(input.amountUsd),
    status: "held",
    created_at: now.toISOString(),
    expires_at: new Date(now.getTime() + (input.leaseMs ?? 15 * 60_000)).toISOString(),
    settled_cost_usd: null,
  };
  s.budget_reservations.push(reservation);
  return { ok: true, reservation };
}

/**
 * Replace a hold with the actual cost reported by the API. The usage log entry is the record
 * that counts from now on (verified=false until reconciled with the provider's cost report).
 */
export function settleReservation(
  s: ReserveState,
  reservationId: string,
  actual: Omit<UsageLog, "id" | "created_at" | "verified" | "is_demo" | "task_id" | "agent_id"> & { now?: Date },
): UsageLog {
  const r = s.budget_reservations.find((x) => x.id === reservationId);
  if (!r) throw new Error(`Unknown reservation ${reservationId}`);
  if (r.status !== "held") throw new Error(`Reservation ${reservationId} is already ${r.status}`);
  const log: UsageLog = {
    id: newId("use"),
    agent_id: r.agent_id,
    task_id: r.task_id,
    model: actual.model,
    input_tokens: actual.input_tokens,
    output_tokens: actual.output_tokens,
    cache_read_tokens: actual.cache_read_tokens,
    cost_usd: round6(actual.cost_usd),
    verified: false,
    created_at: (actual.now ?? new Date()).toISOString(),
    is_demo: false,
  };
  s.usage.push(log);
  r.status = "settled";
  r.settled_cost_usd = log.cost_usd;
  return log;
}

/** Give a hold back without spending (the call never happened). */
export function releaseReservation(s: { budget_reservations: BudgetReservation[] }, reservationId: string) {
  const r = s.budget_reservations.find((x) => x.id === reservationId);
  if (r && r.status === "held") r.status = "released";
}

/** Drop settled/released/expired reservations older than a week to keep storage small. */
export function pruneReservations(s: { budget_reservations: BudgetReservation[] }, now = new Date()) {
  const cutoff = now.getTime() - 7 * 86400_000;
  s.budget_reservations = s.budget_reservations.filter((r) => r.status === "held" || Date.parse(r.created_at) > cutoff);
}

const round6 = (n: number) => Math.round(n * 1e6) / 1e6;
