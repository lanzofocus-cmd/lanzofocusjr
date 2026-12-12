"use client";
/** CEO action forms: assign a task, send an instruction. Used in the office and on pages. */
import { useState } from "react";
import { api, idemKey, useHQ } from "@/lib/database/client";
import { Button, Field, inputCls } from "@/components/ui/primitives";
import type { TaskPriority } from "@/lib/database/schema";

export function AssignTaskForm({ agentId, onDone }: { agentId?: string; onDone?: () => void }) {
  const snap = useHQ((s) => s.snap);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [assignee, setAssignee] = useState(agentId ?? "__manager__");
  const [priority, setPriority] = useState<TaskPriority>("normal");
  const [deadline, setDeadline] = useState("");
  const [deps, setDeps] = useState<string[]>([]);
  const [budget, setBudget] = useState("");
  const [busy, setBusy] = useState(false);
  // One key per form instance: a double-click or retry can never create two tasks.
  const [key, setKey] = useState(idemKey);
  if (!snap) return null;
  const open = snap.tasks.filter((t) => !["completed", "cancelled", "failed"].includes(t.status));

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    const viaManager = assignee === "__manager__";
    const r = await api(
      "/api/tasks",
      "POST",
      {
        title,
        description,
        assigned_agent_id: viaManager ? null : assignee || null,
        delegate_via_manager: viaManager,
        priority,
        dependencies: deps,
        deadline: deadline ? new Date(deadline).toISOString() : null,
        budget_usd: budget ? Number(budget) : null,
        idempotency_key: key,
      },
      "Task created",
    );
    setBusy(false);
    if (r) {
      setTitle("");
      setDescription("");
      setDeps([]);
      setKey(idemKey());
      onDone?.();
    }
  };

  return (
    <form onSubmit={submit} className="space-y-4">
      <Field label="Title">
        <input required maxLength={160} className={inputCls} value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. Research trending discipline hooks" />
      </Field>
      <Field label="Instructions">
        <textarea rows={4} maxLength={8000} className={inputCls} value={description} onChange={(e) => setDescription(e.target.value)} placeholder="What should be done, and what does 'done' look like?" />
      </Field>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Assign to">
          <select className={inputCls} value={assignee} onChange={(e) => setAssignee(e.target.value)}>
            <option value="__manager__">Delegate via Manager</option>
            {snap.agents
              .filter((a) => a.enabled)
              .map((a) => (
                <option key={a.id} value={a.id}>
                  {a.name} · {a.title}
                </option>
              ))}
            <option value="">Unassigned</option>
          </select>
        </Field>
        <Field label="Priority">
          <select className={inputCls} value={priority} onChange={(e) => setPriority(e.target.value as TaskPriority)}>
            {(["low", "normal", "high", "urgent"] as const).map((p) => (
              <option key={p}>{p}</option>
            ))}
          </select>
        </Field>
        <Field label="Deadline">
          <input type="datetime-local" className={inputCls} value={deadline} onChange={(e) => setDeadline(e.target.value)} />
        </Field>
        <Field label="Task budget (USD)" hint={`Default: $${snap.settings.per_task_limit_usd.toFixed(2)}`}>
          <input type="number" min={0} step={0.05} className={inputCls} value={budget} onChange={(e) => setBudget(e.target.value)} />
        </Field>
      </div>
      {open.length > 0 && (
        <Field label="Depends on" hint="The task only starts once these are completed or approved. Ctrl/Cmd-click to pick several.">
          <select multiple className={`${inputCls} h-24`} value={deps} onChange={(e) => setDeps([...e.target.selectedOptions].map((o) => o.value))}>
            {open.map((t) => (
              <option key={t.id} value={t.id}>
                {t.is_demo ? "[DEMO] " : ""}
                {t.title}
              </option>
            ))}
          </select>
        </Field>
      )}
      <p className="text-xs text-slate-500">
        {snap.worker_online
          ? "A worker is online and will pick this up."
          : "No AI worker is connected yet (Phase 1). The task is stored and queued; it starts once workers are added in Phase 2."}
      </p>
      <div className="flex justify-end">
        <Button disabled={busy || !title.trim()}>{busy ? "Creating…" : "Create task"}</Button>
      </div>
    </form>
  );
}

export function InstructionForm({ agentId, taskId, onDone }: { agentId: string; taskId?: string | null; onDone?: () => void }) {
  const [body, setBody] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    const r = await api("/api/messages", "POST", { agent_id: agentId, body, task_id: taskId ?? null }, "Instruction sent");
    setBusy(false);
    if (r) {
      setBody("");
      onDone?.();
    }
  };
  return (
    <form onSubmit={submit} className="flex gap-2">
      <input required maxLength={8000} className={inputCls} value={body} onChange={(e) => setBody(e.target.value)} placeholder="Send an instruction…" aria-label="Instruction" />
      <Button disabled={busy || !body.trim()}>Send</Button>
    </form>
  );
}
