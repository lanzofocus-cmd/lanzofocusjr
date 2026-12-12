/**
 * CEO authentication: sign-in with lockout, sessions, the one-time bootstrap credential,
 * password changes and recovery codes. SERVER ONLY. Every protected API route and the
 * proxy call `validateSession`; nothing here trusts the browser.
 */
import "server-only";
import { randomUUID } from "node:crypto";
import { getAuthStore, type AuthState, type AuthStoreLike as AuthStore, type Session, type Throttle } from "./store";
import { dummyVerify, hashPassword, newRecoveryCode, newToken, normalizeRecoveryCode, passwordProblem, secretEquals, sha256, verifyPassword } from "./password";

export const AUTH_POLICY = {
  maxFailuresBeforeLock: 5,
  baseLockMs: 15 * 60_000,
  maxLockMs: 24 * 60 * 60_000,
  /** A source's escalation level is forgotten after a day without failures. */
  lockCountDecayMs: 24 * 60 * 60_000,
  globalWindowMs: 60 * 60_000,
  globalMaxFailures: 30,
  globalLockMs: 60 * 60_000,
  rememberMs: 30 * 24 * 60 * 60_000,
  sessionMs: 12 * 60 * 60_000,
  passwordChangeStageMs: 15 * 60_000,
  touchEveryMs: 5 * 60_000,
  maxSessions: 20,
  recoveryCodeCount: 10,
} as const;

export type Ctx = { ip: string; userAgent: string; now?: Date; store?: AuthStore; bootstrap?: string | null };

export class AuthError extends Error {
  constructor(message: string, readonly status: number, readonly retryAfterSec?: number) {
    super(message);
  }
}

const bootstrapSecret = (ctx: Ctx) => (ctx.bootstrap !== undefined ? ctx.bootstrap : process.env.HQ_BOOTSTRAP_PASSWORD || null);
const storeOf = (ctx: { store?: AuthStore }) => ctx.store ?? getAuthStore();
const iso = (d: Date) => d.toISOString();

/** Whether sign-in is possible at all (a password exists, or the one-time setup credential is configured). */
export async function authStatus(ctx: Pick<Ctx, "store" | "bootstrap"> = {}) {
  const s = await storeOf(ctx).read();
  return {
    passwordSet: !!s.password_hash,
    bootstrapAvailable: !s.password_hash && !s.bootstrap_consumed && !!bootstrapSecret(ctx as Ctx),
    recoveryCodesRemaining: s.recovery_codes.filter((c) => !c.used_at).length,
  };
}

/* ---------------- throttling ---------------- */

function lockedFor(s: AuthState, key: string, now: Date): number {
  const until = Math.max(Date.parse(s.throttle[key]?.locked_until ?? "") || 0, Date.parse(s.global.locked_until ?? "") || 0);
  return Math.max(0, until - now.getTime());
}

function recordFailure(s: AuthState, key: string, now: Date) {
  const t: Throttle = s.throttle[key] ?? { failures: 0, locked_until: null, lock_count: 0, last_failure_at: null };
  if (t.last_failure_at && now.getTime() - Date.parse(t.last_failure_at) > AUTH_POLICY.lockCountDecayMs) t.lock_count = 0;
  t.failures += 1;
  t.last_failure_at = iso(now);
  if (t.failures >= AUTH_POLICY.maxFailuresBeforeLock) {
    const ms = Math.min(AUTH_POLICY.baseLockMs * 2 ** t.lock_count, AUTH_POLICY.maxLockMs);
    t.locked_until = iso(new Date(now.getTime() + ms));
    t.lock_count += 1;
    t.failures = 0;
  }
  s.throttle[key] = t;

  if (now.getTime() - Date.parse(s.global.window_start) > AUTH_POLICY.globalWindowMs) s.global = { window_start: iso(now), failures: 0, locked_until: s.global.locked_until };
  s.global.failures += 1;
  if (s.global.failures >= AUTH_POLICY.globalMaxFailures) {
    s.global.locked_until = iso(new Date(now.getTime() + AUTH_POLICY.globalLockMs));
    s.global.failures = 0;
    s.global.window_start = iso(now);
  }
  // Keep the throttle table small.
  const keys = Object.keys(s.throttle);
  if (keys.length > 500) for (const k of keys.sort((a, b) => (s.throttle[a].last_failure_at ?? "").localeCompare(s.throttle[b].last_failure_at ?? "")).slice(0, keys.length - 500)) delete s.throttle[k];
}

function clearFailures(s: AuthState, key: string) {
  const t = s.throttle[key];
  if (t) {
    t.failures = 0;
    t.locked_until = null;
  }
}

const tooMany = (ms: number) => new AuthError("Too many attempts. Try again later.", 429, Math.ceil(ms / 1000));

