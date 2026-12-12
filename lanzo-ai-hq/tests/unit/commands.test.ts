import { describe, expect, it, vi } from "vitest";
vi.mock("server-only", () => ({}));
import { buildSeed } from "@/lib/database/seed";
import { HQSnapshot } from "@/lib/database/schema";
import { toSnapshot } from "@/lib/database/store";
import { createTask, taskAction, decideApproval, updateAgent, clearDemoData, createAgent, CommandError } from "@/backend/orchestration/commands";
import { CreateTaskInput } from "@/backend/validation/inputs";

const input = (o: object = {}) => CreateTaskInput.parse({ title: "Test", idempotency_key: "key-12345678", assigned_agent_id: "agent-researcher", ...o });

describe("commands", () => {
  it("seed is valid against the schema", () => {
    expect(() => HQSnapshot.parse(toSnapshot(buildSeed()))).not.toThrow();
  });
  it("creates and queues a task, never starts it", () => {
    const s = buildSeed();
    const { task } = createTask(s, input());
    expect(task.status).toBe("queued");
    expect(s.agents.find((a) => a.id === "agent-researcher")!.current_task_id).not.toBe(task.id);
    expect(s.messages.some((m) => m.task_id === task.id && m.kind === "instruction")).toBe(true);
  });
  it("prevents duplicate tasks with the same idempotency key", () => {
    const s = buildSeed();
    const a = createTask(s, input());
    const b = createTask(s, input());
    expect(b.duplicate).toBe(true);
    expect(b.task.id).toBe(a.task.id);
  });
  it("keeps tasks with unmet dependencies pending", () => {
    const s = buildSeed();
    const { task } = createTask(s, input({ dependencies: ["demo-t5"] }));
    expect(task.status).toBe("pending");
  });
  it("delegates via the manager", () => {
    const s = buildSeed();
    const { task } = createTask(s, input({ assigned_agent_id: null, delegate_via_manager: true }));
    expect(task.assigned_agent_id).toBe("agent-manager");
  });
  it("pauses, resumes and cancels", () => {
    const s = buildSeed();
    const { task } = createTask(s, input());
    taskAction(s, task.id, { action: "pause" });
    expect(task.paused).toBe(true);
    taskAction(s, task.id, { action: "resume" });
    expect(task.paused).toBe(false);
    taskAction(s, task.id, { action: "cancel" });
    expect(task.status).toBe("cancelled");
    expect(() => taskAction(s, task.id, { action: "cancel" })).toThrow(CommandError);
  });
  it("routes permission widening through approval", () => {
    const s = buildSeed();
    const { approval } = updateAgent(s, "agent-researcher", { tools: ["web_search", "save_research", "send_message", "save_memory"] });
    expect(approval).toBeNull(); // narrowing applies directly
    const r = updateAgent(s, "agent-researcher", { tools: ["web_search", "web_fetch", "save_research", "send_message", "save_memory"] });
    expect(r.approval?.kind).toBe("permission_change");
    expect(s.agents.find((a) => a.id === "agent-researcher")!.tools).not.toContain("web_fetch");
    decideApproval(s, r.approval!.id, { decision: "approved" });
    expect(s.agents.find((a) => a.id === "agent-researcher")!.tools).toContain("web_fetch");
    expect(() => decideApproval(s, r.approval!.id, { decision: "rejected" })).toThrow();
  });
  it("refuses tools outside the role ceiling", () => {
    const s = buildSeed();
    expect(() => updateAgent(s, "agent-scriptwriter", { tools: ["publish_external"] })).toThrow(CommandError);
  });
  it("clears demo data and resets demo statuses", () => {
    const s = buildSeed();
    createTask(s, input());
    clearDemoData(s);
    expect(s.tasks.every((t) => !t.is_demo)).toBe(true);
    expect(s.tasks.length).toBe(1);
    expect(s.agents.every((a) => a.status === "idle")).toBe(true);
  });
  it("adds employees with a desk", () => {
    const s = buildSeed();
    const a = createAgent(s, { name: "Iris", title: "Editor", department_id: "creative", personality: "", responsibilities: [], color: "#ffffff" });
    expect(s.office.workstations[a.id]).toBeDefined();
    expect(a.tools).toEqual(["send_message", "save_memory"]);
  });
});
