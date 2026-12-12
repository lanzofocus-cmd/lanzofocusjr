import { describe, expect, it, vi } from "vitest";
vi.mock("server-only", () => ({}));
import { buildSeed, normalizeState, type StoredState } from "@/lib/database/seed";
import { applyDrafts, deriveNotifications, fingerprint } from "@/backend/notifications/engine";
import { addSubscription, createDeliveryTest, markRead, removeSubscription, updatePrefs } from "@/backend/notifications/commands";
import { isAllowedEndpoint, withNotificationId } from "@/backend/notifications/push";
import { toSnapshot } from "@/lib/database/store";
import { PushSubscribeInput } from "@/backend/validation/inputs";

const NOW = new Date("2026-12-12T12:00:00Z");

/** Seed with all demo data removed: only "real" records remain. */
function realState(): StoredState {
  const s = buildSeed(NOW.getTime());
  s.tasks = s.tasks.filter((t) => !t.is_demo);
  s.approvals = s.approvals.filter((a) => !a.is_demo);
  s.task_events = s.task_events.filter((e) => !e.is_demo);
  s.messages = s.messages.filter((m) => !m.is_demo);
  s.usage = s.usage.filter((u) => !u.is_demo);
  for (const a of s.agents) {
    a.status = "idle";
    s.agent_status_source[a.id] = "system";
  }
  return s;
}

/** Run a mutation the way the store does and return the notifications it created. */
function run(s: StoredState, fn: (s: StoredState) => void) {
  const before = fingerprint(s);
  fn(s);
  return applyDrafts(s, deriveNotifications(before, s, NOW), NOW);
}

function addTask(s: StoredState, over: Partial<StoredState["tasks"][number]> = {}) {
  const t = { id: `task-${s.tasks.length + 1}`, title: "Write hook", description: "", assigned_agent_id: "agent-scriptwriter", delegated_via_manager: false, parent_task_id: null, priority: "normal" as const, status: "in_progress" as const, paused: false, dependencies: [], deadline: null, created_at: NOW.toISOString(), started_at: null, completed_at: null, result: null, budget_usd: null, idempotency_key: `k-${s.tasks.length}-xxxxxxxx`, is_demo: false, ...over };
  s.tasks.push(t);
  return t;
}

const manager = (s: StoredState) => s.agents.find((a) => a.role === "manager")!.id;

