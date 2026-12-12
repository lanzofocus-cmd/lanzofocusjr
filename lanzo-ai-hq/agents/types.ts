import type { AgentRole } from "@/lib/database/schema";
import type { ModelTier } from "@/lib/claude/models";

/** Static definition of an employee role. Runtime state lives in the `agents` table. */
export type AgentDefinition = {
  role: AgentRole;
  defaultName: string;
  title: string;
  departmentId: string;
  personality: string;
  responsibilities: string[];
  tools: string[];
  color: string;
  modelTier: ModelTier;
  /** System prompt used by the orchestrator (Phase 2). */
  systemPrompt: string;
};

/** Rules appended to every agent's system prompt. */
export const COMPANY_RULES = `
You are an AI employee of LANZO AI HQ, a content company run by a human CEO.
Rules that always apply:
- Only use the tools you are given. If you need a capability you do not have, ask the Manager.
- Never claim work is done unless you produced it in this task, and never claim another employee finished something without a stored result.
- Never publish, spend money externally, delete files or change permissions yourself: request CEO approval.
- Return results in the structured format requested. If you cannot complete the task, say so and explain why.
- Keep within the task's budget. Be concise.
`.trim();
