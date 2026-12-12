-- LANZO AI HQ Phase 2: spending reservations, AI execution log, budget guard.
-- NOT APPLIED. Review, then apply to a staging project first (see docs/phase-2-plan.md).
-- Mirrors lib/database/schema.ts (BudgetReservation, AgentRun) and backend/execution/budget.ts.

-- ---------- spending reservations ----------
create table public.budget_reservations (
  id text primary key default gen_random_uuid()::text,
  task_id text not null references public.tasks(id) on delete cascade,
  agent_id text not null references public.agents(id),
  amount_usd numeric(12,6) not null check (amount_usd > 0),
  status text not null default 'held' check (status in ('held','settled','released')),
  created_at timestamptz not null default now(),
  expires_at timestamptz not null,
  settled_cost_usd numeric(12,6)
);
create index budget_reservations_held_idx on public.budget_reservations(status, expires_at) where status = 'held';

-- Atomic reserve: the company_settings row lock serialises every reservation, so concurrent
-- workers can never both pass the check with the same headroom. Demo usage never counts.
create or replace function public.reserve_budget(p_task text, p_agent text, p_amount numeric, p_lease_seconds int default 900)
returns text language plpgsql security definer set search_path = public as $$
declare
  s public.company_settings;
  v_day numeric; v_month numeric; v_task numeric; v_task_limit numeric; v_id text;
begin
  if p_amount is null or p_amount <= 0 then raise exception 'A positive cost estimate is required'; end if;
  select * into s from public.company_settings where id = 1 for update;
  if s.spending_suspended then raise exception 'Spending is suspended in Settings'; end if;

  select coalesce(sum(cost_usd), 0) into v_day from public.usage_logs
   where not is_demo and created_at >= date_trunc('day', now() at time zone 'utc') at time zone 'utc';
  select v_day + coalesce(sum(amount_usd), 0) into v_day from public.budget_reservations
   where status = 'held' and expires_at > now() and created_at >= date_trunc('day', now() at time zone 'utc') at time zone 'utc';
  if v_day + p_amount > s.daily_limit_usd then raise exception 'Daily spending limit reached'; end if;

  select coalesce(sum(cost_usd), 0) into v_month from public.usage_logs
   where not is_demo and created_at >= date_trunc('month', now() at time zone 'utc') at time zone 'utc';
  select v_month + coalesce(sum(amount_usd), 0) into v_month from public.budget_reservations
   where status = 'held' and expires_at > now() and created_at >= date_trunc('month', now() at time zone 'utc') at time zone 'utc';
  if v_month + p_amount > s.monthly_limit_usd then raise exception 'Monthly spending limit reached'; end if;

  select coalesce(budget_usd, s.per_task_limit_usd) into v_task_limit from public.tasks where id = p_task;
  select coalesce(sum(cost_usd), 0) into v_task from public.usage_logs where not is_demo and task_id = p_task;
  select v_task + coalesce(sum(amount_usd), 0) into v_task from public.budget_reservations
   where status = 'held' and expires_at > now() and task_id = p_task;
  if v_task + p_amount > v_task_limit then raise exception 'Per-task spending limit reached'; end if;

  insert into public.budget_reservations (task_id, agent_id, amount_usd, expires_at)
  values (p_task, p_agent, p_amount, now() + make_interval(secs => p_lease_seconds)) returning id into v_id;
  return v_id;
end $$;

-- Replace a hold with the actual usage reported by the API (one usage_logs row per call).
create or replace function public.settle_reservation(p_id text, p_model text, p_input int, p_output int, p_cache_read int, p_cost numeric, p_request_id text)
returns text language plpgsql security definer set search_path = public as $$
declare r public.budget_reservations; v_log text;
begin
  select * into r from public.budget_reservations where id = p_id for update;
  if not found then raise exception 'Unknown reservation'; end if;
  if r.status <> 'held' then raise exception 'Reservation is already %', r.status; end if;
  insert into public.usage_logs (agent_id, task_id, model, input_tokens, output_tokens, cache_read_tokens, cost_usd, verified, request_id)
  values (r.agent_id, r.task_id, p_model, p_input, p_output, p_cache_read, p_cost, false, p_request_id) returning id into v_log;
  update public.budget_reservations set status = 'settled', settled_cost_usd = p_cost where id = p_id;
  return v_log;
end $$;

create or replace function public.release_reservation(p_id text)
returns void language sql security definer set search_path = public as $$
  update public.budget_reservations set status = 'released' where id = p_id and status = 'held';
$$;

revoke all on function public.reserve_budget(text, text, numeric, int) from public, anon, authenticated;
revoke all on function public.settle_reservation(text, text, int, int, int, numeric, text) from public, anon, authenticated;
revoke all on function public.release_reservation(text) from public, anon, authenticated;

-- ---------- AI execution log (one row per employee run) ----------
create table public.agent_runs (
  id text primary key default gen_random_uuid()::text,
  agent_id text not null references public.agents(id),
  task_id text not null references public.tasks(id) on delete cascade,
  worker_id text not null,
  model text not null default '',
  status text not null check (status in ('running','succeeded','failed','blocked')),
  started_at timestamptz not null default now(),
  finished_at timestamptz,
  reserved_usd numeric(12,6) not null default 0,
  cost_usd numeric(12,6) not null default 0,
  input_tokens int not null default 0,
  output_tokens int not null default 0,
  tool_calls jsonb not null default '[]',
  summary text,
  error text
);
create index agent_runs_agent_idx on public.agent_runs(agent_id, started_at desc);

-- ---------- RLS: members read; only workers (service role) write ----------
alter table public.budget_reservations enable row level security;
alter table public.agent_runs enable row level security;
create policy budget_reservations_read on public.budget_reservations for select to authenticated using (public.is_member());
create policy agent_runs_read on public.agent_runs for select to authenticated using (public.is_member());
alter publication supabase_realtime add table public.agent_runs;

-- ---------- spending limits can only be RAISED by the HQ server ----------
-- The server re-checks the CEO's password before raising a limit or resuming spending, then
-- writes through its own database connection. Browser sessions (PostgREST roles anon and
-- authenticated) may only lower limits or suspend spending.
create or replace function public.guard_spending_settings() returns trigger
language plpgsql as $$
begin
  if current_user in ('anon', 'authenticated') and (
       new.daily_limit_usd > old.daily_limit_usd or new.monthly_limit_usd > old.monthly_limit_usd
    or new.per_task_limit_usd > old.per_task_limit_usd or (old.spending_suspended and not new.spending_suspended)) then
    raise exception 'Raising spending limits requires password confirmation through LANZO AI HQ';
  end if;
  return new;
end $$;
create trigger company_settings_guard before update on public.company_settings
  for each row execute function public.guard_spending_settings();
