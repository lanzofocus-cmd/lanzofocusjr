/**
 * Budget changes that increase spending power need the CEO to re-confirm their password.
 * Nothing in the system ever raises a limit on its own: AI employees have no tool that
 * touches settings, and budget changes they want go through an approval request.
 */
import type { CompanySettings } from "@/lib/database/schema";

type LimitPatch = Partial<Pick<CompanySettings, "daily_limit_usd" | "monthly_limit_usd" | "per_task_limit_usd" | "spending_suspended">>;

/** Lists the changes that widen spending (empty = nothing needs confirmation). */
export function wideningChanges(current: CompanySettings, patch: LimitPatch): string[] {
  const out: string[] = [];
  if (patch.daily_limit_usd !== undefined && patch.daily_limit_usd > current.daily_limit_usd) out.push("daily limit");
  if (patch.monthly_limit_usd !== undefined && patch.monthly_limit_usd > current.monthly_limit_usd) out.push("monthly limit");
  if (patch.per_task_limit_usd !== undefined && patch.per_task_limit_usd > current.per_task_limit_usd) out.push("per-task limit");
  if (patch.spending_suspended === false && current.spending_suspended) out.push("resume spending");
  return out;
}
