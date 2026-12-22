"use client";
/**
 * The office floor, styled like a realistic game interior (a cutaway with no ceiling): oak
 * plank floor, floor-to-ceiling windows in dark aluminium frames, plaster columns, the building
 * core with elevators, a wall-mounted screen with LIVE company numbers from the snapshot, a
 * meeting table, server racks, a lounge and potted plants.
 */
import * as THREE from "three";
import { useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import type { HQSnapshot } from "@/lib/database/schema";
import { drawText, useTextTexture } from "./textures";
import { furniture, woodFloorTexture } from "./materials";

export const FLOOR = { w: 50, d: 40, cx: 0, cz: 2 };
/** The HQ is this floor of a TOTAL_FLOORS tower (the city around it is in Skyline.tsx). */
export const FLOOR_NUMBER = 50;
export const TOTAL_FLOORS = 100;
/** Window height (the floor is drawn as a cutaway: no ceiling, nothing above). */
export const WALL_H = 4.2;
const BACK = FLOOR.cz - FLOOR.d / 2;
const CORE_Z = BACK + 0.5;

export function Building({ snap, quality }: { snap: HQSnapshot; quality: "low" | "medium" | "high" }) {
  return (
    <group>
      <Floor />
      <Windows />
      <Core />
      <Columns />
      <WallDisplay snap={snap} />
      <MeetingTable />
      <ServerRacks lights={quality !== "low"} />
      <Lounge />
      <Plants />
    </group>
  );
}

function Floor() {
  const mat = useMemo(() => {
    const t = woodFloorTexture().clone();
    t.needsUpdate = true;
    t.repeat.set(FLOOR.w / 3, FLOOR.d / 3);
    return new THREE.MeshStandardMaterial({ map: t, color: "#ddd8d0", roughness: 0.5, metalness: 0.02 });
  }, []);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[FLOOR.cx, 0, FLOOR.cz]} receiveShadow name="floor" material={mat}>
        <planeGeometry args={[FLOOR.w, FLOOR.d]} />
      </mesh>
    </group>
  );
}

/** Floor-to-ceiling glazing: faintly tinted glass, aluminium mullions every 2.5 m, a sill and head. */
function Windows() {
  const glass = useMemo(() => new THREE.MeshStandardMaterial({ color: "#a9c4d6", transparent: true, opacity: 0.1, roughness: 0.05, metalness: 0.2, side: THREE.DoubleSide, depthWrite: false }), []);
  const { mullion } = furniture();
  const left = FLOOR.cx - FLOOR.w / 2, right = FLOOR.cx + FLOOR.w / 2, front = FLOOR.cz + FLOOR.d / 2;
  const posts: [number, number][] = [];
  for (let z = BACK + 2.5; z <= front + 0.01; z += 2.5) posts.push([left, z], [right, z]);
  const sides: { pos: [number, number, number]; rot: number; len: number }[] = [
    { pos: [left, 0, FLOOR.cz], rot: Math.PI / 2, len: FLOOR.d },
    { pos: [right, 0, FLOOR.cz], rot: Math.PI / 2, len: FLOOR.d },
  ];
  return (
    <group>
      {sides.map((s, i) => (
        <group key={i} position={s.pos} rotation={[0, s.rot, 0]}>
          <mesh position={[0, WALL_H / 2, 0]} material={glass}>
            <planeGeometry args={[s.len, WALL_H]} />
          </mesh>
          <mesh position={[0, 0.06, 0]} material={mullion}>
            <boxGeometry args={[s.len, 0.12, 0.14]} />
          </mesh>
          <mesh position={[0, WALL_H, 0]} material={mullion}>
            <boxGeometry args={[s.len, 0.14, 0.16]} />
          </mesh>
        </group>
      ))}
      {posts.map(([x, z]) => (
        <mesh key={`${x},${z}`} position={[x, WALL_H / 2, z]} material={mullion}>
          <boxGeometry args={[0.08, WALL_H, 0.08]} />
        </mesh>
      ))}
      {/* The camera side is a cutaway (as in building games): a waist-high glass railing keeps
          the floor enclosed without blocking the view. */}
      <group position={[FLOOR.cx, 0, front]}>
        <mesh position={[0, 0.55, 0]} material={glass}>
          <planeGeometry args={[FLOOR.w, 1.1]} />
        </mesh>
        <mesh position={[0, 1.12, 0]} material={mullion}>
          <boxGeometry args={[FLOOR.w, 0.06, 0.1]} />
        </mesh>
        <mesh position={[0, 0.06, 0]} material={mullion}>
          <boxGeometry args={[FLOOR.w, 0.12, 0.14]} />
        </mesh>
        {Array.from({ length: 11 }, (_, i) => left + i * 5).map((x) => (
          <mesh key={x} position={[x, 0.56, 0]} material={mullion}>
            <boxGeometry args={[0.06, 1.12, 0.06]} />
          </mesh>
        ))}
        {/* cut ends of the side walls */}
        {[left, right].map((x) => (
          <mesh key={x} position={[x, WALL_H / 2, 0]} material={mullion}>
            <boxGeometry args={[0.12, WALL_H, 0.12]} />
          </mesh>
        ))}
      </group>
    </group>
  );
}

