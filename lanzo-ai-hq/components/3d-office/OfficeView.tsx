"use client";
/** Office page: the 3D scene plus the HUD (camera presets, layout editor, profile drawer, feed). */
import dynamic from "next/dynamic";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api, useHQ } from "@/lib/database/client";
import type { OfficeState } from "@/lib/database/schema";
import type { Focus } from "./OfficeScene";
import { EmployeeProfile } from "@/components/employee-panels/EmployeeProfile";
import { Button, DemoTag, Icon } from "@/components/ui/primitives";
import { AGENT_STATUS_META, timeAgo } from "@/lib/utilities/status";
import { FloorPlan } from "./FloorPlan";
import { startAmbience } from "./ambience";
import { daylightAt, localHours } from "./daylight";
import { employeeOfWeek } from "@/lib/utilities/content";
import { deviceClass, effectiveQuality, graphicsChoice, hasWebGL, lowPower, setGraphicsChoice, type DeviceClass, type GraphicsChoice } from "@/lib/utilities/device";

const OfficeScene = dynamic(() => import("./OfficeScene"), {
  ssr: false,
  loading: () => <Loading />,
});

const TIME_PRESETS = {
  morning: { label: "Morning", h: 7.6 },
  noon: { label: "Midday", h: 12.5 },
  sunset: { label: "Sunset", h: 16.9 },
  night: { label: "Night", h: 21.5 },
} as const;
type TimeMode = "live" | keyof typeof TIME_PRESETS;

function Loading() {
  return (
    <div className="grid h-full place-items-center">
      <div className="text-center">
        <div className="mx-auto h-10 w-10 animate-spin rounded-full border-2 border-cyan-400/20 border-t-cyan-400" />
        <div className="mt-3 text-xs uppercase tracking-[0.3em] text-cyan-200/70">Entering headquarters</div>
      </div>
    </div>
  );
}

