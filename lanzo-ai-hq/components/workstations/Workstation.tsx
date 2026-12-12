"use client";
/**
 * A futuristic desk: graphite slab with a glowing edge, twin monitors and a chair.
 * The main monitor shows the employee's REAL current task title and status (from the
 * snapshot), so the screen is information, not decoration.
 */
import * as THREE from "three";
import { useRef } from "react";
import { useFrame, type ThreeEvent } from "@react-three/fiber";
import type { Agent, Task } from "@/lib/database/schema";
import { AGENT_STATUS_META } from "@/lib/utilities/status";
import { drawText, useTextTexture, blobTexture } from "@/components/3d-office/textures";

const graphite = new THREE.MeshStandardMaterial({ color: "#11151f", roughness: 0.35, metalness: 0.6 });
const darkMetal = new THREE.MeshStandardMaterial({ color: "#1b2233", roughness: 0.5, metalness: 0.8 });
const chairMat = new THREE.MeshStandardMaterial({ color: "#0c1120", roughness: 0.7, metalness: 0.2 });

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
};

export function Workstation({ agent, task, position, rotation, selected, editing, dragging, onPointerDown, onClick }: Props) {
  const status = AGENT_STATUS_META[agent.status];
  const screenMat = useRef<THREE.MeshBasicMaterial>(null);
  const edgeMat = useRef<THREE.MeshBasicMaterial>(null);

  const screenTex = useTextTexture(512, 300, `${agent.name}|${agent.status}|${task?.title ?? ""}|${task?.status ?? ""}`, (c) =>
    drawText(
      c,
      [
        { text: agent.name.toUpperCase(), size: 34, color: "#e0f2fe", weight: 800, letterSpacing: 6, glow: agent.color },
        { text: status.label.toUpperCase(), size: 26, color: status.color, weight: 700, letterSpacing: 4 },
        { text: task ? "CURRENT TASK" : "NO ACTIVE TASK", size: 18, color: "#64748b", weight: 600, letterSpacing: 3 },
        { text: task?.title ?? "Awaiting assignment", size: 24, color: "#cbd5e1", weight: 500 },
        ...(task ? [{ text: task.status.replace("_", " ").toUpperCase() + (task.is_demo ? "  ·  DEMO" : ""), size: 18, color: task.is_demo ? "#fcd34d" : "#7dd3fc", weight: 700, letterSpacing: 3 }] : []),
      ],
      { bg: "rgba(8,47,73,0.95)", border: `${agent.color}aa`, pad: 26 },
    ),
  );

  useFrame(({ clock }) => {
    const t = clock.elapsedTime;
    const active = agent.status === "working" || agent.status === "thinking" || agent.status === "reviewing";
    if (edgeMat.current) edgeMat.current.opacity = selected || editing ? 0.95 : active ? 0.55 + Math.sin(t * 3) * 0.25 : 0.35;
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
        <meshBasicMaterial map={blobTexture()} color="#000" transparent opacity={0.55} depthWrite={false} />
      </mesh>
      {/* selection / edit ring */}
      {(selected || editing) && (
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 0.3]}>
          <ringGeometry args={[1.75, 1.85, 64]} />
          <meshBasicMaterial color={dragging ? "#fbbf24" : agent.color} transparent opacity={0.9} toneMapped={false} />
        </mesh>
      )}

      {/* desk slab */}
      <mesh position={[0, 0.76, 0]} material={graphite}>
        <boxGeometry args={[2.4, 0.06, 1.1]} />
      </mesh>
      {/* glowing front edge */}
      <mesh position={[0, 0.76, 0.555]}>
        <boxGeometry args={[2.4, 0.025, 0.01]} />
        <meshBasicMaterial ref={edgeMat} color={agent.color} transparent toneMapped={false} />
      </mesh>
      {/* legs */}
      {[-1.1, 1.1].map((x) => (
        <mesh key={x} position={[x, 0.38, 0]} material={darkMetal}>
          <boxGeometry args={[0.06, 0.76, 0.9]} />
        </mesh>
      ))}

      {/* main monitor */}
      <group position={[0, 1.22, -0.35]}>
        <mesh material={darkMetal}>
          <boxGeometry args={[1.32, 0.8, 0.04]} />
        </mesh>
        <mesh position={[0, 0, 0.022]}>
          <planeGeometry args={[1.26, 0.74]} />
          <meshBasicMaterial ref={screenMat} map={screenTex} toneMapped={false} />
        </mesh>
        <mesh position={[0, -0.45, -0.02]} material={darkMetal}>
          <boxGeometry args={[0.06, 0.2, 0.04]} />
        </mesh>
      </group>
      {/* side holo panel */}
      <mesh position={[0.95, 1.12, -0.2]} rotation={[0, -0.5, 0]}>
        <planeGeometry args={[0.5, 0.36]} />
        <meshBasicMaterial color={agent.color} transparent opacity={0.18} side={THREE.DoubleSide} toneMapped={false} />
      </mesh>
      {/* keyboard */}
      <mesh position={[0, 0.8, 0.12]}>
        <boxGeometry args={[0.6, 0.015, 0.18]} />
        <meshStandardMaterial color="#0f172a" emissive={agent.color} emissiveIntensity={0.25} />
      </mesh>

      {/* chair */}
      <group position={[0, 0, 1.3]}>
        <mesh position={[0, 0.48, 0]} material={chairMat}>
          <boxGeometry args={[0.55, 0.08, 0.55]} />
        </mesh>
        <mesh position={[0, 0.85, 0.26]} material={chairMat}>
          <boxGeometry args={[0.55, 0.7, 0.07]} />
        </mesh>
        <mesh position={[0, 0.24, 0]} material={darkMetal}>
          <cylinderGeometry args={[0.04, 0.04, 0.45, 8]} />
        </mesh>
        <mesh position={[0, 0.03, 0]} material={darkMetal}>
          <cylinderGeometry args={[0.3, 0.3, 0.03, 16]} />
        </mesh>
      </group>
    </group>
  );
}