/** The back wall (the building core) across the full width, with two elevators and a floor indicator. */
function Core() {
  const { plaster, steel } = furniture();
  const sign = useTextTexture(256, 128, "floor-sign", (c) =>
    drawText(c, [{ text: String(FLOOR_NUMBER), size: 64, color: "#f8fafc", weight: 700 }, { text: "▲ ▼", size: 26, color: "#fbbf24", weight: 700 }], { align: "center", pad: 14, bg: "rgba(17,17,20,1)" }),
  );
  return (
    <group position={[0, 0, CORE_Z]}>
      <mesh position={[0, WALL_H / 2, 0]} material={plaster}>
        <boxGeometry args={[FLOOR.w, WALL_H, 0.6]} />
      </mesh>
      <mesh position={[0, 0.06, 0.31]}>
        <boxGeometry args={[FLOOR.w, 0.12, 0.02]} />
        <meshStandardMaterial color="#3b3530" roughness={0.6} />
      </mesh>
      {[-12.4, 12.4].map((x) => (
        <group key={x} position={[x, 0, 0.31]}>
          <mesh position={[0, 1.25, 0]} material={steel}>
            <boxGeometry args={[1.7, 2.5, 0.04]} />
          </mesh>
          <mesh position={[0, 1.2, 0.025]}>
            <boxGeometry args={[0.02, 2.4, 0.01]} />
            <meshStandardMaterial color="#555b61" />
          </mesh>
          <mesh position={[0, 2.85, 0.01]}>
            <planeGeometry args={[0.6, 0.3]} />
            <meshBasicMaterial map={sign} toneMapped={false} />
          </mesh>
          <mesh position={[1.1, 1.2, 0.02]} material={steel}>
            <boxGeometry args={[0.12, 0.3, 0.02]} />
          </mesh>
        </group>
      ))}
    </group>
  );
}

