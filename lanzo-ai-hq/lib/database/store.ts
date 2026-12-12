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
import { buildSeed, type StoredState } from "./seed";
import type { HQSnapshot } from "./schema";
import { assertNoSecretsInPublicEnv, selectedStore } from "@/lib/supabase/config";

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
      this.cache = JSON.parse(await fs.readFile(this.file, "utf8")) as StoredState;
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

const g = globalThis as unknown as { __hqStore?: HQStore };

export function getStore(): HQStore {
  assertNoSecretsInPublicEnv();
  if (selectedStore() === "supabase") {
    // Requested explicitly but not built yet (Phase 2). Fail loudly rather than silently using local data.
    throw new Error("HQ_STORE=supabase is set, but the Supabase store ships in Phase 2. Remove HQ_STORE to use the local store.");
  }
  if (!g.__hqStore) g.__hqStore = new FileStore(process.env.HQ_DATA_FILE || path.join(process.cwd(), ".data", "hq.json"));
  return g.__hqStore;
}

export function toSnapshot(s: StoredState): HQSnapshot {
  const last = s.worker_last_seen ? Date.parse(s.worker_last_seen) : 0;
  return { ...s, mode: "demo", worker_online: Date.now() - last < WORKER_FRESH_MS };
}

/** For tests: a store backed by a specific file. */
export function createFileStore(file: string): HQStore {
  return new FileStore(file);
}
