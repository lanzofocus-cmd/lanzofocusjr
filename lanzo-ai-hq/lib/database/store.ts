/**
 * Persistence layer.
 *
 * Phase 1 uses a local JSON file store (default `.data/hq.json`) so the app runs with zero
 * credentials. Writes are serialised through an in-process lock and written atomically
 * (temp file + rename) so a crash can never leave half-written state.
 *
 * Phase 2 swaps this for Supabase (see lib/supabase and supabase/migrations) behind the same
 * `HQStore` interface; route handlers and commands do not change.
 *
 * SERVER ONLY.
 */
import "server-only";
import { promises as fs } from "node:fs";
import path from "node:path";
import { buildSeed, normalizeState, type StoredState } from "./seed";
import { applyDrafts, deriveNotifications, fingerprint } from "@/backend/notifications/engine";
import type { Notification } from "./schema";
import { sendBriefIfDue } from "@/backend/content/commands";
import type { HQSnapshot } from "./schema";
import { assertNoSecretsInPublicEnv, selectedStore } from "@/lib/supabase/config";
import { PgStore } from "./pg-store";
import { getPool } from "./pg";

export interface HQStore {
  read(): Promise<StoredState>;
  /** Apply a mutation atomically. The callback may throw to abort without writing. */
  mutate<T>(fn: (s: StoredState) => T): Promise<T>;
  reset(): Promise<void>;
}

const WORKER_FRESH_MS = 60_000;

class FileStore implements HQStore {
  private lock: Promise<unknown> = Promise.resolve();
  private cache: StoredState | null = null;
  constructor(private file: string) {}

  private async load(): Promise<StoredState> {
    if (this.cache) return this.cache;
    try {
      this.cache = normalizeState(JSON.parse(await fs.readFile(this.file, "utf8")) as StoredState);
    } catch (e: unknown) {
      if ((e as NodeJS.ErrnoException).code !== "ENOENT") throw e;
      this.cache = buildSeed();
      await this.write(this.cache);
    }
    return this.cache;
  }

  private async write(s: StoredState) {
    await fs.mkdir(path.dirname(this.file), { recursive: true });
    const tmp = `${this.file}.${process.pid}.${Date.now()}.tmp`;
    await fs.writeFile(tmp, JSON.stringify(s, null, 1));
    await fs.rename(tmp, this.file);
  }

  private exclusive<T>(fn: () => Promise<T>): Promise<T> {
    const run = this.lock.then(fn, fn);
    this.lock = run.catch(() => undefined);
    return run;
  }

  read() {
    return this.exclusive(async () => structuredClone(await this.load()));
  }

  mutate<T>(fn: (s: StoredState) => T): Promise<T> {
    return this.exclusive(async () => {
      const draft = structuredClone(await this.load());
      const out = fn(draft); // throws -> nothing written
      await this.write(draft);
      this.cache = draft;
      return out;
    });
  }

  reset() {
    return this.exclusive(async () => {
      this.cache = buildSeed();
      await this.write(this.cache);
    });
  }
}

/**
 * Wraps a store so that every write is checked for notification-worthy events
 * (backend/notifications/engine.ts) inside the same atomic write, and new notifications are
 * delivered by push after the write is saved.
 */
class NotifyingStore implements HQStore {
  constructor(private inner: HQStore, private onCreated: (store: HQStore, created: Notification[]) => Promise<void>) {}
  read() {
    return this.inner.read();
  }
  reset() {
    return this.inner.reset();
  }
  async mutate<T>(fn: (s: StoredState) => T): Promise<T> {
    const { out, created } = await this.inner.mutate((s) => {
      const before = fingerprint(s);
      const existing = new Set(s.notifications.map((n) => n.id));
      const out = fn(s);
      applyDrafts(s, [...deriveNotifications(before, s), ...sendBriefIfDue(s)]);
      return { out, created: s.notifications.filter((n) => !existing.has(n.id)) };
    });
    if (created.length) {
      try {
        await this.onCreated(this.inner, created);
      } catch (e) {
        console.error("[notifications] delivery failed", e); // never fail the user's action
      }
    }
    return out;
  }
}

const g = globalThis as unknown as { __hqStore?: HQStore };

export function getStore(): HQStore {
  assertNoSecretsInPublicEnv();
  if (!g.__hqStore) {
    // Explicit choice only: credentials in the environment never switch stores by themselves.
    const inner: HQStore =
      selectedStore() === "supabase" ? new PgStore(getPool()) : new FileStore(process.env.HQ_DATA_FILE || path.join(process.cwd(), ".data", "hq.json"));
    g.__hqStore = new NotifyingStore(inner, async (store, created) => (await import("@/backend/notifications/dispatcher")).deliver(store, created));
  }
  return g.__hqStore;
}

export const SNAPSHOT_READ_HISTORY = 200;

/** The browser-facing view. Push subscription endpoints and keys are NOT included. */
export function toSnapshot(s: StoredState): HQSnapshot {
  const last = s.worker_last_seen ? Date.parse(s.worker_last_seen) : 0;
  const { push_subscriptions, notifications, ...rest } = s;
  // Newest first. Every unread notification is included (so counts are exact) plus the latest read history.
  const sorted = [...notifications].sort((a, b) => b.created_at.localeCompare(a.created_at));
  let readKept = 0;
  const visible = sorted.filter((n) => !n.read_at || readKept++ < SNAPSHOT_READ_HISTORY);
  return {
    ...rest,
    notifications: visible,
    push_devices: push_subscriptions.map((p) => ({ id: p.id, device_label: p.device_label, created_at: p.created_at, last_success_at: p.last_success_at })),
    mode: selectedStore() === "supabase" ? "supabase" : "demo",
    worker_online: Date.now() - last < WORKER_FRESH_MS,
  };
}

/** For tests: a store backed by a Postgres pool. */
export function createPgStore(pool: import("pg").Pool, onCreated?: (store: HQStore, created: Notification[]) => Promise<void>): HQStore {
  return new NotifyingStore(new PgStore(pool), onCreated ?? (async () => {}));
}

/** For tests: a store backed by a specific file. */
export function createFileStore(file: string, onCreated?: (store: HQStore, created: Notification[]) => Promise<void>): HQStore {
  return new NotifyingStore(new FileStore(file), onCreated ?? (async () => {}));
}
