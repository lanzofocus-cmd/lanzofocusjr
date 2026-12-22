"use client";
/** A department area: a tinted carpet with a border, and a freestanding sign at the back. */
import * as THREE from "three";
import { useMemo } from "react";
import type { Department } from "@/lib/database/schema";
import { drawText, useTextTexture } from "@/components/3d-office/textures";
import { carpetTexture, furniture } from "@/components/3d-office/materials";

export function DepartmentZone({ dept, staff, active, onClick }: { dept: Department; staff: number; active: number; onClick?: () => void }) {
  const { x, z, w, d } = dept.zone;
  const { rug, border } = useMemo(() => {
    const tex = carpetTexture().clone();
    tex.needsUpdate = true;
    tex.repeat.set(w / 2, d / 2);
    const tint = new THREE.Color(dept.color).lerp(new THREE.Color("#8d8a84"), 0.62);
    return {
      rug: new THREE.MeshStandardMaterial({ map: tex, color: tint, roughness: 1 }),
      border: new THREE.MeshStandardMaterial({ color: tint.clone().multiplyScalar(0.55), roughness: 1 }),
    };
  }, [dept.color, w, d]);
  const sign = useTextTexture(1024, 256, `${dept.name}|${staff}|${active}`, (c) => {
    const ctx = c.getContext("2d")!;
    drawText(
      c,
      [
        { text: dept.name, size: dept.name.length > 16 ? 70 : 84, color: "#1f2328", weight: 800 },
        { text: `${staff} employee${staff === 1 ? "" : "s"}  ·  ${active} active`, size: 44, color: "#5b616b", weight: 600 },
      ],
      { align: "center", pad: 46 },
    );
    // drawText clears the canvas, so paint the panel behind the text afterwards
    ctx.globalCompositeOperation = "destination-over";
    ctx.fillStyle = "#f4f1ec";
    ctx.fillRect(0, 0, c.width, c.height);
    ctx.globalCompositeOperation = "source-over";
    ctx.fillStyle = dept.color;
    ctx.fillRect(0, 0, 22, c.height);
  });
  const m = furniture();
  const sw = Math.min(w * 0.42, 4.2);

  return (
    <group position={[x, 0, z]}>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.004, 0]} onClick={onClick} receiveShadow material={border}>
        <planeGeometry args={[w, d]} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.007, 0]} receiveShadow material={rug}>
        <planeGeometry args={[w - 0.3, d - 0.3]} />
      </mesh>
      {/* freestanding sign at the back edge */}
      <group position={[0, 0, -d / 2 + 0.15]}>
        {[-sw / 2 + 0.1, sw / 2 - 0.1].map((px) => (
          <mesh key={px} position={[px, 0.85, 0]} material={m.mullion}>
            <boxGeometry args={[0.05, 1.7, 0.05]} />
          </mesh>
        ))}
        <mesh position={[0, 1.7, 0]} material={m.mullion}>
          <boxGeometry args={[sw + 0.06, sw / 4 + 0.06, 0.04]} />
        </mesh>
        <mesh position={[0, 1.7, 0.022]}>
          <planeGeometry args={[sw, sw / 4]} />
          <meshStandardMaterial map={sign} roughness={0.7} />
        </mesh>
      </group>
    </group>
  );
}
