/**
 * Permission-based tools. An agent can only call a tool listed for its role here AND in its
 * own `tools` array (the CEO may narrow an agent, never widen it beyond the role ceiling
 * without an approved permission_change).
 *
 * Tools marked `requiresApproval` never execute directly: calling them creates an approval
 * request in the Approval Center, and the action runs only after the CEO approves.
 */
import type { AgentRole } from "@/lib/database/schema";

export type ToolDef = {
  name: string;
  description: string;
  /** Sensitive / irreversible / external actions. */
  requiresApproval: boolean;
  /** Implemented by the worker (backend/tools, or a Claude server tool). Runs only when paid AI execution is enabled. */
  implemented: boolean;
};

export const TOOLS: Record<string, ToolDef> = {
  delegate_task: { name: "delegate_task", description: "Create a sub-task and assign it to an employee", requiresApproval: false, implemented: true },
  send_message: { name: "send_message", description: "Send a structured message to another employee or the CEO", requiresApproval: false, implemented: true },
  read_task_board: { name: "read_task_board", description: "Read task statuses and progress", requiresApproval: false, implemented: true },
  request_ceo_approval: { name: "request_ceo_approval", description: "Open an approval request for the CEO", requiresApproval: false, implemented: true },
  web_search: { name: "web_search", description: "Search the web (Claude server tool)", requiresApproval: false, implemented: true },
  web_fetch: { name: "web_fetch", description: "Read a web page (Claude server tool)", requiresApproval: false, implemented: false },
  save_research: { name: "save_research", description: "Save a research report deliverable", requiresApproval: false, implemented: true },
  write_script: { name: "write_script", description: "Create or revise a script deliverable", requiresApproval: false, implemented: true },
  organize_assets: { name: "organize_assets", description: "Organize production assets in storage", requiresApproval: false, implemented: false },
  write_production_plan: { name: "write_production_plan", description: "Write production instructions", requiresApproval: false, implemented: true },
  review_deliverable: { name: "review_deliverable", description: "Approve or reject a deliverable with notes", requiresApproval: false, implemented: true },
  prepare_captions: { name: "prepare_captions", description: "Prepare platform captions and schedules", requiresApproval: false, implemented: true },
  publish_external: { name: "publish_external", description: "Publish to an external platform", requiresApproval: true, implemented: true },
  read_analytics: { name: "read_analytics", description: "Read authorized performance data", requiresApproval: false, implemented: false },
  write_report: { name: "write_report", description: "Save an analytics report", requiresApproval: false, implemented: true },
  delete_files: { name: "delete_files", description: "Delete stored files", requiresApproval: true, implemented: true },
  save_memory: { name: "save_memory", description: "Store a long-term memory note", requiresApproval: false, implemented: true },
};

export const ROLE_TOOL_CEILING: Record<AgentRole, string[]> = {
  manager: ["delegate_task", "send_message", "read_task_board", "request_ceo_approval", "save_memory"],
  researcher: ["web_search", "web_fetch", "save_research", "send_message", "save_memory"],
  scriptwriter: ["write_script", "send_message", "save_memory"],
  producer: ["organize_assets", "write_production_plan", "send_message", "save_memory"],
  quality_control: ["review_deliverable", "send_message", "save_memory"],
  publishing: ["prepare_captions", "publish_external", "request_ceo_approval", "send_message", "save_memory"],
  analyst: ["read_analytics", "write_report", "send_message", "save_memory"],
  custom: ["send_message", "save_memory"],
};

export type PermissionDecision =
  | { allowed: true; needsApproval: boolean }
  | { allowed: false; reason: string };

export function checkTool(role: AgentRole, agentTools: string[], tool: string): PermissionDecision {
  const def = TOOLS[tool];
  if (!def) return { allowed: false, reason: `Unknown tool "${tool}"` };
  if (!ROLE_TOOL_CEILING[role].includes(tool)) return { allowed: false, reason: `Role "${role}" may not use "${tool}"` };
  if (!agentTools.includes(tool)) return { allowed: false, reason: `Tool "${tool}" is not enabled for this employee` };
  return { allowed: true, needsApproval: def.requiresApproval };
}

/** Changing an agent's tool list is a permission change and always needs CEO approval
 *  when it ADDS a tool. Removing tools (narrowing) is applied directly. */
export function diffTools(current: string[], next: string[]) {
  const added = next.filter((t) => !current.includes(t));
  const removed = current.filter((t) => !next.includes(t));
  return { added, removed, widens: added.length > 0 };
}
