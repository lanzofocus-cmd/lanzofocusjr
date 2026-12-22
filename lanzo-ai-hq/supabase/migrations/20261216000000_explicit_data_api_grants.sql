-- Explicit privileges for the browser roles (Supabase Data API).
--
-- Older Supabase projects grant anon and authenticated ALL privileges on every new table, and
-- rely on Row Level Security alone. Newer projects grant nothing by default, so signed-in members
-- could not even read what RLS allows them to. This migration makes both kinds of project
-- identical: it removes every table privilege from the browser roles, then grants back only what
-- an RLS policy exists for. RLS still decides which rows; these grants decide which operations.
--
-- Never granted: DELETE and TRUNCATE (nothing is deleted through the Data API), any access for
-- anon, and any access to push_subscriptions or hq_auth_state (server only).

revoke all on all tables in schema public from anon, authenticated;
revoke all on all sequences in schema public from anon, authenticated;

grant usage on schema public to authenticated;

-- Read: members see company data (policies *_read use is_member()).
grant select on
  public.departments, public.agents, public.tasks, public.task_events, public.agent_messages,
  public.deliverables, public.approvals, public.agent_memory, public.usage_logs,
  public.office_state, public.company_settings, public.worker_heartbeats, public.audit_log,
  public.company_members, public.notifications, public.budget_reservations, public.agent_runs
to authenticated;

-- CEO writes (policies *_ceo_insert / *_ceo_update use is_ceo()).
grant insert on public.tasks, public.agent_messages, public.agents, public.departments to authenticated;
grant update on public.tasks, public.approvals, public.office_state, public.company_settings, public.agents to authenticated;
-- Notifications: the CEO may only mark them read.
grant update (read_at) on public.notifications to authenticated;

-- The policies call these; they reveal only whether the caller is a member / the CEO.
grant execute on function public.is_member(), public.is_ceo() to authenticated;
