/**
 * Model selection and price list (USD per million tokens, Anthropic first-party API).
 * The orchestrator picks a tier from the agent's preference and the task's complexity.
 * Prices are used for ESTIMATED cost; reconcile against the provider's cost report for verified values.
 */
export const MODELS = {
  deep: { id: "claude-opus-5-5", input: 4, output: 20, cacheRead: 0.2 },
  balanced: { id: "claude-sonnet-5-5", input: 2, output: 10, cacheRead: 0.1 },
  fast: { id: "claude-haiku-5-5", input: 0.1, output: 0.5, cacheRead: 0.01 },
} as const;
export type ModelTier = keyof typeof MODELS;

export function pickModel(agentTier: ModelTier, complexity: "simple" | "standard" | "complex"): (typeof MODELS)[ModelTier] {
  if (complexity === "complex") return MODELS.deep;
  if (complexity === "simple") return agentTier === "deep" ? MODELS.balanced : MODELS.fast;
  return MODELS[agentTier];
}

export function estimateCost(modelId: string, inputTokens: number, outputTokens: number, cacheReadTokens = 0): number {
  const m = Object.values(MODELS).find((x) => x.id === modelId);
  if (!m) return 0;
  return (inputTokens * m.input + outputTokens * m.output + cacheReadTokens * m.cacheRead) / 1_000_000;
}
