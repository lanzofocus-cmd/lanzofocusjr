// Fails if a migration is missing or the database's schema does not match what the app needs.
export const REQUIRED_TABLES = ["departments", "agents", "tasks", "task_events", "agent_messages", "deliverables", "approvals", "agent_memory", "usage_logs", "office_state", "company_settings", "worker_heartbeats", "audit_log", "company_members", "notifications", "push_subscriptions", "budget_reservations", "agent_runs", "hq_auth_state", "videos", "channel_stats"];
export async function missingTables(client) {
  const r = await client.query("select tablename from pg_tables where schemaname = 'public'");
  const have = new Set(r.rows.map((x) => x.tablename));
  return REQUIRED_TABLES.filter((t) => !have.has(t));
}
