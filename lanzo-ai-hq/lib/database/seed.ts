/**
 * Initial data for a fresh HQ.
 *
 * - Departments, employees, office layout and settings are the REAL company configuration.
 * - Everything with `is_demo: true` (tasks, events, messages, deliverables, approvals,
 *   usage logs, memory) is SAMPLE DATA so the Phase 1 office has something to show.
 *   It is labelled "DEMO" everywhere in the UI and can be removed in Settings.
 * - Employee statuses seeded from demo tasks are marked `status_source: "demo"`.
 */
import { AGENT_DEFINITIONS } from "@/agents/registry";
import type { Video, Agent, AgentMessage, Approval, Deliverable, Department, HQSnapshot, Task, TaskEvent, UsageLog, AgentMemory, NotificationPrefs, PushSubscriptionRecord } from "./schema";

export type StoredState = Omit<HQSnapshot, "mode" | "worker_online" | "push_devices"> & { push_subscriptions: PushSubscriptionRecord[] };

export const DEFAULT_NOTIFICATION_PREFS: NotificationPrefs = {
  task_completed: true,
  approval_required: true,
  employee_error: true,
  manager_attention: true,
  spending: true,
  delivery_test: true,
  morning_brief: true,
};

/** Bring a stored state written by an older version up to the current shape. */
export function normalizeState(s: StoredState): StoredState {
  s.notifications ??= [];
  s.push_subscriptions ??= [];
  s.budget_reservations ??= [];
  s.agent_runs ??= [];
  s.videos ??= [];
  s.channel_stats ??= [];
  s.settings.brief_time ??= null;
  s.settings.timezone ??= "Asia/Manila";
  s.settings.brief_last_sent ??= null;
  s.settings.notification_prefs = { ...DEFAULT_NOTIFICATION_PREFS, ...(s.settings.notification_prefs ?? {}) };
  return s;
}

const ago = (now: number, minutes: number) => new Date(now - minutes * 60_000).toISOString();

export const DEPARTMENTS_SEED = (t: string): Department[] => [
  { id: "command", name: "Command Center", description: "Coordination, planning and CEO liaison.", color: "#38bdf8", zone: { x: 0, z: -9, w: 12, d: 7 }, is_demo: false, created_at: t },
  { id: "research", name: "Research & Intelligence", description: "Research, trends and performance analytics.", color: "#a78bfa", zone: { x: -13, z: 1, w: 11, d: 9 }, is_demo: false, created_at: t },
  { id: "creative", name: "Creative Studio", description: "Scripts, hooks and storytelling.", color: "#f472b6", zone: { x: 0, z: 1, w: 11, d: 9 }, is_demo: false, created_at: t },
  { id: "production", name: "Production Bay", description: "Production plans and asset management.", color: "#fbbf24", zone: { x: 13, z: 1, w: 11, d: 9 }, is_demo: false, created_at: t },
  { id: "quality", name: "Quality & Publishing", description: "Quality control and publishing preparation.", color: "#34d399", zone: { x: 0, z: 11, w: 22, d: 6 }, is_demo: false, created_at: t },
];

/** Default desk positions per agent id. */
export const DEFAULT_WORKSTATIONS: Record<string, { x: number; z: number; rot: number }> = {
  "agent-manager": { x: -3.5, z: -10, rot: 0 },
  "agent-researcher": { x: -15, z: 1, rot: 0 },
  "agent-analyst": { x: -11, z: 1, rot: 0 },
  "agent-scriptwriter": { x: 0, z: 1, rot: 0 },
  "agent-producer": { x: 13, z: 1, rot: 0 },
  "agent-quality_control": { x: -4, z: 11, rot: Math.PI },
  "agent-publishing": { x: 4, z: 11, rot: Math.PI },
};

