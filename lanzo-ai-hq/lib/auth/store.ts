/**
 * Credential and session storage for the CEO account. SERVER ONLY.
 *
 * Local mode keeps this in its own file (default `.data/auth.json`, mode 0600), separate from
 * company data so it can never be sent to a browser with a snapshot. Writes are atomic and
 * serialised; the file is re-read on every access so the server-side reset command
 * (scripts/auth-reset.mjs) takes effect immediately. With Supabase (Phase 2) the password and
 * sessions move to Supabase Auth; see docs/security.md.
 */
import "server-only";
import { promises as fs } from "node:fs";
import path from "node:path";
import { getPool } from "@/lib/database/pg";

export type Session = {
  id: string;
  token_hash: string;
  stage: "full" | "password_change";
  remember: boolean;
  created_at: string;
  last_seen_at: string;
  expires_at: string;
  user_agent: string;
  ip: string;
};

export type Throttle = { failures: number; locked_until: string | null; lock_count: number; last_failure_at: string | null };

export type AuthState = {
  version: 1;
  password_hash: string | null;
  password_changed_at: string | null;
  /** True once the bootstrap credential has been used to set a real password. It can never be used again. */
  bootstrap_consumed: boolean;
  sessions: Session[];
  recovery_codes: { hash: string; used_at: string | null }[];
  throttle: Record<string, Throttle>;
  /** All failures across every source, for distributed attempts. */
  global: { window_start: string; failures: number; locked_until: string | null };
};

export const emptyAuthState = (): AuthState => ({
  version: 1,
  password_hash: null,
  password_changed_at: null,
  bootstrap_consumed: false,
  sessions: [],
  recovery_codes: [],
  throttle: {},
  global: { window_start: new Date(0).toISOString(), failures: 0, locked_until: null },
});

/** Where sign-in state lives: a 0600 file locally, a server-only table on Postgres. */
export interface AuthStoreLike {
  read(): Promise<AuthState>;
  /** The callback may be async (password hashing). Throwing aborts without writing. */
  mutate<T>(fn: (s: AuthState) => T | Promise<T>): Promise<T>;
}

export class AuthStore implements AuthStoreLike {
  private lock: Promise<unknown> = Promise.resolve();
  constructor(readonly file: string) {}

  private async load(): Promise<AuthState> {
    try {
      return { ...emptyAuthState(), ...(JSON.parse(await fs.readFile(this.file, "utf8")) as AuthState) };
    } catch (e) {
      if ((e as NodeJS.ErrnoException).code === "ENOENT") return emptyAuthState();
      throw e;
    }
  }

  private async write(s: AuthState) {
    await fs.mkdir(path.dirname(this.file), { recursive: true });
    const tmp = `${this.file}.${process.pid}.${Date.now()}.tmp`;
    await fs.writeFile(tmp, JSON.stringify(s), { mode: 0o600 });
    await fs.rename(tmp, this.file);
  }

  private exclusive<T>(fn: () => Promise<T>): Promise<T> {
    const run = this.lock.then(fn, fn);
    this.lock = run.catch(() => undefined);
    return run;
  }

  read(): Promise<AuthState> {
    return this.exclusive(() => this.load());
  }

  /** The callback may be async (password hashing). Throwing aborts without writing. */
  mutate<T>(fn: (s: AuthState) => T | Promise<T>): Promise<T> {
    return this.exclusive(async () => {
      const s = await this.load();
      const out = await fn(s);
      await this.write(s);
      return out;
    });
  }
}

/**
 * Postgres-backed sign-in state (table public.hq_auth_state: RLS on, no policies, no browser
 * privileges). Row lock per mutation, so several app servers share lockouts and sessions safely.
 */
export class PgAuthStore implements AuthStoreLike {
  constructor(private pool: import("pg").Pool) {}

  async read(): Promise<AuthState> {
    const r = await this.pool.query("select state from public.hq_auth_state where id = 1");
    return { ...emptyAuthState(), ...((r.rows[0]?.state as AuthState | undefined) ?? {}) };
  }

  async mutate<T>(fn: (s: AuthState) => T | Promise<T>): Promise<T> {
    const c = await this.pool.connect();
    try {
      await c.query("begin");
      await c.query("insert into public.hq_auth_state (id, state) values (1, $1) on conflict (id) do nothing", [JSON.stringify(emptyAuthState())]);
      const r = await c.query("select state from public.hq_auth_state where id = 1 for update");
      const s: AuthState = { ...emptyAuthState(), ...(r.rows[0].state as AuthState) };
      const out = await fn(s);
      await c.query("update public.hq_auth_state set state = $1, updated_at = now() where id = 1", [JSON.stringify(s)]);
      await c.query("commit");
      return out;
    } catch (e) {
      await c.query("rollback").catch(() => {});
      throw e;
    } finally {
      c.release();
    }
  }
}

const g = globalThis as unknown as { __hqAuthStores?: Map<string, AuthStoreLike> };

/**
 * One store per process (shared by proxy and route handlers, which can be separate bundles).
 * HQ_STORE=supabase keeps sign-in state in the database; otherwise in a local 0600 file.
 */
export function getAuthStore(file = process.env.HQ_AUTH_FILE || path.join(process.cwd(), ".data", "auth.json")): AuthStoreLike {
  g.__hqAuthStores ??= new Map();
  const key = process.env.HQ_STORE === "supabase" ? "pg" : file;
  let s = g.__hqAuthStores.get(key);
  if (!s) {
    if (key === "pg") {
      s = new PgAuthStore(getPool());
    } else s = new AuthStore(file);
    g.__hqAuthStores.set(key, s);
  }
  return s;
}