export function OfficeView() {
  const snap = useHQ((s) => s.snap);
  const [selected, setSelected] = useState<string | null>(null);
  const [focus, setFocus] = useState<Focus>({ kind: "overview" });
  const [nonce, setNonce] = useState(0);
  const [editing, setEditing] = useState(false);
  const [labels, setLabels] = useState(true);
  const [draft, setDraft] = useState<OfficeState["workstations"] | null>(null);
  const [deskSel, setDeskSel] = useState<string | null>(null);
  const [feedOpen, setFeedOpen] = useState(true);
  // Device capabilities are only known in the browser; until then nothing heavy is mounted.
  const [dev, setDev] = useState<{ cls: DeviceClass; webgl: boolean; weak: boolean } | null>(null);
  const [view, setView] = useState<"3d" | "2d">("3d");
  const [gfx, setGfx] = useState<GraphicsChoice>("auto");
  const [timeMode, setTimeMode] = useState<TimeMode>("live");
  const [sound, setSound] = useState(false);
  const [clock, setClock] = useState("");
  const ambience = useRef<ReturnType<typeof startAmbience>>(null);
  const tz = snap?.settings.timezone ?? "Asia/Manila";
  const working = snap?.agents.filter((a) => !["idle", "completed", "error"].includes(a.status)).length ?? 0;
  useEffect(() => {
    const tick = () => setClock(new Date().toLocaleTimeString("en-US", { timeZone: tz, hour: "numeric", minute: "2-digit" }));
    tick();
    const t = setInterval(tick, 30_000);
    return () => clearInterval(t);
  }, [tz]);
  useEffect(() => {
    const h = timeMode === "live" ? localHours(new Date(), tz) : TIME_PRESETS[timeMode].h;
    ambience.current?.setActivity(working, daylightAt(h).night);
  }, [working, timeMode, tz, sound]);
  useEffect(() => () => ambience.current?.stop(), []);
  const toggleSound = () => {
    if (ambience.current) {
      ambience.current.stop();
      ambience.current = null;
      setSound(false);
    } else {
      ambience.current = startAmbience();
      setSound(!!ambience.current);
    }
  };

  const go = useCallback((f: Focus) => {
    setFocus(f);
    setNonce((n) => n + 1);
  }, []);

  useEffect(() => {
    // collapse the feed on small screens by default
    if (window.innerWidth < 900) setFeedOpen(false);
    const d = { cls: deviceClass(), webgl: hasWebGL(), weak: lowPower() };
    setDev(d);
    setGfx(graphicsChoice());
    // Phones open on the light 2D plan (the full 3D office is one tap away); no WebGL means 2D only.
    const remembered = sessionStorage.getItem("hq.office.view");
    setView(!d.webgl ? "2d" : remembered === "3d" || remembered === "2d" ? remembered : d.cls === "phone" ? "2d" : "3d");
  }, []);
  const switchView = (v: "3d" | "2d") => {
    sessionStorage.setItem("hq.office.view", v);
    setView(v);
  };

  const select = useCallback(
    (id: string | null) => {
      setSelected(id);
      if (id) go({ kind: "agent", id });
    },
    [go],
  );

  const layout = draft ?? snap?.office.workstations ?? {};
  const dirty = !!draft;

  const feed = useMemo(() => {
    if (!snap) return [];
    const name = (id: string) => (id === "ceo" ? "CEO" : id === "system" ? "System" : (snap.agents.find((a) => a.id === id)?.name ?? id));
    const ev = snap.task_events.map((e) => ({ id: e.id, at: e.created_at, demo: e.is_demo, text: `${name(e.actor)}: ${e.message}`, err: e.type === "error" }));
    const ms = snap.messages.map((m) => ({ id: m.id, at: m.created_at, demo: m.is_demo, text: `${name(m.from)} → ${name(m.to)}: ${m.subject}`, err: m.kind === "problem_report" }));
    return [...ev, ...ms].sort((a, b) => b.at.localeCompare(a.at)).slice(0, 14);
  }, [snap]);

  if (!snap || !dev) return <Loading />;
  const trophy = employeeOfWeek(snap);
  const quality = effectiveQuality(snap.settings.graphics_quality, gfx, dev.cls, dev.weak);
  const is3d = view === "3d" && dev.webgl;

  const startEdit = () => {
    setSelected(null);
    setEditing(true);
    setDraft({ ...snap.office.workstations });
    go({ kind: "overview" });
  };
  const save = async () => {
    if (!draft) return setEditing(false);
    const r = await api("/api/office", "PATCH", { workstations: draft }, "Office layout saved");
    if (r) {
      setDraft(null);
      setEditing(false);
      setDeskSel(null);
    }
  };
  const cancelEdit = () => {
    setDraft(null);
    setEditing(false);
    setDeskSel(null);
  };
  const rotate = () => {
    if (!deskSel || !draft) return;
    const w = draft[deskSel];
    setDraft({ ...draft, [deskSel]: { ...w, rot: ((w.rot + Math.PI / 2 + Math.PI) % (Math.PI * 2)) - Math.PI } });
  };

  return (
    <div className="absolute inset-x-0 top-0 bottom-[var(--tabbar-h)] overflow-hidden" data-testid="office" data-office-view={is3d ? "3d" : "2d"} data-quality={quality}>
      {!is3d ? (
        <FloorPlan snap={snap} layout={layout} selectedId={selected} onSelect={(id) => setSelected(id)} />
      ) : (
      <OfficeScene
        quality={quality}
        hours={timeMode === "live" ? null : TIME_PRESETS[timeMode].h}
        trophyFor={trophy?.agentId ?? null}
        snap={snap}
        layout={layout}
        selectedId={selected}
        focus={focus}
        focusNonce={nonce}
        editing={editing}
        showLabels={labels}
        onSelect={select}
        onSelectDesk={setDeskSel}
        onMoveDesk={(id, x, z) => setDraft((d) => (d ? { ...d, [id]: { ...d[id], x, z } } : d))}
      />
      )}

      {/* Top-left: title + camera presets */}
      <div className="z-20 pointer-events-none absolute left-3 top-14 flex sm:top-5 max-w-[calc(100%-1.5rem)] flex-col gap-2 sm:left-5 sm:top-5">
        <div className="glass pointer-events-auto hidden self-start rounded-xl px-4 py-2.5 sm:block">
          <div className="text-[10px] font-semibold uppercase tracking-[0.3em] text-cyan-300/80">Virtual headquarters</div>
          <div className="text-sm text-slate-300">
            {snap.agents.length} employees · {snap.agents.filter((a) => a.status !== "idle").length} active ·{" "}
            <span className={snap.worker_online ? "text-emerald-300" : "text-amber-200"}>worker {snap.worker_online ? "online" : "offline"}</span>
          </div>
        </div>
        {is3d && <div className="pointer-events-auto flex max-w-[calc(100vw-1.5rem)] gap-1.5 overflow-x-auto sm:max-w-none sm:flex-wrap">
          <Chip onClick={() => { setSelected(null); go({ kind: "overview" }); }}>Overview</Chip>
          {snap.departments.map((d) => (
            <Chip key={d.id} color={d.color} onClick={() => go({ kind: "dept", id: d.id })}>
              {d.name}
            </Chip>
          ))}
        </div>}
      </div>

      {/* Top-right: tools */}
      <div className="z-20 absolute right-3 top-3 flex gap-1.5 sm:right-5 sm:top-5">
        {!editing ? (
          <>
            {dev.webgl && (
              <Button size="sm" variant={is3d ? "subtle" : "primary"} onClick={() => switchView(is3d ? "2d" : "3d")} data-testid="toggle-3d">
                {is3d ? "2D plan" : "Launch 3D office"}
              </Button>
            )}
            {is3d && (
              <select
                aria-label="Graphics quality on this device"
                title="Graphics quality on this device"
                className="glass rounded-lg px-2 py-1 text-xs text-slate-200 outline-none"
                value={gfx}
                onChange={(e) => {
                  const v = e.target.value as GraphicsChoice;
                  setGraphicsChoice(v);
                  setGfx(v);
                }}
              >
                <option value="auto">Auto ({effectiveQuality(snap.settings.graphics_quality, "auto", dev.cls, dev.weak)})</option>
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
              </select>
            )}
            {is3d && (
              <select aria-label="Time of day" title="Time of day in the office" className="glass rounded-lg px-2 py-1 text-xs text-slate-200 outline-none" value={timeMode} onChange={(e) => setTimeMode(e.target.value as TimeMode)} data-testid="time-of-day">
                <option value="live">Live ({clock})</option>
                {Object.entries(TIME_PRESETS).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
              </select>
            )}
            {is3d && (
              <Button size="sm" variant="subtle" onClick={toggleSound} aria-pressed={sound} aria-label={sound ? "Turn office sound off" : "Turn office sound on"} title="Office sound" data-testid="sound-toggle">
                <Icon name={sound ? "sound" : "mute"} className="h-3.5 w-3.5" />
              </Button>
            )}
            {is3d && <Button size="sm" variant="subtle" onClick={() => setLabels((l) => !l)} aria-pressed={labels}>
              Labels {labels ? "on" : "off"}
            </Button>}
            {is3d && dev.cls !== "phone" && (
              <Button size="sm" variant="ghost" onClick={startEdit}>
                <Icon name="move" className="h-3.5 w-3.5" /> Edit layout
              </Button>
            )}
          </>
        ) : (
          <div className="glass flex flex-wrap items-center gap-1.5 rounded-xl p-1.5">
            <span className="px-2 text-xs text-amber-200">Drag desks to move{deskSel ? ` · ${snap.agents.find((a) => a.id === deskSel)?.name}` : ""}</span>
            <Button size="sm" variant="subtle" disabled={!deskSel} onClick={rotate}>Rotate 90°</Button>
            <Button size="sm" variant="subtle" onClick={async () => { await api("/api/office", "DELETE", undefined, "Layout reset to default"); cancelEdit(); }}>Reset</Button>
            <Button size="sm" variant="subtle" onClick={cancelEdit}>Cancel</Button>
            <Button size="sm" onClick={save} disabled={!dirty}>Save layout</Button>
          </div>
        )}
      </div>

      {/* Bottom-left: roster */}
      {!editing && (
        <div className="z-20 absolute bottom-3 left-3 right-3 flex gap-1.5 overflow-x-auto pb-1 sm:bottom-5 sm:left-5 sm:right-auto sm:max-w-[60%]">
          {snap.agents.map((a) => {
            const m = AGENT_STATUS_META[a.status];
            return (
              <button key={a.id} onClick={() => select(a.id)} data-roster={a.id} className={`glass flex shrink-0 items-center gap-2 rounded-xl px-3 py-2 text-left transition hover:border-cyan-300/50 ${selected === a.id ? "border-cyan-300/70" : ""}`}>
                <span className="h-2 w-2 rounded-full" style={{ background: m.color, boxShadow: `0 0 8px ${m.color}` }} />
                <span>
                  <span className="block text-xs font-semibold text-white">{a.name}</span>
                  <span className="block text-[10px]" style={{ color: m.color }}>{m.label}</span>
                </span>
              </button>
            );
          })}
        </div>
      )}

      {/* Bottom-right: live activity feed */}
      {!selected && !editing && (
        <div className="z-20 absolute bottom-20 right-3 w-[min(22rem,calc(100%-1.5rem))] sm:right-5 xl:bottom-5">
          <div className="glass rounded-2xl">
            <button className="flex w-full items-center justify-between px-4 py-2.5 text-[11px] font-semibold uppercase tracking-[0.18em] text-cyan-200/80" onClick={() => setFeedOpen((o) => !o)}>
              Activity feed <span className="text-slate-500">{feedOpen ? "−" : "+"}</span>
            </button>
            {feedOpen && (
              <ul className="max-h-64 space-y-2 overflow-y-auto px-4 pb-3">
                {feed.map((f) => (
                  <li key={f.id} className="text-xs">
                    <span className="text-slate-500">{timeAgo(f.at)}</span> <DemoTag show={f.demo} />
                    <div className={f.err ? "text-red-200" : "text-slate-300"}>{f.text}</div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}

      {/* Profile drawer */}
      {selected && !editing && (
        <aside className="glass-strong absolute inset-x-0 bottom-0 top-auto z-30 max-h-[70%] overflow-hidden rounded-t-2xl sm:inset-y-3 sm:left-auto sm:right-3 sm:top-3 sm:max-h-none sm:w-[400px] sm:rounded-2xl">
          <EmployeeProfile agentId={selected} onClose={() => { setSelected(null); go({ kind: "overview" }); }} />
        </aside>
      )}
    </div>
  );
}

function Chip({ children, onClick, color = "#22d3ee" }: { children: React.ReactNode; onClick: () => void; color?: string }) {
  return (
    <button onClick={onClick} className="glass rounded-lg px-2.5 py-1 text-[11px] font-medium text-slate-200 transition hover:text-white" style={{ boxShadow: `inset 0 -2px 0 ${color}66` }}>
      {children}
    </button>
  );
}
