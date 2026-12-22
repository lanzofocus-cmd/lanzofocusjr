"use client";
/**
 * The 3D headquarters. Everything visible is derived from the HQ snapshot:
 * employees, their statuses, desks (office_state), departments and the wall display.
 */
import * as THREE from "three";
import { Suspense, useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame, useThree, type ThreeEvent } from "@react-three/fiber";
import { CameraControls, AdaptiveDpr, PerformanceMonitor } from "@react-three/drei";
import { EffectComposer, Bloom, Vignette } from "@react-three/postprocessing";
import type { HQSnapshot, OfficeState } from "@/lib/database/schema";
import { Building, FLOOR } from "./Environment";
import { Skyline } from "./Skyline";
import { applyDaylight, daylightAt, hazeColor, localHours } from "./daylight";
import { DepartmentZone } from "@/components/departments/DepartmentZone";
import { Workstation } from "@/components/workstations/Workstation";
import { Character } from "@/components/characters/Character";

export type Focus = { kind: "overview" } | { kind: "agent"; id: string } | { kind: "dept"; id: string };

type Props = {
  snap: HQSnapshot;
  layout: OfficeState["workstations"];
  selectedId: string | null;
  focus: Focus;
  focusNonce: number;
  editing: boolean;
  showLabels: boolean;
  onSelect: (id: string | null) => void;
  onMoveDesk: (id: string, x: number, z: number) => void;
  onSelectDesk: (id: string) => void;
  /** Quality after device capping (lib/utilities/device.ts). */
  quality: "low" | "medium" | "high";
  /** Local hour to show (0-24) instead of the live clock, or null/undefined for live. */
  hours?: number | null;
  /** Agent id whose desk gets the employee-of-the-week trophy. */
  trophyFor?: string | null;
};

const OVERVIEW = { pos: new THREE.Vector3(0, 19, 26), target: new THREE.Vector3(0, 0, -2.5) };

/** Character home = 0.8 m in front of its desk; it faces the monitor. */
export function homeFor(ws: { x: number; z: number; rot: number }) {
  return { pos: new THREE.Vector3(ws.x + Math.sin(ws.rot) * 0.8, 0, ws.z + Math.cos(ws.rot) * 0.8), heading: ws.rot + Math.PI };
}

export default function OfficeScene(props: Props) {
  const quality = props.quality;
  const [degraded, setDegraded] = useState(false);
  // If the frame rate keeps dropping, step down one level (high -> medium -> low).
  const q = degraded ? (quality === "high" ? "medium" : "low") : quality;
  return (
    <Canvas
      dpr={q === "high" ? [1, 2] : q === "medium" ? [1, 1.5] : 1}
      shadows={q !== "low"}
      gl={{ antialias: q !== "low", powerPreference: q === "low" ? "low-power" : "high-performance", alpha: false }}
      camera={{ position: OVERVIEW.pos.toArray(), fov: 42, near: 0.5, far: 2600 }}
      onPointerMissed={() => !props.editing && props.onSelect(null)}
      data-testid="office-canvas"
    >
      <color attach="background" args={["#d9a985"]} />
      {/* Haze over the city: the office (within ~60 m) stays clear, the skyline fades out. Its colour follows the time of day. */}
      <fog attach="fog" args={["#d4ab8d", 180, q === "low" ? 850 : 1500]} />
      {/* Step down only after a sustained drop, not a single slow moment while the scene loads. */}
      <PerformanceMonitor bounds={() => [30, 55]} onDecline={() => setDegraded(true)} />
      <AdaptiveDpr pixelated={false} />
      <Lights quality={q} timeZone={props.snap.settings.timezone} hours={props.hours} />
      <Skyline quality={q} />
      <Suspense fallback={null}>
        <SceneContent {...props} quality={q} />
      </Suspense>
      {q !== "low" && (
        <EffectComposer multisampling={q === "high" ? 4 : 0}>
          <Bloom mipmapBlur intensity={0.3} luminanceThreshold={0.9} luminanceSmoothing={0.15} />
          <Vignette eskil={false} offset={0.3} darkness={0.45} />
        </EffectComposer>
      )}
    </Canvas>
  );
}

