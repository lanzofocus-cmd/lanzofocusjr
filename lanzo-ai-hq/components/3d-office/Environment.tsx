"use client";
/**
 * The building: floor with a fading grid, glass curtain walls, light pillars, the central
 * holographic command table, a server wall and a huge wall display that shows LIVE company
 * numbers from the snapshot.
 */
import * as THREE from "three";
import { useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import { Grid } from "@react-three/drei";
import type { HQSnapshot } from "@/lib/database/schema";
import { drawText, useTextTexture } from "./textures";

export const FLOOR = { w: 50, d: 40, cx: 0, cz: 2 };
/** The HQ is this floor of a TOTAL_FLOORS tower (the city around it is in Skyline.tsx). */
export const FLOOR_NUMBER = 50;
export const TOTAL_FLOORS = 100;

export function Building({ snap, quality }: { snap: HQSnapshot; quality: "low" | "medium" | "high" }) {
  return (
    <group>
      <Floor />
      <GlassWalls />
      <Pillars />
      <WallDisplay snap={snap} />
      <CommandTable />
      <ServerWall lights={quality !== "low"} />
      <Plants />
    </group>
  );
}

function Floor() {
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[FLOOR.cx, 0, FLOOR.cz]} receiveShadow name="floor">
        <planeGeometry args={[FLOOR.w, FLOOR.d]} />
        <meshStandardMaterial color="#070b16" roughness={0.42} metalness={0.6} />
      </mesh>
      <Grid
        position={[FLOOR.cx, 0.003, FLOOR.cz]}
        args={[FLOOR.w, FLOOR.d]}
        cellSize={1}
        cellThickness={0.5}
        cellColor="#0e3a5c"
        sectionSize={5}
        sectionThickness={1}
        sectionColor="#0891b2"
        fadeDistance={60}
        fadeStrength={1.5}
        infiniteGrid={false}
      />
    </group>
  );
}

function GlassWalls() {
  const glass = useMemo(() => new THREE.MeshStandardMaterial({ color: "#0ea5e9", transparent: true, opacity: 0.06, roughness: 0.05, metalness: 0.9, side: THREE.DoubleSide, depthWrite: false }), []);
  const frame = useMemo(() => new THREE.MeshBasicMaterial({ color: "#22d3ee", toneMapped: false, transparent: true, opacity: 0.55 }), []);
  const H = 7.5;
  const back = FLOOR.cz - FLOOR.d / 2;
  const left = FLOOR.cx - FLOOR.w / 2;
  const right = FLOOR.cx + FLOOR.w / 2;
  const panels: { pos: [number, number, number]; rot: number; w: number }[] = [];
  for (let x = left; x < right - 0.01; x += 5) panels.push({ pos: [x + 2.5, H / 2, back], rot: 0, w: 5 });
  for (let z = back; z < FLOOR.cz + FLOOR.d / 2 - 0.01; z += 5) {
    panels.push({ pos: [left, H / 2, z + 2.5], rot: Math.PI / 2, w: 5 });
    panels.push({ pos: [right, H / 2, z + 2.5], rot: Math.PI / 2, w: 5 });
  }
  return (
    <group>
      {panels.map((p, i) => (
        <group key={i} position={p.pos} rotation={[0, p.rot, 0]}>
          <mesh material={glass}>
            <planeGeometry args={[p.w, H]} />
          </mesh>
          <mesh position={[-p.w / 2, 0, 0]} material={frame}>
            <boxGeometry args={[0.05, H, 0.05]} />
          </mesh>
          <mesh position={[0, H / 2, 0]} material={frame}>
            <boxGeometry args={[p.w, 0.04, 0.04]} />
          </mesh>
          <mesh position={[0, -H / 2 + 0.02, 0]} material={frame}>
            <boxGeometry args={[p.w, 0.03, 0.03]} />
          </mesh>
        </group>
      ))}
    </group>
  );
}

function Pillars() {
  const pts: [number, number][] = [[-19, -6], [19, -6], [-19, 7], [19, 7], [-11.5, -14], [11.5, -14]];
  return (
    <group>
      {pts.map(([x, z]) => (
        <group key={`${x},${z}`} position={[x, 0, z]}>
          <mesh position={[0, 2.5, 0]}>
            <boxGeometry args={[0.6, 5, 0.6]} />
            <meshStandardMaterial color="#0b1020" metalness={0.7} roughness={0.3} />
          </mesh>
          <mesh position={[0, 2.5, 0.305]}>
            <boxGeometry args={[0.06, 4.6, 0.01]} />
            <meshBasicMaterial color="#38bdf8" toneMapped={false} />
          </mesh>
        </group>
      ))}
    </group>
  );
}