/* ---------------- sessions ---------------- */

function pruneSessions(s: AuthState, now: Date) {
  s.sessions = s.sessions.filter((x) => Date.parse(x.expires_at) > now.getTime());
  if (s.sessions.length > AUTH_POLICY.maxSessions) s.sessions = s.sessions.sort((a, b) => b.last_seen_at.localeCompare(a.last_seen_at)).slice(0, AUTH_POLICY.maxSessions);
}

function createSession(s: AuthState, stage: Session["stage"], remember: boolean, ctx: Ctx, now: Date) {
  const token = newToken();
  const ms = stage === "password_change" ? AUTH_POLICY.passwordChangeStageMs : remember ? AUTH_POLICY.rememberMs : AUTH_POLICY.sessionMs;
  const session: Session = {
    id: randomUUID(),
    token_hash: sha256(token),
    stage,
    remember: stage === "full" && remember,
    created_at: iso(now),
    last_seen_at: iso(now),
    expires_at: iso(new Date(now.getTime() + ms)),
    user_agent: ctx.userAgent.slice(0, 160),
    ip: ctx.ip.slice(0, 64),
  };
  pruneSessions(s, now);
  s.sessions.push(session);
  return { token, session };
}

export type SessionInfo = Pick<Session, "id" | "stage" | "remember" | "expires_at" | "created_at">;

/** Validate a session token. Read-only except an occasional last-seen update. */
export async function validateSession(token: string | null | undefined, ctx: { now?: Date; store?: AuthStore } = {}): Promise<SessionInfo | null> {
  if (!token || token.length > 200) return null;
  const now = ctx.now ?? new Date();
  const store = storeOf(ctx);
  const hash = sha256(token);
  const s = await store.read();
  const found = s.sessions.find((x) => x.token_hash === hash);
  if (!found || Date.parse(found.expires_at) <= now.getTime()) return null;
  if (found.stage === "full" && !s.password_hash) return null; // password was reset on the server
  if (now.getTime() - Date.parse(found.last_seen_at) > AUTH_POLICY.touchEveryMs) {
    await store.mutate((st) => {
      const x = st.sessions.find((y) => y.id === found.id);
      if (x) x.last_seen_at = iso(now);
    });
  }
  return { id: found.id, stage: found.stage, remember: found.remember, expires_at: found.expires_at, created_at: found.created_at };
}

/* ---------------- sign-in ---------------- */

export type LoginResult = { token: string; session: SessionInfo };

export async function login(password: string, remember: boolean, ctx: Ctx): Promise<LoginResult> {
  const now = ctx.now ?? new Date();
  const key = `ip:${ctx.ip}`;
  const store = storeOf(ctx);
  // Fail fast while locked, without spending CPU on hashing.
  const pre = await store.read();
  const wait = lockedFor(pre, key, now);
  if (wait > 0) throw tooMany(wait);

  let stage: Session["stage"] | null = null;
  if (pre.password_hash) {
    if (await verifyPassword(password, pre.password_hash)) stage = "full";
  } else {
    const boot = bootstrapSecret(ctx);
    await dummyVerify(password); // same cost whichever path runs
    if (!pre.bootstrap_consumed && boot && secretEquals(password, boot)) stage = "password_change";
    if (!boot && !pre.bootstrap_consumed) console.warn("[auth] No password is set and HQ_BOOTSTRAP_PASSWORD is not configured: sign-in is impossible until it is set (see docs/security.md).");
  }

  // Errors are returned from the write, not thrown in it: a throw would discard the recorded failure.
  const r = await store.mutate((s): LoginResult | AuthError => {
    const again = lockedFor(s, key, now); // another request may have locked it meanwhile
    if (again > 0) return tooMany(again);
    if (!stage) {
      recordFailure(s, key, now);
      return new AuthError("Incorrect password.", 401);
    }
    clearFailures(s, key);
    const { token, session } = createSession(s, stage, remember, ctx, now);
    return { token, session: { id: session.id, stage, remember: session.remember, expires_at: session.expires_at, created_at: session.created_at } };
  });
  if (r instanceof AuthError) throw r;
  return r;
}

/** Step-up check (e.g. raising spending limits). Failures count towards the lockout. */
export async function confirmPassword(password: string, ctx: Ctx): Promise<boolean> {
  const now = ctx.now ?? new Date();
  const key = `ip:${ctx.ip}`;
  const store = storeOf(ctx);
  const s = await store.read();
  const wait = lockedFor(s, key, now);
  if (wait > 0) throw tooMany(wait);
  const okPw = !!s.password_hash && (await verifyPassword(password, s.password_hash));
  if (!okPw) await store.mutate((st) => recordFailure(st, key, now));
  return okPw;
}