/**
 * Sun (or moon) through the windows with real shadows above "low", sky fill and the office's own
 * ceiling lights, all following the local time of day (daylight.ts). Updates twice a minute.
 */
function Lights({ quality, timeZone, hours }: { quality: string; timeZone: string; hours?: number | null }) {
  const map = quality === "high" ? 4096 : 2048;
  const sun = useRef<THREE.DirectionalLight>(null);
  const hemi = useRef<THREE.HemisphereLight>(null);
  const fill = useRef<THREE.DirectionalLight>(null);
  const amb = useRef<THREE.AmbientLight>(null);
  const lamps = useRef<(THREE.PointLight | null)[]>([]);
  const last = useRef(-1);
  const { scene } = useThree();
  useFrame(({ clock }) => {
    const t = clock.elapsedTime;
    if (last.current >= 0 && t - last.current < 30 && hours == null) return;
    if (last.current >= 0 && t - last.current < 0.5) return;
    last.current = t;
    const d = daylightAt(hours ?? localHours(new Date(), timeZone));
    applyDaylight(d);
    const day = 1 - d.night;
    if (sun.current) {
      sun.current.position.copy(d.dir).multiplyScalar(70);
      sun.current.color.copy(d.sunColor);
      sun.current.intensity = 0.35 + 3.05 * day;
    }
    if (hemi.current) {
      hemi.current.color.set("#ffe9d2").lerp(new THREE.Color("#5b6c96"), d.night);
      hemi.current.groundColor.set("#6d5c4c").lerp(new THREE.Color("#2a2420"), d.night);
      hemi.current.intensity = 0.4 + 0.2 * day;
    }
    if (fill.current) fill.current.intensity = 0.1 + 0.25 * day;
    if (amb.current) amb.current.intensity = quality === "low" ? 0.15 + 0.35 * d.night : 0.15;
    for (const l of lamps.current) if (l) l.intensity = 4 + 2.5 * d.night;
    const haze = hazeColor(d);
    if (scene.fog instanceof THREE.Fog) scene.fog.color.copy(haze);
    if (scene.background instanceof THREE.Color) scene.background.copy(haze);
  });
  return (
    <>
      <hemisphereLight ref={hemi} args={["#ffe9d2", "#6d5c4c", 0.6]} />
      <ambientLight ref={amb} intensity={0.15} color="#ffffff" />
      <directionalLight
        ref={sun}
        position={[-56, 38, -24]}
        intensity={3.4}
        color="#ffc995"
        castShadow={quality !== "low"}
        shadow-mapSize-width={map}
        shadow-mapSize-height={map}
        shadow-camera-left={-34}
        shadow-camera-right={34}
        shadow-camera-top={34}
        shadow-camera-bottom={-34}
        shadow-camera-near={10}
        shadow-camera-far={160}
        shadow-bias={-0.0004}
        shadow-normalBias={0.03}
      />
      <directionalLight ref={fill} position={[40, 30, 50]} intensity={0.35} color="#b9d3ff" />
      {quality !== "low" &&
        [
          [-13, 3.6, 1, 16],
          [0, 3.6, 1, 16],
          [13, 3.6, 1, 16],
          [0, 3.6, 11, 18],
        ].map(([x, y, z, dist], i) => <pointLight key={i} ref={(l) => void (lamps.current[i] = l)} position={[x, y, z]} color="#ffdcb4" intensity={4} distance={dist} />)}
    </>
  );
}

/** Lets solid meshes in the office cast and receive shadows (glass and decals do not). */
function useShadowCasting(root: React.RefObject<THREE.Group | null>, enabled: boolean) {
  useEffect(() => {
    root.current?.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      const mat = m.material as THREE.Material;
      const solid = !mat.transparent && !(mat as THREE.MeshBasicMaterial).isMeshBasicMaterial;
      m.castShadow = enabled && solid && m.name !== "floor";
      m.receiveShadow = enabled && solid;
    });
  });
}

