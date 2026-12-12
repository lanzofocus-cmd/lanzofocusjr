-- LANZO AI HQ: server-side CEO sign-in state (password hash, hashed session tokens, lockouts,
-- hashed recovery codes) so sign-in works when the app runs on several servers.
-- Only the HQ server's own database connection can read it: RLS is on with NO policies and the
-- browser roles have no privileges, so it is invisible through the Supabase Data API.
-- Replaced by Supabase Auth later (docs/security.md); the CEO session checks keep the same shape.
create table public.hq_auth_state (
  id int primary key default 1 check (id = 1),
  state jsonb not null,
  updated_at timestamptz not null default now()
);
alter table public.hq_auth_state enable row level security;
revoke all on public.hq_auth_state from anon, authenticated;
