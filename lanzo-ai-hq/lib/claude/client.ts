/**
 * Claude API access (Phase 2). SERVER/WORKER ONLY: the key never reaches the browser.
 * Nothing in Phase 1 calls this. The worker (backend/workers) will call `runAgentTurn`
 * only after `checkBudget()` allows it, and will record a UsageLog from `response.usage`.
 */
import "server-only";
import Anthropic from "@anthropic-ai/sdk";

let client: Anthropic | null = null;

export class ClaudeNotConfiguredError extends Error {
  constructor() {
    super("ANTHROPIC_API_KEY is not set. Add it to the worker's environment to enable AI execution.");
  }
}

export function getClaude(): Anthropic {
  if (!process.env.ANTHROPIC_API_KEY) throw new ClaudeNotConfiguredError();
  client ??= new Anthropic();
  return client;
}
