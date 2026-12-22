"use client";
/**
 * An office worker built from primitives (no model download, tiny GPU cost): skin, hair,
 * a shirt in the employee's colour, trousers, shoes and an ID badge.
 *
 * The animation is a pure function of the employee's stored status:
 *   idle          breathing, glancing around
 *   thinking      hand to chin, orbiting thought particles
 *   working       typing at the desk, screen-facing
 *   communicating walks to the recipient of its latest message and back
 *   waiting       foot tapping, looking around
 *   reviewing     holds a tablet
 *   completed     a short celebration, then relaxed idle
 *   error         slumped, head down
 */
import * as THREE from "three";
import { useMemo, useRef } from "react";
import { useFrame, type ThreeEvent } from "@react-three/fiber";
import { Html } from "@react-three/drei";
import type { Agent } from "@/lib/database/schema";
import { AGENT_STATUS_META } from "@/lib/utilities/status";
import { blobTexture } from "@/components/3d-office/textures";

type Props = {
  agent: Agent;
  home: THREE.Vector3;
  heading: number;
  /** Where to walk while communicating (another employee's desk). */
  walkTarget: THREE.Vector3 | null;
  selected: boolean;
  isDemoStatus: boolean;
  showLabel: boolean;
  /** Hidden while the layout editor is open. Kept mounted: unmounting drei <Html> mid-render
   *  can throw a DOM removeChild error, and staying mounted lets the character walk to a moved desk. */
  hidden?: boolean;
  onSelect: (id: string) => void;
  /** Lets the camera follow the character's live position. */
  registerRef?: (id: string, obj: THREE.Object3D | null) => void;
};

const SKIN = ["#f1c9a5", "#e0ac83", "#c68a62", "#a86f4c", "#7d4f34", "#5a3825"];
const HAIR = ["#1c1410", "#3a2618", "#5e3b22", "#8a5a33", "#b98a57", "#2b2b2b", "#d8c29a"];
const TROUSERS = ["#2b3140", "#3b3f46", "#4a4237", "#1f2329", "#55606e"];
const shoeMat = new THREE.MeshStandardMaterial({ color: "#1a1714", roughness: 0.5 });
const eyeMat = new THREE.MeshStandardMaterial({ color: "#1b1b1f", roughness: 0.2 });

