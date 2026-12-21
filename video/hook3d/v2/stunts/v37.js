(() => {
// ---- shared helpers for v37-v43 (inlined per file, wrapped in an IIFE) ----
if (!ENVS['undefined']) ENVS['undefined'] = ENVS.hall;   // stunt templates have no env mapping in scenes2.js
const V3 = THREE.Vector3, PI = Math.PI;
const sstep = (a, b, x) => { x = cl((x - a) / (b - a)); return x * x * (3 - 2 * x) };
function baseRoom(o = {}) {
  S.background = new THREE.Color(o.bg ?? 0x0d3fa8); S.fog = null; S.environmentIntensity = .55; R.toneMappingExposure = 1.0;
  gridRoom();
  const key = new THREE.DirectionalLight(0xffffff, o.key ?? 2.6); key.position.set(o.kx ?? 4, 12, o.kz ?? 9); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  const sc = key.shadow.camera; sc.left = -9; sc.right = 9; sc.top = 9; sc.bottom = -22; sc.far = 50; key.target.position.set(0, 0, -4); S.add(key, key.target);
  S.add(new THREE.HemisphereLight(0xcfe4ff, 0x1c3a8a, .9));
  const rim = new THREE.DirectionalLight(0x7fd2ff, 2.2); rim.position.set(-6, 6, -10); S.add(rim);
  const rim2 = new THREE.DirectionalLight(0xffd0a0, 1.2); rim2.position.set(8, 4, 6); S.add(rim2);
  S.userData.bloom = { strength: .42, radius: .65, threshold: .86 };
  const n = 260, pp = new Float32Array(n * 3); for (let i = 0; i < n; i++) { pp[i * 3] = (rnd() - .5) * 20; pp[i * 3 + 1] = rnd() * 12; pp[i * 3 + 2] = -24 + rnd() * 30 }
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pp, 3)); S.add(new THREE.Points(pg, new THREE.PointsMaterial({ color: 0xcfe6ff, size: .07, transparent: true, opacity: .7, depthWrite: false })));
  return { key };
}
const MAT = (c, r = .5, m = .05, x = {}) => new THREE.MeshStandardMaterial(Object.assign({ color: c, roughness: r, metalness: m }, x));
function add(g, m, p, castS = true) { if (p) m.position.set(p[0], p[1], p[2]); m.castShadow = castS; m.receiveShadow = true; g.add(m); return m }
const BOX = (w, h, d, c, r, m) => new THREE.Mesh(new THREE.BoxGeometry(w, h, d), MAT(c, r, m));
const CYL = (r0, r1, h, c, r, m, seg = 28) => new THREE.Mesh(new THREE.CylinderGeometry(r0, r1, h, seg), MAT(c, r, m));
const SPH = (r, c, rr, m) => new THREE.Mesh(new THREE.SphereGeometry(r, 36, 24), MAT(c, rr, m));
// continuous camera path: keys [t, px,py,pz, lx,ly,lz, fov]; C1 Hermite so the camera never "cuts"
function camVals(keys, t) {
  const n = keys.length; t = cl(t, keys[0][0], keys[n - 1][0]); let i = 0; while (i < n - 2 && t > keys[i + 1][0]) i++;
  const k0 = keys[i], k1 = keys[i + 1], dt = k1[0] - k0[0], u = cl((t - k0[0]) / dt); const km = keys[Math.max(0, i - 1)], kp = keys[Math.min(n - 1, i + 2)];
  const h00 = 2 * u ** 3 - 3 * u ** 2 + 1, h10 = u ** 3 - 2 * u ** 2 + u, h01 = -2 * u ** 3 + 3 * u ** 2, h11 = u ** 3 - u ** 2; const o = [];
  for (let c = 1; c <= 7; c++) { const m0 = (k1[c] - km[c]) / Math.max(1e-3, k1[0] - km[0]), m1 = (kp[c] - k0[c]) / Math.max(1e-3, kp[0] - k0[0]); o.push(h00 * k0[c] + h10 * dt * m0 + h01 * k1[c] + h11 * dt * m1) }
  return o;
}
function camPath(keys, t) { const o = camVals(keys, t); CAM.position.set(o[0], o[1], o[2]); CAM.lookAt(o[3], o[4], o[5]); CAM.fov = o[6]; CAM.updateProjectionMatrix() }
// camera in a moving subject's frame: keys give [side, up, fwd] for position and look point; yaw/origin of the subject
function camFollow(keys, t, org, yaw) { const o = camVals(keys, t); const F = new V3(Math.sin(yaw), 0, Math.cos(yaw)), Sd = new V3(Math.cos(yaw), 0, -Math.sin(yaw)); const w = (a, b, c) => org.clone().addScaledVector(Sd, a).addScaledVector(F, c).add(new V3(0, b, 0)); CAM.position.copy(w(o[0], o[1], o[2])); CAM.lookAt(w(o[3], o[4], o[5])); CAM.fov = o[6]; CAM.updateProjectionMatrix() }
const RJ = (j, x = 0, y = 0, z = 0) => j.rotation.set(x, y, z);
// bouncing ballistic point: returns [pos, vel] at time t (starts at t=0 with p0,v0), floor at fy, restitution e
function bounce(p0, v0, t, o = {}) {
  const g = o.g ?? 9.8, e = o.e ?? .5, fy = o.fy ?? 0, fr = o.fr ?? .85; let x = p0[0], y = p0[1], z = p0[2], vx = v0[0], vy = v0[1], vz = v0[2], tt = 0; const dt = 1 / 120;
  while (tt < t - 1e-9) { const h = Math.min(dt, t - tt); vy -= g * h; x += vx * h; y += vy * h; z += vz * h; if (y < fy) { y = fy; if (Math.abs(vy) < 1.1) vy = 0; else vy = -vy * e; vx *= fr; vz *= fr } tt += h }
  return [x, y, z, vx, vy, vz];
}
// stretch a unit cylinder (along y) between two points
const _up = new V3(0, 1, 0), _d = new V3();
function link(m, a, b, r) { _d.subVectors(b, a); const L = _d.length(); m.position.copy(a).addScaledVector(_d, .5); if (L > 1e-5) m.quaternion.setFromUnitVectors(_up, _d.multiplyScalar(1 / L)); m.scale.set(r, L, r) }
function unitCyl(c, o = {}) { const m = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 1, 8), MAT(c, o.r ?? .3, 0, o.x || {})); m.castShadow = true; return m }
function palm(f, side) { const j = f.userData.J[side < 0 ? 'rWr' : 'lWr']; return j.localToWorld(new V3(0, -.09, .03)) }
function wristW(f, side) { const j = f.userData.J[side < 0 ? 'rWr' : 'lWr']; return j.localToWorld(new V3(0, 0, 0)) }
function burstSprites(n, color, add_ = true) { const a = []; for (let i = 0; i < n; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: GT, color, transparent: true, depthWrite: false, blending: add_ ? THREE.AdditiveBlending : THREE.NormalBlending, opacity: 0 })); s.visible = false; S.add(s); a.push(s) } return a }
// radial burst at point P starting at time t0 (sprites)
function updBurst(a, P, t, t0, sp = 6, size = 1.6, life = 1.2) { const e = t - t0; a.forEach((s, i) => { s.visible = e > 0 && e < life; if (!s.visible) return; const th = i * 2.399, ph = Math.acos(1 - 2 * ((i * .618) % 1)); const d = sp * (1 - Math.exp(-e * 3)) / 3 * (.5 + (i % 5) * .15); s.position.set(P.x + Math.sin(ph) * Math.cos(th) * d, P.y + Math.cos(ph) * d * .8 + Math.max(0, e - .3) * -1.5, P.z + Math.sin(ph) * Math.sin(th) * d); s.scale.setScalar(size * (.5 + .5 * Math.min(1, e * 4)) * (1 - e / life * .4)); s.material.opacity = Math.max(0, 1 - e / life) * .9 }) }
function finishFlash(t, hit) { S.userData.whiteFlash = seg(t, 9.55, 10.08) + (t > hit && t < hit + .12 ? .55 : 0) }

