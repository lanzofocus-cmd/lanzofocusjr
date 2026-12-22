"use client";
/**
 * An office desk: oak top on a white steel frame, a monitor, keyboard, mouse, a mug, a small
 * plant and a mesh chair.
 * The main monitor shows the employee's REAL current task title and status (from the
 * snapshot), so the screen is information, not decoration.
 */
import * as THREE from "three";
import { useRef } from "react";
import { useFrame, type ThreeEvent } from "@react-three/fiber";
import type { Agent, Task } from "@/lib/database/schema";
import { AGENT_STATUS_META } from "@/lib/utilities/status";
import { drawText, useTextTexture, blobTexture } from "@/components/3d-office/textures";
import { furniture } from "@/components/3d-office/materials";
import { OfficeChair, Plant } from "@/components/3d-office/Environment";


type Props = {
  agent: Agent;
  task: Task | undefined;
  position: [number, number, number];
  rotation: number;
  selected: boolean;
  editing: boolean;
  dragging: boolean;
  onPointerDown?: (e: ThreeEvent<PointerEvent>) => void;
  onClick?: (e: ThreeEvent<MouseEvent>) => void;
  /** Employee of the week: a gold trophy on the desk. */
  trophy?: boolean;
};

const gold = new THREE.MeshStandardMaterial({ color: "#e6b422", metalness: 1, roughness: 0.22, emissive: "#3a2a00", emissiveIntensity: 0.4 });
const plinth = new THREE.MeshStandardMaterial({ color: "#1d1f24", roughness: 0.45, metalness: 0.2 });

/** Small gold cup on a black plinth. */
function Trophy() {
  return (
    <group position={[-0.98, 0.77, -0.32]} scale={1.15} name="trophy">
      <mesh position={[0, 0.03, 0]} material={plinth}>
        <boxGeometry args={[0.11, 0.06, 0.11]} />
      </mesh>
      <mesh position={[0, 0.1, 0]} material={gold}>
        <cylinderGeometry args={[0.012, 0.02, 0.08, 12]} />
      </mesh>
      <mesh position={[0, 0.18, 0]} material={gold}>
        <cylinderGeometry args={[0.055, 0.025, 0.1, 20, 1, true]} />
      </mesh>
      {[-1, 1].map((sx) => (
        <mesh key={sx} position={[sx * 0.055, 0.185, 0]} rotation={[0, 0, sx * 0.25]} material={gold}>
          <torusGeometry args={[0.025, 0.006, 8, 16, Math.PI * 1.2]} />
        </mesh>
      ))}
    </group>
  );
}

export function Workstation({ agent, task, position, rotation, selected, editing, dragging, onPointerDown, onClick, trophy }: Props) {
  const m = furniture();
  const status = AGENT_STATUS_META[agent.status];
  const screenMat = useRef<THREE.MeshBasicMaterial>(null);

  const screenTex = useTextTexture(512, 300, `${agent.name}|${agent.status}|${task?.title ?? ""}|${task?.status ?? ""}`, (c) =>
    drawText(
      c,
      [
        { text: agent.name.toUpperCase(), size: 34, color: "#e0f2fe", weight: 800, letterSpacing: 6 },
        { text: status.label.toUpperCase(), size: 26, color: status.color, weight: 700, letterSpacing: 4 },
        { text: task ? "CURRENT TASK" : "NO ACTIVE TASK", size: 18, color: "#64748b", weight: 600, letterSpacing: 3 },
        { text: task?.title ?? "Awaiting assignment", size: 24, color: "#cbd5e1", weight: 500 },
        ...(task ? [{ text: task.status.replace("_", " ").toUpperCase() + (task.is_demo ? "  ·  DEMO" : ""), size: 18, color: task.is_demo ? "#fcd34d" : "#7dd3fc", weight: 700, letterSpacing: 3 }] : []),
      ],
      { bg: "rgba(22,30,44,1)", border: `${agent.color}66`, pad: 26 },
    ),
  );

  useFrame(({ clock }) => {
    const t = clock.elapsedTime;
    if (screenMat.current) {
      const flick = agent.status === "error" ? (Math.sin(t * 20) > 0.6 ? 0.5 : 1) : 1;
      screenMat.current.color.setScalar(flick);
    }
  });

  return (
    <group position={position} rotation={[0, rotation, 0]} onPointerDown={onPointerDown} onClick={onClick}>
      {/* soft floor shadow */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.01, 0.2]}>
        <planeGeometry args={[3.6, 2.6]} />
        <meshBasicMaterial map={blobTexture()} color="#000" transparent opacity={0.3} depthWrite={false} />
      </mesh>
      {/* selection / edit ring */}
      {(selected || editing) && (
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 0.3]}>
          <ringGeometry args={[1.75, 1.85, 64]} />
          <meshBasicMaterial color={dragging ? "#fbbf24" : agent.color} transparent opacity={0.9} toneMapped={false} />
        </mesh>
      )}

      {/* desk: oak top on a white steel frame */}
      <mesh position={[0, 0.75, 0]} material={m.deskTop}>
        <boxGeometry args={[2.4, 0.04, 1.1]} />
      </mesh>
      {[-1.12, 1.12].map((x) => (
        <group key={x} position={[x, 0, 0]}>
          <mesh position={[0, 0.37, 0]} material={m.frameWhite}>
            <boxGeometry args={[0.05, 0.74, 0.05]} />
          </mesh>
          <mesh position={[0, 0.015, 0]} material={m.frameWhite}>
            <boxGeometry args={[0.06, 0.03, 0.95]} />
          </mesh>
        </group>
      ))}
      <mesh position={[0, 0.7, -0.4]} material={m.frameWhite}>
        <boxGeometry args={[2.2, 0.05, 0.03]} />
      </mesh>

      {/* monitor */}
      <group position={[0, 1.18, -0.35]}>
        <mesh material={m.blackPlastic}>
          <boxGeometry args={[1.2, 0.7, 0.035]} />
        </mesh>
        <mesh position={[0, 0.01, 0.019]}>
          <planeGeometry args={[1.15, 0.64]} />
          <meshBasicMaterial ref={screenMat} map={screenTex} toneMapped={false} />
        </mesh>
        <mesh position={[0, -0.32, -0.05]} material={m.blackPlastic}>
          <boxGeometry args={[0.06, 0.25, 0.04]} />
        </mesh>
        <mesh position={[0, -0.42, -0.02]} material={m.blackPlastic}>
          <boxGeometry args={[0.32, 0.012, 0.2]} />
        </mesh>
      </group>
      {/* keyboard and mouse */}
      <mesh position={[0, 0.778, 0.12]} material={m.greyPlastic}>
        <boxGeometry args={[0.46, 0.012, 0.15]} />
      </mesh>
      <mesh position={[0.4, 0.78, 0.14]} material={m.greyPlastic}>
        <boxGeometry args={[0.06, 0.02, 0.1]} />
      </mesh>
      {/* mug, notebook, small plant */}
      <mesh position={[-0.7, 0.82, 0.05]} material={m.ceramic}>
        <cylinderGeometry args={[0.045, 0.04, 0.1, 14]} />
      </mesh>
      <mesh position={[-0.55, 0.775, 0.25]} rotation={[0, 0.3, 0]}>
        <boxGeometry args={[0.22, 0.012, 0.3]} />
        <meshStandardMaterial color={agent.color} roughness={0.8} />
      </mesh>
      <Plant position={[0.95, 0.77, -0.3]} scale={0.32} />
      {trophy && <Trophy />}

      <OfficeChair position={[0, 0, 1.35]} />
    </group>
  );
}