/* ---------------- password changes ---------------- */

async function issueRecoveryCodes(s: AuthState) {
  const codes = Array.from({ length: AUTH_POLICY.recoveryCodeCount }, newRecoveryCode);
  s.recovery_codes = codes.map((c) => ({ hash: sha256(normalizeRecoveryCode(c)), used_at: null }));
  return codes;
}

/**
 * Set a new password from a signed-in session. From the setup stage (after the bootstrap
 * credential) no current password is asked again; otherwise it is required. All other
 * sessions are revoked and the caller gets a fresh session token.
 */
export async function changePassword(sessionToken: string, input: { current_password?: string; new_password: string; remember?: boolean }, ctx: Ctx) {
  const now = ctx.now ?? new Date();
  const store = storeOf(ctx);
  const current = await validateSession(sessionToken, { now, store });
  if (!current) throw new AuthError("Not signed in.", 401);
  const pre = await store.read();
  if (current.stage === "full") {
    if (!input.current_password || !(await confirmPassword(input.current_password, ctx))) throw new AuthError("Current password is incorrect.", 403);
  }
  const forbidden = [bootstrapSecret(ctx) ?? "", input.current_password ?? ""];
  const problem = passwordProblem(input.new_password, forbidden);
  if (problem) throw new AuthError(problem, 422);
  if (pre.password_hash && (await verifyPassword(input.new_password, pre.password_hash))) throw new AuthError("Choose a password you have not used for this account.", 422);
  const hash = await hashPassword(input.new_password);

  return store.mutate(async (s) => {
    s.password_hash = hash;
    s.password_changed_at = iso(now);
    s.bootstrap_consumed = true;
    s.sessions = []; // sign out everywhere, including the setup session
    const codes = await issueRecoveryCodes(s);
    const { token, session } = createSession(s, "full", input.remember ?? current.remember, ctx, now);
    return { token, session: { id: session.id, stage: session.stage, remember: session.remember, expires_at: session.expires_at, created_at: session.created_at }, recovery_codes: codes };
  });
}

/** Reset the password with a single-use recovery code (shown once when the password was set). */
export async function recoverWithCode(code: string, newPassword: string, ctx: Ctx) {
  const now = ctx.now ?? new Date();
  const key = `ip:${ctx.ip}`;
  const store = storeOf(ctx);
  const pre = await store.read();
  const wait = lockedFor(pre, key, now);
  if (wait > 0) throw tooMany(wait);
  const problem = passwordProblem(newPassword, [bootstrapSecret(ctx) ?? ""]);
  if (problem) throw new AuthError(problem, 422);
  const hash = await hashPassword(newPassword);
  const codeHash = sha256(normalizeRecoveryCode(code));

  const r = await store.mutate((s) => {
    const again = lockedFor(s, key, now);
    if (again > 0) return tooMany(again);
    const entry = s.password_hash ? s.recovery_codes.find((c) => !c.used_at && secretEquals(c.hash, codeHash)) : undefined;
    if (!entry) {
      recordFailure(s, key, now);
      return new AuthError("That recovery code is not valid.", 401);
    }
    entry.used_at = iso(now);
    clearFailures(s, key);
    s.password_hash = hash;
    s.password_changed_at = iso(now);
    s.sessions = [];
    const { token, session } = createSession(s, "full", false, ctx, now);
    return {
      token,
      session: { id: session.id, stage: session.stage, remember: session.remember, expires_at: session.expires_at, created_at: session.created_at },
      recovery_codes_remaining: s.recovery_codes.filter((c) => !c.used_at).length,
    };
  });
  if (r instanceof AuthError) throw r;
  return r;
}

export async function regenerateRecoveryCodes(password: string, ctx: Ctx) {
  if (!(await confirmPassword(password, ctx))) throw new AuthError("Password is incorrect.", 403);
  return storeOf(ctx).mutate((s) => issueRecoveryCodes(s));
}

export async function logout(sessionToken: string, all: boolean, ctx: { store?: AuthStore } = {}) {
  const hash = sha256(sessionToken);
  return storeOf(ctx).mutate((s) => {
    const before = s.sessions.length;
    s.sessions = all ? [] : s.sessions.filter((x) => x.token_hash !== hash);
    return { revoked: before - s.sessions.length };
  });
}

export async function listSessions(ctx: { store?: AuthStore } = {}) {
  const s = await storeOf(ctx).read();
  const now = Date.now();
  return s.sessions
    .filter((x) => x.stage === "full" && Date.parse(x.expires_at) > now)
    .map((x) => ({ id: x.id, created_at: x.created_at, last_seen_at: x.last_seen_at, expires_at: x.expires_at, remember: x.remember, user_agent: x.user_agent }));
}
