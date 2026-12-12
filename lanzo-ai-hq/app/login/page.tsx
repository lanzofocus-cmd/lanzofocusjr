"use client";
/** CEO sign-in. All checks happen on the server; this page only collects input. */
import { useEffect, useRef, useState } from "react";

type Step = "signin" | "setup" | "codes" | "recover" | "loading";

async function post(path: string, body: unknown) {
  const r = await fetch(path, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
  const j = await r.json().catch(() => ({ ok: false, error: "Unexpected response" }));
  const retry = Number(r.headers.get("retry-after") || 0);
  return { ...j, status: r.status, retry } as { ok: boolean; data?: Record<string, unknown>; error?: string; status: number; retry: number };
}

function destination() {
  const next = new URLSearchParams(window.location.search).get("next");
  return next && next.startsWith("/") && !next.startsWith("//") && !next.startsWith("/\\") && !next.startsWith("/login") ? next : "/";
}

function waitText(sec: number) {
  if (sec <= 0) return "";
  const m = Math.ceil(sec / 60);
  return m >= 60 ? ` Try again in about ${Math.ceil(m / 60)} h.` : ` Try again in about ${m} min.`;
}

export default function Login() {
  const [step, setStep] = useState<Step>("loading");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [codes, setCodes] = useState<string[]>([]);

  useEffect(() => {
    fetch("/api/auth/session", { cache: "no-store" })
      .then((r) => r.json())
      .then((j) => {
        if (j.ok && j.data.authenticated && j.data.stage === "full") window.location.replace(destination());
        else setStep(j.ok && j.data.stage === "password_change" ? "setup" : "signin");
      })
      .catch(() => setStep("signin"));
  }, []);

  const go = (s: Step) => {
    setError(null);
    setStep(s);
  };

  return (
    <div className="relative grid min-h-dvh place-items-center overflow-hidden px-4 py-10 pt-[max(2.5rem,env(safe-area-inset-top))]">
      <Backdrop />
      <main className="relative w-full max-w-[420px]">
        <div className="mb-8 flex flex-col items-center text-center">
          <img src="/icons/icon-192.png" alt="" className="h-20 w-20 rounded-[22px] shadow-[0_0_60px_-8px_rgba(34,211,238,.9)]" />
          <div className="mt-5 text-xl font-bold tracking-[0.35em] text-white">LANZO</div>
          <div className="mt-1 text-[11px] font-semibold tracking-[0.4em] text-cyan-300/80">AI HEADQUARTERS</div>
        </div>

        <section className="glass-strong rounded-3xl p-6 sm:p-8" aria-live="polite">
          {step === "loading" && <div className="py-10 text-center text-xs uppercase tracking-[0.3em] text-cyan-200/60">Securing connection…</div>}

          {step === "signin" && (
            <SignIn
              busy={busy}
              error={error}
              onSubmit={async (password, remember) => {
                setBusy(true);
                setError(null);
                const r = await post("/api/auth/login", { password, remember });
                setBusy(false);
                if (r.ok) return r.data?.stage === "password_change" ? go("setup") : window.location.replace(destination());
                setError(r.status === 429 ? `Too many attempts.${waitText(r.retry)}` : r.status === 401 ? "Incorrect password." : (r.error ?? "Sign-in failed."));
              }}
              onForgot={() => go("recover")}
            />
          )}

          {step === "setup" && (
            <NewPassword
              title="Create your password"
              subtitle="Your setup credential works only once. Choose a strong, private password to finish securing LANZO AI HQ."
              busy={busy}
              error={error}
              submitLabel="Save and continue"
              onSubmit={async (new_password, remember) => {
                setBusy(true);
                setError(null);
                const r = await post("/api/auth/password", { new_password, remember });
                setBusy(false);
                if (!r.ok) return setError(r.status === 401 || r.status === 403 ? "Your setup session expired. Sign in again." : (r.error ?? "Could not save the password."));
                setCodes((r.data?.recovery_codes as string[]) ?? []);
                go("codes");
              }}
            />
          )}

          {step === "codes" && <RecoveryCodes codes={codes} onDone={() => window.location.replace(destination())} />}

          {step === "recover" && <Recover busy={busy} setBusy={setBusy} onBack={() => go("signin")} />}
        </section>

        <p className="mt-6 text-center text-[11px] text-slate-500">Private system · authorised access only</p>
      </main>
    </div>
  );
}

function Backdrop() {
  return (
    <div aria-hidden className="pointer-events-none absolute inset-0">
      <div className="absolute inset-0 grid-bg opacity-60 [mask-image:radial-gradient(ellipse_at_center,black_20%,transparent_75%)]" />
      <div className="absolute left-1/2 top-1/3 h-[520px] w-[520px] -translate-x-1/2 -translate-y-1/2 rounded-full bg-cyan-500/10 blur-[110px]" />
      <div className="absolute -bottom-40 left-1/4 h-[420px] w-[420px] rounded-full bg-blue-700/20 blur-[120px]" />
      <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-cyan-400/40 to-transparent" />
    </div>
  );
}

const field = "w-full rounded-xl border border-white/10 bg-slate-950/70 px-4 py-3 text-[15px] text-white placeholder:text-slate-500 outline-none transition focus:border-cyan-400/70 focus:ring-4 focus:ring-cyan-400/15";
const primary = "w-full rounded-xl bg-gradient-to-r from-cyan-400 to-blue-500 px-4 py-3 text-sm font-bold tracking-wide text-slate-950 shadow-[0_0_30px_-6px_rgba(34,211,238,.9)] transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50";

function PasswordInput({ id, label, value, onChange, autoComplete, autoFocus }: { id: string; label: string; value: string; onChange: (v: string) => void; autoComplete: string; autoFocus?: boolean }) {
  const [show, setShow] = useState(false);
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-xs font-medium text-slate-300">{label}</label>
      <div className="relative">
        <input
          id={id}
          type={show ? "text" : "password"}
          className={`${field} pr-16`}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          autoComplete={autoComplete}
          autoCapitalize="off"
          autoCorrect="off"
          spellCheck={false}
          autoFocus={autoFocus}
          maxLength={200}
          required
        />
        <button type="button" onClick={() => setShow((s) => !s)} className="absolute right-2 top-1/2 -translate-y-1/2 rounded-lg px-2 py-1 text-[11px] font-semibold text-cyan-300/80 hover:bg-white/5 hover:text-cyan-100" aria-label={show ? "Hide password" : "Show password"}>
          {show ? "Hide" : "Show"}
        </button>
      </div>
    </div>
  );
}

