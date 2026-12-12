"use client";
/** A department area: tinted floor pad, glowing outline and a floating holographic sign. */
import * as THREE from "three";
import { useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import type { Department } from "@/lib/database/schema";
import { drawText, useTextTexture } from "@/components/3d-office/textures";

export function DepartmentZone({ dept, staff, active, onClick }: { dept: Department; staff: number; active: number; onClick?: () => void }) {
  const { x, z, w, d } = dept.zone;
  const outline = useMemo(() => {
    const pts = [
      [-w / 2, -d / 2], [w / 2, -d / 2], [w / 2, d / 2], [-w / 2, d / 2], [-w / 2, -d / 2],
    ].map(([a, b]) => new THREE.Vector3(a, 0, b));
    return new THREE.BufferGeometry().setFromPoints(pts);
  }, [w, d]);
  const sign = useTextTexture(1024, 200, `${dept.name}|${staff}|${active}`, (c) =>
    drawText(
      c,
      [
        { text: dept.name.toUpperCase(), size: dept.name.length > 16 ? 50 : 64, color: "#f0f9ff", weight: 800, letterSpacing: 10, glow: dept.color },
        { text: `${staff} EMPLOYEE${staff === 1 ? "" : "S"}  ·  ${active} ACTIVE`, size: 34, color: dept.color, weight: 700, letterSpacing: 8 },
      ],
      { align: "center", pad: 28 },
    ),
  );
  const signRef = useRef<THREE.Mesh>(null);
  useFrame(({ clock }) => {
    if (signRef.current) signRef.current.position.y = 2.35 + Math.sin(clock.elapsedTime * 0.8 + x) * 0.06;
  });

  return (
    <group position={[x, 0, z]}>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.004, 0]} onClick={onClick}>
        <planeGeometry args={[w, d]} />
        <meshBasicMaterial color={dept.color} transparent opacity={0.035} depthWrite={false} />
      </mesh>
      <lineSegments position={[0, 0.01, 0]}>
        <primitive object={outline} attach="geometry" />
        <lineBasicMaterial color={dept.color} transparent opacity={0.7} toneMapped={false} />
      </lineSegments>
      {/* corner posts */}
      {[[-1, -1], [1, -1]].map(([sx, sz]) => (
        <mesh key={`${sx}${sz}`} position={[(sx * w) / 2, 1.6, (sz * d) / 2]}>
          <boxGeometry args={[0.06, 3.2, 0.06]} />
          <meshBasicMaterial color={dept.color} toneMapped={false} transparent opacity={0.8} />
        </mesh>
      ))}
      <mesh ref={signRef} position={[0, 2.35, -d / 2]}>
        <planeGeometry args={[Math.min(w * 0.7, 6.5), Math.min(w * 0.7, 6.5) * 0.195]} />
        <meshBasicMaterial map={sign} transparent side={THREE.DoubleSide} toneMapped={false} depthWrite={false} />
      </mesh>
    </group>
  );
}
