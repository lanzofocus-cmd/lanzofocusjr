/**
 * Day and night: the sun follows the local clock of the company's time zone (Settings > Morning
 * brief > Time zone, default Asia/Manila). Sunrise ~6:00, sunset ~18:00 (Manila barely changes
 * through the year). One set of uniforms is shared by the sky, the facades and the streets, and
 * the office lights read the same state, so everything changes together.
 */
import * as THREE from "three";

export type Daylight = {
  /** Direction TOWARDS the sun (or the moon at night, which lights the scene dimly). */
  dir: THREE.Vector3;
  sunColor: THREE.Color;
  /** 0 = full day, 1 = deep night. */
  night: number;
  /** 0 = high noon, 1 = golden hour (low sun). */
  warm: number;
  /** Sun elevation, -1..1. */
  elevation: number;
};

/** Decimal local hours (0..24) of an instant in a time zone. */
export function localHours(d: Date, timeZone: string): number {
  const p = new Intl.DateTimeFormat("en-GB", { timeZone, hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23" }).formatToParts(d);
  const n = (t: string) => Number(p.find((x) => x.type === t)?.value ?? 0);
  return n("hour") + n("minute") / 60 + n("second") / 3600;
}

const smooth = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

/** Sun position and light colours for a local hour. */
export function daylightAt(hours: number): Daylight {
  const p = (hours - 6) / 12; // 0 sunrise (east, +x), 0.5 noon, 1 sunset (west, -x)
  const a = Math.PI * p;
  const elevation = Math.sin(a);
  const night = 1 - smooth(-0.12, 0.12, elevation);
  const warm = 1 - smooth(0.25, 0.75, elevation);
  let dir: THREE.Vector3;
  if (night < 0.98) {
    dir = new THREE.Vector3(Math.cos(a), Math.max(0.06, elevation * 0.95), -0.35).normalize();
  } else {
    dir = new THREE.Vector3(0.3, 0.7, -0.6).normalize(); // moonlight from high in the south
  }
  const sunColor = new THREE.Color(1, 0.98, 0.94).lerp(new THREE.Color(1, 0.72, 0.45), warm).lerp(new THREE.Color(0.35, 0.42, 0.62), night);
  return { dir, sunColor, night, warm, elevation };
}

/** Shared shader uniforms (the same objects in every material). */
export const SKY_UNIFORMS = {
  uSunDir: { value: new THREE.Vector3(-0.8, 0.55, -0.35).normalize() },
  uSunCol: { value: new THREE.Color(1, 0.78, 0.55) },
  uNight: { value: 0 },
  uWarm: { value: 1 },
};

export function applyDaylight(d: Daylight) {
  SKY_UNIFORMS.uSunDir.value.copy(d.dir);
  SKY_UNIFORMS.uSunCol.value.copy(d.sunColor);
  SKY_UNIFORMS.uNight.value = d.night;
  SKY_UNIFORMS.uWarm.value = d.warm;
}

/** Haze/background colour for the scene at this light. */
export function hazeColor(d: Daylight): THREE.Color {
  return new THREE.Color("#c9d6e2").lerp(new THREE.Color("#d4ab8d"), d.warm).lerp(new THREE.Color("#0c1220"), d.night);
}
