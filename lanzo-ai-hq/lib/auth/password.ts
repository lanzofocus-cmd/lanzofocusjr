/**
 * Password hashing (scrypt, memory-hard) and token helpers. SERVER ONLY.
 * Stored format: scrypt$<N>$<r>$<p>$<salt b64url>$<hash b64url>
 */
import "server-only";
import { randomBytes, scrypt as scryptCb, timingSafeEqual, createHash, type ScryptOptions } from "node:crypto";

const N = 2 ** 15;
const R = 8;
const P = 1;
const KEYLEN = 64;
const MAXMEM = 128 * N * R * 2;

function scrypt(password: string, salt: Buffer, n = N, r = R, p = P): Promise<Buffer> {
  const opts: ScryptOptions = { N: n, r, p, maxmem: Math.max(MAXMEM, 128 * n * r * 2) };
  return new Promise((resolve, reject) => scryptCb(password.normalize("NFKC"), salt, KEYLEN, opts, (e, key) => (e ? reject(e) : resolve(key))));
}

export async function hashPassword(password: string): Promise<string> {
  const salt = randomBytes(16);
  const key = await scrypt(password, salt);
  return `scrypt$${N}$${R}$${P}$${salt.toString("base64url")}$${key.toString("base64url")}`;
}

export async function verifyPassword(password: string, stored: string): Promise<boolean> {
  const parts = stored.split("$");
  if (parts.length !== 6 || parts[0] !== "scrypt") return false;
  const [, n, r, p, salt, hash] = parts;
  const expected = Buffer.from(hash, "base64url");
  const key = await scrypt(password, Buffer.from(salt, "base64url"), Number(n), Number(r), Number(p));
  return key.length === expected.length && timingSafeEqual(key, expected);
}

/** Spend the same time as a real verification (used when there is nothing to compare against). */
export async function dummyVerify(password: string): Promise<void> {
  await scrypt(password, Buffer.alloc(16));
}

/** Constant-time comparison of two secrets of any length. */
export function secretEquals(a: string, b: string): boolean {
  const ha = createHash("sha256").update(a.normalize("NFKC")).digest();
  const hb = createHash("sha256").update(b.normalize("NFKC")).digest();
  return timingSafeEqual(ha, hb);
}

export const sha256 = (s: string) => createHash("sha256").update(s).digest("hex");
export const newToken = (bytes = 32) => randomBytes(bytes).toString("base64url");

/** Human-friendly single-use recovery code: 4 groups of 5 from an unambiguous alphabet (~100 bits). */
export function newRecoveryCode(): string {
  const alphabet = "ABCDEFGHJKMNPQRSTUVWXYZ23456789";
  const bytes = randomBytes(20);
  let out = "";
  for (let i = 0; i < 20; i++) {
    out += alphabet[bytes[i] % alphabet.length];
    if (i % 5 === 4 && i < 19) out += "-";
  }
  return out;
}

export const normalizeRecoveryCode = (c: string) => c.toUpperCase().replace(/[^A-Z0-9]/g, "");

const COMMON = new Set(["password", "password1", "password123", "1234567890", "0123456789", "qwertyuiop", "letmein123", "iloveyou12", "administrator", "lanzoaihq", "lanzofocus"]);

/** Returns a reason the password is unacceptable, or null. */
export function passwordProblem(pw: string, forbidden: string[] = []): string | null {
  if (pw.length < 10) return "Use at least 10 characters.";
  if (pw.length > 128) return "Use at most 128 characters.";
  if (/^(.)\1+$/.test(pw)) return "Avoid repeating a single character.";
  if (COMMON.has(pw.toLowerCase().replace(/\s/g, ""))) return "This password is too common.";
  if (forbidden.some((f) => f && secretEquals(f, pw))) return "Choose a password you have not used for this account.";
  return null;
}
