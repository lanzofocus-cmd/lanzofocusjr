/**
 * Task state machine. Every status change in the system goes through `transition()`,
 * so an invalid jump (e.g. cancelled -> completed) is impossible from any caller:
 * API route, worker, or agent tool.
 */
import type { TaskStatus } from "@/lib/database/schema";

/** Allowed next statuses for each status. */
export const TRANSITIONS: Record<TaskStatus, TaskStatus[]> = {
  pending: ["queued", "cancelled"],
  queued: ["in_progress", "cancelled", "pending"],
  in_progress: ["waiting", "under_review", "completed", "failed", "cancelled"],
  waiting: ["in_progress", "queued", "cancelled", "failed"],
  under_review: ["approved", "rejected", "cancelled"],
  rejected: ["queued", "in_progress", "cancelled"],
  approved: ["completed"],
  completed: [],
  failed: ["queued"], // retry
  cancelled: [],
};

/** Completed and cancelled tasks can never change again. */
export function isTerminal(s: TaskStatus): boolean {
  return TRANSITIONS[s].length === 0;
}

export function canTransition(from: TaskStatus, to: TaskStatus): boolean {
  return TRANSITIONS[from].includes(to);
}

export class InvalidTransitionError extends Error {
  constructor(public from: TaskStatus, public to: TaskStatus) {
    super(`Task cannot move from "${from}" to "${to}"`);
  }
}

export function transition(from: TaskStatus, to: TaskStatus): TaskStatus {
  if (!canTransition(from, to)) throw new InvalidTransitionError(from, to);
  return to;
}

/** Statuses where pausing makes sense (work not yet finished or not yet started). */
export function canPause(s: TaskStatus): boolean {
  return s === "pending" || s === "queued" || s === "in_progress" || s === "waiting";
}

export function canCancel(s: TaskStatus): boolean {
  return TRANSITIONS[s].includes("cancelled");
}

/** Dependencies must all be completed/approved before a task may start. */
export function dependenciesMet(deps: string[], statusOf: (id: string) => TaskStatus | undefined): boolean {
  return deps.every((d) => {
    const s = statusOf(d);
    return s === "completed" || s === "approved";
  });
}
