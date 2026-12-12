-- LANZO AI HQ: notification history, push subscriptions and per-category preferences.
-- One company account, one set of tables: every device (desktop, iPad, iPhone) reads the same rows.

create type public.notification_category as enum (
  'task_completed', 'approval_required', 'employee_error', 'manager_attention', 'spending', 'delivery_test'
);

create table public.notifications (
  id text primary key,
  category public.notification_category not null,
  title text not null check (char_length(title) <= 160),
  body text not null check (char_length(body) <= 1000),
  url text not null check (url like '/%'),            -- in-app path only, never an external link
  dedupe_key text not null unique,                     -- one notification per real event, ever
  task_id uuid references public.tasks(id) on delete set null,
  approval_id uuid references public.approvals(id) on delete set null,
  agent_id text references public.agents(id) on delete set null,
  created_at timestamptz not null default now(),
  read_at timestamptz,
  push_attempted int not null default 0,
  push_delivered int not null default 0,
  push_skipped_reason text
);
create index notifications_created_idx on public.notifications (created_at desc);
create index notifications_unread_idx on public.notifications (created_at desc) where read_at is null;

-- Browser push subscriptions. Endpoints and keys are credentials for reaching a device:
-- no client policy exists, so only the server (secret key, bypasses RLS) can read or write them.
create table public.push_subscriptions (
  id text primary key,
  endpoint text not null unique check (endpoint like 'https://%'),
  p256dh text not null,
  auth text not null,
  device_label text not null check (char_length(device_label) <= 80),
  created_at timestamptz not null default now(),
  last_success_at timestamptz,
  failure_count int not null default 0
);

alter table public.company_settings
  add column notification_prefs jsonb not null default
    '{"task_completed":true,"approval_required":true,"employee_error":true,"manager_attention":true,"spending":true,"delivery_test":true}'::jsonb;

alter table public.notifications enable row level security;
alter table public.push_subscriptions enable row level security;

create policy notifications_read on public.notifications for select to authenticated using (public.is_member());
-- The CEO may only change read state; everything else is written by the server from real events.
create policy notifications_ceo_mark_read on public.notifications for update to authenticated using (public.is_ceo()) with check (public.is_ceo());
revoke update on public.notifications from authenticated;
grant update (read_at) on public.notifications to authenticated;

alter publication supabase_realtime add table public.notifications;
