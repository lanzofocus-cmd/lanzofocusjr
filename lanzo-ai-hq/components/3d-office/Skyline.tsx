"use client";
/**
 * The world outside: the HQ is floor 50 of a 100-floor tower in a city at golden hour.
 *
 * Only what is BELOW the office floor of our own tower is drawn (its floors down to the
 * street), so nothing ever sits above the camera. Around it: a city of instanced towers lit by
 * the low sun, with windows drawn procedurally in the shader (one draw call, no textures) that
 * reflect the sky, a few already lit inside; streets with traffic and parks far below; blinking
 * aviation lights; and a sunset sky dome with the sun in it. Everything is seeded, so the
 * skyline looks the same on every visit.
 */
import * as THREE from "three";
import { useCallback, useEffect, useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import { FLOOR, FLOOR_NUMBER } from "./Environment";
import { SKY_UNIFORMS } from "./daylight";

/** Floor-to-floor height of the tower below us, in metres. */
const STOREY = 4;
/** Street level, relative to our office floor (y = 0). */
export const GROUND_Y = -(FLOOR_NUMBER - 1) * STOREY - 4;
/** No other building closer than this to the HQ, so the camera can never fly into one. */
const CLEAR_RADIUS = 150;
/** Inside this radius every building stays below our floor, so the windows look DOWN on the
 *  city instead of facing walls of nearby towers (which read as "more floors" of our tower). */
const LOW_RADIUS = 380;

type Quality = "low" | "medium" | "high";

export function Skyline({ quality }: { quality: Quality }) {
  return (
    <group>
      <SkyDome />
      <Streets />
      <City quality={quality} />
      <OurTower />
      <Airliner />
      <Helicopter />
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
  uniform vec3 uBase;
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
    vTint = uBase;
    #ifdef USE_INSTANCING_COLOR
      vTint = instanceColor;
    #endif
    vec4 mvPosition = viewMatrix * wp;
    gl_Position = projectionMatrix * mvPosition;
    #include <fog_vertex>
  }
`;

const SKY_GLSL = /* glsl */ `
  uniform vec3 uSunDir;
  uniform vec3 uSunCol;
  uniform float uNight;
  uniform float uWarm;
  vec3 skyColor(vec3 d) {
    float y = d.y;
    // golden hour, clear midday and night palettes, blended by the sun's height
    vec3 horizon = mix(vec3(0.78, 0.86, 0.94), vec3(0.98, 0.68, 0.46), uWarm);
    vec3 mid = mix(vec3(0.52, 0.70, 0.92), vec3(0.62, 0.66, 0.78), uWarm);
    vec3 zenith = mix(vec3(0.22, 0.46, 0.84), vec3(0.24, 0.40, 0.66), uWarm);
    horizon = mix(horizon, vec3(0.10, 0.11, 0.19), uNight);
    mid = mix(mid, vec3(0.035, 0.05, 0.11), uNight);
    zenith = mix(zenith, vec3(0.01, 0.015, 0.05), uNight);
    vec3 col = mix(horizon, mid, smoothstep(0.0, 0.22, y));
    col = mix(col, zenith, smoothstep(0.2, 0.75, y));
    float s = max(dot(d, uSunDir), 0.0);
    col += uSunCol * (pow(s, 6.0) * 0.35 + pow(s, 64.0) * 0.6) * (1.0 - 0.8 * uNight);
    return col;
  }
`;

// Facades: base material lit by the sun and the sky; a 3.2 m x 4 m window grid in world space.
// Windows reflect the sky (and glint towards the sun); a few are lit warm inside. Far away the
// grid would shimmer, so it fades to its average there.
const FACADE_FRAG = /* glsl */ `
  uniform float uTime;
  uniform float uDensity;
  varying vec3 vWorld;
  varying vec3 vNormalW;
  varying vec3 vTint;
  ${SKY_GLSL}
  #include <fog_pars_fragment>
  float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  void main() {
    vec3 n = normalize(vNormalW);
    vec3 v = normalize(vWorld - cameraPosition);
    float sun = max(dot(n, uSunDir), 0.0);
    vec3 ambient = vec3(0.36, 0.38, 0.46) * (0.75 + 0.25 * n.y) * (1.0 - 0.82 * uNight);
    vec3 wall = vTint * (ambient + uSunCol * sun * 0.95);
    vec3 col;
    if (abs(n.y) > 0.5) {
      col = wall * 0.9;
    } else {
      float u = abs(n.x) > 0.5 ? vWorld.z : vWorld.x;
      vec2 cell = vec2(u / 3.2, vWorld.y / ${STOREY.toFixed(1)});
      vec2 id = floor(cell);
      vec2 f = fract(cell);
      float win = step(0.1, f.x) * step(f.x, 0.9) * step(0.18, f.y) * step(f.y, 0.88);
      float seed = vTint.r * 13.0 + vTint.b * 7.0 + n.x * 3.1 + n.z * 1.7;
      vec3 r = reflect(v, n);
      vec3 sky = skyColor(normalize(vec3(r.x, abs(r.y), r.z)));
      float glint = pow(max(dot(r, uSunDir), 0.0), 40.0);
      vec3 glass = mix(vec3(0.06, 0.08, 0.1), sky, 0.5 + 0.12 * hash(id + seed)) + uSunCol * glint * 1.4;
      float on = step(1.0 - min(0.75, uDensity + uNight * 0.42), hash(id * 1.3 + seed));
      vec3 lit = vec3(1.0, 0.8, 0.55) * (0.6 + 0.3 * hash(id * 1.7 + 3.0)) * (1.0 + 0.5 * uNight);
      vec3 pane = mix(glass, lit, on * 0.85);
      vec3 detail = mix(wall, pane, win);
      vec3 average = mix(wall, mix(vec3(0.06, 0.08, 0.1), sky, 0.5), 0.55) + vec3(1.0, 0.8, 0.55) * uNight * min(0.75, uDensity + 0.42) * 0.45;
      float far = clamp(length(fwidth(cell)) * 1.6 - 0.3, 0.0, 1.0);
      col = mix(detail, average, far);
      col *= 1.0 - 0.25 * (1.0 - step(0.06, f.y)) * (1.0 - far); // floor slab lines
    }
    gl_FragColor = vec4(col, 1.0);
    #include <fog_fragment>
  }
`;

/** Point a material's sky uniforms at the shared day/night state (daylight.ts). */
function shareSky<M extends THREE.ShaderMaterial>(m: M): M {
  Object.assign(m.uniforms, SKY_UNIFORMS);
  return m;
}

function facadeMaterial(opts: { base?: string; density: number }) {
  return shareSky(
    new THREE.ShaderMaterial({
      vertexShader: FACADE_VERT,
      fragmentShader: FACADE_FRAG,
      fog: true,
      uniforms: THREE.UniformsUtils.merge([
        THREE.UniformsLib.fog,
        {
          uTime: { value: 0 },
          uBase: { value: new THREE.Color(opts.base ?? "#ffffff") },
          uDensity: { value: opts.density },
        },
      ]),
    }),
  );
}

function useTime(mat: THREE.ShaderMaterial) {
  useFrame(({ clock }) => void (mat.uniforms.uTime.value = clock.elapsedTime));
}

/* ------------------------------------------------------------------ our tower */

/** The 49 floors below the office, down to the street, plus the office's floor slab. */
function OurTower() {
  const mat = useMemo(
    () => facadeMaterial({ base: "#8e9aa6", density: 0.12 }),
    [],
  );
  useTime(mat);
  useEffect(() => () => mat.dispose(), [mat]);
  const w = FLOOR.w + 0.6,
    d = FLOOR.d + 0.6,
    h = -GROUND_Y - 0.8;
  return (
    <group position={[FLOOR.cx, 0, FLOOR.cz]}>
      <mesh position={[0, -0.8 - h / 2, 0]} material={mat}>
        <boxGeometry args={[w, h, d]} />
      </mesh>
      {/* the office's own floor slab. Its top stays 5 cm below the floor surface: at the same
          height the two would fight for the same pixels and the floor would flicker. */}
      <mesh position={[0, -0.45, 0]}>
        <boxGeometry args={[w + 0.4, 0.8, d + 0.4]} />
        <meshStandardMaterial color="#7c848c" metalness={0.3} roughness={0.6} />
      </mesh>
      {[
        [0, (d + 0.4) / 2, w + 0.4, 0.05],
        [0, -(d + 0.4) / 2, w + 0.4, 0.05],
        [(w + 0.4) / 2, 0, 0.05, d + 0.4],
        [-(w + 0.4) / 2, 0, 0.05, d + 0.4],
      ].map(([x, z, sx, sz], i) => (
        <mesh key={i} position={[x, -0.15, z]}>
          <boxGeometry args={[sx + 0.02, 0.06, sz + 0.02]} />
          <meshStandardMaterial
            color="#2a2d31"
            roughness={0.5}
            metalness={0.6}
          />
        </mesh>
      ))}
    </group>
  );
}

/* ------------------------------------------------------------------ city */

type Building = {
  x: number;
  z: number;
  w: number;
  d: number;
  h: number;
  tint: THREE.Color;
};

function useCity(quality: Quality): Building[] {
  return useMemo(() => {
    const rand = mulberry32(5050);
    const radius = quality === "high" ? 760 : quality === "medium" ? 560 : 380;
    const BLOCK = 72,
      ROAD = 18;
    const palette = [
      "#b9ad9b",
      "#8f969e",
      "#6f8296",
      "#4c5560",
      "#c4a582",
      "#d6d2c9",
      "#7b6a5c",
    ].map((c) => new THREE.Color(c));
    const out: Building[] = [];
    const n = Math.ceil(radius / BLOCK);
    for (let gx = -n; gx <= n; gx++) {
      for (let gz = -n; gz <= n; gz++) {
        const bx = gx * BLOCK,
          bz = gz * BLOCK;
        const dist = Math.hypot(bx, bz);
        if (dist > radius) continue;
        const lots = 1 + Math.floor(rand() * 3);
        for (let i = 0; i < lots; i++) {
          const inner = BLOCK - ROAD;
          const w =
            12 + rand() * (inner / lots - 12 > 6 ? inner / lots - 12 : 6);
          const d = 14 + rand() * (inner - 18);
          const x = bx - inner / 2 + (inner / lots) * i + w / 2 + rand() * 2;
          const z = bz - inner / 2 + d / 2 + rand() * Math.max(0, inner - d);
          if (Math.hypot(x, z) < CLEAR_RADIUS + Math.max(w, d) / 2) continue;
          // Most buildings are below us (we look down on their roofs); some rise above floor 50.
          const near = Math.hypot(x, z) < LOW_RADIUS;
          const tall = !near && rand() < 0.16;
          const h = tall
            ? 220 + rand() * 200
            : near
              ? 25 + rand() * rand() * 150
              : 30 + rand() * rand() * 190;
          const tint = palette[Math.floor(rand() * palette.length)]
            .clone()
            .multiplyScalar(0.88 + rand() * 0.24);
          out.push({ x, z, w, d, h, tint });
        }
      }
    }
    return out;
  }, [quality]);
}

function City({ quality }: { quality: Quality }) {
  const buildings = useCity(quality);
  const mat = useMemo(() => facadeMaterial({ density: 0.14 }), []);
  useTime(mat);
  const geo = useMemo(
    () => new THREE.BoxGeometry(1, 1, 1).translate(0, 0.5, 0),
    [],
  );
  useEffect(() => () => (mat.dispose(), geo.dispose()), [mat, geo]);
  // Fill the instances whenever a mesh mounts or is recreated (see Beacons).
  const place = useCallback(
    (m: THREE.InstancedMesh | null) => {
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
    },
    [buildings],
  );

  const beacons = useMemo(
    () => buildings.filter((b) => b.h > 200),
    [buildings],
  );
  return (
    <group>
      <instancedMesh
        key={buildings.length}
        ref={place}
        args={[geo, mat, buildings.length]}
        frustumCulled={false}
      />
      <Beacons tops={beacons} />
    </group>
  );
}

/** Red aviation lights on the tallest towers, blinking slowly. */
function Beacons({ tops }: { tops: Building[] }) {
  const mat = useMemo(
    () => new THREE.MeshBasicMaterial({ color: "#ff2d2d", toneMapped: false }),
    [],
  );
  // Place the lights whenever the mesh mounts (a new mesh starts with every instance at the
  // origin, which is the middle of our office), not only when the list of towers changes.
  const place = useCallback(
    (m: THREE.InstancedMesh | null) => {
      if (!m) return;
      const o = new THREE.Object3D();
      tops.forEach((b, i) => {
        o.position.set(b.x, GROUND_Y + b.h + 1.5, b.z);
        o.updateMatrix();
        m.setMatrixAt(i, o.matrix);
      });
      m.instanceMatrix.needsUpdate = true;
      m.computeBoundingSphere();
    },
    [tops],
  );
  useFrame(({ clock }) => {
    const on = Math.sin(clock.elapsedTime * 2.2) > 0.2;
    mat.color.setRGB(on ? 2.2 : 0.25, on ? 0.15 : 0.02, on ? 0.15 : 0.02);
  });
  useEffect(() => () => mat.dispose(), [mat]);
  if (!tops.length) return null;
  return (
    <instancedMesh
      key={tops.length}
      ref={place}
      args={[undefined, mat, tops.length]}
      frustumCulled={false}
    >
      <sphereGeometry args={[1.6, 8, 6]} />
    </instancedMesh>
  );
}

/* ------------------------------------------------------------------ streets */

// Streets far below: asphalt with lane markings, pavements, some blocks are parks, and cars
// (small coloured boxes) moving both ways along every road.
const STREET_FRAG = /* glsl */ `
  uniform float uTime;
  uniform float uNight;
  varying vec3 vWorld;
  #include <fog_pars_fragment>
  float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  vec3 carColor(float h) {
    if (h < 0.3) return vec3(0.85);
    if (h < 0.5) return vec3(0.12);
    if (h < 0.65) return vec3(0.55, 0.57, 0.6);
    if (h < 0.78) return vec3(0.6, 0.1, 0.08);
    if (h < 0.9) return vec3(0.15, 0.25, 0.5);
    return vec3(0.9, 0.75, 0.2);
  }
  void main() {
    float B = 72.0;
    vec2 p = vWorld.xz + B * 0.5;
    vec2 m = mod(p, B);
    vec2 block = floor(p / B);
    float onRoadX = step(m.x, 18.0);
    float onRoadZ = step(m.y, 18.0);
    float road = max(onRoadX, onRoadZ);
    float park = step(0.82, hash(block));
    vec3 ground = mix(vec3(0.46, 0.44, 0.41), vec3(0.30, 0.42, 0.24), park);
    vec3 col = ground;
    // pavement ring around each block
    float pave = (1.0 - road) * (1.0 - step(21.0, min(m.x, m.y)));
    col = mix(col, vec3(0.6, 0.58, 0.55), pave);
    vec3 asphalt = vec3(0.17, 0.17, 0.18);
    col = mix(col, asphalt, road);
    // centre lines (dashed)
    float dashZ = onRoadX * (1.0 - onRoadZ) * step(abs(m.x - 9.0), 0.15) * step(0.5, fract(vWorld.z / 6.0));
    float dashX = onRoadZ * (1.0 - onRoadX) * step(abs(m.y - 9.0), 0.15) * step(0.5, fract(vWorld.x / 6.0));
    col = mix(col, vec3(0.85, 0.8, 0.6), max(dashZ, dashX));
    // cars
    float dirZ = m.x < 9.0 ? 1.0 : -1.0;
    float sZ = (vWorld.z + uTime * 12.0 * dirZ) / 19.0;
    float carZ = onRoadX * (1.0 - onRoadZ) * step(0.8, fract(sZ)) * step(abs(mod(m.x, 9.0) - 4.5), 1.0) * step(0.45, hash(vec2(floor(sZ), block.x * 3.0 + dirZ)));
    float dirX = m.y < 9.0 ? 1.0 : -1.0;
    float sX = (vWorld.x + uTime * 11.0 * dirX) / 23.0;
    float carX = onRoadZ * (1.0 - onRoadX) * step(0.82, fract(sX)) * step(abs(mod(m.y, 9.0) - 4.5), 1.0) * step(0.45, hash(vec2(floor(sX), block.y * 5.0 + dirX)));
    col = mix(col, carColor(hash(vec2(floor(sZ), m.x > 9.0 ? 1.0 : 0.0) + block)), carZ);
    col = mix(col, carColor(hash(vec2(floor(sX), m.y > 9.0 ? 2.0 : 3.0) + block)), carX);
    col *= mix(vec3(1.0, 0.93, 0.85), vec3(0.1, 0.11, 0.17), uNight); // daylight → night
    // at night: sodium street lights along the roads and car head/tail lights
    float lamp = road * (0.5 + 0.5 * step(0.5, fract((vWorld.x + vWorld.z) / 24.0)));
    col += vec3(1.0, 0.62, 0.25) * lamp * 0.16 * uNight;
    vec3 headZ = dirZ > 0.0 ? vec3(1.6, 1.45, 1.1) : vec3(1.4, 0.15, 0.08);
    vec3 headX = dirX > 0.0 ? vec3(1.6, 1.45, 1.1) : vec3(1.4, 0.15, 0.08);
    col = mix(col, headZ, carZ * uNight * 0.9);
    col = mix(col, headX, carX * uNight * 0.9);
    gl_FragColor = vec4(col, 1.0);
    #include <fog_fragment>
  }
`;

function Streets() {
  const mat = useMemo(
    () =>
      shareSky(
        new THREE.ShaderMaterial({
          vertexShader: FACADE_VERT,
          fragmentShader: STREET_FRAG,
          fog: true,
          uniforms: THREE.UniformsUtils.merge([
            THREE.UniformsLib.fog,
            {
              uTime: { value: 0 },
              uBase: { value: new THREE.Color("#ffffff") },
            },
          ]),
        }),
      ),
    [],
  );
  useTime(mat);
  useEffect(() => () => mat.dispose(), [mat]);
  return (
    <mesh
      rotation={[-Math.PI / 2, 0, 0]}
      position={[0, GROUND_Y, 0]}
      material={mat}
    >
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
        uniforms: SKY_UNIFORMS,
        vertexShader: /* glsl */ `
          varying vec3 vDir;
          void main() {
            vDir = normalize(position);
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          }
        `,
        fragmentShader: /* glsl */ `
          varying vec3 vDir;
          ${SKY_GLSL}
          void main() {
            vec3 d = normalize(vDir);
            vec3 col = skyColor(vec3(d.x, max(d.y, 0.0), d.z));
            float s = dot(d, uSunDir);
            vec3 disc = mix(vec3(1.0, 0.95, 0.82) * 1.6, vec3(0.85, 0.88, 0.95), uNight); // sun, or the moon at night
            col = mix(col, disc, smoothstep(0.9991, 0.9995, s));
            // stars
            vec3 g = floor(d * 380.0);
            float h = fract(sin(dot(g, vec3(12.99, 78.23, 37.71))) * 43758.55);
            col += vec3(0.9, 0.92, 1.0) * step(0.9975, h) * smoothstep(0.05, 0.3, d.y) * uNight * (0.6 + 0.4 * fract(h * 91.0));
            vec3 haze = mix(mix(vec3(0.74, 0.78, 0.82), vec3(0.78, 0.62, 0.52), uWarm), vec3(0.06, 0.08, 0.13), uNight);
            col = mix(col, haze, smoothstep(0.0, -0.08, d.y));      // haze below
            gl_FragColor = vec4(col, 1.0);
          }
        `,
      }),
    [],
  );
  useEffect(() => () => mat.dispose(), [mat]);
  return (
    <mesh material={mat} renderOrder={-1}>
      <sphereGeometry args={[1800, 48, 24]} />
    </mesh>
  );
}

/* ------------------------------------------------------------------ air traffic */

/** Where a flyer is at time t on its cycle: a straight pass across the sky, then a pause. */
function flightPath(
  t: number,
  o: {
    cycle: number;
    fly: number;
    length: number;
    minDist: number;
    maxDist: number;
    height: [number, number];
    seed: number;
  },
) {
  const n = Math.floor(t / o.cycle);
  const local = t - n * o.cycle;
  if (local > o.fly) return null;
  const r = mulberry32(o.seed + n * 7919);
  const heading = r() * Math.PI * 2;
  const dist = o.minDist + r() * (o.maxDist - o.minDist); // closest distance to our tower
  const y = o.height[0] + r() * (o.height[1] - o.height[0]);
  const dir = new THREE.Vector3(Math.cos(heading), 0, Math.sin(heading));
  const side = new THREE.Vector3(-dir.z, 0, dir.x).multiplyScalar(dist);
  const k = local / o.fly - 0.5;
  return { pos: side.addScaledVector(dir, k * o.length).setY(y), dir, local };
}

const white = new THREE.MeshStandardMaterial({
  color: "#eef1f4",
  roughness: 0.4,
  metalness: 0.3,
});
const grey = new THREE.MeshStandardMaterial({
  color: "#9aa3ad",
  roughness: 0.5,
  metalness: 0.4,
});
const dark = new THREE.MeshStandardMaterial({
  color: "#23272d",
  roughness: 0.5,
  metalness: 0.3,
});

/** A passenger jet crossing high over the city every ~45 s, with blinking navigation lights. */
function Airliner() {
  const ref = useRef<THREE.Group>(null);
  const strobe = useRef<THREE.MeshBasicMaterial>(null);
  useFrame(({ clock }) => {
    const g = ref.current;
    if (!g) return;
    const p = flightPath(clock.elapsedTime + 12, {
      cycle: 45,
      fly: 32,
      length: 2200,
      minDist: 320,
      maxDist: 650,
      height: [250, 330],
      seed: 101,
    });
    g.visible = !!p;
    if (!p) return;
    g.position.copy(p.pos);
    g.rotation.set(0, Math.atan2(p.dir.x, p.dir.z), 0);
    if (strobe.current)
      strobe.current.color.setScalar(clock.elapsedTime % 1.2 < 0.08 ? 3 : 0.05);
  });
  return (
    <group ref={ref} visible={false}>
      <mesh rotation={[Math.PI / 2, 0, 0]} material={white}>
        <capsuleGeometry args={[2, 30, 6, 12]} />
      </mesh>
      <mesh position={[0, -0.6, 1]} material={grey}>
        <boxGeometry args={[34, 0.5, 5]} />
      </mesh>
      {[-7, 7].map((x) => (
        <mesh
          key={x}
          position={[x, -1.6, 2.5]}
          rotation={[Math.PI / 2, 0, 0]}
          material={dark}
        >
          <cylinderGeometry args={[0.9, 1, 4, 12]} />
        </mesh>
      ))}
      <mesh position={[0, 0.2, -15]} material={grey}>
        <boxGeometry args={[12, 0.4, 3]} />
      </mesh>
      <mesh position={[0, 3.5, -15]} material={white}>
        <boxGeometry args={[0.5, 6.5, 4]} />
      </mesh>
      <mesh position={[-17, -0.5, 1]}>
        <sphereGeometry args={[0.5, 8, 6]} />
        <meshBasicMaterial color="#ff2a2a" toneMapped={false} />
      </mesh>
      <mesh position={[17, -0.5, 1]}>
        <sphereGeometry args={[0.5, 8, 6]} />
        <meshBasicMaterial color="#2aff6a" toneMapped={false} />
      </mesh>
      <mesh position={[0, -2.1, 0]}>
        <sphereGeometry args={[0.6, 8, 6]} />
        <meshBasicMaterial ref={strobe} color="#ffffff" toneMapped={false} />
      </mesh>
    </group>
  );
}

/** A helicopter passing lower and closer every ~70 s, its rotor spinning. */
function Helicopter() {
  const ref = useRef<THREE.Group>(null);
  const rotor = useRef<THREE.Group>(null);
  const tail = useRef<THREE.Mesh>(null);
  useFrame(({ clock }, dt) => {
    const g = ref.current;
    if (!g) return;
    const p = flightPath(clock.elapsedTime + 40, {
      cycle: 70,
      fly: 38,
      length: 900,
      minDist: 170,
      maxDist: 280,
      height: [40, 75],
      seed: 202,
    });
    g.visible = !!p;
    if (!p) return;
    g.position.copy(p.pos);
    g.position.y += Math.sin(clock.elapsedTime * 0.8) * 1.2;
    g.rotation.set(0.12, Math.atan2(p.dir.x, p.dir.z), 0, "YXZ"); // nose down a little, as in forward flight
    if (rotor.current) rotor.current.rotation.y += dt * 28;
    if (tail.current) tail.current.rotation.x += dt * 40;
  });
  const body = useMemo(
    () =>
      new THREE.MeshStandardMaterial({
        color: "#c0392b",
        roughness: 0.35,
        metalness: 0.4,
      }),
    [],
  );
  return (
    <group ref={ref} visible={false} scale={1.6}>
      <mesh scale={[1, 1, 1.5]} material={body}>
        <sphereGeometry args={[1.4, 16, 12]} />
      </mesh>
      <mesh position={[0, 0.3, 1.2]} scale={[0.9, 0.7, 0.8]}>
        <sphereGeometry args={[1.2, 16, 12]} />
        <meshStandardMaterial color="#26323d" roughness={0.1} metalness={0.6} />
      </mesh>
      <mesh
        position={[0, 0.4, -4]}
        rotation={[Math.PI / 2, 0, 0]}
        material={body}
      >
        <cylinderGeometry args={[0.18, 0.4, 5, 8]} />
      </mesh>
      <mesh position={[0, 1, -6.3]} material={body}>
        <boxGeometry args={[0.15, 1.6, 0.8]} />
      </mesh>
      <mesh ref={tail} position={[0.25, 1, -6.4]} material={dark}>
        <boxGeometry args={[0.05, 1.6, 0.18]} />
      </mesh>
      {[-0.8, 0.8].map((x) => (
        <mesh key={x} position={[x, -1.55, 0]} material={dark}>
          <boxGeometry args={[0.12, 0.12, 3.6]} />
        </mesh>
      ))}
      <mesh position={[0, 1.55, 0]} material={dark}>
        <cylinderGeometry args={[0.15, 0.15, 0.5, 8]} />
      </mesh>
      <group ref={rotor} position={[0, 1.85, 0]}>
        {[0, Math.PI / 2].map((a) => (
          <mesh key={a} rotation={[0, a, 0]} material={dark}>
            <boxGeometry args={[11, 0.06, 0.35]} />
          </mesh>
        ))}
      </group>
    </group>
  );
}
