-- LANZO AI HQ initial schema (Phase 2 target). Mirrors lib/database/schema.ts.
-- Single-company, CEO-owned model: every row belongs to the company; only the CEO
-- (an authenticated user listed in company_members with role 'ceo') can read/write
-- through the API. Workers use the service-role key, which bypasses RLS, and are the
-- only writers of execution state (status transitions beyond 'queued', usage logs).

create extension if not exists pgcrypto;
create extension if not exists pgmq;          -- Supabase Queues

-- ---------- membership ----------
create table public.company_members (
  user_id uuid primary key references auth.users(id) on delete cascade,
  role text not null check (role in ('ceo', 'viewer')),
  created_at timestamptz not null default now()
);

create or replace function public.is_ceo() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.company_members where user_id = auth.uid() and role = 'ceo');
$$;

create or replace function public.is_member() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.company_members where user_id = auth.uid());
$$;

-- ---------- enums ----------
create type agent_status as enum ('idle','thinking','working','communicating','waiting','reviewing','completed','error');
create type agent_role as enum ('manager','researcher','scriptwriter','producer','quality_control','publishing','analyst','custom');
create type task_status as enum ('pending','queued','in_progress','waiting','under_review','approved','rejected','completed','failed','cancelled');
create type task_priority as enum ('low','normal','high','urgent');

-- ---------- core tables ----------
create table public.departments (
  id text primary key,
  name text not null check (char_length(name) between 1 and 60),
  description text not null default '',
  color text not null check (color ~ '^#[0-9a-fA-F]{6}$'),
  zone jsonb not null,
  is_demo boolean not null default false,
  created_at timestamptz not null default now()
);

