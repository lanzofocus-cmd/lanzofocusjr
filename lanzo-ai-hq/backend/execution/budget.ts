/**
 * Spending controls. Workers MUST call `checkBudget()` before every Claude API call and
 * refuse to proceed when it returns allowed=false. Costs are estimates from token counts
 * and the price table in lib/claude/models.ts until reconciled (UsageLog.verified).
 */
import type { CompanySettings, UsageLog } from "@/lib/database/schema";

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
