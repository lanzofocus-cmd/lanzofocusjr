"use client";
/**
 * The world outside: the HQ is floor 50 of a 100-floor tower in a city at night.
 *
 * Only what is BELOW the office floor of our own tower is drawn (its lit floors down to the
 * street), so nothing ever sits above the camera. Around it: a city of instanced towers whose
 * windows are drawn procedurally in the shader (one draw call, no textures), streets with moving
 * car lights far below, blinking aviation lights, a sky dome with a glowing horizon, and stars.
 * Everything is deterministic (seeded) so the skyline looks the same on every visit.
 */
import * as THREE from "three";
import { useEffect, useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import { FLOOR, FLOOR_NUMBER } from "./Environment";

/** Floor-to-floor height of the tower below us, in metres. */
const STOREY = 4;
/** Street level, relative to our office floor (y = 0). */
export const GROUND_Y = -(FLOOR_NUMBER - 1) * STOREY - 4;
/** No other building closer than this to the HQ, so the camera can never fly into one. */
const CLEAR_RADIUS = 120;

type Quality = "low" | "medium" | "high";

export function Skyline({ quality }: { quality: Quality }) {
  return (
    <group>
      <SkyDome />
      {quality !== "low" && <Stars />}
      <Streets />
      <City quality={quality} />
      <OurTower />
    </group>
  );
}

/* ------------------------------------------------------------------ shared */

function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const FACADE_VERT = /* glsl */ `
  varying vec3 vWorld;
  varying vec3 vNormalW;
  varying vec3 vTint;
  #include <fog_pars_vertex>
  void main() {
    mat4 m = modelMatrix;
    #ifdef USE_INSTANCING
      m = modelMatrix * instanceMatrix;
    #endif
    vec4 wp = m * vec4(position, 1.0);
    vWorld = wp.xyz;
    vNormalW = normalize(mat3(m) * normal);
    vTint = vec3(1.0);
    #ifdef USE_INSTANCING_COLOR
      vTint = instanceColor;
    #endif
    vec4 mvPosition = viewMatrix * wp;
    gl_Position = projectionMatrix * mvPosition;
    #include <fog_vertex>
  }
`;

// Windows: a 3.2 m x 4 m grid in world space on every wall; each window is lit or dark by a hash
// of its cell. Far away the grid would shimmer, so it fades to its average brightness there.
const FACADE_FRAG = /* glsl */ `
  uniform float uTime;
  uniform vec3 uGlass;
  uniform vec3 uLit;
  uniform float uDensity;
  varying vec3 vWorld;
  varying vec3 vNormalW;
  varying vec3 vTint;
  #include <fog_pars_fragment>
  float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  void main() {
    vec3 n = normalize(vNormalW);
    vec3 col;
    if (abs(n.y) > 0.5) {
      col = uGlass * 0.55; // roofs
    } else {
      float u = abs(n.x) > 0.5 ? vWorld.z : vWorld.x;
      vec2 cell = vec2(u / 3.2, vWorld.y / ${STOREY.toFixed(1)});
      vec2 id = floor(cell);
      vec2 f = fract(cell);
      float win = step(0.12, f.x) * step(f.x, 0.88) * step(0.2, f.y) * step(f.y, 0.85);
      float seed = vTint.r * 13.0 + vTint.b * 7.0 + n.x * 3.1 + n.z * 1.7;
      float on = step(1.0 - uDensity, hash(id + seed));
      float flicker = 0.9 + 0.1 * sin(uTime * 0.7 + hash(id * 1.3) * 60.0);
      vec3 lit = uLit * vTint * (0.55 + 0.6 * hash(id * 1.7 + 3.0)) * flicker;
      vec3 detail = uGlass + win * mix(uGlass * 0.5, lit, on);
      vec3 average = uGlass + 0.53 * uDensity * uLit * vTint * 0.8;
      float far = clamp(length(fwidth(cell)) * 1.6 - 0.3, 0.0, 1.0);
      col = mix(detail, average, far);
      col += vec3(0.015, 0.04, 0.06) * (1.0 - step(0.07, f.y)) * (1.0 - far); // floor slab lines
    }
    gl_FragColor = vec4(col, 1.0);
    #include <fog_fragment>
  }
`;

function facadeMaterial(opts: { glass: string; lit: string; density: number }) {
  return new THREE.ShaderMaterial({
    vertexShader: FACADE_VERT,
    fragmentShader: FACADE_FRAG,
    fog: true,
    uniforms: THREE.UniformsUtils.merge([
      THREE.UniformsLib.fog,
      { uTime: { value: 0 }, uGlass: { value: new THREE.Color(opts.glass) }, uLit: { value: new THREE.Color(opts.lit) }, uDensity: { value: opts.density } },
    ]),
  });
}

function useTime(mat: THREE.ShaderMaterial) {
  useFrame(({ clock }) => void (mat.uniforms.uTime.value = clock.elapsedTime));
}

/* ------------------------------------------------------------------ our tower */

/** The 49 floors below the office, down to the street, plus the office's floor slab. */
function OurTower() {
  const mat = useMemo(() => facadeMaterial({ glass: "#060c18", lit: "#bfe9ff", density: 0.55 }), []);
  useTime(mat);
  useEffect(() => () => mat.dispose(), [mat]);
  const w = FLOOR.w + 0.6, d = FLOOR.d + 0.6, h = -GROUND_Y - 0.8;
  return (
    <group position={[FLOOR.cx, 0, FLOOR.cz]}>
      <mesh position={[0, -0.8 - h / 2, 0]} material={mat}>
        <boxGeometry args={[w, h, d]} />
      </mesh>
      {/* the office's own floor slab, with a light line around its edge */}
      <mesh position={[0, -0.4, 0]}>
        <boxGeometry args={[w + 0.4, 0.8, d + 0.4]} />
        <meshStandardMaterial color="#0a1020" metalness={0.7} roughness={0.35} />
      </mesh>
      {[
        [0, (d + 0.4) / 2, w + 0.4, 0.05],
        [0, -(d + 0.4) / 2, w + 0.4, 0.05],
        [(w + 0.4) / 2, 0, 0.05, d + 0.4],
        [-(w + 0.4) / 2, 0, 0.05, d + 0.4],
      ].map(([x, z, sx, sz], i) => (
        <mesh key={i} position={[x, -0.15, z]}>
          <boxGeometry args={[sx + 0.02, 0.06, sz + 0.02]} />
          <meshBasicMaterial color="#22d3ee" toneMapped={false} />
        </mesh>
      ))}
    </group>
  );
}

/* ------------------------------------------------------------------ city */

type Building = { x: number; z: number; w: number; d: number; h: number; tint: THREE.Color };

function useCity(quality: Quality): Building[] {
  return useMemo(() => {
    const rand = mulberry32(5050);
    const radius = quality === "high" ? 760 : quality === "medium" ? 560 : 380;
    const BLOCK = 72, ROAD = 18;
    const warm = new THREE.Color("#ffd9a8"), cool = new THREE.Color("#a8dcff"), white = new THREE.Color("#f1f5ff");
    const out: Building[] = [];
    const n = Math.ceil(radius / BLOCK);
    for (let gx = -n; gx <= n; gx++) {
      for (let gz = -n; gz <= n; gz++) {
        const bx = gx * BLOCK, bz = gz * BLOCK;
        const dist = Math.hypot(bx, bz);
        if (dist > radius) continue;
        const lots = 1 + Math.floor(rand() * 3);
        for (let i = 0; i < lots; i++) {
          const inner = BLOCK - ROAD;
          const w = 12 + rand() * (inner / lots - 12 > 6 ? inner / lots - 12 : 6);
          const d = 14 + rand() * (inner - 18);
          const x = bx - inner / 2 + (inner / lots) * i + w / 2 + rand() * 2;
          const z = bz - inner / 2 + d / 2 + rand() * Math.max(0, inner - d);
          if (Math.hypot(x, z) < CLEAR_RADIUS + Math.max(w, d) / 2) continue;
          // Most buildings are below us (we look down on their roofs); some rise above floor 50.
          const tall = rand() < 0.14;
          const nearBoost = 1 - Math.min(1, dist / radius) * 0.5;
          const h = tall ? 220 + rand() * 200 : (30 + rand() * rand() * 190) * nearBoost + 20;
          const pick = rand();
          const tint = (pick < 0.45 ? warm : pick < 0.8 ? cool : white).clone().multiplyScalar(0.85 + rand() * 0.3);
          out.push({ x, z, w, d, h, tint });
        }
      }
    }
    return out;
  }, [quality]);
}

function City({ quality }: { quality: Quality }) {
  const buildings = useCity(quality);
  const mat = useMemo(() => facadeMaterial({ glass: "#050914", lit: "#ffffff", density: 0.42 }), []);
  useTime(mat);
  const geo = useMemo(() => new THREE.BoxGeometry(1, 1, 1).translate(0, 0.5, 0), []);
  useEffect(() => () => (mat.dispose(), geo.dispose()), [mat, geo]);
  const ref = useRef<THREE.InstancedMesh>(null);

  useEffect(() => {
    const m = ref.current;
    if (!m) return;
    const o = new THREE.Object3D();
    buildings.forEach((b, i) => {
      o.position.set(b.x, GROUND_Y, b.z);
      o.scale.set(b.w, b.h, b.d);
      o.updateMatrix();
      m.setMatrixAt(i, o.matrix);
      m.setColorAt(i, b.tint);
    });
    m.instanceMatrix.needsUpdate = true;
    if (m.instanceColor) m.instanceColor.needsUpdate = true;
    m.computeBoundingSphere();
  }, [buildings]);

  const beacons = useMemo(() => buildings.filter((b) => b.h > 200), [buildings]);
  return (
    <group>
      <instancedMesh key={buildings.length} ref={ref} args={[geo, mat, buildings.length]} frustumCulled={false} />
      <Beacons tops={beacons} />
    </group>
  );
}

/** Red aviation lights on the tallest towers, blinking slowly. */
function Beacons({ tops }: { tops: Building[] }) {
  const mat = useMemo(() => new THREE.MeshBasicMaterial({ color: "#ff2d2d", toneMapped: false }), []);
  const ref = useRef<THREE.InstancedMesh>(null);
  useEffect(() => {
    const m = ref.current;
    if (!m) return;
    const o = new THREE.Object3D();
    tops.forEach((b, i) => {
      o.position.set(b.x, GROUND_Y + b.h + 1.5, b.z);
      o.updateMatrix();
      m.setMatrixAt(i, o.matrix);
    });
    m.instanceMatrix.needsUpdate = true;
    m.computeBoundingSphere();
  }, [tops]);
  useFrame(({ clock }) => {
    const on = Math.sin(clock.elapsedTime * 2.2) > 0.2;
    mat.color.setRGB(on ? 2.2 : 0.25, on ? 0.15 : 0.02, on ? 0.15 : 0.02);
  });
  useEffect(() => () => mat.dispose(), [mat]);
  if (!tops.length) return null;
  return (
    <instancedMesh key={tops.length} ref={ref} args={[undefined, mat, tops.length]} frustumCulled={false}>
      <sphereGeometry args={[1.6, 8, 6]} />
    </instancedMesh>
  );
}

/* ------------------------------------------------------------------ streets */

const STREET_FRAG = /* glsl */ `
  uniform float uTime;
  varying vec3 vWorld;
  #include <fog_pars_fragment>
  void main() {
    float B = 72.0;
    vec2 p = vWorld.xz + B * 0.5;
    vec2 m = mod(p, B);
    float onRoadX = step(m.x, 18.0);
    float onRoadZ = step(m.y, 18.0);
    float road = max(onRoadX, onRoadZ);
    vec3 col = vec3(0.012, 0.016, 0.03);
    col += road * vec3(0.10, 0.06, 0.025);
    // car lights: dots moving along both directions of every street
    float carsZ = onRoadX * step(0.86, fract((vWorld.z + uTime * 14.0 * (m.x < 9.0 ? 1.0 : -1.0)) / 23.0)) * step(abs(mod(m.x, 9.0) - 4.5), 1.4);
    float carsX = onRoadZ * step(0.86, fract((vWorld.x + uTime * 12.0 * (m.y < 9.0 ? 1.0 : -1.0)) / 27.0)) * step(abs(mod(m.y, 9.0) - 4.5), 1.4);
    col += carsZ * (m.x < 9.0 ? vec3(1.0, 0.85, 0.6) : vec3(1.0, 0.18, 0.12));
    col += carsX * (m.y < 9.0 ? vec3(1.0, 0.85, 0.6) : vec3(1.0, 0.18, 0.12));
    gl_FragColor = vec4(col, 1.0);
    #include <fog_fragment>
  }
`;

function Streets() {
  const mat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        vertexShader: FACADE_VERT,
        fragmentShader: STREET_FRAG,
        fog: true,
        uniforms: THREE.UniformsUtils.merge([THREE.UniformsLib.fog, { uTime: { value: 0 } }]),
      }),
    [],
  );
  useTime(mat);
  useEffect(() => () => mat.dispose(), [mat]);
  return (
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, GROUND_Y, 0]} material={mat}>
      <planeGeometry args={[2400, 2400]} />
    </mesh>
  );
}