function ErrorLine({ error }: { error: string | null }) {
  return error ? <p role="alert" className="rounded-lg border border-red-400/30 bg-red-500/10 px-3 py-2 text-sm text-red-200">{error}</p> : null;
}

function SignIn({ busy, error, onSubmit, onForgot }: { busy: boolean; error: string | null; onSubmit: (pw: string, remember: boolean) => void; onForgot: () => void }) {
  const [pw, setPw] = useState("");
  const [remember, setRemember] = useState(true);
  return (
    <form className="space-y-5" onSubmit={(e) => (e.preventDefault(), pw && onSubmit(pw, remember))}>
      <div>
        <h1 className="text-lg font-semibold text-white">Sign in</h1>
        <p className="mt-1 text-sm text-slate-400">CEO console access.</p>
      </div>
      <PasswordInput id="password" label="Password" value={pw} onChange={setPw} autoComplete="current-password" autoFocus />
      <label className="flex cursor-pointer select-none items-center gap-2.5 text-sm text-slate-300">
        <input type="checkbox" className="h-4 w-4 accent-cyan-400" checked={remember} onChange={(e) => setRemember(e.target.checked)} />
        Keep me signed in on this device
      </label>
      <ErrorLine error={error} />
      <button className={primary} disabled={busy || !pw}>{busy ? "Signing in…" : "Sign in"}</button>
      <button type="button" onClick={onForgot} className="block w-full text-center text-xs text-slate-400 hover:text-cyan-200">Forgot password?</button>
    </form>
  );
}

function NewPassword({ title, subtitle, busy, error, submitLabel, onSubmit, extra }: { title: string; subtitle: string; busy: boolean; error: string | null; submitLabel: string; onSubmit: (pw: string, remember: boolean) => void; extra?: React.ReactNode }) {
  const [pw, setPw] = useState("");
  const [confirm, setConfirm] = useState("");
  const [local, setLocal] = useState<string | null>(null);
  const strength = pw.length === 0 ? 0 : Math.min(4, Math.floor(pw.length / 4) + (/[^A-Za-z0-9]/.test(pw) ? 1 : 0) + (/[A-Z]/.test(pw) && /[a-z]/.test(pw) ? 1 : 0) - 1);
  return (
    <form
      className="space-y-5"
      onSubmit={(e) => {
        e.preventDefault();
        if (pw.length < 10) return setLocal("Use at least 10 characters.");
        if (pw !== confirm) return setLocal("The passwords do not match.");
        setLocal(null);
        onSubmit(pw, true);
      }}
    >
      <div>
        <h1 className="text-lg font-semibold text-white">{title}</h1>
        <p className="mt-1 text-sm text-slate-400">{subtitle}</p>
      </div>
      {extra}
      <PasswordInput id="new-password" label="New password" value={pw} onChange={setPw} autoComplete="new-password" autoFocus={!extra} />
      <div className="flex gap-1.5" aria-hidden>
        {[0, 1, 2, 3].map((i) => (
          <span key={i} className={`h-1 flex-1 rounded-full ${i < strength ? (strength >= 3 ? "bg-emerald-400" : "bg-cyan-400") : "bg-white/10"}`} />
        ))}
      </div>
      <PasswordInput id="confirm-password" label="Confirm new password" value={confirm} onChange={setConfirm} autoComplete="new-password" />
      <p className="text-xs text-slate-500">At least 10 characters. A passphrase of several words is easiest to remember.</p>
      <ErrorLine error={local ?? error} />
      <button className={primary} disabled={busy}>{busy ? "Saving…" : submitLabel}</button>
    </form>
  );
}