export function Character({ agent, home, heading, walkTarget, selected, isDemoStatus, showLabel, hidden = false, onSelect, registerRef }: Props) {
  const root = useRef<THREE.Group>(null);
  const body = useRef<THREE.Group>(null);
  const head = useRef<THREE.Group>(null);
  const armL = useRef<THREE.Group>(null);
  const armR = useRef<THREE.Group>(null);
  const legL = useRef<THREE.Group>(null);
  const legR = useRef<THREE.Group>(null);
  const ring = useRef<THREE.Mesh>(null);
  const orbs = useRef<THREE.Group>(null);
  const tablet = useRef<THREE.Group>(null);
  const walk = useRef({ phase: 0, t: 0, pos: home.clone(), facing: heading, celebrated: 0 });

  const statusColor = AGENT_STATUS_META[agent.status].color;
  const phaseSeed = useMemo(() => [...agent.id].reduce((a, c) => a + c.charCodeAt(0), 0) % 100, [agent.id]);
  // Looks are a fixed function of the employee id, so each person always looks the same.
  const look = useMemo(() => {
    const h = [...agent.id].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7);
    return {
      skin: new THREE.MeshStandardMaterial({ color: SKIN[h % SKIN.length], roughness: 0.6 }),
      hair: new THREE.MeshStandardMaterial({ color: HAIR[(h >>> 3) % HAIR.length], roughness: 0.85 }),
      shirt: new THREE.MeshStandardMaterial({ color: new THREE.Color(agent.color).lerp(new THREE.Color("#e9e4dc"), 0.35), roughness: 0.85 }),
      trousers: new THREE.MeshStandardMaterial({ color: TROUSERS[(h >>> 6) % TROUSERS.length], roughness: 0.8 }),
      badge: new THREE.MeshStandardMaterial({ color: agent.color, roughness: 0.4 }),
      longHair: ((h >>> 9) & 1) === 1,
    };
  }, [agent.id, agent.color]);

  useFrame(({ clock }, dt) => {
    const t = clock.elapsedTime + phaseSeed;
    const w = walk.current;
    const st = agent.status;
    const r = root.current;
    if (!r || !body.current || !head.current || !armL.current || !armR.current || !legL.current || !legR.current) return;

    // ---- locomotion ----
    let moving = false;
    let goal = home;
    if (st === "communicating" && walkTarget) {
      // Loop: walk there (phase 0), talk 3 s (1), walk back (2), work 4 s (3).
      w.t += dt;
      if (w.phase === 0) goal = walkTarget;
      if (w.phase === 1) {
        goal = walkTarget;
        if (w.t > 3) { w.phase = 2; w.t = 0; }
      }
      if (w.phase === 3 && w.t > 4) { w.phase = 0; w.t = 0; }
    } else {
      w.phase = 0;
      w.t = 0;
    }
    const d = new THREE.Vector3().subVectors(goal, w.pos);
    d.y = 0;
    const dist = d.length();
    if (dist > 0.05) {
      moving = true;
      const step = Math.min(dist, 1.6 * dt);
      w.pos.addScaledVector(d.normalize(), step);
      const target = Math.atan2(d.x, d.z);
      w.facing = lerpAngle(w.facing, target, Math.min(1, dt * 8));
    } else {
      if (st === "communicating" && walkTarget) {
        if (w.phase === 0) { w.phase = 1; w.t = 0; }
        else if (w.phase === 2) { w.phase = 3; w.t = 0; }
      }
      // face the desk when home, face the colleague when visiting
      const faceTo = w.phase === 1 ? heading + Math.PI : heading;
      w.facing = lerpAngle(w.facing, faceTo, Math.min(1, dt * 5));
    }
    r.position.copy(w.pos);
    r.rotation.y = w.facing;

    // ---- pose ----
    const k = Math.min(1, dt * 8);
    const pose = { bodyY: 0, bodyX: 0, headX: 0, headY: 0, aLx: 0, aLz: 0.08, aRx: 0, aRz: -0.08, lL: 0, lR: 0 };
    if (moving) {
      const s = Math.sin(t * 9);
      pose.lL = s * 0.6; pose.lR = -s * 0.6; pose.aLx = -s * 0.5; pose.aRx = s * 0.5;
      pose.bodyY = Math.abs(Math.cos(t * 9)) * 0.04;
    } else if (st === "working") {
      pose.aLx = -1.1 + Math.sin(t * 14) * 0.08; pose.aRx = -1.1 + Math.sin(t * 14 + 1.7) * 0.08;
      pose.headX = 0.18; pose.bodyX = 0.08;
    } else if (st === "thinking") {
      pose.aRx = -2.1; pose.aRz = 0.5; pose.headX = -0.1; pose.headY = Math.sin(t * 0.8) * 0.25;
    } else if (st === "reviewing") {
      pose.aLx = -1.2; pose.aRx = -1.2; pose.aLz = 0.25; pose.aRz = -0.25; pose.headX = 0.3;
    } else if (st === "waiting") {
      pose.headY = Math.sin(t * 0.7) * 0.6; pose.lR = Math.max(0, Math.sin(t * 6)) * -0.25;
      pose.aLz = 0.15; pose.aRz = -0.15;
    } else if (st === "communicating") {
      pose.aRx = -0.6 + Math.sin(t * 3) * 0.3; pose.aRz = -0.3; pose.headY = Math.sin(t * 1.5) * 0.15;
    } else if (st === "completed") {
      const c = (t % 6) < 1.2 ? Math.sin(((t % 6) / 1.2) * Math.PI) : 0;
      pose.bodyY = c * 0.25; pose.aLx = -2.6 * c; pose.aRx = -2.6 * c; pose.aLz = 0.08 + 0.3 * c; pose.aRz = -0.08 - 0.3 * c;
    } else if (st === "error") {
      pose.bodyX = 0.25; pose.headX = 0.45; pose.aLz = 0.02; pose.aRz = -0.02;
    } else {
      pose.headY = Math.sin(t * 0.35) * 0.35;
    }
    const breath = Math.sin(t * 1.6) * 0.012;
    body.current.position.y = THREE.MathUtils.lerp(body.current.position.y, pose.bodyY + breath, k);
    body.current.rotation.x = THREE.MathUtils.lerp(body.current.rotation.x, pose.bodyX, k);
    head.current.rotation.x = THREE.MathUtils.lerp(head.current.rotation.x, pose.headX, k);
    head.current.rotation.y = THREE.MathUtils.lerp(head.current.rotation.y, pose.headY, k);
    armL.current.rotation.x = THREE.MathUtils.lerp(armL.current.rotation.x, pose.aLx, k);
    armL.current.rotation.z = THREE.MathUtils.lerp(armL.current.rotation.z, pose.aLz, k);
    armR.current.rotation.x = THREE.MathUtils.lerp(armR.current.rotation.x, pose.aRx, k);
    armR.current.rotation.z = THREE.MathUtils.lerp(armR.current.rotation.z, pose.aRz, k);
    legL.current.rotation.x = THREE.MathUtils.lerp(legL.current.rotation.x, pose.lL, k);
    legR.current.rotation.x = THREE.MathUtils.lerp(legR.current.rotation.x, pose.lR, k);

    if (ring.current) {
      const s = 1 + (st === "idle" ? 0 : Math.sin(t * 3) * 0.06) + (selected ? 0.15 : 0);
      ring.current.scale.setScalar(s);
    }
    if (orbs.current) {
      orbs.current.visible = st === "thinking" && !moving;
      orbs.current.rotation.y = t * 2;
    }
    if (tablet.current) tablet.current.visible = st === "reviewing" && !moving;
  });

  const click = (e: ThreeEvent<MouseEvent>) => {
    if (hidden) return;
    e.stopPropagation();
    onSelect(agent.id);
  };

  return (
    <group
      ref={(g) => {
        root.current = g;
        registerRef?.(agent.id, g);
      }}
      position={home}
      visible={!hidden}
      onClick={click}
      onPointerOver={(e) => {
        if (hidden) return;
        e.stopPropagation();
        document.body.style.cursor = "pointer";
      }}
      onPointerOut={() => (document.body.style.cursor = "")}
    >
      {/* shadow + status ring */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.012, 0]}>
        <planeGeometry args={[1.1, 1.1]} />
        <meshBasicMaterial map={blobTexture()} color="#000" transparent opacity={0.35} depthWrite={false} />
      </mesh>
      <mesh ref={ring} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 0]}>
        <ringGeometry args={[0.38, 0.42, 48]} />
        <meshBasicMaterial color={statusColor} transparent opacity={selected ? 0.95 : 0.55} />
      </mesh>

      <group ref={body}>
        {/* legs: trousers and shoes */}
        {[
          [legL, -0.1],
          [legR, 0.1],
        ].map(([ref, x]) => (
          <group key={x as number} ref={ref as React.RefObject<THREE.Group>} position={[x as number, 0.86, 0]}>
            <mesh position={[0, -0.4, 0]} material={look.trousers}>
              <capsuleGeometry args={[0.07, 0.66, 4, 10]} />
            </mesh>
            <mesh position={[0, -0.82, 0.05]} material={shoeMat}>
              <boxGeometry args={[0.11, 0.08, 0.26]} />
            </mesh>
          </group>
        ))}
        {/* hips and torso */}
        <mesh position={[0, 0.92, 0]} material={look.trousers}>
          <capsuleGeometry args={[0.17, 0.08, 4, 12]} />
        </mesh>
        <mesh position={[0, 1.2, 0]} scale={[1, 1, 0.75]} material={look.shirt}>
          <capsuleGeometry args={[0.2, 0.38, 6, 14]} />
        </mesh>
        {/* ID badge */}
        <mesh position={[0.09, 1.26, 0.155]} material={look.badge}>
          <boxGeometry args={[0.06, 0.08, 0.01]} />
        </mesh>
        {/* arms: sleeves and hands */}
        {[
          [armL, -0.27],
          [armR, 0.27],
        ].map(([ref, x]) => (
          <group key={x as number} ref={ref as React.RefObject<THREE.Group>} position={[x as number, 1.44, 0]}>
            <mesh position={[0, -0.27, 0]} material={look.shirt}>
              <capsuleGeometry args={[0.058, 0.44, 4, 10]} />
            </mesh>
            <mesh position={[0, -0.57, 0]} material={look.skin}>
              <sphereGeometry args={[0.055, 12, 10]} />
            </mesh>
          </group>
        ))}
        {/* head: neck, face, eyes, hair */}
        <group ref={head} position={[0, 1.62, 0]}>
          <mesh position={[0, 0, 0]} material={look.skin}>
            <cylinderGeometry args={[0.05, 0.06, 0.12, 10]} />
          </mesh>
          <mesh position={[0, 0.16, 0]} scale={[0.92, 1.08, 0.98]} material={look.skin}>
            <sphereGeometry args={[0.13, 24, 18]} />
          </mesh>
          {[-0.045, 0.045].map((ex) => (
            <mesh key={ex} position={[ex, 0.17, 0.118]} material={eyeMat}>
              <sphereGeometry args={[0.015, 8, 6]} />
            </mesh>
          ))}
          <mesh position={[0, 0.115, 0.125]} material={look.skin}>
            <sphereGeometry args={[0.018, 8, 6]} />
          </mesh>
          <mesh position={[0, 0.2, -0.012]} scale={[1, 0.85, 1.03]} material={look.hair}>
            <sphereGeometry args={[0.135, 24, 14, 0, Math.PI * 2, 0, Math.PI * 0.55]} />
          </mesh>
          {look.longHair && (
            <mesh position={[0, 0.1, -0.06]} material={look.hair}>
              <capsuleGeometry args={[0.11, 0.14, 4, 12]} />
            </mesh>
          )}
        </group>
        {/* reviewing: a tablet */}
        <group ref={tablet} position={[0, 1.05, 0.38]} rotation={[-0.9, 0, 0]} visible={false}>
          <mesh>
            <boxGeometry args={[0.3, 0.22, 0.012]} />
            <meshStandardMaterial color="#1d1f23" roughness={0.3} />
          </mesh>
          <mesh position={[0, 0, 0.007]}>
            <planeGeometry args={[0.27, 0.19]} />
            <meshBasicMaterial color="#cfe3f5" toneMapped={false} />
          </mesh>
        </group>
        {/* thinking: orbiting particles */}
        <group ref={orbs} position={[0, 2.12, 0]} visible={false}>
          {[0, 1, 2, 3].map((i) => (
            <mesh key={i} position={[Math.cos((i / 4) * Math.PI * 2) * 0.3, Math.sin(i * 1.3) * 0.05, Math.sin((i / 4) * Math.PI * 2) * 0.3]}>
              <sphereGeometry args={[0.035, 8, 8]} />
              <meshStandardMaterial color="#f8fafc" roughness={0.4} />
            </mesh>
          ))}
        </group>
      </group>

      <Html position={[0, 2.45, 0]} center zIndexRange={[5, 0]} style={{ pointerEvents: "auto", display: showLabel && !hidden && !selected ? "block" : "none" }}>
          <button
            data-agent-label={agent.id}
            onClick={(e) => {
              e.stopPropagation();
              onSelect(agent.id);
            }}
            className={`flex select-none items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 py-0.5 text-[12px] font-semibold backdrop-blur-md transition ${selected ? "border-cyan-300/80 bg-cyan-400/20 text-white" : "border-white/15 bg-slate-950/70 text-slate-100 hover:border-cyan-300/60"}`}
          >
            <span className="h-2 w-2 rounded-full" style={{ background: statusColor, boxShadow: `0 0 8px ${statusColor}` }} />
            {agent.name}
            <span className="text-[11px] font-medium" style={{ color: statusColor }}>
              {AGENT_STATUS_META[agent.status].label}
            </span>
            {isDemoStatus && <span className="rounded bg-amber-300/20 px-1 text-[9px] font-bold tracking-widest text-amber-200">DEMO</span>}
          </button>
      </Html>
    </group>
  );
}

function lerpAngle(a: number, b: number, t: number) {
  let d = ((b - a + Math.PI) % (Math.PI * 2)) - Math.PI;
  if (d < -Math.PI) d += Math.PI * 2;
  return a + d * t;
}
