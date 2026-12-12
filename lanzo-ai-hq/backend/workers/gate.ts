/**
 * The paid-execution switch. AI employees call the Claude API ONLY when BOTH are true:
 *   HQ_AI_EXECUTION=enabled   (explicit opt-in, default off)
 *   ANTHROPIC_API_KEY is set  (worker environment only, never NEXT_PUBLIC_*)
 * Anything else keeps the workforce idle: tasks stay queued and nothing is billed.
 */
export type ExecutionGate = { enabled: boolean; reason: string };

export function executionGate(env: Record<string, string | undefined> = process.env): ExecutionGate {
  if (env.HQ_AI_EXECUTION !== "enabled") return { enabled: false, reason: "Paid AI execution is off (HQ_AI_EXECUTION is not 'enabled')" };
  if (!env.ANTHROPIC_API_KEY) return { enabled: false, reason: "ANTHROPIC_API_KEY is not set in the worker environment" };
  return { enabled: true, reason: "AI execution enabled" };
}