describe("notification engine", () => {
  it("notifies once when a real task completes, with a deep link to the task", () => {
    const s = realState();
    const t = addTask(s);
    const created = run(s, (x) => (x.tasks.find((y) => y.id === t.id)!.status = "completed"));
    expect(created).toHaveLength(1);
    expect(created[0]).toMatchObject({ category: "task_completed", task_id: t.id, url: `/tasks?task=${t.id}` });
    // Any later write must not repeat it.
    expect(run(s, () => {})).toHaveLength(0);
    expect(run(s, (x) => (x.settings.company_name = "X"))).toHaveLength(0);
  });

  it("never notifies for demo records", () => {
    const s = realState();
    const t = addTask(s, { is_demo: true });
    s.agent_status_source["agent-producer"] = "demo";
    const created = run(s, (x) => {
      x.tasks.find((y) => y.id === t.id)!.status = "completed";
      x.approvals.push({ id: "apr-demo", kind: "other", title: "x", details: "", requested_by: "agent-producer", task_id: null, payload: {}, status: "pending", decision_note: null, created_at: NOW.toISOString(), decided_at: null, is_demo: true });
      x.agents.find((a) => a.id === "agent-producer")!.status = "error";
      x.usage.push({ id: "u-demo", agent_id: "agent-producer", task_id: null, model: "m", input_tokens: 1, output_tokens: 1, cache_read_tokens: 0, cost_usd: 1000, verified: false, created_at: NOW.toISOString(), is_demo: true });
    });
    expect(created).toHaveLength(0);
  });

  it("notifies for new approvals from employees but not ones the CEO created", () => {
    const s = realState();
    const base = { kind: "external_publish" as const, details: "", task_id: null, payload: {}, status: "pending" as const, decision_note: null, created_at: NOW.toISOString(), decided_at: null, is_demo: false };
    const created = run(s, (x) => {
      x.approvals.push({ ...base, id: "apr-1", title: "Publish video", requested_by: "agent-publishing" });
      x.approvals.push({ ...base, id: "apr-2", title: "Mine", requested_by: "ceo" });
    });
    expect(created.map((n) => n.approval_id)).toEqual(["apr-1"]);
    expect(created[0].url).toBe("/approvals?approval=apr-1");
  });

  it("notifies for error events and for error status without an event, without doubling up", () => {
    const s = realState();
    const t = addTask(s, { assigned_agent_id: "agent-researcher" });
    const created = run(s, (x) => {
      x.task_events.push({ id: "ev-1", task_id: t.id, agent_id: "agent-researcher", type: "error", message: "Search API timed out", actor: "agent-researcher", created_at: NOW.toISOString(), is_demo: false });
      x.agents.find((a) => a.id === "agent-researcher")!.status = "error";
    });
    expect(created).toHaveLength(1);
    expect(created[0]).toMatchObject({ category: "employee_error", agent_id: "agent-researcher", body: "Search API timed out" });

    const created2 = run(s, (x) => (x.agents.find((a) => a.id === "agent-analyst")!.status = "error"));
    expect(created2).toHaveLength(1);
    expect(created2[0].agent_id).toBe("agent-analyst");
  });

  it("notifies when the Manager asks the CEO for attention, not for other messages", () => {
    const s = realState();
    const m = manager(s);
    const msg = (id: string, from: string, to: string, kind: StoredState["messages"][number]["kind"]) => ({ id, from, to, kind, subject: `S ${id}`, body: "", task_id: null, created_at: NOW.toISOString(), read: false, is_demo: false });
    const created = run(s, (x) => {
      x.messages.push(msg("m1", m, "ceo", "clarification_request"));
      x.messages.push(msg("m2", m, "agent-researcher", "clarification_request"));
      x.messages.push(msg("m3", "agent-researcher", "ceo", "problem_report"));
      x.messages.push(msg("m4", m, "ceo", "status_update" as never));
    });
    expect(created.map((n) => n.dedupe_key)).toEqual(["message:m1"]);
  });

  it("fires spending alerts at 80% and 100% once per month", () => {
    const s = realState();
    s.settings.monthly_limit_usd = 10;
    s.settings.daily_limit_usd = 1000;
    const use = (id: string, cost: number) => ({ id, agent_id: "agent-producer", task_id: null, model: "m", input_tokens: 1, output_tokens: 1, cache_read_tokens: 0, cost_usd: cost, verified: false, created_at: NOW.toISOString(), is_demo: false });
    expect(run(s, (x) => x.usage.push(use("u1", 7)))).toHaveLength(0);
    const at80 = run(s, (x) => x.usage.push(use("u2", 1.5)));
    expect(at80.map((n) => n.dedupe_key)).toEqual(["spend:2026-12:80"]);
    expect(run(s, (x) => x.usage.push(use("u3", 0.1)))).toHaveLength(0);
    const at100 = run(s, (x) => x.usage.push(use("u4", 2)));
    expect(at100.map((n) => n.dedupe_key)).toEqual(["spend:2026-12:100"]);
    expect(at100[0].url).toBe("/costs");
  });

  it("fires daily spending alerts at 80% and 100% once per day", () => {
    const s = realState();
    s.settings.daily_limit_usd = 5;
    s.settings.monthly_limit_usd = 1000;
    const use = (id: string, cost: number) => ({ id, agent_id: "agent-producer", task_id: null, model: "m", input_tokens: 1, output_tokens: 1, cache_read_tokens: 0, cost_usd: cost, verified: false, created_at: NOW.toISOString(), is_demo: false });
    expect(run(s, (x) => x.usage.push(use("d1", 3.9)))).toHaveLength(0);
    expect(run(s, (x) => x.usage.push(use("d2", 0.1))).map((n) => n.dedupe_key)).toEqual(["spend-day:2026-12-12:80"]);
    expect(run(s, (x) => x.usage.push(use("d3", 0.5)))).toHaveLength(0);
    const full = run(s, (x) => x.usage.push(use("d4", 0.5)));
    expect(full.map((n) => n.title)).toEqual(["Daily API limit reached"]);
  });

  it("dedupes drafts with the same key within one write", () => {
    const s = realState();
    const d = { category: "delivery_test" as const, title: "t", body: "b", url: "/notifications", dedupe_key: "same", task_id: null, approval_id: null, agent_id: null };
    expect(applyDrafts(s, [d, d], NOW)).toHaveLength(1);
    expect(applyDrafts(s, [d], NOW)).toHaveLength(0);
  });
});