export function buildSeed(nowMs = Date.now()): StoredState {
  const t = new Date(nowMs).toISOString();
  const departments = DEPARTMENTS_SEED(t);

  const agents: Agent[] = AGENT_DEFINITIONS.map((d) => ({
    id: `agent-${d.role}`,
    name: d.defaultName,
    role: d.role,
    title: d.title,
    department_id: d.departmentId,
    personality: d.personality,
    responsibilities: d.responsibilities,
    tools: d.tools,
    status: "idle",
    current_task_id: null,
    color: d.color,
    model_tier: d.modelTier,
    enabled: true,
    is_demo: false,
    created_at: t,
    updated_at: t,
  }));

  /* ---- DEMO project: "Motivational video about discipline" ---- */
  const base = { is_demo: true } as const;
  const task = (p: Partial<Task> & Pick<Task, "id" | "title" | "status">): Task => ({
    description: "",
    assigned_agent_id: null,
    delegated_via_manager: false,
    parent_task_id: null,
    priority: "normal",
    paused: false,
    dependencies: [],
    deadline: null,
    created_at: ago(nowMs, 180),
    started_at: null,
    completed_at: null,
    result: null,
    budget_usd: null,
    idempotency_key: p.id,
    ...base,
    ...p,
  });

  const tasks: Task[] = [
    task({ id: "demo-t1", title: "Motivational video about discipline", description: "DEMO PROJECT. CEO instruction: create a motivational short-form video about discipline.", assigned_agent_id: "agent-manager", delegated_via_manager: true, status: "in_progress", priority: "high", started_at: ago(nowMs, 175) }),
    task({ id: "demo-t2", title: "Research: why discipline beats motivation", parent_task_id: "demo-t1", assigned_agent_id: "agent-researcher", status: "completed", started_at: ago(nowMs, 170), completed_at: ago(nowMs, 140), result: "Research report submitted (see Deliverables)." }),
    task({ id: "demo-t3", title: "Script: 'Discipline is a decision'", parent_task_id: "demo-t1", assigned_agent_id: "agent-scriptwriter", status: "in_progress", dependencies: ["demo-t2"], started_at: ago(nowMs, 60), description: "Revise v1 using QC notes." }),
    task({ id: "demo-t4", title: "QC review of script", parent_task_id: "demo-t1", assigned_agent_id: "agent-quality_control", status: "waiting", dependencies: ["demo-t3"], started_at: ago(nowMs, 95), description: "Waiting for revised script v2." }),
    task({ id: "demo-t5", title: "Production plan", parent_task_id: "demo-t1", assigned_agent_id: "agent-producer", status: "pending", dependencies: ["demo-t4"] }),
    task({ id: "demo-t6", title: "Captions and publishing schedule", parent_task_id: "demo-t1", assigned_agent_id: "agent-publishing", status: "pending", dependencies: ["demo-t5"] }),
    task({ id: "demo-t7", title: "Weekly performance report", assigned_agent_id: "agent-analyst", status: "failed", started_at: ago(nowMs, 300), completed_at: ago(nowMs, 298), result: "No analytics integration connected: nothing to analyse.", created_at: ago(nowMs, 302) }),
  ];

  const ev = (id: string, task_id: string, agent_id: string | null, type: TaskEvent["type"], message: string, actor: string, min: number): TaskEvent => ({ id, task_id, agent_id, type, message, actor, created_at: ago(nowMs, min), ...base });
  const task_events: TaskEvent[] = [
    ev("demo-e1", "demo-t1", "agent-manager", "created", "CEO instruction received", "ceo", 180),
    ev("demo-e2", "demo-t1", "agent-manager", "log", "Split project into 5 sub-tasks", "agent-manager", 176),
    ev("demo-e3", "demo-t2", "agent-researcher", "handoff", "Assigned to Nova by Atlas", "agent-manager", 172),
    ev("demo-e4", "demo-t2", "agent-researcher", "tool_call", "web_search: 'discipline vs motivation habit research'", "agent-researcher", 165),
    ev("demo-e5", "demo-t2", "agent-researcher", "deliverable_submitted", "Research report v1 submitted", "agent-researcher", 140),
    ev("demo-e6", "demo-t3", "agent-scriptwriter", "deliverable_submitted", "Script v1 submitted for QC", "agent-scriptwriter", 100),
    ev("demo-e7", "demo-t4", "agent-quality_control", "review", "Script v1 rejected: hook too slow, one unsourced claim", "agent-quality_control", 92),
    ev("demo-e8", "demo-t3", "agent-scriptwriter", "status_changed", "Revision in progress (v2)", "agent-scriptwriter", 60),
    ev("demo-e9", "demo-t7", "agent-analyst", "error", "read_analytics: no analytics source connected", "agent-analyst", 298),
  ];

  const msg = (id: string, from: string, to: string, kind: AgentMessage["kind"], subject: string, body: string, task_id: string | null, min: number): AgentMessage => ({ id, from, to, kind, subject, body, task_id, created_at: ago(nowMs, min), read: true, ...base });
  const messages: AgentMessage[] = [
    msg("demo-m1", "ceo", "agent-manager", "instruction", "Discipline video", "Create a motivational video about discipline.", "demo-t1", 180),
    msg("demo-m2", "agent-manager", "agent-researcher", "handoff", "Research brief", "Find evidence for why discipline outlasts motivation. 5 sources minimum.", "demo-t2", 172),
    msg("demo-m3", "agent-researcher", "agent-scriptwriter", "deliverable", "Research report ready", "Report v1 attached. Strongest angle: habits remove the need for willpower.", "demo-t2", 140),
    msg("demo-m4", "agent-quality_control", "agent-scriptwriter", "feedback", "Script v1: revisions", "1) Hook must land in under 3 s. 2) Remove the '90% of people' claim or source it.", "demo-t4", 92),
    msg("demo-m5", "agent-analyst", "agent-manager", "problem_report", "No analytics source", "I cannot produce the weekly report: no analytics integration is connected.", "demo-t7", 297),
  ];

  const deliverables: Deliverable[] = [
    { id: "demo-d1", task_id: "demo-t2", agent_id: "agent-researcher", type: "research_report", title: "Discipline vs motivation: research report", version: 1, status: "approved", review_notes: null, created_at: ago(nowMs, 140), ...base,
      content: "DEMO DELIVERABLE (sample text, not produced by an AI worker)\n\nKey findings\n1. Motivation fluctuates; habits run on cues and routine.\n2. Implementation intentions ('when X, I will Y') improve follow-through.\n3. Environment design reduces the need for willpower.\n\nContent angles\n- 'Motivation is a visitor. Discipline lives here.'\n- Show the same morning twice: with and without a routine." },
    { id: "demo-d2", task_id: "demo-t3", agent_id: "agent-scriptwriter", type: "script", title: "Discipline is a decision (v1)", version: 1, status: "rejected", review_notes: "Hook too slow; unsourced statistic in line 4.", created_at: ago(nowMs, 100), ...base,
      content: "DEMO DELIVERABLE (sample text)\n\nHOOK: Most people wait to feel ready.\n1. You won't feel like it tomorrow either.\n2. Motivation is a visitor.\n3. Discipline lives here.\n4. 90% of people quit in the first week.\nCTA: Follow for daily discipline." },
  ];

  const approvals: Approval[] = [
    { id: "demo-a1", kind: "external_spend", title: "Increase research budget for trend tools", details: "DEMO REQUEST. Nova asks to use a paid trend-data API ($19/month). No such integration exists yet; approving this demo request records the decision only.", requested_by: "agent-researcher", task_id: null, payload: { amount_usd: 19 }, status: "pending", decision_note: null, created_at: ago(nowMs, 50), decided_at: null, ...base },
  ];

  const memory: AgentMemory[] = [
    { id: "demo-mem1", agent_id: "agent-scriptwriter", key: "hook-rule", content: "QC wants hooks that land in under 3 seconds.", importance: 0.9, created_at: ago(nowMs, 90), ...base },
  ];

  const u = (id: string, agent_id: string, task_id: string, model: string, i: number, o: number, cost: number, min: number): UsageLog => ({ id, agent_id, task_id, model, input_tokens: i, output_tokens: o, cache_read_tokens: 0, cost_usd: cost, verified: false, created_at: ago(nowMs, min), ...base });
  const usage: UsageLog[] = [
    u("demo-u1", "agent-manager", "demo-t1", "claude-opus-5-5", 4200, 900, 0.0348, 176),
    u("demo-u2", "agent-researcher", "demo-t2", "claude-sonnet-5-5", 21000, 3100, 0.073, 150),
    u("demo-u3", "agent-scriptwriter", "demo-t3", "claude-sonnet-5-5", 6400, 1800, 0.0308, 100),
    u("demo-u4", "agent-quality_control", "demo-t4", "claude-opus-5-5", 5200, 700, 0.0348, 92),
    u("demo-u5", "agent-scriptwriter", "demo-t3", "claude-sonnet-5-5", 7100, 600, 0.0202, 55),
  ];

  // Demo statuses that match the demo tasks.
  const demoStatus: Record<string, [Agent["status"], string | null]> = {
    "agent-manager": ["communicating", "demo-t1"],
    "agent-researcher": ["completed", "demo-t2"],
    "agent-scriptwriter": ["working", "demo-t3"],
    "agent-quality_control": ["waiting", "demo-t4"],
    "agent-analyst": ["error", "demo-t7"],
  };
  const agent_status_source: StoredState["agent_status_source"] = {};
  for (const a of agents) {
    const ds = demoStatus[a.id];
    if (ds) {
      a.status = ds[0];
      a.current_task_id = ds[1];
      agent_status_source[a.id] = "demo";
    } else agent_status_source[a.id] = "system";
  }

  return {
    departments,
    agents,
    tasks,
    task_events,
    messages,
    deliverables,
    approvals,
    memory,
    usage,
    office: { workstations: { ...DEFAULT_WORKSTATIONS }, updated_at: t },
    settings: {
      company_name: "LANZO AI HQ",
      daily_limit_usd: 5,
      monthly_limit_usd: 50,
      per_task_limit_usd: 1,
      alert_threshold: 0.8,
      spending_suspended: false,
      require_approval_for_publish: true,
      graphics_quality: "high",
      notification_prefs: { ...DEFAULT_NOTIFICATION_PREFS },
      brief_time: null,
      timezone: "Asia/Manila",
      brief_last_sent: null,
      updated_at: t,
    },
    worker_last_seen: null,
    agent_status_source,
    // Notifications are never seeded: each one must come from a real event.
    notifications: [],
    push_subscriptions: [],
    budget_reservations: [],
    agent_runs: [],
    videos: demoVideos(nowMs),
    // Channel numbers are never seeded: only real readings the CEO enters.
    channel_stats: [],
  };
}

