# Moving sign-in to Supabase Auth (prepared, not switched on)

## Where sign-in is today

- Sign-in runs on the HQ server (`lib/auth/service.ts`): scrypt password hash, server-side
  sessions (only a SHA-256 of each token is stored), lockouts, recovery codes, setup credential
  retired after first use. Details: `docs/security.md`.
- Its state lives in the same place as the company data:
  - Local store: `.data/auth.json`.
  - `HQ_STORE=supabase`: one row in `public.hq_auth_state`. RLS is on, there are no policies, and
    anon/authenticated have no grants, so only the server's database connection can read it.
- Browsers never talk to Supabase. The HQ server is the only database client: it connects with
  `SUPABASE_DB_URL`, and the publishable key is unused.

So the database switch does **not** require Supabase Auth. Sign-in keeps working, and is shared by
every server instance, as soon as `HQ_STORE=supabase` is set. This was tested on Postgres with two
separate connection pools: a sign-in on one is valid on the other.

## Why move to Supabase Auth later

| Need | Today | With Supabase Auth |
|---|---|---|
| Live updates without polling (Realtime) | Browser polls the HQ server | Browser subscribes directly, and RLS decides what it sees |
| Second factor | Recovery codes only | TOTP authenticator app (Supabase MFA) |
| Password reset by email | Recovery codes or `npm run auth:reset` on the server | Email link |
| Leaked-password check | Length and common-password rules | Supabase leaked-password protection (Pro plan) |
| More than one person (viewer accounts) | Single owner | One Supabase user per person + `company_members` role |

The database is already prepared for this. Every RLS policy uses `auth.uid()` and
`company_members`, and 37 checks (`npm run staging:test`) prove that a signed-in CEO, a viewer, a
signed-in non-member and an anonymous visitor each get exactly their access.

## Migration steps (each needs your go-ahead)

1. **Staging project settings** (Supabase dashboard > Authentication):
   - Turn off "Allow new users to sign up". You create the one account yourself.
   - Turn on TOTP under Multi-Factor.
   - Set the Site URL to the staging app's https address.
2. **Create your user** in Authentication > Users > Add user, with your email and a new password.
   Don't reuse the setup credential. Then make yourself CEO in the SQL editor:
   ```sql
   insert into public.company_members (user_id, role)
   select id, 'ceo' from auth.users where email = 'you@example.com';
   ```
3. **Code** (not written yet, about one day of work):
   - Add `@supabase/ssr`. The login page calls `signInWithPassword` and then the TOTP challenge.
   - `proxy.ts` validates the Supabase session cookie instead of the HQ session. It requires
     `aal2` (MFA done) and checks that the user has a `company_members` row.
   - Swap the implementation behind the `lib/auth/service.ts` functions
     (`validateSession`, `login`, `logout`, `changePassword`). API routes already call only these,
     so nothing else changes.
   - The browser reads through the HQ API as before. Realtime is added later, with the publishable
     key and the user's session.
4. **Test on staging**:
   - The existing end-to-end sign-in tests: wrong password, lockout, sign-out ends the session.
   - Plus: no access without MFA, and a non-member account is refused.
   - Re-run `npm run staging:test`.
5. **Retire the old sign-in**: delete `HQ_BOOTSTRAP_PASSWORD` and the `hq_auth_state` row.

Rollback: set the auth mode back. The old server-side sign-in stays in the code until Supabase
Auth has run on staging for a while.

## What does not change

- Secrets stay server-side. The publishable key is browser-safe only because RLS is on for every
  table, which `staging:test` verifies.
- Raising spending limits or resuming spending still needs the password in the HQ server. The
  database also refuses it from any browser session (trigger `guard_spending_settings`).