// walking pose applied after f.userData.update(): phase in radians, amp 0..1
function walkPose(f, ph, amp = 1) { const J = f.userData.J, s = Math.sin(ph) * amp, c = Math.cos(ph) * amp;
  RJ(J.rHp, .55 * s, 0, -.03); RJ(J.lHp, -.55 * s, 0, .03); RJ(J.rKn, .1 + .85 * Math.max(0, -Math.sin(ph + 1.0)) * amp); RJ(J.lKn, .1 + .85 * Math.max(0, Math.sin(ph + 1.0)) * amp);
  RJ(J.rAn, -.1 * s); RJ(J.lAn, .1 * s); RJ(J.rSh, -.5 * s, 0, .1); RJ(J.lSh, .5 * s, 0, -.1); RJ(J.rEl, -.35 - .25 * Math.max(0, -s)); RJ(J.lEl, -.35 - .25 * Math.max(0, s));
  J.hips.position.y = .98 - .035 * Math.abs(c) * amp; J.hips.rotation.y = .1 * s; J.spine.rotation.y = -.1 * s; }
T.v37 = (P) => {
  baseRoom({ kx: 3 });
  S.userData.blurN = t => ((t > .2 && t < 2.3) || (t > 8.6 && t < 9.4)) ? 4 : 1;
  const f = humanMan({ skin: 0xe2b38a, hair: 0x6a3b1d, cloth: 0xb8372f, pants: 0x2a3a52, shoe: 0x2b2b2b, stubble: false }); S.add(f); const J = f.userData.J;
  const GL = MAT(0xf4f1e6, .18, 0, { transparent: true, opacity: .9, emissive: 0x332f20 });
  const cols = [0xe23a3a, 0xf2c230, 0x2fb8a6], BR = .22; const balls = cols.map(c => { const b = SPH(BR, c, .28, .1); b.castShadow = true; S.add(b); return b });
  const BT = .42, HH = .95;
  const hands = (t) => ({ r: wristW(f, -1), l: wristW(f, 1) });
  const strands = []; for (let i = 0; i < 14; i++) { const m = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 1, 8), GL); m.castShadow = true; m.visible = false; S.add(m); strands.push(m) }
  const ep = (i) => (3 * 0 + 0); // placeholder
  // juggle path for ball i at time t (uses the two palm positions at that time; frozen hand table so hands move smoothly)
  const palmAt = (t, side) => { const x = side * .32, bob = Math.sin(t / BT * PI * 2) * .05; return new V3(x, 1.0 + bob, .4) };
  const juggle = (i, t) => {
    const s = t / BT + i, n = Math.floor(s / 3), c = s - 3 * n; const sd = (n % 2 === 0) ? -1 : 1;   // thrown from side sd, lands on -sd
    const a = palmAt(t, sd), b = palmAt(t, -sd);
    if (c < 2) { const k = c / 2; const p = a.clone().lerp(b, k); p.y += 4 * HH * k * (1 - k); p.z += .02 * i; return p }
    const k = c - 2; const p = b.clone().lerp(palmAt(t, -sd).add(new V3(sd * .12, 0, 0)), k); p.y -= .04 * Math.sin(k * PI); return p;
  };
  const T_STICK = 2.1, T_LSTICK = 4.3, T_FOOT = 6.4;
  // fallen balls (1,2) after T_STICK: ballistic from juggle state
  const fallen = [1, 2].map(i => { const p = juggle(i, T_STICK), q = juggle(i, T_STICK + .01); const v = q.clone().sub(p).multiplyScalar(100); v.add(new V3(i === 1 ? -1.2 : 1.6, 0, 1.2)); return { p, v } });
  // glue bottle
  const bottle = new THREE.Group(); { add(bottle, CYL(.62, .62, 1.7, 0xf5f5f0, .35, 0), [0, 0, 0]); add(bottle, CYL(.2, .62, .5, 0xf5f5f0, .35, 0), [0, 1.1, 0]); add(bottle, CYL(.22, .22, .3, 0xff7a1a, .4, 0), [0, 1.5, 0]); const lab = CYL(.635, .635, .75, 0x2f6fd8, .5, 0); add(bottle, lab, [0, -.1, 0]); }
  bottle.visible = false; bottle.scale.setScalar(1.5); S.add(bottle);
  const stream = unitCyl(0xf4f1e6, { x: { emissive: 0x332f20, transparent: true, opacity: .92 } }); stream.visible = false; S.add(stream);
  const glob = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 20), GL); glob.visible = false; glob.castShadow = true; S.add(glob);
  const burst = burstSprites(26, 0xfff4cc); const burst2 = burstSprites(14, 0xffffff, false);
  const sfoot = []; 
  return (u) => {
    const t = CURT; const bob = Math.sin(t / BT * PI * 2);
    // ---- man pose ----
    f.userData.update(t, 'stand', {});
    const juggling = t < T_STICK + .35;
    if (juggling) { RJ(J.rSh, -.5 + .1 * bob, -.1, .3); RJ(J.lSh, -.5 - .1 * bob, .1, -.3); RJ(J.rEl, -1.15); RJ(J.lEl, -1.15); RJ(J.rWr, -.25); RJ(J.lWr, -.25); RJ(J.head, -.18 + .05 * bob, .08 * Math.sin(t * 2.2), 0) }
    else {
      const thrash = sstep(T_STICK + .2, T_STICK + .7, t); const w = Math.sin(t * 8.5);
      // right arm yanks up/down trying to shake the ball off
      RJ(J.rSh, lerp(-.85, -1.2 + .8 * w * (t < T_LSTICK ? 1 : .35), thrash), -.1, .22 + .25 * w * thrash * (t < T_LSTICK ? 1 : .3)); RJ(J.rEl, -1.55 + .35 * w * thrash);
      if (t < T_LSTICK - .5) { RJ(J.lSh, -.55 + .15 * Math.sin(t * 5), .1, -.5); RJ(J.lEl, -1.0) }       // left hand reaching to help
      else { const k = sstep(T_LSTICK - .5, T_LSTICK, t); RJ(J.lSh, lerp(-.55, -1.1, k), lerp(.1, -.5, k), lerp(-.5, -.2, k)); RJ(J.lEl, lerp(-1.0, -1.5, k)) }
      RJ(J.head, -.3, .15 * Math.sin(t * 3), 0);
      if (t > T_LSTICK) { const pull = Math.sin(t * 6) * sstep(T_LSTICK, T_LSTICK + .5, t); J.rSh.rotation.z += .25 * pull; J.lSh.rotation.z -= .25 * pull }
    }
    // body motion: hopping when the shoe sticks
    const foot = t > T_FOOT; let hop = 0; if (foot) { const k = t - T_FOOT; hop = Math.max(0, Math.sin(k * 9)) * .12 * (t < 8.7 ? 1 : 0); f.userData.J.hips.position.y += hop; RJ(J.rHp, -.9 * sstep(T_FOOT, T_FOOT + .4, t), 0, -.03); RJ(J.rKn, 1.1 * sstep(T_FOOT, T_FOOT + .4, t)) }
    f.position.set(0, 0, 0); f.rotation.set(0, .22 * Math.sin(t * .8) * (t < 7 ? 1 : 0), 0);
    if (t > 8.75) { const e = t - 8.75; f.rotation.x = -.15 * Math.min(1, e * 3) * Math.exp(-e * 2); f.position.y = 0 }
    f.updateMatrixWorld(true);
    const pr = palm(f, -1), pl = palm(f, 1);
    // ---- balls ----
    // ball 0: juggled, then stuck to right hand, then pinched by the left hand too
    let b0;
    if (t < T_STICK) b0 = juggle(0, t); else { const lag = palm(f, -1); const wob = new V3(Math.sin(t * 8.5 - .9) * .1, -.2 + Math.cos(t * 8.5 - .9) * .1 * (t < T_LSTICK ? 1 : .2), .12); b0 = lag.clone().add(wob); if (t > T_LSTICK) b0.lerp(pl.clone().add(pr).multiplyScalar(.5).add(new V3(0, -.12, .14)), sstep(T_LSTICK, T_LSTICK + .3, t)) }
    balls[0].position.copy(b0); balls[0].rotation.set(t * 3, t * 2, 0);
    for (let k = 0; k < 2; k++) {
      const i = k + 1, b = balls[i]; let p;
      if (t < T_STICK) p = juggle(i, t); else {
        const o = bounce([fallen[k].p.x, fallen[k].p.y - BR * 0, fallen[k].p.z], [fallen[k].v.x, fallen[k].v.y, fallen[k].v.z], t - T_STICK, { fy: BR, e: .62, fr: .88 }); p = new V3(o[0], o[1], o[2]);
        if (i === 2) { // rolls toward shoe and sticks to it at T_FOOT
          const q = p.clone(); const kk = sstep(T_FOOT - 1.1, T_FOOT, t); const shoe = f.userData.J.rAn.localToWorld(new V3(0, -.06, .1)); q.lerp(new V3(shoe.x, Math.max(BR, shoe.y + .18), shoe.z + .1), kk); p = t > T_FOOT ? shoe.clone().add(new V3(0, .17 + (J.rHp.rotation.x < -.3 ? 0 : 0), .1)) : q }
      }
      b.position.copy(p); b.rotation.set(t * 2 + i, t * 3, 0);
    }
    // ---- glue strands ----
    let si = 0; const S_ = (a, b, r) => { if (si >= strands.length) return; const m = strands[si++]; m.visible = true; link(m, a, b, r) };
    const thin = (a, b, r0) => r0 / Math.sqrt(Math.max(1, a.distanceTo(b) / .12));
    if (t > T_STICK) { for (let k = 0; k < 3; k++) { const o = new V3((k - 1) * .035, 0, (k - 1) * .02); const a = pr.clone().add(o); const b = b0.clone().add(new V3((k - 1) * .09, .18, 0)); S_(a, b, thin(a, b, .045)) } }
    if (t > T_LSTICK) { for (let k = 0; k < 3; k++) { const o = new V3((k - 1) * .035, 0, (k - 1) * .02); const a = pl.clone().add(o); const b = b0.clone().add(new V3((k - 1) * .09, .1, .1)); S_(a, b, thin(a, b, .045)) } }
    if (t > T_FOOT) { const sh = f.userData.J.rAn.localToWorld(new V3(0, -.05, .12)); const bb = balls[2].position; for (let k = 0; k < 3; k++) { const a = sh.clone().add(new V3((k - 1) * .05, 0, 0)), b = bb.clone().add(new V3((k - 1) * .1, -.14, .02)); S_(a, b, thin(a, b, .045)) } }
    for (; si < strands.length; si++) strands[si].visible = false;
    // ---- bottle + pour ----
    const bv = t > 6.7; bottle.visible = bv;
    const tipT = new V3(lerp(2.2, .05, io(seg(t, 6.7, 7.9))), lerp(7.5, 3.2, io(seg(t, 6.7, 7.9))), lerp(.5, .15, io(seg(t, 6.7, 7.9))));
    const tilt = lerp(.15, 2.35, io(seg(t, 7.2, 8.3)));
    bottle.rotation.set(0, 0, tilt); bottle.position.copy(tipT).sub(new V3(0, 1.62 * 1.5, 0).applyEuler(bottle.rotation));
    const pouring = t > 7.9 && t < 8.8; const head = new V3(0, 1.97, .02);
    stream.visible = pouring; if (pouring) { const k = seg(t, 7.9, 8.8); const a = tipT.clone(); const b = a.clone().lerp(head, ease(k * 1.3)); link(stream, a, b, .11 + .04 * Math.sin(t * 20)) }
    const gl = t > 8.8; glob.visible = gl; if (gl) { const e = t - 8.8; const g = ease(e * 2.2); glob.position.set(0, 1.98 - .05 * g, .02); glob.scale.set(.2 + .55 * g, .13 + .25 * g, .2 + .55 * g) }
    updBurst(burst, new V3(0, 1.95, .1), t, 8.8, 7, 1.7, 1.1); updBurst(burst2, new V3(0, 1.9, .1), t, 8.8, 5, 1.1, 1.0);
    // ---- camera ----
    camPath([[0, 1.0, 1.2, 3.6, 0, 1.15, .4, 46], [1.1, 1.8, 1.7, 4.0, 0, 1.25, .3, 48], [2.1, -1.2, 1.35, 3.0, .1, 1.1, .4, 44], [3.4, -.5, 1.6, 3.6, 0, 1.2, .3, 46], [5.0, 1.9, 1.3, 3.8, 0, 1.0, .3, 50], [6.4, .8, .6, 3.8, .1, .6, .2, 50], [7.4, -1.3, 1.5, 4.8, 0, 2.0, 0, 52], [8.5, -.2, 2.05, 3.4, 0, 1.9, 0, 46], [9.2, 0, 1.95, 2.4, 0, 1.9, 0, 38], [10.12, 0, 1.95, 2.0, 0, 1.9, 0, 34]], t);
    if (t > 8.8) { const e = t - 8.8, sh = .12 * Math.exp(-e * 3) * Math.sin(t * 100); CAM.position.x += sh; CAM.position.y += sh }
    finishFlash(t, 8.8);
  };
};
})();
