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

export class AuthStore {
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

const g = globalThis as unknown as { __hqAuthStores?: Map<string, AuthStore> };

/** One store per file per process (shared by proxy and route handlers, which can be separate bundles). */
export function getAuthStore(file = process.env.HQ_AUTH_FILE || path.join(process.cwd(), ".data", "auth.json")): AuthStore {
  g.__hqAuthStores ??= new Map();
  let s = g.__hqAuthStores.get(file);
  if (!s) g.__hqAuthStores.set(file, (s = new AuthStore(file)));
  return s;
}