/* ------------------------------------------------------------------ sky */

function SkyDome() {
  const mat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        side: THREE.BackSide,
        depthWrite: false,
        fog: false,
        vertexShader: /* glsl */ `
          varying vec3 vDir;
          void main() {
            vDir = normalize(position);
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          }
        `,
        fragmentShader: /* glsl */ `
          varying vec3 vDir;
          void main() {
            float y = vDir.y;
            vec3 zenith = vec3(0.006, 0.01, 0.03);
            vec3 high = vec3(0.02, 0.05, 0.12);
            vec3 horizon = vec3(0.16, 0.10, 0.26);
            vec3 glow = vec3(0.35, 0.16, 0.28);
            vec3 col = mix(horizon, high, smoothstep(0.02, 0.25, y));
            col = mix(col, zenith, smoothstep(0.25, 0.8, y));
            col += glow * exp(-abs(y) * 22.0) * 0.6;   // city glow on the horizon
            col = mix(col, vec3(0.03, 0.035, 0.06), smoothstep(0.0, -0.12, y)); // haze below
            gl_FragColor = vec4(col, 1.0);
          }
        `,
      }),
    [],
  );
  useEffect(() => () => mat.dispose(), [mat]);
  return (
    <mesh material={mat} renderOrder={-1}>
      <sphereGeometry args={[1800, 32, 16]} />
    </mesh>
  );
}

function Stars() {
  const geo = useMemo(() => {
    const rand = mulberry32(42);
    const pts: number[] = [];
    for (let i = 0; i < 700; i++) {
      const u = rand() * Math.PI * 2, y = 0.15 + rand() * 0.85;
      const r = Math.sqrt(1 - y * y);
      pts.push(Math.cos(u) * r * 1700, y * 1700, Math.sin(u) * r * 1700);
    }
    return new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
  }, []);
  useEffect(() => () => geo.dispose(), [geo]);
  return (
    <points geometry={geo}>
      <pointsMaterial color="#cbd5e1" size={1.6} sizeAttenuation={false} fog={false} transparent opacity={0.8} depthWrite={false} />
    </points>
  );
}