/** Sample videos for the library and calendar (labelled DEMO, removed by "clear demo data"). */
function demoVideos(nowMs: number): Video[] {
  const t = new Date(nowMs).toISOString();
  const day = (offset: number) => localDay(new Date(nowMs + offset * 86_400_000), "Asia/Manila");
  const v = (id: string, number: number, title: string, status: Video["status"], scheduled: number | null, posted = false): Video => ({
    id: `video-demo-${id}`,
    number,
    title,
    status,
    platform: "both",
    scheduled_for: scheduled === null ? null : day(scheduled),
    posted_at: posted ? new Date(nowMs - 2 * 86_400_000).toISOString() : null,
    url: null,
    thumbnail: null,
    notes: "",
    task_id: null,
    created_at: t,
    updated_at: t,
    is_demo: true,
  });
  return [
    v("1", 329, "Why discipline beats motivation", "posted", -2, true),
    v("2", 330, "The 5 a.m. myth", "ready", 0),
    v("3", 331, "You will miss this life", "editing", 2),
    v("4", 332, "Stop waiting to feel ready", "scripting", 4),
    v("5", 333, "What nobody tells you about your 20s", "idea", null),
  ];
}

/** Local calendar date (YYYY-MM-DD) of an instant in a time zone. */
export function localDay(d: Date, timeZone: string): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone, year: "numeric", month: "2-digit", day: "2-digit" }).format(d);
}