function SceneContent({ snap, layout, selectedId, focus, focusNonce, editing, showLabels, onSelect, onMoveDesk, onSelectDesk, quality, trophyFor }: Props & { quality: "low" | "medium" | "high" }) {
  const controls = useRef<CameraControls>(null);
  const charRefs = useRef(new Map<string, THREE.Object3D>());
  const [dragId, setDragId] = useState<string | null>(null);
  const { gl, camera, size } = useThree();
  const shadowRoot = useRef<THREE.Group>(null);
  useShadowCasting(shadowRoot, quality !== "low");

  // Test/automation hook: project a desk's floor position to screen pixels (used by e2e tests).
  useEffect(() => {
    const w = window as unknown as { __HQ_OFFICE__?: { projectDesk: (id: string) => { x: number; y: number } | null } };
    w.__HQ_OFFICE__ = {
      projectDesk: (id) => {
        const ws = layout[id];
        if (!ws) return null;
        const v = new THREE.Vector3(ws.x, 0.77, ws.z).project(camera);
        const r = gl.domElement.getBoundingClientRect();
        return { x: r.left + ((v.x + 1) / 2) * size.width, y: r.top + ((1 - v.y) / 2) * size.height };
      },
    };
  }, [layout, camera, gl, size]);

  const homes = useMemo(() => {
    const m = new Map<string, { pos: THREE.Vector3; heading: number }>();
    for (const a of snap.agents) {
      const ws = layout[a.id];
      if (ws) m.set(a.id, homeFor(ws));
    }
    return m;
  }, [snap.agents, layout]);

  // Walk target for communicating employees: the recipient of their most recent message.
  const walkTargets = useMemo(() => {
    const m = new Map<string, THREE.Vector3>();
    for (const a of snap.agents) {
      if (a.status !== "communicating") continue;
      const last = [...snap.messages].filter((x) => x.from === a.id && x.to !== "ceo").sort((x, y) => y.created_at.localeCompare(x.created_at))[0];
      const to = last && homes.get(last.to);
      const from = homes.get(a.id);
      if (to && from) {
        const dir = new THREE.Vector3().subVectors(from.pos, to.pos).setY(0).normalize();
        m.set(a.id, to.pos.clone().addScaledVector(dir, 1.1));
      }
    }
    return m;
  }, [snap.agents, snap.messages, homes]);

  // Camera transitions
  useEffect(() => {
    const c = controls.current;
    if (!c) return;
    if (focus.kind !== "agent") c.setFocalOffset(0, 0, 0, true);
    if (focus.kind === "overview") {
      // Portrait screens need a longer shot to fit the floor width.
      const k = size.width < size.height ? 1.9 : 1;
      const eye = OVERVIEW.target.clone().add(OVERVIEW.pos.clone().sub(OVERVIEW.target).multiplyScalar(k));
      c.setLookAt(...eye.toArray(), ...OVERVIEW.target.toArray(), true);
    } else if (focus.kind === "agent") {
      const obj = charRefs.current.get(focus.id);
      const h = homes.get(focus.id);
      const p = obj ? obj.position.clone() : h?.pos;
      if (!p) return;
      // Three-quarter view from the desk side so both the employee and the monitor are visible.
      const hd = h?.heading ?? 0;
      const fwd = new THREE.Vector3(Math.sin(hd), 0, Math.cos(hd)); // towards the desk
      const side = new THREE.Vector3(fwd.z, 0, -fwd.x);
      const look = p.clone().addScaledVector(fwd, 0.4).setY(1.1);
      const eye = look.clone().addScaledVector(fwd, 3.6).addScaledVector(side, 3.4).setY(3.6);
      c.setLookAt(eye.x, eye.y, eye.z, look.x, look.y, look.z, true);
      // Shift the subject left of centre so the profile drawer does not cover it (desktop only).
      if (size.width > 900) c.setFocalOffset(1.6, 0, 0, true);
    } else {
      const d = snap.departments.find((x) => x.id === focus.id);
      if (!d) return;
      c.setLookAt(d.zone.x, 11, d.zone.z + 13, d.zone.x, 0.5, d.zone.z, true);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [focusNonce]);

  // Keep the camera inside the tower: never through the side or back walls, never under the
  // floor. The open camera side (a cutaway) may extend out in front, as in building games.
  useEffect(() => {
    controls.current?.setBoundary(new THREE.Box3(new THREE.Vector3(FLOOR.cx - FLOOR.w / 2 + 1, 0, FLOOR.cz - FLOOR.d / 2 + 1), new THREE.Vector3(FLOOR.cx + FLOOR.w / 2 - 1, 6, FLOOR.cz + FLOOR.d / 2)));
  }, []);
  useFrame(() => {
    const c = controls.current;
    if (!c) return;
    const p = c.camera.position;
    const x = THREE.MathUtils.clamp(p.x, FLOOR.cx - FLOOR.w / 2 + 0.6, FLOOR.cx + FLOOR.w / 2 - 0.6);
    const z = Math.max(p.z, FLOOR.cz - FLOOR.d / 2 + 1.2);
    const y = Math.max(p.y, 0.6);
    if (x !== p.x || y !== p.y || z !== p.z) c.setPosition(x, y, z, false);
  });

  useEffect(() => {
    if (controls.current) controls.current.enabled = !dragId;
  }, [dragId]);

  const floorMove = (e: ThreeEvent<PointerEvent>) => {
    if (!dragId) return;
    e.stopPropagation();
    const snapTo = (v: number) => Math.round(v * 2) / 2;
    const x = THREE.MathUtils.clamp(snapTo(e.point.x), FLOOR.cx - FLOOR.w / 2 + 2, FLOOR.cx + FLOOR.w / 2 - 2);
    const z = THREE.MathUtils.clamp(snapTo(e.point.z), FLOOR.cz - FLOOR.d / 2 + 2, FLOOR.cz + FLOOR.d / 2 - 2);
    onMoveDesk(dragId, x, z);
  };
  const endDrag = () => {
    if (dragId) {
      setDragId(null);
      gl.domElement.style.cursor = "";
    }
  };

  const tasksById = useMemo(() => new Map(snap.tasks.map((t) => [t.id, t])), [snap.tasks]);

  return (
    <>
      <CameraControls
        ref={controls}
        makeDefault
        minDistance={4}
        maxDistance={58}
        maxPolarAngle={Math.PI * 0.46}
        smoothTime={0.6}
        dollyToCursor
      />
      <group ref={shadowRoot}>
      <Building snap={snap} quality={quality} />

      {snap.departments.map((d) => {
        const staff = snap.agents.filter((a) => a.department_id === d.id);
        return <DepartmentZone key={d.id} dept={d} staff={staff.length} active={staff.filter((a) => a.status !== "idle" && a.status !== "completed").length} />;
      })}

      {/* Invisible drag plane, only active while moving a desk */}
      {editing && (
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.005, FLOOR.cz]} onPointerMove={floorMove} onPointerUp={endDrag} onPointerLeave={endDrag}>
          <planeGeometry args={[FLOOR.w * 1.5, FLOOR.d * 1.5]} />
          <meshBasicMaterial transparent opacity={0} depthWrite={false} />
        </mesh>
      )}

      {snap.agents.map((a) => {
        const ws = layout[a.id];
        const home = homes.get(a.id);
        if (!ws || !home) return null;
        return (
          <group key={a.id}>
            <Workstation
              agent={a}
              task={a.current_task_id ? tasksById.get(a.current_task_id) : undefined}
              position={[ws.x, 0, ws.z]}
              rotation={ws.rot}
              selected={selectedId === a.id}
              trophy={trophyFor === a.id}
              editing={editing}
              dragging={dragId === a.id}
              onPointerDown={
                editing
                  ? (e) => {
                      e.stopPropagation();
                      setDragId(a.id);
                      onSelectDesk(a.id);
                      gl.domElement.style.cursor = "grabbing";
                    }
                  : undefined
              }
              onClick={
                editing
                  ? undefined
                  : (e) => {
                      e.stopPropagation();
                      onSelect(a.id);
                    }
              }
            />
            <Character
                agent={a}
                home={home.pos}
                heading={home.heading}
                walkTarget={walkTargets.get(a.id) ?? null}
                selected={selectedId === a.id}
                isDemoStatus={snap.agent_status_source[a.id] === "demo"}
                showLabel={showLabels}
                hidden={editing}
                onSelect={(id) => onSelect(id)}
                registerRef={(id, o) => (o ? charRefs.current.set(id, o) : charRefs.current.delete(id))}
              />
          </group>
        );
      })}
      </group>
    </>
  );
}