function Columns() {
  const { plaster } = furniture();
  const pts: [number, number][] = [[-19, -6], [19, -6], [-19, 7], [19, 7], [-11.5, -14], [11.5, -14]];
  return (
    <group>
      {pts.map(([x, z]) => (
        <mesh key={`${x},${z}`} position={[x, WALL_H / 2, z]} material={plaster}>
          <boxGeometry args={[0.7, WALL_H, 0.7]} />
        </mesh>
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
    drawText(c, [{ text: "LANZO AI HQ", size: 120, color: "#ecfeff", weight: 900, letterSpacing: 30, glow: "#38bdf8" }, { text: `AUTONOMOUS CONTENT COMPANY · FLOOR ${FLOOR_NUMBER} OF ${TOTAL_FLOORS}`, size: 40, color: "#67e8f9", weight: 600, letterSpacing: 12 }], { align: "center", pad: 40, bg: "rgba(8,47,73,0.6)", border: "#22d3eeaa" });
    const stats: [string, number, string][] = [["ACTIVE EMPLOYEES", active, "#22d3ee"], ["IN PROGRESS", inProg, "#38bdf8"], ["QUEUED", queued, "#a78bfa"], ["COMPLETED", done, "#34d399"], ["APPROVALS", approvals, "#fbbf24"]];
    const colW = c.width / stats.length;
    stats.forEach(([label, v, col], i) => {
      const cx = colW * i + colW / 2;
      ctx.textAlign = "center";
      ctx.fillStyle = col;
      ctx.shadowColor = col;
      ctx.shadowBlur = 12;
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
  const z = CORE_Z + 0.33;
  // A large wall-mounted screen: black bezel, the live numbers on the panel.
  return (
    <group position={[0, 2.35, z]}>
      <mesh position={[0, 0, -0.04]}>
        <boxGeometry args={[13.2, 4.3, 0.08]} />
        <meshStandardMaterial color="#111214" roughness={0.3} metalness={0.4} />
      </mesh>
      <mesh position={[0, 0, 0.002]}>
        <planeGeometry args={[12.8, 4]} />
        <meshBasicMaterial color="#0a1422" />
      </mesh>
      <mesh position={[0, 0, 0.004]}>
        <planeGeometry args={[12.8, 4]} />
        <meshBasicMaterial map={tex} transparent toneMapped={false} />
      </mesh>
    </group>
  );
}

/** The CEO's round meeting table with six chairs and a laptop. */
function MeetingTable() {
  const m = furniture();
  return (
    <group position={[2.6, 0, -9.2]} scale={0.85}>
      <mesh position={[0, 0.76, 0]} material={m.walnut}>
        <cylinderGeometry args={[1.5, 1.5, 0.06, 48]} />
      </mesh>
      <mesh position={[0, 0.38, 0]} material={m.blackPlastic}>
        <cylinderGeometry args={[0.12, 0.12, 0.72, 16]} />
      </mesh>
      <mesh position={[0, 0.02, 0]} material={m.blackPlastic}>
        <cylinderGeometry args={[0.6, 0.65, 0.04, 32]} />
      </mesh>
      {/* laptop */}
      <group position={[0.4, 0.8, 0.2]} rotation={[0, -0.4, 0]}>
        <mesh material={m.greyPlastic}>
          <boxGeometry args={[0.36, 0.015, 0.25]} />
        </mesh>
        <mesh position={[0, 0.12, -0.125]} rotation={[-0.25, 0, 0]} material={m.greyPlastic}>
          <boxGeometry args={[0.36, 0.24, 0.01]} />
        </mesh>
        <mesh position={[0, 0.12, -0.118]} rotation={[-0.25, 0, 0]}>
          <planeGeometry args={[0.33, 0.21]} />
          <meshBasicMaterial color="#9cc8f0" toneMapped={false} />
        </mesh>
      </group>
      <mesh position={[-0.5, 0.86, -0.3]} material={m.ceramic}>
        <cylinderGeometry args={[0.05, 0.045, 0.12, 16]} />
      </mesh>
      {[0, 1, 2, 3, 4, 5].map((i) => {
        const a = (i / 6) * Math.PI * 2 + 0.3;
        return <OfficeChair key={i} position={[Math.sin(a) * 2.05, 0, Math.cos(a) * 2.05]} rotation={a + Math.PI} />;
      })}
    </group>
  );
}

/** A mesh office chair on a five-star base. Used at desks and the meeting table. */
export function OfficeChair({ position, rotation = 0 }: { position: [number, number, number]; rotation?: number }) {
  const m = furniture();
  return (
    <group position={position} rotation={[0, rotation, 0]}>
      <mesh position={[0, 0.47, 0]} material={m.chairFabric}>
        <boxGeometry args={[0.52, 0.09, 0.5]} />
      </mesh>
      <mesh position={[0, 0.85, 0.25]} rotation={[-0.12, 0, 0]} material={m.chairFabric}>
        <boxGeometry args={[0.5, 0.62, 0.06]} />
      </mesh>
      {[-0.27, 0.27].map((x) => (
        <mesh key={x} position={[x, 0.63, 0.02]} material={m.blackPlastic}>
          <boxGeometry args={[0.04, 0.04, 0.36]} />
        </mesh>
      ))}
      <mesh position={[0, 0.27, 0]} material={m.chrome}>
        <cylinderGeometry args={[0.03, 0.03, 0.38, 10]} />
      </mesh>
      {[0, 1, 2, 3, 4].map((i) => {
        const a = (i / 5) * Math.PI * 2;
        return (
          <group key={i} rotation={[0, a, 0]}>
            <mesh position={[0, 0.06, 0.15]} material={m.blackPlastic}>
              <boxGeometry args={[0.04, 0.03, 0.3]} />
            </mesh>
            <mesh position={[0, 0.03, 0.29]} material={m.blackPlastic}>
              <sphereGeometry args={[0.03, 8, 6]} />
            </mesh>
          </group>
        );
      })}
    </group>
  );
}

function ServerRacks({ lights }: { lights: boolean }) {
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
      c.set(i % 9 === 0 ? "#f59e0b" : "#4ade80").multiplyScalar(on ? 1 : 0.15);
      m.setColorAt(i, c);
    }
    if (m.instanceColor) m.instanceColor.needsUpdate = true;
  });
  const x = FLOOR.cx + FLOOR.w / 2 - 0.8;
  return (
    <group position={[x, 0, -13]} rotation={[0, -Math.PI / 2, 0]}>
      {[0, 1, 2, 3, 4, 5].map((i) => (
        <group key={i} position={[i * 0.9 - 2.25, 0, 0]}>
          <mesh position={[0, 1.1, 0]}>
            <boxGeometry args={[0.8, 2.2, 0.9]} />
            <meshStandardMaterial color="#1a1c20" metalness={0.5} roughness={0.45} />
          </mesh>
          <mesh position={[0, 1.1, 0.452]}>
            <planeGeometry args={[0.7, 2.05]} />
            <meshStandardMaterial color="#2a2e34" metalness={0.7} roughness={0.35} />
          </mesh>
        </group>
      ))}
      {lights && (
        <instancedMesh
          ref={(m) => {
            ref.current = m;
            if (!m) return;
            for (let i = 0; i < count; i++) {
              const rack = Math.floor(i / 14);
              const row = i % 14;
              dummy.position.set(rack * 0.9 - 2.25 - 0.25, 0.25 + row * 0.14, 0.46);
              dummy.updateMatrix();
              m.setMatrixAt(i, dummy.matrix);
              m.setColorAt(i, new THREE.Color("#4ade80"));
            }
            m.instanceMatrix.needsUpdate = true;
          }}
          args={[undefined, undefined, count]}
        >
          <boxGeometry args={[0.03, 0.02, 0.01]} />
          <meshBasicMaterial toneMapped={false} />
        </instancedMesh>
      )}
    </group>
  );
}

/** A lounge corner by the windows: sofa, armchairs, a rug and a coffee table. */
function Lounge() {
  const m = furniture();
  return (
    <group position={[-20, 0, 17]} rotation={[0, Math.PI / 4, 0]}>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.006, 0]}>
        <planeGeometry args={[4.6, 3.4]} />
        <meshStandardMaterial color="#c9bfae" roughness={1} />
      </mesh>
      <group position={[0, 0, -1.2]}>
        <mesh position={[0, 0.25, 0]} material={m.sofa}>
          <boxGeometry args={[2.6, 0.4, 0.9]} />
        </mesh>
        <mesh position={[0, 0.65, -0.35]} material={m.sofa}>
          <boxGeometry args={[2.6, 0.5, 0.22]} />
        </mesh>
        {[-1.35, 1.35].map((x) => (
          <mesh key={x} position={[x, 0.4, 0]} material={m.sofa}>
            <boxGeometry args={[0.2, 0.6, 0.9]} />
          </mesh>
        ))}
      </group>
      {[-1.6, 1.6].map((x) => (
        <group key={x} position={[x, 0, 0.4]} rotation={[0, x < 0 ? Math.PI / 2.4 : -Math.PI / 2.4, 0]}>
          <mesh position={[0, 0.25, 0]} material={m.leather}>
            <boxGeometry args={[0.8, 0.4, 0.8]} />
          </mesh>
          <mesh position={[0, 0.62, -0.32]} material={m.leather}>
            <boxGeometry args={[0.8, 0.5, 0.16]} />
          </mesh>
        </group>
      ))}
      <mesh position={[0, 0.4, 0.2]} material={m.walnut}>
        <boxGeometry args={[1.3, 0.05, 0.7]} />
      </mesh>
      {[[-0.55, -0.25], [0.55, -0.25], [-0.55, 0.25], [0.55, 0.25]].map(([x, z]) => (
        <mesh key={`${x}${z}`} position={[x, 0.19, 0.2 + z]} material={m.blackPlastic}>
          <boxGeometry args={[0.04, 0.38, 0.04]} />
        </mesh>
      ))}
    </group>
  );
}

/** A large potted plant: ceramic pot, soil and a bushy crown. */
export function Plant({ position, scale = 1 }: { position: [number, number, number]; scale?: number }) {
  const m = furniture();
  return (
    <group position={position} scale={scale}>
      <mesh position={[0, 0.3, 0]} material={m.ceramic}>
        <cylinderGeometry args={[0.32, 0.24, 0.6, 20]} />
      </mesh>
      <mesh position={[0, 0.59, 0]} material={m.soil}>
        <cylinderGeometry args={[0.3, 0.3, 0.02, 20]} />
      </mesh>
      <mesh position={[0, 0.9, 0]} material={m.leafDark}>
        <cylinderGeometry args={[0.02, 0.03, 0.6, 6]} />
      </mesh>
      {[[0, 1.35, 0, 0.42], [0.2, 1.15, 0.12, 0.32], [-0.18, 1.2, -0.1, 0.3], [0.05, 1.62, -0.05, 0.3], [-0.1, 1.05, 0.2, 0.26]].map(([x, y, z, r], i) => (
        <mesh key={i} position={[x, y, z]} material={i % 2 ? m.leafDark : m.leaf}>
          <icosahedronGeometry args={[r, 1]} />
        </mesh>
      ))}
    </group>
  );
}

function Plants() {
  const spots: [number, number][] = [[-23, -16], [23, 19], [-14.5, -16], [14.5, -16], [-23, 6], [23, 6], [-17, 19.5], [8, 19.5]];
  return (
    <group>
      {spots.map(([x, z]) => (
        <Plant key={`${x},${z}`} position={[x, 0, z]} />
      ))}
    </group>
  );
}