function WallDisplay({ snap }: { snap: HQSnapshot }) {
  const real = snap.tasks.filter((t) => !t.is_demo);
  const all = snap.tasks;
  const inProg = all.filter((t) => t.status === "in_progress").length;
  const queued = all.filter((t) => t.status === "queued" || t.status === "pending").length;
  const done = all.filter((t) => t.status === "completed" || t.status === "approved").length;
  const approvals = snap.approvals.filter((a) => a.status === "pending").length;
  const active = snap.agents.filter((a) => a.status !== "idle" && a.status !== "completed").length;
  const key = [inProg, queued, done, approvals, active, real.length, snap.worker_online].join("|");
  const tex = useTextTexture(2048, 640, key, (c) => {
    const ctx = c.getContext("2d")!;
    drawText(c, [{ text: "LANZO AI HQ", size: 120, color: "#ecfeff", weight: 900, letterSpacing: 30, glow: "#22d3ee" }, { text: `AUTONOMOUS CONTENT COMPANY · FLOOR ${FLOOR_NUMBER} OF ${TOTAL_FLOORS}`, size: 40, color: "#67e8f9", weight: 600, letterSpacing: 12 }], { align: "center", pad: 40, bg: "rgba(8,47,73,0.6)", border: "#22d3eeaa" });
    const stats: [string, number, string][] = [["ACTIVE EMPLOYEES", active, "#22d3ee"], ["IN PROGRESS", inProg, "#38bdf8"], ["QUEUED", queued, "#a78bfa"], ["COMPLETED", done, "#34d399"], ["APPROVALS", approvals, "#fbbf24"]];
    const colW = c.width / stats.length;
    stats.forEach(([label, v, col], i) => {
      const cx = colW * i + colW / 2;
      ctx.textAlign = "center";
      ctx.fillStyle = col;
      ctx.shadowColor = col;
      ctx.shadowBlur = 30;
      ctx.font = "800 150px Inter, system-ui, sans-serif";
      ctx.fillText(String(v), cx, 300);
      ctx.shadowBlur = 0;
      ctx.fillStyle = "#94a3b8";
      ctx.font = "700 34px Inter, system-ui, sans-serif";
      ctx.fillText(label, cx, 470);
    });
    ctx.textAlign = "center";
    ctx.font = "600 30px Inter, system-ui, sans-serif";
    ctx.fillStyle = snap.worker_online ? "#34d399" : "#fbbf24";
    ctx.fillText(snap.worker_online ? "● AI WORKER ONLINE" : "● AI WORKER OFFLINE · INCLUDES DEMO DATA", c.width / 2, 560);
  });
  const z = FLOOR.cz - FLOOR.d / 2 + 0.15;
  return (
    <group position={[0, 4.2, z]}>
      <mesh>
        <planeGeometry args={[19.2, 6]} />
        <meshBasicMaterial map={tex} transparent toneMapped={false} />
      </mesh>
      <pointLight position={[0, 0, 2]} color="#22d3ee" intensity={6} distance={14} />
    </group>
  );
}

