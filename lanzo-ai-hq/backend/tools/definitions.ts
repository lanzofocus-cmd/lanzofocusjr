/**
 * Input contracts for the internal tools AI employees can call (Phase 2 worker).
 * Each tool has a Zod schema (validated server-side before anything runs) and a JSON schema
 * generated from it for the Claude API (`strict: true`, no extra properties).
 *
 * Tools not listed here (web_search / web_fetch are Claude server tools; organize_assets and
 * read_analytics need storage / analytics integrations) are never offered to the model.
 */
import { z } from "zod";
import { TOOLS } from "@/backend/permissions/policy";

const short = z.string().min(1).max(160);
const long = z.string().min(1).max(20000);

export const DELEGATABLE_ROLES = ["researcher", "scriptwriter", "producer", "quality_control", "publishing", "analyst"] as const;

export const TOOL_INPUTS = {
  delegate_task: z.object({
    role: z.enum(DELEGATABLE_ROLES).describe("Which employee role does the work"),
    title: short,
    description: z.string().min(1).max(4000).describe("What to do, the inputs to use, and the acceptance criteria"),
    priority: z.enum(["low", "normal", "high", "urgent"]),
    depends_on_task_ids: z.array(z.string().max(64)).max(10).describe("Sub-task ids (from earlier delegate_task results) that must finish first; [] if none"),
  }),
  send_message: z.object({
    to: z.enum(["ceo", "manager", ...DELEGATABLE_ROLES]),
    kind: z.enum(["handoff", "clarification_request", "problem_report", "assistance_request", "feedback", "status_update"]),
    subject: short,
    body: z.string().min(1).max(4000),
  }),
  read_task_board: z.object({}),
  request_ceo_approval: z.object({
    kind: z.enum(["external_publish", "external_spend", "delete_files", "other"]),
    title: short,
    details: z.string().min(1).max(4000),
  }),
  save_research: z.object({ title: short, content: long }),
  write_script: z.object({ title: short, content: long }),
  write_production_plan: z.object({ title: short, content: long }),
  prepare_captions: z.object({ title: short, content: long }),
  write_report: z.object({ title: short, content: long }),
  review_deliverable: z.object({
    deliverable_id: z.string().max(64),
    decision: z.enum(["approve", "request_revision"]),
    notes: z.string().min(1).max(4000).describe("What is good, what must change, and why"),
  }),
  publish_external: z.object({ platform: z.string().min(1).max(40), deliverable_id: z.string().max(64), details: z.string().min(1).max(2000) }),
  delete_files: z.object({ paths: z.array(z.string().max(300)).min(1).max(50), reason: z.string().min(1).max(1000) }),
  save_memory: z.object({ key: z.string().min(1).max(120), content: z.string().min(1).max(4000), importance: z.number() }),
} as const;

export type InternalTool = keyof typeof TOOL_INPUTS;
export const INTERNAL_TOOLS = Object.keys(TOOL_INPUTS) as InternalTool[];

/** Deliverable-producing tools and the deliverable type they create. */
export const DELIVERABLE_TOOLS: Partial<Record<InternalTool, "research_report" | "script" | "production_plan" | "caption_pack" | "analytics_report">> = {
  save_research: "research_report",
  write_script: "script",
  write_production_plan: "production_plan",
  prepare_captions: "caption_pack",
  write_report: "analytics_report",
};

/** Keys strict tool schemas do not accept; Zod still enforces them server-side. */
const UNSUPPORTED = new Set(["$schema", "minLength", "maxLength", "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "minItems", "maxItems", "pattern", "format"]);

function clean(node: unknown): unknown {
  if (Array.isArray(node)) return node.map(clean);
  if (node && typeof node === "object") {
    const out: Record<string, unknown> = {};
    for (const [k, v] of Object.entries(node)) if (!UNSUPPORTED.has(k)) out[k] = clean(v);
    return out;
  }
  return node;
}

export type ClaudeToolSpec = { name: string; description: string; strict: true; input_schema: Record<string, unknown> };

/** Claude tool definitions for the tools this employee may use (permission-checked list). */
export function claudeToolSpecs(allowed: string[]): ClaudeToolSpec[] {
  return INTERNAL_TOOLS.filter((t) => allowed.includes(t)).map((t) => ({
    name: t,
    description: TOOLS[t].requiresApproval ? `${TOOLS[t].description}. This does NOT run directly: it opens a CEO approval request.` : TOOLS[t].description,
    strict: true,
    input_schema: clean(z.toJSONSchema(TOOL_INPUTS[t])) as Record<string, unknown>,
  }));
}
