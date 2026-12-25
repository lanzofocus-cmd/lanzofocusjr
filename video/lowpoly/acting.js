// Small acting helpers: easing, arm angles, and an arm solver that puts a hand on a target.
import * as THREE from 'three';
export const ease = (a, b, t) => { const x = Math.min(1, Math.max(0, (t - a) / (b - a))); return x * x * x * (x * (6 * x - 15) + 10); };
export const bump = (a, b, t) => { const x = Math.min(1, Math.max(0, (t - a) / (b - a))); return Math.sin(x * Math.PI) ** 2; };
// [shoulder x, y, z, elbow x, wrist x, wrist z]
export const armAngles = (c, s) => { const J = c.joints, a = J['shoulder' + s].rotation, w = J['wrist' + s].rotation; return [a.x, a.y, a.z, J['elbow' + s].rotation.x, w.x, w.z]; };
export function setArm(c, s, v) { const J = c.joints; J['shoulder' + s].rotation.set(v[0], v[1], v[2], 'ZXY'); J['elbow' + s].rotation.x = v[3]; const w = J['wrist' + s].rotation; w.x = v[4]; w.z = v[5]; }
export const mixArm = (a, b, k) => a.map((x, i) => x + (b[i] - x) * k);
// Finds arm angles with the middle of the hand at `on`, the fingertips towards `tip` and the palm down. Same input, same result.
export function solveArm(c, side, on, tip, s, palm = 1) {   // palm: 1 faces down, -1 faces up, 0 any
  const J = c.joints, wr = J['wrist' + side], start = armAngles(c, side), P = new THREE.Vector3(), Q = new THREE.Vector3(), X = new THREE.Vector3(), q = new THREE.Quaternion();
  const lo = [-2.6, -1.6, -1.6, -2.3, -1.1, -1.2], hi = [.9, 1.6, 1.6, -.05, 1.1, 1.2];
  const cost = (v) => {
    setArm(c, side, v); J['shoulder' + side].updateWorldMatrix(true, true);
    P.set(0, -.045, 0); wr.localToWorld(P); Q.set(0, -.125, 0); wr.localToWorld(Q); X.set(s, 0, 0).applyQuaternion(wr.getWorldQuaternion(q));
    return P.distanceToSquared(on) * 60 + Q.distanceToSquared(tip) * 14 + (palm ? 1 - palm * X.y : 0) * .035 + v.reduce((k, x, i) => k + (x - start[i]) ** 2, 0) * .0012;
  };
  let best = null, bc = 1e9;
  for (const s0 of [start, [-1, 0, start[2], -1, 0, 0], [-1.2, .6 * s, .5 * s, -.8, 0, 0], [-.8, -.6 * s, .1 * s, -1.4, 0, 0], [-1.3, .9, -.4, -.7, 0, 0], [-1.3, -.9, .4, -.7, 0, 0]]) {
    let v = [...s0], k = cost(v), step = .4;
    while (step > .0008) {
      let moved = false;
      for (let i = 0; i < 6; i++) for (const d of [step, -step]) { const w = [...v]; w[i] = Math.min(hi[i], Math.max(lo[i], w[i] + d)); const e = cost(w); if (e < k - 1e-9) { v = w; k = e; moved = true; } }
      if (!moved) step *= .6;
    }
    if (k < bc) { bc = k; best = v; }
  }
  cost(best); console.log('arm', side, 'miss', P.distanceTo(on).toFixed(3), 'palm', X.y.toFixed(2)); setArm(c, side, start);
  return best;
}

// Walking. d = distance walked so far (root moves with it), so the feet never slide. amp 1 = normal stride.
export function walk(c, d, { stride = .62, lean = .06, arms = .35, drop = .02 } = {}) {
  const J = c.joints, ph = d / (stride * 2), bob = Math.abs(Math.sin(ph * Math.PI * 2));
  J.hips.position.y -= drop + .018 * bob; J.chest.rotation.x += lean;
  for (const [side, s, o] of [['L', 1, 0], ['R', -1, .5]]) {
    const p = (((ph + o) % 1) + 1) % 1, stance = p < .5;
    const z = stance ? stride * (.5 - p * 2) : stride * (-.5 + ease(0, 1, (p - .5) * 2)), y = stance ? 0 : Math.sin((p - .5) * 2 * Math.PI) * .085;
    c.plantFoot(side, s * .085, .105 + y, z * .98, s * .05);
    J['shoulder' + side].rotation.x += Math.cos((p) * Math.PI * 2) * arms; J['elbow' + side].rotation.x -= arms * .5;
  }
}
// Lies on the back with the head towards -x. (x, z) is where the feet are, y the surface.
export function lie(c, x, y, z, turn = Math.PI / 2) { c.root.rotation.set(-Math.PI / 2, turn, 0, 'YXZ'); c.root.position.set(x, y + .16, z); }
export const closeEyes = (c, k) => c.lids.forEach((l) => { l.scale.y = Math.max(l.scale.y, k); });