create table public.agents (
  id text primary key,
  name text not null check (char_length(name) between 1 and 60),
  role agent_role not null,
  title text not null,
  department_id text not null references public.departments(id),
  personality text not null default '',
  responsibilities text[] not null default '{}',
  tools text[] not null default '{}',
  status agent_status not null default 'idle',
  status_source text not null default 'system' check (status_source in ('demo','worker','system')),
  current_task_id text,
  color text not null,
  model_tier text not null default 'balanced' check (model_tier in ('fast','balanced','deep')),
  enabled boolean not null default true,
  is_demo boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.tasks (
  id text primary key default gen_random_uuid()::text,
  title text not null check (char_length(title) between 1 and 160),
  description text not null default '',
  assigned_agent_id text references public.agents(id),
  delegated_via_manager boolean not null default false,
  parent_task_id text references public.tasks(id) on delete set null,
  priority task_priority not null default 'normal',
  status task_status not null default 'pending',
  paused boolean not null default false,
  dependencies text[] not null default '{}',
  deadline timestamptz,
  created_at timestamptz not null default now(),
  started_at timestamptz,
  completed_at timestamptz,
  result text,
  budget_usd numeric(10,4),
  idempotency_key text not null unique,          -- duplicate prevention
  locked_by text,                                -- worker id holding the lease
  locked_until timestamptz,                      -- lease expiry: a crashed worker's task is re-claimable
  attempts int not null default 0,
  is_demo boolean not null default false
);
alter table public.agents add constraint agents_current_task_fk foreign key (current_task_id) references public.tasks(id) on delete set null;
create index tasks_status_idx on public.tasks(status) where status in ('queued','in_progress','waiting');
create index tasks_agent_idx on public.tasks(assigned_agent_id);

create table public.task_events (
  id text primary key default gen_random_uuid()::text,
  task_id text not null references public.tasks(id) on delete cascade,
  agent_id text references public.agents(id),
  type text not null,
  message text not null,
  actor text not null,
  created_at timestamptz not null default now(),
  is_demo boolean not null default false
);
create index task_events_task_idx on public.task_events(task_id, created_at);

create table public.agent_messages (
  id text primary key default gen_random_uuid()::text,
  "from" text not null,
  "to" text not null,
  kind text not null,
  subject text not null default '',
  body text not null,
  task_id text references public.tasks(id) on delete set null,
  read boolean not null default false,
  created_at timestamptz not null default now(),
  is_demo boolean not null default false
);

create table public.deliverables (
  id text primary key default gen_random_uuid()::text,
  task_id text not null references public.tasks(id) on delete cascade,
  agent_id text not null references public.agents(id),
  type text not null,
  title text not null,
  content text not null,
  storage_path text,                              -- Supabase Storage object for large/binary assets
  version int not null default 1,
  status text not null default 'submitted',
  review_notes text,
  created_at timestamptz not null default now(),
  is_demo boolean not null default false,
  unique (task_id, type, version)
);

create table public.approvals (
  id text primary key default gen_random_uuid()::text,
  kind text not null check (kind in ('external_publish','external_spend','delete_files','permission_change','deliverable_signoff','other')),
  title text not null,
  details text not null,
  requested_by text not null,
  task_id text references public.tasks(id) on delete set null,
  payload jsonb not null default '{}',
  status text not null default 'pending' check (status in ('pending','approved','rejected','revision_requested')),
  decision_note text,
  decided_by uuid references auth.users(id),
  created_at timestamptz not null default now(),
  decided_at timestamptz,
  is_demo boolean not null default false
);

create table public.agent_memory (
  id text primary key default gen_random_uuid()::text,
  agent_id text not null references public.agents(id) on delete cascade,
  key text not null,
  content text not null,
  importance real not null default 0.5 check (importance between 0 and 1),
  created_at timestamptz not null default now(),
  is_demo boolean not null default false,
  unique (agent_id, key)
);

create table public.usage_logs (
  id text primary key default gen_random_uuid()::text,
  agent_id text not null references public.agents(id),
  task_id text references public.tasks(id) on delete set null,
  model text not null,
  input_tokens int not null check (input_tokens >= 0),
  output_tokens int not null check (output_tokens >= 0),
  cache_read_tokens int not null default 0,
  cost_usd numeric(12,6) not null,
  verified boolean not null default false,
  request_id text unique,                         -- provider request id, for reconciliation
  created_at timestamptz not null default now(),
  is_demo boolean not null default false
);
create index usage_logs_created_idx on public.usage_logs(created_at);

create table public.office_state (
  id int primary key default 1 check (id = 1),
  workstations jsonb not null default '{}',
  updated_at timestamptz not null default now()
);

create table public.company_settings (
  id int primary key default 1 check (id = 1),
  company_name text not null default 'LANZO AI HQ',
  daily_limit_usd numeric(10,2) not null default 5,
  monthly_limit_usd numeric(10,2) not null default 50,
  per_task_limit_usd numeric(10,2) not null default 1,
  alert_threshold real not null default 0.8,
  spending_suspended boolean not null default false,
  require_approval_for_publish boolean not null default true check (require_approval_for_publish),
  graphics_quality text not null default 'high',
  updated_at timestamptz not null default now(),
  check (daily_limit_usd <= monthly_limit_usd)
);

create table public.worker_heartbeats (
  worker_id text primary key,
  last_seen timestamptz not null default now(),
  info jsonb not null default '{}'
);

create table public.audit_log (
  id bigint generated always as identity primary key,
  actor uuid,
  action text not null,
  target text,
  details jsonb not null default '{}',
  created_at timestamptz not null default now()
);

-- ---------- state machine enforced in the database too ----------
-- Valid next statuses (mirrors backend/execution/task-state.ts TRANSITIONS).
create or replace function public.task_next_statuses(s task_status) returns task_status[]
language sql immutable as $$
  select case s
    when 'pending' then array['queued','cancelled']
    when 'queued' then array['in_progress','cancelled','pending']
    when 'in_progress' then array['waiting','under_review','completed','failed','cancelled']
    when 'waiting' then array['in_progress','queued','cancelled','failed']
    when 'under_review' then array['approved','rejected','cancelled']
    when 'rejected' then array['queued','in_progress','cancelled']
    when 'approved' then array['completed']
    when 'failed' then array['queued']
    else array[]::text[] end::task_status[];
$$;

-- One write may record several valid steps (e.g. under_review -> approved -> completed), so any
-- status reachable through valid transitions is accepted. Completed and cancelled never change.
create or replace function public.enforce_task_transition() returns trigger
language plpgsql as $$
declare
  reach task_status[] := array[old.status];
  frontier task_status[] := array[old.status];
  nxt task_status[];
begin
  if new.status = old.status then return new; end if;
  loop
    select coalesce(array_agg(distinct x), '{}') into nxt
      from unnest(frontier) f, unnest(public.task_next_statuses(f)) x
     where not x = any(reach);
    exit when cardinality(nxt) = 0;
    reach := reach || nxt;
    frontier := nxt;
  end loop;
  if not new.status = any(reach) then raise exception 'invalid task transition % -> %', old.status, new.status; end if;
  return new;
end $$;
create trigger tasks_transition before update of status on public.tasks
  for each row execute function public.enforce_task_transition();

-- Atomic job claim for workers: picks the oldest runnable task and leases it.
create or replace function public.claim_next_task(p_worker text, p_lease_seconds int default 300)
returns public.tasks language plpgsql security definer set search_path = public as $$
declare t public.tasks;
begin
  select * into t from public.tasks
   where status = 'queued' and not paused
     and (locked_until is null or locked_until < now())
   order by case priority when 'urgent' then 0 when 'high' then 1 when 'normal' then 2 else 3 end, created_at
   for update skip locked limit 1;
  if not found then return null; end if;
  update public.tasks set status = 'in_progress', started_at = coalesce(started_at, now()),
         locked_by = p_worker, locked_until = now() + make_interval(secs => p_lease_seconds), attempts = attempts + 1
   where id = t.id returning * into t;
  return t;
end $$;
revoke all on function public.claim_next_task(text, int) from public, anon, authenticated;

-- ---------- RLS ----------
do $$ declare t text; begin
  foreach t in array array['departments','agents','tasks','task_events','agent_messages','deliverables','approvals','agent_memory','usage_logs','office_state','company_settings','worker_heartbeats','audit_log','company_members'] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('create policy %I on public.%I for select to authenticated using (public.is_member())', t || '_read', t);
  end loop;
end $$;

-- CEO writes (the API runs as the signed-in CEO). Execution tables stay worker-only.
create policy tasks_ceo_insert on public.tasks for insert to authenticated with check (public.is_ceo());
create policy tasks_ceo_update on public.tasks for update to authenticated using (public.is_ceo());
create policy messages_ceo_insert on public.agent_messages for insert to authenticated with check (public.is_ceo() and "from" = 'ceo');
create policy approvals_ceo_update on public.approvals for update to authenticated using (public.is_ceo());
create policy office_ceo_update on public.office_state for update to authenticated using (public.is_ceo());
create policy settings_ceo_update on public.company_settings for update to authenticated using (public.is_ceo());
create policy agents_ceo_update on public.agents for update to authenticated using (public.is_ceo());
create policy agents_ceo_insert on public.agents for insert to authenticated with check (public.is_ceo());
create policy departments_ceo_insert on public.departments for insert to authenticated with check (public.is_ceo());
-- usage_logs, deliverables, task_events, agent_memory, worker_heartbeats: written only by workers (service role).

-- ---------- realtime ----------
alter publication supabase_realtime add table public.agents, public.tasks, public.task_events, public.agent_messages, public.deliverables, public.approvals, public.office_state;

-- ---------- queue ----------
select pgmq.create('agent_jobs');

-- ---------- storage ----------
insert into storage.buckets (id, name, public) values ('deliverables', 'deliverables', false) on conflict do nothing;
create policy deliverables_read on storage.objects for select to authenticated using (bucket_id = 'deliverables' and public.is_member());

insert into public.office_state (id) values (1) on conflict do nothing;
insert into public.company_settings (id) values (1) on conflict do nothing;