function RecoveryCodes({ codes, onDone }: { codes: string[]; onDone: () => void }) {
  const [saved, setSaved] = useState(false);
  const text = `LANZO AI HQ recovery codes\nEach code works once. Keep them somewhere safe and private.\n\n${codes.join("\n")}\n`;
  const download = () => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: "text/plain" }));
    a.download = "lanzo-ai-hq-recovery-codes.txt";
    a.click();
    URL.revokeObjectURL(a.href);
  };
  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-lg font-semibold text-white">Save your recovery codes</h1>
        <p className="mt-1 text-sm text-slate-400">If you forget your password, one of these codes lets you set a new one. Each works once. They are shown only now.</p>
      </div>
      <ol className="grid grid-cols-1 gap-1.5 rounded-xl border border-cyan-400/20 bg-slate-950/70 p-4 font-mono text-sm text-cyan-100 sm:grid-cols-2" data-testid="recovery-codes">
        {codes.map((c) => <li key={c}>{c}</li>)}
      </ol>
      <div className="grid grid-cols-2 gap-2">
        <button type="button" onClick={() => navigator.clipboard?.writeText(text)} className="rounded-xl border border-cyan-400/30 px-3 py-2.5 text-sm text-cyan-100 hover:bg-cyan-400/10">Copy</button>
        <button type="button" onClick={download} className="rounded-xl border border-cyan-400/30 px-3 py-2.5 text-sm text-cyan-100 hover:bg-cyan-400/10">Download</button>
      </div>
      <label className="flex cursor-pointer select-none items-center gap-2.5 text-sm text-slate-300">
        <input type="checkbox" className="h-4 w-4 accent-cyan-400" checked={saved} onChange={(e) => setSaved(e.target.checked)} />
        I have saved these codes
      </label>
      <button className={primary} disabled={!saved} onClick={onDone}>Enter headquarters</button>
    </div>
  );
}

function Recover({ busy, setBusy, onBack }: { busy: boolean; setBusy: (b: boolean) => void; onBack: () => void }) {
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<number | null>(null);
  const codeRef = useRef<HTMLInputElement>(null);
  if (done !== null)
    return (
      <div className="space-y-5">
        <h1 className="text-lg font-semibold text-white">Password updated</h1>
        <p className="text-sm text-slate-400">You are signed in and every other device was signed out. {done} recovery code{done === 1 ? "" : "s"} left; you can create new ones in Settings.</p>
        <button className={primary} onClick={() => window.location.replace(destination())}>Enter headquarters</button>
      </div>
    );
  return (
    <div className="space-y-5">
      <NewPassword
        title="Reset your password"
        subtitle="Use one of the recovery codes you saved when you set your password."
        busy={busy}
        error={error}
        submitLabel="Reset password"
        extra={
          <div>
            <label htmlFor="code" className="mb-1.5 block text-xs font-medium text-slate-300">Recovery code</label>
            <input id="code" ref={codeRef} className={`${field} font-mono uppercase tracking-wider`} value={code} onChange={(e) => setCode(e.target.value)} placeholder="XXXXX-XXXXX-XXXXX-XXXXX" autoComplete="one-time-code" autoCapitalize="characters" spellCheck={false} maxLength={40} autoFocus required />
          </div>
        }
        onSubmit={async (new_password) => {
          setBusy(true);
          setError(null);
          const r = await post("/api/auth/recover", { code, new_password });
          setBusy(false);
          if (r.ok) return setDone(Number(r.data?.recovery_codes_remaining ?? 0));
          setError(r.status === 429 ? `Too many attempts.${waitText(r.retry)}` : (r.error ?? "Could not reset the password."));
        }}
      />
      <p className="text-xs leading-relaxed text-slate-500">No recovery codes? Whoever runs the server can reset sign-in with <code className="text-slate-400">npm run auth:reset</code> (see docs/security.md).</p>
      <button type="button" onClick={onBack} className="block w-full text-center text-xs text-slate-400 hover:text-cyan-200">Back to sign in</button>
    </div>
  );
}
