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
T.v40 = (P) => {
  baseRoom({ kx: 2 });
  S.userData.blurN = t => ((t < 3.2) || (t > 8.7 && t < 9.4)) ? 4 : 1;
  const KID = [{ skin: 0xf1c8a4, hair: 0x2a1a10, cloth: 0xd9544a, pants: 0x2a3a5a }, { skin: 0x7a4a2f, hair: 0x120c08, cloth: 0x3f7fd0, pants: 0x3a3a3a }, { skin: 0xe0b08a, hair: 0xb8782a, cloth: 0x4fae6a, pants: 0x2a2a44 }, { skin: 0x9a6a46, hair: 0x2a1a10, cloth: 0xe0a830, pants: 0x30405a }, { skin: 0xf5d0b0, hair: 0x6a2a1a, cloth: 0x8a58c8, pants: 0x2a3030 }];
  const XS = [-1.9, -.95, 0, .95, 1.9], CHOSEN = [1, 2, 4], LIT = { 1: 4.6, 2: 5.9, 4: 7.2 };
  const kids = KID.map((o, i) => { const k = humanMan(o); k.position.set(XS[i], 0, 0); k.scale.setScalar(.8); S.add(k); const mats = []; k.traverse(m => { if (m.isMesh && m.material.emissive && !m.material.transparent) mats.push([m.material, m.material.emissive.clone()]) }); k.userData.mats = mats; return k });
  const teacher = humanMan({ skin: 0xd8a47c, hair: 0x4a4a4a, cloth: 0x6a5a48, pants: 0x2a2a30, shoe: 0x3a2a1a }); teacher.position.set(-4.2, 0, .5); teacher.rotation.y = PI / 2 - .2; S.add(teacher);
  // clipboard with the list
  const cv = document.createElement('canvas'); cv.width = 512; cv.height = 640; const cx = cv.getContext('2d'); const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; let lastTick = -1;
  const names = ['AIDEN', 'BELLA', 'CARLOS', 'DANA', 'ELI'];
  function drawList(nt) { cx.fillStyle = '#f7f4ea'; cx.fillRect(0, 0, 512, 640); cx.fillStyle = '#26334a'; cx.font = '800 46px Arial'; cx.textAlign = 'center'; cx.fillText('CLASS LIST', 256, 80); cx.strokeStyle = '#c9c4b4'; cx.lineWidth = 3; cx.beginPath(); cx.moveTo(40, 110); cx.lineTo(472, 110); cx.stroke();
    names.forEach((n, i) => { const y = 190 + i * 88; cx.fillStyle = '#3a3a3a'; cx.font = '700 40px Arial'; cx.textAlign = 'left'; cx.fillText(n, 120, y); cx.strokeStyle = '#6a6a6a'; cx.lineWidth = 4; cx.strokeRect(50, y - 36, 44, 44); const ci = CHOSEN.indexOf(i); if (ci >= 0 && ci < nt) { cx.strokeStyle = '#e0a000'; cx.lineWidth = 11; cx.beginPath(); cx.moveTo(52, y - 12); cx.lineTo(70, y + 4); cx.lineTo(112, y - 56); cx.stroke() } }); tex.needsUpdate = true }
  drawList(0);
  const board = new THREE.Group(); { add(board, BOX(3.9, 4.6, .12, 0x8a5a30, .5, 0), [0, 0, -.05]); const pg = new THREE.Mesh(new THREE.PlaneGeometry(3.5, 4.375), new THREE.MeshStandardMaterial({ map: tex, roughness: .9, color: 0x9a968c })); pg.position.z = .02; pg.receiveShadow = true; board.add(pg); add(board, CYL(.3, .3, .1, 0xb8b8c0, .3, .9), [0, 2.35, .04]); } board.position.set(0, -3.2, -2.6); S.add(board);
  // giant pencil that ticks
  const pencil = new THREE.Group(); { const body = CYL(.07, .07, 2.2, 0xf2c230, .4, 0, 6); add(pencil, body, [0, 1.1, 0]); add(pencil, new THREE.Mesh(new THREE.ConeGeometry(.07, .3, 6), MAT(0xe8c89a, .6, 0)), [0, -.15, 0]).rotation.x = PI; add(pencil, CYL(.075, .075, .18, 0xe05050, .5, 0, 12), [0, 2.3, 0]); } pencil.visible = false; S.add(pencil);
  // dice
  const dm = []; for (let f_ = 1; f_ <= 6; f_++) { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'); g.fillStyle = '#f2f2f2'; g.fillRect(0, 0, 128, 128); g.fillStyle = '#c8202a'; const dots = { 1: [[.5, .5]], 2: [[.25, .25], [.75, .75]], 3: [[.25, .25], [.5, .5], [.75, .75]], 4: [[.25, .25], [.75, .25], [.25, .75], [.75, .75]], 5: [[.25, .25], [.75, .25], [.5, .5], [.25, .75], [.75, .75]], 6: [[.25, .22], [.75, .22], [.25, .5], [.75, .5], [.25, .78], [.75, .78]] }[f_]; dots.forEach(d => { g.beginPath(); g.arc(d[0] * 128, d[1] * 128, 12, 0, 7); g.fill() }); const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; dm.push(new THREE.MeshStandardMaterial({ map: tx, roughness: .3 })) }
  const dice = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), dm); dice.castShadow = true; S.add(dice);
  // spotlight beam + glows
  const beam = new THREE.Mesh(new THREE.ConeGeometry(1.0, 9, 32, 1, true), new THREE.MeshBasicMaterial({ color: 0xffd36a, transparent: true, opacity: .0, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending })); S.add(beam);
  const spot = new THREE.SpotLight(0xffd88a, 0, 20, .22, .5); spot.position.set(0, 9, 3); S.add(spot, spot.target);
  const crowns = kids.map(() => { const g = glow(0xffd24a, 1.6, 0); S.add(g); return g });
  const conf = []; for (let i = 0; i < 90; i++) { const m = new THREE.Mesh(new THREE.PlaneGeometry(.12, .2), new THREE.MeshBasicMaterial({ color: [0xffd24a, 0xff5a8a, 0x5ad0ff, 0xffffff, 0x7aff9a][i % 5], side: THREE.DoubleSide })); m.visible = false; S.add(m); conf.push(m) }
  const burst = burstSprites(26, 0xffe08a);
  const DV = [0, 6.2, 7.0].map(()=>0);
  return (u) => {
    const t = CURT;
    // dice: rolls toward camera, bounces, stops near x=0.3,z=2.2 showing a face
    { const o = bounce([-.6, 2.4, -2.2], [.5, 3.5, 5.6], t, { fy: .5, e: .55, fr: .84 }); dice.position.set(o[0], o[1], o[2]); const sp = Math.min(1, Math.hypot(o[3], o[5]) / 5); const ang = Math.min(t, 3.4); dice.rotation.set(ang * 4.4 * (1 - ang / 6.8), ang * 3.1 * (1 - ang / 6.8), ang * 2.2 * (1 - ang / 6.8)); if (t > 3.4) dice.rotation.set(.0 + Math.round((3.4 * 4.4 * (1 - 3.4 / 6.8)) / (PI / 2)) * PI / 2, Math.round((3.4 * 3.1 * (1 - 3.4 / 6.8)) / (PI / 2)) * PI / 2, Math.round((3.4 * 2.2 * (1 - 3.4 / 6.8)) / (PI / 2)) * PI / 2); const kk = sstep(3.0, 3.4, t); if (kk < 1 && t > 3.0) dice.rotation.set(lerp(dice.rotation.x, Math.round(dice.rotation.x / (PI / 2)) * PI / 2, kk), lerp(dice.rotation.y, Math.round(dice.rotation.y / (PI / 2)) * PI / 2, kk), lerp(dice.rotation.z, Math.round(dice.rotation.z / (PI / 2)) * PI / 2, kk)); }
    // clipboard rises
    const rise = io(seg(t, 3.0, 4.4)); board.position.y = lerp(-3.2, 2.45, rise);
    const nt = CHOSEN.filter(i => t > LIT[i] + .2).length; if (nt !== lastTick) { lastTick = nt; drawList(nt) }
    // pencil ticks
    const pk = CHOSEN.map(i => LIT[i] - .5); const pa = CHOSEN.findIndex((i, k) => t > LIT[i] - .7 && t < LIT[i] + .3);
    pencil.visible = pa >= 0 && t > 4.4; if (pencil.visible) { const i = CHOSEN[pa]; const ty = 3.9 - (i === 1 ? 1.35 : i === 2 ? 1.0 : 0.0) * 0; const lineY = board.position.y + 2.18 - (.6 + (i * .45) + .4) * .0; const yy = board.position.y + 1.45 - i * .8 + .0; pencil.position.set(.7, yy + .4 + .5 * (1 - sstep(LIT[i] - .7, LIT[i] - .3, t)), -2.9); pencil.rotation.set(.25, 0, -.7 + .3 * Math.sin(t * 25)) }
    // kids
    kids.forEach((k, i) => {
      const ci = CHOSEN.indexOf(i), lt = ci >= 0 ? LIT[i] : 99; const lit = t > lt; const e = t - lt; const cheer = t > 8.7;
      k.userData.update(t + i, lit ? 'stand' : 'limp', {});
      let sc = .8, y = 0;
      if (lit) { const gk = 1 - Math.exp(-e * 5); sc = .8 + .3 * gk + .05 * Math.sin(e * 14) * Math.exp(-e * 3); const J = k.userData.J; const up = sstep(0, .6, e); RJ(J.rSh, -2.5 * up, 0, -.5 * up); RJ(J.lSh, -2.5 * up, 0, .5 * up); RJ(J.rEl, -.2); RJ(J.lEl, -.2); RJ(J.head, -.2, 0, 0); y = Math.max(0, Math.sin(e * 9)) * .12 * Math.exp(-e * 2); if (cheer) { y = Math.abs(Math.sin((t - 8.7) * 7)) * .8 } }
      else { const J = k.userData.J; const idle = Math.sin(t * 1.2 + i); RJ(J.head, .35 + .05 * idle, 0, .06 * idle); RJ(J.rSh, .15, 0, .12); RJ(J.lSh, .15, 0, -.12) }
      k.scale.setScalar(sc); k.position.set(XS[i], y, 0);
      // face the camera slightly
      k.rotation.y = lit ? .15 * Math.sin(t * 2 + i) : 0;
      const gl_ = lit ? Math.min(1, e * 3) * .7 : 0; k.userData.mats.forEach(([m, e0]) => { m.emissive.copy(e0).lerp(new THREE.Color(0xffc040), gl_ * .22); m.emissiveIntensity = 1 });
      const c = crowns[i]; c.visible = lit; if (lit) { c.position.set(XS[i], 1.95 * sc + y, .1); c.material.opacity = Math.min(1, e * 4) * (.35 + .1 * Math.sin(t * 8)); c.scale.setScalar(1.0 + .2 * Math.sin(t * 6)) }
    });
    // teacher points at the board / list
    teacher.userData.update(t, 'stand', {}); { const J = teacher.userData.J; const pt = sstep(3.6, 4.4, t); RJ(J.rSh, lerp(.06, -1.5, pt), lerp(0, .5, pt), lerp(.1, .2, pt)); RJ(J.rEl, lerp(-.25, -.15, pt)); RJ(J.head, 0, -.3 * pt, 0) }
    // spotlight on the currently lit kid
    let cur_ = -1; for (const i of CHOSEN) if (t > LIT[i] - .5 && t < LIT[i] + 1.15) cur_ = i;
    const bo = cur_ >= 0 ? Math.min(1, (t - (LIT[cur_] - .5)) * 3) * .1 : 0; beam.material.opacity += (bo - beam.material.opacity) * 1; spot.intensity = cur_ >= 0 ? 35 : 0;
    if (cur_ >= 0) { beam.position.set(XS[cur_], 4.5, .1); spot.target.position.set(XS[cur_], 1, 0); spot.position.set(XS[cur_] - 1, 9, 3) }
    if (t > 8.5 && t < 9.5) beam.material.opacity = 0;
    // payoff burst + confetti
    updBurst(burst, new V3(0, 1.6, 1), t, 8.8, 9, 2.2, 1.1);
    conf.forEach((m, i) => { const on = t > 8.8 && t < 10.12; m.visible = on; if (!on) return; const e = t - 8.8; const a = i * 2.4; const sp = 2.5 + (i % 7) * .6; const o = bounce([XS[CHOSEN[i % 3]] , 1.9, 0], [Math.cos(a) * sp * .5, 4 + (i % 5) * .8, Math.sin(a) * sp * .6 + 1], e, { fy: .05, e: .1, fr: .3, g: 5 }); m.position.set(o[0], o[1], o[2]); m.rotation.set(e * 6 + i, e * 4, i) });
    // camera
    camPath([[0, .3, .6, 4.4, 0, .5, 2.4, 52], [1.8, 1.0, 1.1, 4.4, 0, .9, 1.0, 50], [3.4, -1.6, 1.5, 6.0, 0, 1.4, -.5, 54], [5.0, 1.4, 1.3, 5.6, .3, 1.2, 0, 54], [6.8, -1.1, 1.2, 5.4, -.2, 1.1, 0, 54], [8.4, 0, 1.3, 5.8, 0, 1.3, 0, 54], [9.2, 0, 1.5, 4.6, 0, 1.6, 0, 46], [10.12, 0, 1.5, 4.2, 0, 1.7, 0, 42]], t);
    if (t > 8.8) { const e = t - 8.8, sh = .1 * Math.exp(-e * 3) * Math.sin(t * 90); CAM.position.x += sh; CAM.position.y += sh }
    finishFlash(t, 8.8);
  };
};
})();
