import { describe, expect, it } from "vitest";
import { canTransition, transition, isTerminal, canPause, canCancel, dependenciesMet, TRANSITIONS } from "@/backend/execution/task-state";
import { TASK_STATUSES } from "@/lib/database/schema";

describe("task state machine", () => {
  it("covers every status", () => {
    expect(Object.keys(TRANSITIONS).sort()).toEqual([...TASK_STATUSES].sort());
  });
  it("allows the normal lifecycle", () => {
    let s = transition("pending", "queued");
    s = transition(s, "in_progress");
    s = transition(s, "under_review");
    s = transition(s, "approved");
    expect(transition(s, "completed")).toBe("completed");
  });
  it("rejects invalid jumps", () => {
    expect(canTransition("cancelled", "completed")).toBe(false);
    expect(canTransition("pending", "completed")).toBe(false);
    expect(() => transition("completed", "queued")).toThrow();
  });
  it("knows terminal, pausable and cancellable states", () => {
    expect(isTerminal("completed")).toBe(true);
    expect(isTerminal("cancelled")).toBe(true);
    expect(isTerminal("failed")).toBe(false);
    expect(canPause("in_progress")).toBe(true);
    expect(canPause("completed")).toBe(false);
    expect(canCancel("queued")).toBe(true);
    expect(canCancel("completed")).toBe(false);
  });
  it("checks dependencies", () => {
    const st: Record<string, "completed" | "queued"> = { a: "completed", b: "queued" };
    expect(dependenciesMet(["a"], (id) => st[id])).toBe(true);
    expect(dependenciesMet(["a", "b"], (id) => st[id])).toBe(false);
  });
});
