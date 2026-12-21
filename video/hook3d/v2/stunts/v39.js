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
T.v39 = (P) => {
  baseRoom({ kx: 5 });
  S.userData.blurN = t => ((t > 6.9 && t < 9.4)) ? 4 : 1;
  const car = new THREE.Group(); S.add(car);
  const f = humanMan({ skin: 0xf0c8a4, hair: 0xc89a4a, cloth: 0x7a2f3a, pants: 0x22304a, shoe: 0x1a1a1a, stubble: true }); f.rotation.y = PI; car.add(f); const J = f.userData.J;
  { add(car, BOX(1.1, .3, 1.0, 0x16161c, .7, 0), [0, .3, 0]); add(car, BOX(1.0, .8, .22, 0x16161c, .7, 0), [0, .8, .55]); 
    add(car, BOX(1.4, .12, 1.8, 0x23232b, .6, .2), [0, .12, -.25]);
    for (const sx of [-1, 1]) add(car, BOX(.12, .45, .9, 0x22222a, .7, 0), [sx * .62, .45, .05]);
    const col = CYL(.045, .06, .9, 0x2a2a30, .5, .4); col.rotation.x = -.9; add(car, col, [0, .85, -.6]);
    add(car, BOX(.5, .5, .5, 0x1b1b22, .6, .2), [0, .45, -.85]); }
  const wheel = new THREE.Group(); { const rim = new THREE.Mesh(new THREE.TorusGeometry(.38, .05, 16, 48), MAT(0x15151a, .45, .2)); rim.castShadow = true; wheel.add(rim); const hub = CYL(.13, .13, .08, 0xb0b0b8, .3, .8); hub.rotation.x = PI / 2; wheel.add(hub);
    for (let i = 0; i < 3; i++) { const sp = BOX(.38, .05, .04, 0x15151a, .5, .2); sp.rotation.z = i * PI * 2 / 3 + PI / 2; sp.position.set(Math.cos(i * PI * 2 / 3 - PI / 2) * .0, 0, 0); wheel.add(sp) } }
  wheel.position.set(0, 1.12, -.6); wheel.rotation.x = -.5; car.add(wheel); const wheelPivot = wheel;
  // coffee cup
  const cup = new THREE.Group(); add(cup, CYL(.17, .13, .36, 0xf4f4f0, .5, 0), [0, .18, 0]); add(cup, CYL(.175, .175, .1, 0x7a3f1f, .6, 0), [0, .17, 0]); add(cup, CYL(.18, .18, .02, 0xffffff, .5, 0), [0, .37, 0]); cup.position.set(.85, .08, -.5); car.add(cup);
  const steam = burstSprites(8, 0xffffff, false); 
  // road furniture
  const dashes = [], poles = [];
  for (let i = 0; i < 12; i++) for (const sx of [-1, 1]) { const d = new THREE.Mesh(new THREE.PlaneGeometry(.22, 1.8), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: .9 })); d.rotation.x = -PI / 2; d.userData.sx = sx; d.userData.i = i; S.add(d); dashes.push(d) }
  for (let i = 0; i < 6; i++) for (const sx of [-1, 1]) { const g = new THREE.Group(); add(g, CYL(.09, .09, 2.4, 0xe9e9ee, .4, .1, 12), [0, 1.2, 0]); add(g, BOX(.5, .22, .06, 0xff5a2a, .4, 0), [0, 2.0, 0]); g.userData.sx = sx; g.userData.i = i; S.add(g); poles.push(g) }
  // barrier
  const bar = new THREE.Group(); { for (let i = 0; i < 4; i++) add(bar, BOX(.8, 2.4, 1.0, i % 2 ? 0xf2f2f2 : 0xe03030, .5, 0), [(i - 1.5) * .8, 1.2, 0]); add(bar, BOX(3.3, .15, 1.1, 0x222222, .5, 0), [0, 2.45, 0]) } bar.visible = false; S.add(bar);
  const burst = burstSprites(30, 0xfff0c0); const burst2 = burstSprites(16, 0xff8a30);
  const SP = 14;
  return (u) => {
    const t = CURT;
    f.userData.update(t, 'stand', {});
    RJ(J.hips); J.hips.position.set(0, .56, .02); RJ(J.rHp, -1.45, 0, -.1); RJ(J.lHp, -1.45, 0, .1); RJ(J.rKn, 1.5); RJ(J.lKn, 1.5); RJ(J.rAn, .15); RJ(J.lAn, .15);
    const nod = Math.pow(Math.max(0, Math.sin(t * 1.15 + .4)), 2); const jerk = (Math.sin(t * 1.15 + .4) < -.97) ? .7 : 0;
    const drop = sstep(7.6, 8.4, t); const hp = .12 + .38 * nod + 1.0 * drop - .35 * jerk; const pitch = clampv(hp, -.3, 1.2);
    RJ(J.head, pitch, .06 * Math.sin(t * .9), .08 * Math.sin(t * 1.3)); RJ(J.neck, pitch * .3, 0, 0); RJ(J.spine, .08 + .25 * drop, 0, 0);
    RJ(J.rSh, -1.05, .1, .12); RJ(J.lSh, -1.05, -.1, -.12); RJ(J.rEl, -.7 - .3 * drop); RJ(J.lEl, -.7 - .3 * drop); RJ(J.rWr, -.3); RJ(J.lWr, -.3);
    const eyeOpen = Math.max(.08, .5 - .35 * nod - .4 * drop + .45 * jerk); J.eyes.forEach(e => e.scale.y = eyeOpen);
    // steering: small corrections, then veer
    const steer = .25 * Math.sin(t * 1.7) + (t > 7.2 ? .9 * sstep(7.2, 8.6, t) : 0); wheel.rotation.set(-.5, 0, steer);
    // swerve
    const sw = sstep(7.4, 8.9, t); car.rotation.set(0, .06 * sw * Math.sin(t * 3) - .25 * sw, .05 * Math.sin(t * 2.2) + .12 * sw); car.position.set(.9 * sw, 0, 0);
    steam.forEach((s, i) => { const a = ((t * .5 + i / 8) % 1); s.visible = true; s.position.set(cup.position.x + Math.sin(i + t) * .05, .5 + a * .9, cup.position.z); s.scale.setScalar(.15 + a * .35); s.material.opacity = (1 - a) * .35 });
    // road streaming toward +z
    dashes.forEach(d => { const z = ((d.userData.i * 4 - SP * t) % 48 + 48) % 48 - 40 + 14; d.position.set(d.userData.sx * 1.9, .012, z) });
    poles.forEach(g => { const z = ((g.userData.i * 8 - SP * t) % 48 + 48) % 48 - 40 + 14; g.position.set(g.userData.sx * 4.3, 0, z) });
    // barrier: comes from the far wall, reaches the car at 8.9
    const bz = -1.55 - SP * Math.max(0, 8.9 - t) * (t < 8.9 ? 1 : 0); bar.visible = t > 6.9 && t < 9.0; bar.position.set(0, 0, bz);
    updBurst(burst, new V3(0, 1.3, -1.2), t, 8.9, 9, 2.0, 1.0); updBurst(burst2, new V3(0, 1.0, -1.2), t, 8.9, 6, 1.6, .9);
    // camera: front close -> orbit side -> behind, looking down the road at the barrier
    camPath([[0, 1.3, 1.95, -3.0, 0, 1.35, 0, 36], [1.6, .4, 1.7, -3.3, 0, 1.3, 0, 36], [3.2, -2.9, 1.3, -1.6, 0, 1.25, -.1, 40], [5.0, -3.2, 1.5, .6, 0, 1.2, -.3, 42], [6.8, -3.6, 1.5, 1.6, .4, 1.15, -.5, 48], [8.0, -4.6, 1.6, 3.0, .8, 1.1, -1.8, 56], [8.9, -4.8, 1.6, 3.4, 1.0, 1.1, -1.6, 60], [10.12, -4.8, 1.6, 3.4, 1.0, 1.1, -1.6, 60]], t);
    if (t > 8.9) { const e = t - 8.9, sh = .2 * Math.exp(-e * 2.5) * Math.sin(t * 90); CAM.position.x += sh; CAM.position.y += sh * .8 }
    finishFlash(t, 8.9);
  };
  function clampv(x, a, b) { return Math.max(a, Math.min(b, x)) }
};
})();
