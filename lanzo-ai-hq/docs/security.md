# Security: CEO sign-in

LANZO AI HQ has one account: the CEO. Every page and every API route except the sign-in endpoints
requires a valid server-side session. Sign-in is not a client-side screen: the checks run in
`proxy.ts` (before any page or API route) and again inside every API handler
(`backend/validation/http.ts`), so data cannot be read or changed without a session.

## First sign-in (setup credential)

1. The CEO puts the setup password they were given into `.env.local` as
   `HQ_BOOTSTRAP_PASSWORD=...`. It lives only on the server. It is not in the code, in git or in any
   browser bundle; the app refuses to start if it sits in a `NEXT_PUBLIC_*` variable.
2. Signing in with it does **not** open the company. It gives a 15-minute session that can only
   do one thing: set a new password (`/api/auth/password`). Every other route answers 403.
3. The new password must be 10–128 characters. It cannot be the setup credential, a common
   password or a single repeated character.
4. Saving the new password permanently consumes the setup credential (`bootstrap_consumed`), signs
   out all sessions, issues 10 one-time recovery codes (shown once) and opens a normal session.
   After that the setup credential is refused even if it is still in `.env.local`. Delete it
   from `.env.local` at that point.

## How credentials are stored

- Passwords are hashed with **scrypt** (N=2^15, r=8, p=1, 16-byte random salt, 64-byte key) and
  compared in constant time. The plaintext is never stored or logged.
- Session tokens are 32 random bytes. The browser holds the token in an **HttpOnly, SameSite=Lax**
  cookie (`__Host-hq_session`, Secure, on HTTPS). The server stores only its SHA-256, so a copy of
  the auth file cannot be replayed as a session.
- Recovery codes are about 100 bits each, stored as SHA-256 and single-use.
- Auth data is kept in `.data/auth.json` (override with `HQ_AUTH_FILE`), file mode 0600, git-ignored,
  and never included in the snapshot sent to browsers. With `HQ_STORE=supabase` it is one row in
  `public.hq_auth_state` instead. RLS is on with no policies, and anon/authenticated have no
  grants, so only the server's own connection can read it.

## Database access (HQ_STORE=supabase)

- The HQ server is the only database client. It connects with `SUPABASE_DB_URL`, which holds the
  database password: server-only, never logged, and refused in `NEXT_PUBLIC_` variables. Set
  `SUPABASE_DB_CA_CERT` so TLS verifies the server. `predeploy:check` requires it.
- RLS is on for every table, as defence in depth if anyone calls the Supabase Data API with the
  publishable key. 37 checks (`scripts/db/security-checks.mjs`) run in one rolled-back
  transaction. They simulate anonymous visitors, signed-in non-members, the CEO and a viewer
  exactly as Supabase's API does (role + JWT claims). Run them with `npm run staging:test` on
  staging, or `npm run test:db` on any Postgres.
- `guard_spending_settings` refuses limit raises and spending resumes from the `anon` and
  `authenticated` roles. The server's connection may raise only after the password check in the
  app.
- Staging tools refuse your production project ref and never print connection strings.

## Sessions

| | Lifetime | Notes |
|---|---|---|
| "Keep me signed in on this device" | 30 days | persistent cookie |
| Not remembered | 12 hours | browser-session cookie |
| Setup / password change | 15 minutes | can only set a password |

- Settings > Security lists signed-in devices and has **Sign out everywhere**.
- Changing the password signs out every other device.
- The service worker never caches the sign-in page or redirected responses. Sign-out clears the
  offline page cache.

## Brute-force protection

- **Rate limit**: 10 sign-in or recovery attempts per minute per client.
- **Lockout**: after 5 failures from one client, sign-in is locked for 15 minutes. Each further
  lock doubles (30 min, 1 h, … up to 24 h). The escalation is forgotten after a day with no
  failures.
- **Global lockout**: 30 failures per hour from any mix of clients locks sign-in for everyone for
  1 hour. This stops distributed guessing.
- While locked, even the correct password is refused. Existing sessions keep working.
- Failed password re-confirmations (for example when raising spending limits) count as failures.
- Error messages are generic ("Incorrect password.", "Too many attempts. Try again in about N
  min."). Nothing reveals what kind of password the account uses.
- Clients are told apart by IP only when `HQ_TRUST_PROXY=1` is set, which is safe only behind a
  proxy that overwrites `X-Forwarded-For`. Without it, all clients share one counter (safer but
  stricter).

## Other protections

- API writes from another site are rejected: the `Origin` header must match the app.
- Redirects after sign-in accept only same-site paths (no open redirect).
- Raising a daily, monthly or per-task limit, or resuming suspended spending, requires the password
  again. Lowering limits does not. Limits are never raised automatically.
- `Cache-Control: private, no-store` on every private response.

## Password recovery

- **Recovery codes**: "Forgot password?" on the sign-in page accepts one of the 10 codes and sets a
  new password. Each code works once. Settings > Security shows how many are left and can issue a
  new set (this needs the current password and invalidates the old set).
- **Server reset** (when every code is lost): on the server run `npm run auth:reset`. This clears the
  password, all sessions and codes and re-enables the setup credential from `HQ_BOOTSTRAP_PASSWORD`,
  so the first-sign-in flow starts again. `npm run auth:reset -- --unlock` only clears lockouts.
  Only someone with shell access to the server can do either.
- Email recovery is not offered yet, because the local auth provider has no email channel. With
  Supabase Auth (Phase 2) it becomes a standard email reset link to the CEO's address.

## About a six-digit PIN

The initial setup password is six digits. It is safe here **only** because of how it is used:

- **It is single-use.** It can only be exchanged for a forced password change, and it stops working
  for good once a new password is saved.
- **The keyspace is small.** Six digits is 1,000,000 combinations. Online guessing is limited by the
  lockout to about 5 guesses per 15+ minutes per client and 30 per hour globally. Even so, a
  six-digit code must never be the long-term password. The app refuses to keep using it.
- **It is weak offline.** If a hash of a 6-digit code ever leaked, it could be brute-forced offline
  in seconds even with scrypt. For that reason the setup credential is never hashed to disk: it is
  compared in memory against the environment variable and only a "consumed" flag is stored.
- **It is not a second factor.** A PIN is something you know, like the password. Asking for both
  adds little against phishing or a compromised device. If a second factor is wanted, the
  recommendation is a **passkey** or an **authenticator app (TOTP)** through Supabase Auth MFA
  (Phase 2), not a PIN. That is why no PIN step was added to sign-in.

## Moving to Supabase Auth (Phase 2)

Full plan: `docs/supabase-auth-migration.md`. In short, the local provider sits behind
`lib/auth/service.ts`. With Supabase:

1. Create the CEO user in Supabase Auth (email + password), add their user id to
   `company_members` with role `ceo`, and turn on MFA (TOTP or passkey).
2. Swap `validateSession`/`login`/`logout` for `@supabase/ssr` cookie sessions. `proxy.ts` and
   `handle()` keep the same shape, so routes do not change.
3. Keep the app-level lockout and the password re-confirmation for raising limits. The database
   enforces the latter too (`guard_spending_settings` trigger).
4. Password recovery becomes Supabase's email reset. Keep the recovery codes as the backup path.
