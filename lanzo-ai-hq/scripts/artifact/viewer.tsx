/**
 * Standalone, read-only viewer of the 3D office, published as a private claude.ai artifact so it
 * can be opened without the app running. It renders the same scene components as /office with a
 * snapshot of the DEMO company baked in (no database, no API, no credentials).
 * Built by scripts/artifact/build.mjs.
 */
import { createRoot } from "react-dom/client";
import { useEffect, useMemo, useState } from "react";
import OfficeScene, { type Focus } from "@/components/3d-office/OfficeScene";
import type { HQSnapshot } from "@/lib/database/schema";
import { AGENT_STATUS_META } from "@/lib/utilities/status";
import { deviceClass, effectiveQuality, lowPower } from "@/lib/utilities/device";
import { employeeOfWeek } from "@/lib/utilities/content";

const TIMES = { live: null, morning: 7.6, noon: 12.5, sunset: 16.9, night: 21.5 } as const;

declare const __SNAPSHOT__: HQSnapshot;
const snap = __SNAPSHOT__;

function App() {
  const [selectedId, setSelected] = useState<string | null>(null);
  const [focus, setFocus] = useState<Focus>({ kind: "overview" });
  const [nonce, setNonce] = useState(0);
  const [time, setTime] = useState<keyof typeof TIMES>("live");
  const trophy = useMemo(() => employeeOfWeek(snap), []);
  useEffect(() => document.getElementById("loading")?.remove(), []);
  const quality = useMemo(() => effectiveQuality(snap.settings.graphics_quality, "auto", deviceClass(), lowPower()), []);
  const go = (f: Focus) => {
    setFocus(f);
    setNonce((n) => n + 1);
  };
  const select = (id: string | null) => {
    setSelected(id);
    if (id) go({ kind: "agent", id });
  };
  const agent = snap.agents.find((a) => a.id === selectedId);
  const task = agent?.current_task_id ? snap.tasks.find((t) => t.id === agent.current_task_id) : undefined;
  const dept = agent && snap.departments.find((d) => d.id === agent.department_id);
  const st = agent && AGENT_STATUS_META[agent.status];
  return (
    <>
      <div id="scene">
        <OfficeScene
          snap={snap}
          layout={snap.office.workstations}
          selectedId={selectedId}
          focus={focus}
          focusNonce={nonce}
          editing={false}
          showLabels
          onSelect={select}
          onMoveDesk={() => {}}
          onSelectDesk={() => {}}
          quality={quality}
          hours={TIMES[time]}
          trophyFor={trophy?.agentId ?? null}
        />
      </div>
      <header>
        <h1>LANZO HQ <span>· floor 50 of 100</span></h1>
        <nav>
          <select aria-label="Time of day" value={time} onChange={(e) => setTime(e.target.value as keyof typeof TIMES)}>
            <option value="live">Live time</option>
            <option value="morning">Morning</option>
            <option value="noon">Midday</option>
            <option value="sunset">Sunset</option>
            <option value="night">Night</option>
          </select>
          <button className={focus.kind === "overview" ? "on" : ""} onClick={() => { setSelected(null); go({ kind: "overview" }); }}>Overview</button>
          {snap.departments.map((d) => (
            <button key={d.id} className={focus.kind === "dept" && focus.id === d.id ? "on" : ""} style={{ borderColor: d.color }} onClick={() => { setSelected(null); go({ kind: "dept", id: d.id }); }}>
              {d.name}
            </button>
          ))}
        </nav>
      </header>
      {agent && st && (
        <aside>
          <button className="x" aria-label="Close" onClick={() => select(null)}>×</button>
          <h2 style={{ color: agent.color }}>{agent.name}</h2>
          <p className="role">{agent.title}{dept ? ` · ${dept.name}` : ""}</p>
          <p><span className="dot" style={{ background: st.color }} /> {st.label}</p>
          <p className="task">{task ? task.title : "No active task"}</p>
          <p className="small">{agent.personality}</p>
        </aside>
      )}
      <footer>Demo snapshot · view only · drag to look around, tap a worker</footer>
    </>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