describe("notification commands", () => {
  it("marks one, all, and back to unread", () => {
    const s = realState();
    const a = createDeliveryTest(s);
    const b = createDeliveryTest(s);
    expect(markRead(s, { ids: [a.id] })).toEqual({ changed: 1, unread: 1 });
    expect(markRead(s, { all: true })).toEqual({ changed: 1, unread: 0 });
    expect(markRead(s, { ids: [b.id], unread: true })).toEqual({ changed: 1, unread: 1 });
  });

  it("merges preference patches", () => {
    const s = realState();
    const p = updatePrefs(s, { spending: false });
    expect(p.spending).toBe(false);
    expect(p.task_completed).toBe(true);
  });

  it("dedupes push subscriptions by endpoint and removes them", () => {
    const s = realState();
    const input = PushSubscribeInput.parse({ subscription: { endpoint: "https://web.push.apple.com/abc", keys: { p256dh: "x".repeat(40), auth: "y".repeat(16) } }, device_label: "iPhone · Installed app" });
    const first = addSubscription(s, input);
    const again = addSubscription(s, input);
    expect(first.created).toBe(true);
    expect(again).toEqual({ id: first.id, created: false });
    expect(s.push_subscriptions).toHaveLength(1);
    expect(removeSubscription(s, { id: first.id })).toEqual({ removed: 1 });
  });

  it("never exposes push endpoints or keys in the browser snapshot", () => {
    const s = realState();
    addSubscription(s, PushSubscribeInput.parse({ subscription: { endpoint: "https://fcm.googleapis.com/fcm/send/secret-token", keys: { p256dh: "p".repeat(40), auth: "a".repeat(16) } }, device_label: "Mac · Chrome" }));
    const snap = toSnapshot(s);
    const json = JSON.stringify(snap);
    expect(json).not.toContain("secret-token");
    expect(json).not.toContain("p".repeat(40));
    expect(snap.push_devices).toEqual([expect.objectContaining({ device_label: "Mac · Chrome" })]);
    expect("push_subscriptions" in snap).toBe(false);
  });

  it("normalizes data files written before notifications existed", () => {
    const s = buildSeed(NOW.getTime()) as Partial<StoredState> & StoredState;
    delete (s as Partial<StoredState>).notifications;
    delete (s as Partial<StoredState>).push_subscriptions;
    delete (s.settings as Partial<StoredState["settings"]>).notification_prefs;
    const n = normalizeState(s);
    expect(n.notifications).toEqual([]);
    expect(n.push_subscriptions).toEqual([]);
    expect(n.settings.notification_prefs.approval_required).toBe(true);
  });
});

describe("push safety", () => {
  it("only accepts real push service endpoints", () => {
    expect(isAllowedEndpoint("https://fcm.googleapis.com/fcm/send/abc")).toBe(true);
    expect(isAllowedEndpoint("https://web.push.apple.com/QK")).toBe(true);
    expect(isAllowedEndpoint("https://updates.push.services.mozilla.com/wpush/v2/x")).toBe(true);
    expect(isAllowedEndpoint("https://wns2-par02p.notify.windows.com/w/?token=x")).toBe(true);
    expect(isAllowedEndpoint("http://fcm.googleapis.com/x")).toBe(false);
    expect(isAllowedEndpoint("https://evil.example.com/push.apple.com")).toBe(false);
    expect(isAllowedEndpoint("https://push.apple.com.evil.com/x")).toBe(false);
    expect(isAllowedEndpoint("https://169.254.169.254/latest")).toBe(false);
    expect(isAllowedEndpoint("not a url")).toBe(false);
  });
  it("tags click URLs with the notification id", () => {
    expect(withNotificationId("/tasks?task=t1", "n1")).toBe("/tasks?task=t1&nid=n1");
    expect(withNotificationId("/costs", "n2")).toBe("/costs?nid=n2");
  });
});
