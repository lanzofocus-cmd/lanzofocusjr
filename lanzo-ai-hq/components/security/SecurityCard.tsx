"use client";
import { useEffect, useState } from "react";
import { signOut, useHQ } from "@/lib/database/client";
import { Button, Card, inputCls } from "@/components/ui/primitives";
import { timeAgo } from "@/lib/utilities/status";

type SessionRow = { id: string; created_at: string; last_seen_at: string; expires_at: string; remember: boolean; user_agent: string };
type Me = { session: { id: string }; sessions: SessionRow[]; recovery_codes_remaining: number };

function device(ua: string) {
  const d = /iPhone/.test(ua) ? "iPhone" : /iPad/.test(ua) || (/Macintosh/.test(ua) && /Mobile/.test(ua)) ? "iPad" : /Android/.test(ua) ? "Android" : /Mac/.test(ua) ? "Mac" : /Windows/.test(ua) ? "Windows" : /Linux/.test(ua) ? "Linux" : "Device";
  const b = /Edg\//.test(ua) ? "Edge" : /Firefox\//.test(ua) ? "Firefox" : /Chrome\//.test(ua) ? "Chrome" : /Safari\//.test(ua) ? "Safari" : "Browser";
  return `${d} · ${b}`;
}

async function post(path: string, body: unknown) {
  const r = await fetch(path, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
  return r.json().catch(() => ({ ok: false, error: "Unexpected response" }));
}

/** Password, recovery codes and signed-in devices. */
export function SecurityCard() {
  const toast = useHQ((s) => s.toast);
  const [me, setMe] = useState<Me | null>(null);
  const [mode, setMode] = useState<"idle" | "password" | "codes">("idle");
  const [cur, setCur] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [codes, setCodes] = useState<string[] | null>(null);
  const [busy, setBusy] = useState(false);

  const load = () => fetch("/api/auth/session", { cache: "no-store" }).then((r) => r.json()).then((j) => j.ok && j.data.authenticated && setMe(j.data));
  useEffect(() => {
    load();
  }, []);

  const reset = () => {
    setCur("");
    setNext("");
    setConfirm("");
    setMode("idle");
  };

  return (
    <Card title="Security">
      <div className="space-y-4 text-sm" data-testid="security-card">
        <div className="flex flex-wrap gap-2">
          <Button size="sm" variant="ghost" onClick={() => setMode(mode === "password" ? "idle" : "password")}>Change password</Button>
          <Button size="sm" variant="ghost" onClick={() => setMode(mode === "codes" ? "idle" : "codes")}>New recovery codes</Button>
          <Button size="sm" variant="danger" onClick={() => confirm_("Sign out every device, including this one?") && signOut(true)}>Sign out everywhere</Button>
        </div>
        {me && <p className="text-xs text-slate-400">{me.recovery_codes_remaining} unused recovery code{me.recovery_codes_remaining === 1 ? "" : "s"}.</p>}

        {mode !== "idle" && (
          <form
            className="space-y-3 rounded-xl border border-white/10 p-3"
            onSubmit={async (e) => {
              e.preventDefault();
              setBusy(true);
              if (mode === "password") {
                if (next !== confirm) {
                  setBusy(false);
                  return toast("error", "The new passwords do not match");
                }
                const r = await post("/api/auth/password", { current_password: cur, new_password: next });
                setBusy(false);
                if (!r.ok) return toast("error", r.error);
                setCodes(r.data.recovery_codes);
                toast("ok", "Password changed. Other devices were signed out.");
              } else {
                const r = await post("/api/auth/recovery-codes", { password: cur });
                setBusy(false);
                if (!r.ok) return toast("error", r.error);
                setCodes(r.data.recovery_codes);
              }
              reset();
              load();
            }}
          >
            <input type="password" className={inputCls} placeholder="Current password" autoComplete="current-password" value={cur} onChange={(e) => setCur(e.target.value)} required aria-label="Current password" />
            {mode === "password" && (
              <>
                <input type="password" className={inputCls} placeholder="New password (at least 10 characters)" autoComplete="new-password" value={next} onChange={(e) => setNext(e.target.value)} required minLength={10} aria-label="New password" />
                <input type="password" className={inputCls} placeholder="Confirm new password" autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} required aria-label="Confirm new password" />
              </>
            )}
            <div className="flex gap-2">
              <Button size="sm" disabled={busy}>{mode === "password" ? "Change password" : "Create new codes"}</Button>
              <Button size="sm" variant="subtle" type="button" onClick={reset}>Cancel</Button>
            </div>
            {mode === "codes" && <p className="text-xs text-slate-500">Your old recovery codes stop working.</p>}
          </form>
        )}

        {codes && (
          <div className="rounded-xl border border-cyan-400/20 bg-slate-950/60 p-3">
            <p className="mb-2 text-xs text-cyan-100">New recovery codes. Save them now; they are not shown again.</p>
            <ol className="grid grid-cols-2 gap-1 font-mono text-xs text-cyan-100">{codes.map((c) => <li key={c}>{c}</li>)}</ol>
            <Button size="sm" variant="subtle" className="mt-2" onClick={() => setCodes(null)}>I saved them</Button>
          </div>
        )}

        {me && (
          <div>
            <h3 className="mb-2 text-xs font-semibold uppercase tracking-[0.2em] text-slate-400">Signed-in devices ({me.sessions.length})</h3>
            <ul className="divide-y divide-white/5 rounded-xl border border-white/5">
              {me.sessions.map((s) => (
                <li key={s.id} className="px-3 py-2">
                  <div className="text-slate-200">
                    {device(s.user_agent)} {s.id === me.session.id && <span className="ml-1 rounded bg-cyan-400/15 px-1.5 text-[10px] font-bold text-cyan-200">THIS DEVICE</span>}
                  </div>
                  <div className="text-[11px] text-slate-500">Signed in {timeAgo(s.created_at)} · active {timeAgo(s.last_seen_at)} · {s.remember ? "remembered for 30 days" : "12-hour session"}</div>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </Card>
  );
}

const confirm_ = (q: string) => typeof window !== "undefined" && window.confirm(q);
