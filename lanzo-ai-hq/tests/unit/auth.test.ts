import { describe, expect, it, vi } from "vitest";
vi.mock("server-only", () => ({}));
import { mkdtempSync, readFileSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { AuthStore } from "@/lib/auth/store";
import { AUTH_POLICY, AuthError, changePassword, confirmPassword, login, logout, recoverWithCode, validateSession } from "@/lib/auth/service";
import { hashPassword, passwordProblem, verifyPassword } from "@/lib/auth/password";
import { wideningChanges } from "@/backend/execution/budget-guard";
import { buildSeed } from "@/lib/database/seed";
import { safeNext } from "@/proxy";

// A throwaway setup credential for tests only (the real one lives in the server's .env.local).
const BOOT = "test-setup-credential";
const fresh = () => new AuthStore(path.join(mkdtempSync(path.join(tmpdir(), "hq-auth-")), "auth.json"));
const ctx = (store: AuthStore, extra: Record<string, unknown> = {}) => ({ store, bootstrap: BOOT, ip: "1.2.3.4", userAgent: "vitest", ...extra });

async function setUp(store: AuthStore, pw = "correct horse battery") {
  const boot = await login(BOOT, false, ctx(store));
  return changePassword(boot.token, { new_password: pw }, ctx(store));
}

describe("password hashing", () => {
  it("hashes with scrypt and salt, never plaintext", async () => {
    const a = await hashPassword("a long secret phrase");
    const b = await hashPassword("a long secret phrase");
    expect(a).toMatch(/^scrypt\$32768\$8\$1\$/);
    expect(a).not.toBe(b);
    expect(a).not.toContain("secret");
    expect(await verifyPassword("a long secret phrase", a)).toBe(true);
    expect(await verifyPassword("a long secret phrasE", a)).toBe(false);
  });
  it("rejects weak or reused passwords", () => {
    expect(passwordProblem("short")).toMatch(/10 characters/);
    expect(passwordProblem("aaaaaaaaaaaa")).toBeTruthy();
    expect(passwordProblem("password123")).toBeTruthy();
    expect(passwordProblem(BOOT, [BOOT])).toBeTruthy();
    expect(passwordProblem("a fine long passphrase")).toBeNull();
  });
});

describe("first sign-in with the setup credential", () => {
  it("only grants a password-setup session, then can never be used again", async () => {
    const store = fresh();
    const boot = await login(BOOT, true, ctx(store));
    expect(boot.session.stage).toBe("password_change");
    expect(boot.session.remember).toBe(false); // setup sessions are short-lived
    const set = await changePassword(boot.token, { new_password: "my new strong passphrase" }, ctx(store));
    expect(set.recovery_codes).toHaveLength(AUTH_POLICY.recoveryCodeCount);
    expect(await validateSession(boot.token, { store })).toBeNull(); // setup session revoked
    expect((await validateSession(set.token, { store }))?.stage).toBe("full");
    await expect(login(BOOT, false, ctx(store))).rejects.toMatchObject({ status: 401 });
    expect((await login("my new strong passphrase", false, ctx(store))).session.stage).toBe("full");
  });

  it("refuses the setup credential as the new password and stores no plaintext", async () => {
    const store = fresh();
    const boot = await login(BOOT, false, ctx(store));
    await expect(changePassword(boot.token, { new_password: BOOT }, ctx(store))).rejects.toMatchObject({ status: 422 });
    await changePassword(boot.token, { new_password: "another strong phrase" }, ctx(store));
    const raw = readFileSync(store.file, "utf8");
    expect(raw).not.toContain("another strong phrase");
    expect(raw).not.toContain(BOOT);
    expect(statSync(store.file).mode & 0o077).toBe(0); // owner-only file
  });

  it("cannot sign in at all when no password and no setup credential exist", async () => {
    const store = fresh();
    await expect(login("anything", false, ctx(store, { bootstrap: null }))).rejects.toMatchObject({ status: 401 });
  });

  it("a setup session cannot change the password once its window has passed", async () => {
    const store = fresh();
    const boot = await login(BOOT, false, ctx(store));
    const later = new Date(Date.now() + AUTH_POLICY.passwordChangeStageMs + 1000);
    await expect(changePassword(boot.token, { new_password: "too late passphrase" }, ctx(store, { now: later }))).rejects.toMatchObject({ status: 401 });
  });
});

describe("brute-force protection", () => {
  it("locks a source after repeated failures, even for the right password, with escalating lock times", async () => {
    const store = fresh();
    await setUp(store, "the right passphrase");
    const t0 = new Date();
    for (let i = 0; i < AUTH_POLICY.maxFailuresBeforeLock; i++) await expect(login("wrong guess", false, ctx(store, { now: t0 }))).rejects.toMatchObject({ status: 401 });
    const locked = await login("the right passphrase", false, ctx(store, { now: t0 })).catch((e) => e);
    expect(locked).toBeInstanceOf(AuthError);
    expect(locked.status).toBe(429);
    expect(locked.retryAfterSec).toBeGreaterThan(14 * 60);
    // Another source is unaffected.
    expect((await login("the right passphrase", false, ctx(store, { now: t0, ip: "5.6.7.8" }))).session.stage).toBe("full");
    // After the lock, a second round of failures locks for twice as long.
    const t1 = new Date(t0.getTime() + AUTH_POLICY.baseLockMs + 1000);
    for (let i = 0; i < AUTH_POLICY.maxFailuresBeforeLock; i++) await login("wrong", false, ctx(store, { now: t1 })).catch(() => {});
    const again = await login("the right passphrase", false, ctx(store, { now: t1 })).catch((e) => e);
    expect(again.retryAfterSec).toBeGreaterThan(29 * 60);
  });

  it("locks everyone out after many failures from many sources (distributed guessing)", async () => {
    const store = fresh();
    await setUp(store, "the right passphrase");
    const now = new Date();
    for (let i = 0; i < AUTH_POLICY.globalMaxFailures; i++) await login("guess", false, ctx(store, { now, ip: `10.0.0.${i}` })).catch(() => {});
    await expect(login("the right passphrase", false, ctx(store, { now, ip: "9.9.9.9" }))).rejects.toMatchObject({ status: 429 });
  }, 30_000);

  it("password confirmations count towards the lockout", async () => {
    const store = fresh();
    await setUp(store, "the right passphrase");
    for (let i = 0; i < AUTH_POLICY.maxFailuresBeforeLock; i++) expect(await confirmPassword("nope", ctx(store))).toBe(false);
    await expect(confirmPassword("the right passphrase", ctx(store))).rejects.toMatchObject({ status: 429 });
  });
});

describe("sessions", () => {
  it("expire: 12 hours normally, 30 days when remembered", async () => {
    const store = fresh();
    await setUp(store, "the right passphrase");
    const short = await login("the right passphrase", false, ctx(store));
    const long = await login("the right passphrase", true, ctx(store));
    const in13h = new Date(Date.now() + 13 * 3600_000);
    expect(await validateSession(short.token, { store, now: in13h })).toBeNull();
    expect(await validateSession(long.token, { store, now: in13h })).not.toBeNull();
    expect(await validateSession(long.token, { store, now: new Date(Date.now() + 31 * 86400_000) })).toBeNull();
  });
  it("only stores token hashes, rejects unknown tokens, and signs out one or all", async () => {
    const store = fresh();
    await setUp(store, "the right passphrase");
    const a = await login("the right passphrase", true, ctx(store));
    const b = await login("the right passphrase", true, ctx(store));
    expect(readFileSync(store.file, "utf8")).not.toContain(a.token);
    expect(await validateSession("forged-token", { store })).toBeNull();
    await logout(a.token, false, { store });
    expect(await validateSession(a.token, { store })).toBeNull();
    expect(await validateSession(b.token, { store })).not.toBeNull();
    await logout(b.token, true, { store });
    expect(await validateSession(b.token, { store })).toBeNull();
  });
  it("changing the password signs out every other device and needs the current password", async () => {
    const store = fresh();
    await setUp(store, "the right passphrase");
    const phone = await login("the right passphrase", true, ctx(store));
    const desk = await login("the right passphrase", true, ctx(store));
    await expect(changePassword(desk.token, { current_password: "wrong", new_password: "brand new passphrase" }, ctx(store))).rejects.toMatchObject({ status: 403 });
    const r = await changePassword(desk.token, { current_password: "the right passphrase", new_password: "brand new passphrase" }, ctx(store));
    expect(await validateSession(phone.token, { store })).toBeNull();
    expect(await validateSession(r.token, { store })).not.toBeNull();
  });
});

describe("recovery codes", () => {
  it("each code resets the password once and signs everything else out", async () => {
    const store = fresh();
    const { recovery_codes, token } = await setUp(store, "forgotten passphrase");
    const r = await recoverWithCode(recovery_codes[0].toLowerCase(), "recovered passphrase", ctx(store));
    expect(r.recovery_codes_remaining).toBe(AUTH_POLICY.recoveryCodeCount - 1);
    expect(await validateSession(token, { store })).toBeNull();
    expect((await login("recovered passphrase", false, ctx(store))).session.stage).toBe("full");
    await expect(recoverWithCode(recovery_codes[0], "another passphrase", ctx(store))).rejects.toMatchObject({ status: 401 });
  });
  it("wrong codes count towards the lockout", async () => {
    const store = fresh();
    await setUp(store);
    for (let i = 0; i < AUTH_POLICY.maxFailuresBeforeLock; i++) await recoverWithCode("AAAAA-AAAAA-AAAAA-AAAAA", "whatever passphrase", ctx(store)).catch(() => {});
    await expect(recoverWithCode("AAAAA-AAAAA-AAAAA-AAAAA", "whatever passphrase", ctx(store))).rejects.toMatchObject({ status: 429 });
  });
});

describe("guards", () => {
  it("raising limits or resuming spending needs confirmation; lowering does not", () => {
    const s = buildSeed().settings;
    expect(wideningChanges(s, { daily_limit_usd: s.daily_limit_usd - 1, monthly_limit_usd: s.monthly_limit_usd })).toEqual([]);
    expect(wideningChanges(s, { monthly_limit_usd: s.monthly_limit_usd + 1 })).toEqual(["monthly limit"]);
    expect(wideningChanges({ ...s, spending_suspended: true }, { spending_suspended: false })).toEqual(["resume spending"]);
  });
  it("post-login redirects stay on this site", () => {
    expect(safeNext("/tasks?task=1")).toBe("/tasks?task=1");
    expect(safeNext("//evil.example")).toBe("/");
    expect(safeNext("https://evil.example")).toBe("/");
    expect(safeNext("/\\evil.example")).toBe("/");
    expect(safeNext("/login")).toBe("/");
  });
});
