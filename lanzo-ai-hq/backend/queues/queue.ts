/**
 * Job queue contract (Phase 2). Implementation: Supabase Queues (pgmq) + the
 * `claim_next_task` SQL function, which leases a task atomically (FOR UPDATE SKIP LOCKED)
 * so two workers can never execute the same task. Leases expire, so a crashed worker's
 * task becomes claimable again; `attempts` caps retries.
 */
import type { Task } from "@/lib/database/schema";

export interface TaskQueue {
  /** Atomically claim the next runnable task (queued, not paused, deps met) or null. */
  claim(workerId: string, leaseSeconds: number): Promise<Task | null>;
  /** Extend the lease while a long task is still running. */
  heartbeat(taskId: string, workerId: string, leaseSeconds: number): Promise<void>;
  /** Release the lease after the task reaches a stable state. */
  release(taskId: string, workerId: string): Promise<void>;
}
