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
T.v38 = (P) => {
  baseRoom({ kx: 2 });
  S.userData.blurN = t => ((t > 8.5 && t < 9.3)) ? 4 : 1;
  const f = humanMan({ skin: 0x8a5a3c, hair: 0x15100c, cloth: 0x2f7a68, pants: 0x3a3a46, shoe: 0xe8e8e8, stubble: true }); S.add(f); const J = f.userData.J;
  // desk on wheels
  const desk = new THREE.Group(); S.add(desk);
  { const wood = 0xb07a45; add(desk, BOX(2.1, .09, 1.05, wood, .45, 0), [0, .86, 0]);
    for (const sx of [-1, 1]) { add(desk, BOX(.07, .8, .9, 0x8a5a30, .5, 0), [sx * .98, .45, 0]); }
    add(desk, BOX(.7, .5, .85, 0x9a6a38, .5, 0), [.55, .55, 0]); for (let i = 0; i < 3; i++) add(desk, BOX(.62, .13, .02, 0xd0a070, .4, .2), [.55, .72 - i * .15, .43]);
    for (const [x, z] of [[-.95, -.4], [.95, -.4], [-.95, .4], [.95, .4]]) { const w = CYL(.09, .09, .06, 0x222222, .6, 0, 20); w.rotation.z = PI / 2; add(desk, w, [x, .09, z]); }
    const lap = new THREE.Group(); add(lap, BOX(.62, .03, .42, 0xc8ccd4, .3, .8), [0, 0, 0]); const scr = new THREE.Group(); add(scr, BOX(.62, .42, .025, 0xc8ccd4, .3, .8), [0, .21, 0]);
    const sm = new THREE.Mesh(new THREE.PlaneGeometry(.56, .36), new THREE.MeshBasicMaterial({ color: 0xbfe3ff })); sm.position.set(0, .21, .014); scr.add(sm); scr.position.set(0, .015, -.2); scr.rotation.x = -.25; lap.add(scr); lap.position.set(-.3, .92, 0); desk.add(lap);
    add(desk, CYL(.06, .05, .11, 0xffffff, .4, 0), [.25, .96, .25]); if (0) { const lampB = CYL(.1, .12, .03, 0x222222, .5, .2); add(desk, lampB, [-.8, .92, -.3]);
    const arm = CYL(.012, .012, .5, 0x222222, .4, .5); add(desk, arm, [-.8, 1.17, -.3]); add(desk, new THREE.Mesh(new THREE.ConeGeometry(.12, .16, 20, 1, true), MAT(0x2f9a6a, .4, 0, { side: THREE.DoubleSide })), [-.7, 1.4, -.3]);
    }  }
  const papers = []; for (let i = 0; i < 12; i++) { const p = new THREE.Mesh(new THREE.PlaneGeometry(.3, .4), new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .8, side: THREE.DoubleSide })); p.castShadow = true; S.add(p); papers.push(p) }
  // lightbulb
  const bulb = new THREE.Group(); { const gl = new THREE.Mesh(new THREE.SphereGeometry(.38, 32, 24), new THREE.MeshStandardMaterial({ color: 0xfff1b0, emissive: 0xffd24a, emissiveIntensity: 3, roughness: .1 })); gl.scale.set(1, 1.12, 1); bulb.add(gl);
    add(bulb, CYL(.17, .22, .22, 0xb8b8c0, .3, .9), [0, -.46, 0]); add(bulb, CYL(.16, .16, .1, 0x333333, .5, .3), [0, -.6, 0]); }
  bulb.visible = false; S.add(bulb); const bl = new THREE.PointLight(0xffd870, 0, 12); S.add(bl); const halo = glow(0xffe08a, 4.5, 0); S.add(halo);
  const burst = burstSprites(24, 0xffe9a0);
  const CX = 0, CZ = -4, RR = 3.3, OM = .46, TH0 = -.9, R0 = RR;
  const posAt = (th, r = RR) => new V3(CX + r * Math.sin(th), 0, CZ + r * Math.cos(th));
  const yawAt = th => Math.atan2(Math.cos(th), -Math.sin(th));
  return (u) => {
    const t = CURT; const walk = 1 - sstep(8.0, 8.5, t); const stopT = Math.min(t, 8.3);
    const th = TH0 + OM * (t < 8.3 ? t : 8.3 + (t - 8.3) * 0) ;   // man stops at 8.3
    const yaw = yawAt(th); const mp = posAt(th);
    f.userData.update(t, 'stand', {}); const ph = t * 6.3; if (walk > 0) walkPose(f, ph, walk);
    f.position.copy(mp); f.rotation.set(0, yaw, 0);
    // desk lags behind on the same circle; catches up at the end
    const gap = lerp(.9, .3, sstep(7.5, 8.6, t)); const dth = th - gap - .06 * Math.sin(t * 2.3) + (t > 8.3 ? (OM * (t - 8.3)) * .0 : 0);
    let dyaw = yawAt(dth); const dpos = posAt(dth, RR);
    if (t >= 8.3) { const k = sstep(8.3, 8.72, t); const d2 = th - lerp(gap, .26, k); dyaw = yawAt(d2); dpos.copy(posAt(d2, RR)) }
    desk.position.copy(dpos); desk.rotation.set(.025 * Math.sin(t * 9), dyaw + PI / 2 - PI / 2 + PI * 0, .05 * Math.sin(t * 7.3));
    desk.rotation.order = 'YXZ'; desk.rotation.set(.02 * Math.sin(t * 9), dyaw + PI / 2, .05 * Math.sin(t * 7.3));
    // impact: man lurches forward
    if (t > 8.72) { const e = t - 8.72; f.rotation.x = .28 * Math.exp(-e * 3.5) * Math.cos(e * 9); f.position.addScaledVector(new V3(Math.sin(yaw), 0, Math.cos(yaw)), .35 * (1 - Math.exp(-e * 12)) * Math.exp(-e * 1.2)); RJ(J.rSh, -.9, 0, .6); RJ(J.lSh, -.9, 0, -.6); RJ(J.head, -.3, 0, 0) }
    // papers trailing the desk
    papers.forEach((p, i) => { const k = (i / papers.length); const age = ((t * .6 + k) % 1); const back = .6 + age * 3.5; const thp = dth - back / RR; const pp = posAt(thp, RR + Math.sin(i * 3.1 + t * 2) * .6); p.position.set(pp.x, .7 + age * 1.8 + Math.sin(t * 3 + i) * .3, pp.z); p.rotation.set(t * 2 + i, t * 3 + i * 2, i); p.visible = t < 8.9; });
    // bulb
    const bt = t - 8.75; const bon = bt > 0; bulb.visible = bon; if (bon) { const sc = Math.min(1, bt * 7) * (1 + .15 * Math.sin(bt * 30) * Math.exp(-bt * 6)) * (1 + bt * .6); bulb.scale.setScalar(sc * 1.1); const hp = f.position.clone().add(new V3(0, 2.7 + .25 * Math.min(1, bt * 4), 0)); bulb.position.copy(hp); bl.position.copy(hp); bl.intensity = 60 * Math.min(1, bt * 8); halo.position.copy(hp); halo.material.opacity = Math.min(1, bt * 6) * .9; halo.scale.setScalar(3.5 + bt * 3) } else { bl.intensity = 0; halo.material.opacity = 0 }
    updBurst(burst, f.position.clone().add(new V3(0, 2.7, 0)), t, 8.75, 8, 1.8, 1.0);
    // camera in man's frame (orbits from front, to side, behind (desk in foreground), back to front)
    const mf = f.position.clone(); const my = yaw;
    camFollow([[0, 2.6, 1.0, 3.2, 0, .95, .3, 46], [1.5, 3.4, 1.2, 1.0, 0, .95, -.2, 46], [3.2, 3.6, 1.0, -1.5, 0, .9, -.6, 46], [5.0, 1.6, 1.4, -4.2, 0, .9, -1.8, 50], [6.6, -2.8, 1.6, -1.2, 0, .9, -.8, 48], [7.9, -2.6, 1.5, 2.8, 0, 1.2, .2, 46], [8.6, -.8, 1.7, 3.4, 0, 1.5, -.1, 42], [9.2, 0, 2.0, 3.4, 0, 2.2, 0, 38], [10.12, 0, 2.3, 3.6, 0, 2.6, 0, 38]], t, new V3(lerp(mp.x, f.position.x, 1), 0, lerp(mp.z, f.position.z, 1)), my);
    if (t > 8.72) { const e = t - 8.72, sh = .1 * Math.exp(-e * 3) * Math.sin(t * 100); CAM.position.x += sh; CAM.position.y += sh }
    finishFlash(t, 8.75);
  };
};
})();