function CommandTable() {
  const globe = useRef<THREE.Mesh>(null);
  const rings = useRef<THREE.Group>(null);
  useFrame((_, dt) => {
    if (globe.current) globe.current.rotation.y += dt * 0.35;
    if (rings.current) {
      rings.current.rotation.y -= dt * 0.6;
      rings.current.rotation.x = Math.sin(performance.now() / 3000) * 0.2;
    }
  });
  return (
    <group position={[2.6, 0, -9.2]} scale={0.85}>
      <mesh position={[0, 0.45, 0]}>
        <cylinderGeometry args={[1.6, 1.8, 0.9, 48]} />
        <meshStandardMaterial color="#0b1222" metalness={0.8} roughness={0.25} />
      </mesh>
      <mesh position={[0, 0.91, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[1.3, 1.6, 64]} />
        <meshBasicMaterial color="#22d3ee" toneMapped={false} transparent opacity={0.8} />
      </mesh>
      <mesh position={[0, 0.92, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[1.3, 48]} />
        <meshBasicMaterial color="#0e7490" transparent opacity={0.35} toneMapped={false} />
      </mesh>
      {/* light cone */}
      <mesh position={[0, 1.8, 0]}>
        <cylinderGeometry args={[0.9, 1.3, 1.8, 32, 1, true]} />
        <meshBasicMaterial color="#22d3ee" transparent opacity={0.06} side={THREE.DoubleSide} depthWrite={false} toneMapped={false} />
      </mesh>
      <mesh ref={globe} position={[0, 2.1, 0]}>
        <icosahedronGeometry args={[0.65, 2]} />
        <meshBasicMaterial color="#67e8f9" wireframe transparent opacity={0.7} toneMapped={false} />
      </mesh>
      <group ref={rings} position={[0, 2.1, 0]}>
        <mesh rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[0.95, 0.01, 6, 64]} />
          <meshBasicMaterial color="#38bdf8" toneMapped={false} />
        </mesh>
        <mesh rotation={[Math.PI / 3, 0.4, 0]}>
          <torusGeometry args={[1.1, 0.008, 6, 64]} />
          <meshBasicMaterial color="#a78bfa" toneMapped={false} />
        </mesh>
      </group>
      <pointLight position={[0, 2.2, 0]} color="#22d3ee" intensity={8} distance={9} />
    </group>
  );
}

function ServerWall({ lights }: { lights: boolean }) {
  const ref = useRef<THREE.InstancedMesh>(null);
  const count = 6 * 14;
  const dummy = useMemo(() => new THREE.Object3D(), []);
  useFrame(({ clock }) => {
    const m = ref.current;
    if (!m) return;
    const t = Math.floor(clock.elapsedTime * 3);
    const c = new THREE.Color();
    for (let i = 0; i < count; i++) {
      const on = ((i * 7919 + t * (i % 5 + 1)) % 11) > 3;
      c.set(i % 9 === 0 ? "#34d399" : "#22d3ee").multiplyScalar(on ? 1 : 0.15);
      m.setColorAt(i, c);
    }
    if (m.instanceColor) m.instanceColor.needsUpdate = true;
  });
  const x = FLOOR.cx + FLOOR.w / 2 - 0.8;
  return (
    <group position={[x, 0, -13]} rotation={[0, -Math.PI / 2, 0]}>
      {[0, 1, 2, 3, 4, 5].map((i) => (
        <mesh key={i} position={[i * 0.9 - 2.25, 1.3, 0]}>
          <boxGeometry args={[0.8, 2.6, 0.9]} />
          <meshStandardMaterial color="#0a0f1c" metalness={0.6} roughness={0.4} />
        </mesh>
      ))}
      {lights && (
        <instancedMesh
          ref={(m) => {
            ref.current = m;
            if (!m) return;
            for (let i = 0; i < count; i++) {
              const rack = Math.floor(i / 14);
              const row = i % 14;
              dummy.position.set(rack * 0.9 - 2.25 - 0.25, 0.3 + row * 0.16, 0.46);
              dummy.updateMatrix();
              m.setMatrixAt(i, dummy.matrix);
              m.setColorAt(i, new THREE.Color("#22d3ee"));
            }
            m.instanceMatrix.needsUpdate = true;
          }}
          args={[undefined, undefined, count]}
        >
          <boxGeometry args={[0.12, 0.03, 0.01]} />
          <meshBasicMaterial toneMapped={false} />
        </instancedMesh>
      )}
    </group>
  );
}

function Plants() {
  const spots: [number, number][] = [[-23, -16], [23, 19], [-23, 19], [-8, -16], [8, -16], [-23, 6], [23, 6]];
  return (
    <group>
      {spots.map(([x, z]) => (
        <group key={`${x},${z}`} position={[x, 0, z]}>
          <mesh position={[0, 0.3, 0]}>
            <cylinderGeometry args={[0.35, 0.28, 0.6, 16]} />
            <meshStandardMaterial color="#111827" metalness={0.6} roughness={0.3} />
          </mesh>
          <mesh position={[0, 0.61, 0]} rotation={[-Math.PI / 2, 0, 0]}>
            <ringGeometry args={[0.3, 0.35, 24]} />
            <meshBasicMaterial color="#22d3ee" toneMapped={false} />
          </mesh>
          {[0, 1, 2].map((i) => (
            <mesh key={i} position={[Math.sin(i * 2.1) * 0.12, 1.0 + i * 0.25, Math.cos(i * 2.1) * 0.12]}>
              <coneGeometry args={[0.38 - i * 0.09, 0.6, 7]} />
              <meshStandardMaterial color="#065f46" emissive="#064e3b" emissiveIntensity={0.4} roughness={0.8} />
            </mesh>
          ))}
        </group>
      ))}
    </group>
  );
}
