/**
 * Server-side sign-in recovery for the CEO account. Needs shell access to the server, which is
 * the point: it cannot be reached over the network.
 *
 *   npm run auth:reset            Forget the password, sign out every device, delete recovery codes,
 *                                 and re-enable the one-time setup credential (HQ_BOOTSTRAP_PASSWORD).
 *                                 Set a NEW HQ_BOOTSTRAP_PASSWORD in .env.local before restarting.
 *   npm run auth:reset -- --unlock   Only clear lockouts after too many failed attempts.
 *
 * Uses HQ_AUTH_FILE (default .data/auth.json). No company data is touched.
 */
import { readFileSync, writeFileSync, renameSync, existsSync } from "node:fs";
import path from "node:path";

const file = process.env.HQ_AUTH_FILE || path.join(process.cwd(), ".data", "auth.json");
const unlockOnly = process.argv.includes("--unlock");
if (!existsSync(file)) {
  console.log(`No auth file at ${file}. Nothing to reset: the setup credential already works.`);
  process.exit(0);
}
const s = JSON.parse(readFileSync(file, "utf8"));
s.throttle = {};
s.global = { window_start: new Date(0).toISOString(), failures: 0, locked_until: null };
if (!unlockOnly) {
  s.password_hash = null;
  s.password_changed_at = null;
  s.bootstrap_consumed = false;
  s.sessions = [];
  s.recovery_codes = [];
}
const tmp = `${file}.reset.tmp`;
writeFileSync(tmp, JSON.stringify(s), { mode: 0o600 });
renameSync(tmp, file);
console.log(
  unlockOnly
    ? "Lockouts cleared. Sign-in attempts are allowed again."
    : "Sign-in reset. Every device is signed out. Put a NEW value in HQ_BOOTSTRAP_PASSWORD (.env.local), restart the server, sign in with it, and choose a new password.",
);
