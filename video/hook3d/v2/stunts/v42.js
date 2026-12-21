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
T.v42 = (P) => {
  baseRoom({ kx: 3 });
  S.userData.blurN = t => ((t < 2.6) || (t > 8.3 && t < 9.4)) ? 4 : 1;
  const f = humanMan({ skin: 0xdcae86, hair: 0x3a2a1c, cloth: 0x3d6fa8, pants: 0x4a4540, shoe: 0xd8d8d8, stubble: true }); f.position.set(-1.1, 0, .6); S.add(f); const J = f.userData.J;
  // striped tub
  const stripe = () => { const c = document.createElement('canvas'); c.width = 256; c.height = 64; const g = c.getContext('2d'); for (let i = 0; i < 12; i++) { g.fillStyle = i % 2 ? '#f5f1e6' : '#d8262e'; g.fillRect(i * 21.4, 0, 22, 64) } const t_ = new THREE.CanvasTexture(c); t_.colorSpace = THREE.SRGBColorSpace; t_.wrapS = THREE.RepeatWrapping; return t_ };
  const SP = stripe();
  const mkTub = (r, h) => { const g = new THREE.Group(); const body = new THREE.Mesh(new THREE.CylinderGeometry(r * 1.15, r * .8, h, 40, 1, true), new THREE.MeshStandardMaterial({ map: SP, roughness: .6, side: THREE.DoubleSide, color: 0x9a9a9a })); body.position.y = h / 2; body.castShadow = true; body.receiveShadow = true; g.add(body);
    const bot = new THREE.Mesh(new THREE.CircleGeometry(r * .8, 32), MAT(0xd8262e, .5, 0)); bot.rotation.x = -PI / 2; bot.position.y = .01; g.add(bot); const lip = new THREE.Mesh(new THREE.TorusGeometry(r * 1.15, r * .05, 10, 40), MAT(0xf5f1e6, .5, 0)); lip.rotation.x = PI / 2; lip.position.y = h; g.add(lip);
    // heap of popcorn on top
    const heap = new THREE.Group(); const pc = new THREE.MeshStandardMaterial({ color: 0xfff3d0, roughness: .8 }); for (let i = 0; i < 16; i++) { const b = new THREE.Mesh(new THREE.IcosahedronGeometry(r * (.28 + .12 * ((i * 7) % 3) / 2), 1), pc); const a = i * 2.4, rr = r * .75 * Math.sqrt((i % 6) / 6); b.position.set(Math.cos(a) * rr, h + r * .15 + (1 - rr / r) * r * .25, Math.sin(a) * rr); b.castShadow = true; heap.add(b) } g.add(heap); g.userData = { r, h }; return g };
  const tubS = mkTub(.34, .85), tubM = mkTub(.6, 1.6), tubL = mkTub(1.0, 3.2);
  tubS.position.set(-2.3, 0, -1.7); tubM.position.set(0, 0, -1.9); tubL.position.set(2.7, 0, -2.0); S.add(tubS, tubM, tubL);
  const tag = (txt, col) => { const l = label(txt, col, 90); l.visible = true; l.scale.set(4.2, 1.05, 1); l.userData.set(txt, 1); S.add(l); return l };
  const tS = tag('$3', '#ffffff'), tM = tag('$6.50', '#ff6a5a'), tL = tag('$7', '#ffd24a');
  // cup in man's hand
  const cup = new THREE.Group(); add(cup, new THREE.Mesh(new THREE.CylinderGeometry(.075, .055, .16, 20), new THREE.MeshStandardMaterial({ map: SP, roughness: .5 })), [0, .0, 0]); S.add(cup);
  // popcorn particles
  const NP = 420, NA = 170; const geo = new THREE.IcosahedronGeometry(.13, 1); { const p = geo.attributes.position; for (let i = 0; i < p.count; i++) { const k = 1 + .25 * Math.sin(p.getX(i) * 40) * Math.cos(p.getY(i) * 37 + p.getZ(i) * 23); p.setXYZ(i, p.getX(i) * k, p.getY(i) * k, p.getZ(i) * k) } geo.computeVertexNormals() }
  const inst = new THREE.InstancedMesh(geo, new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .75 }), NP); inst.castShadow = true; inst.frustumCulled = false; S.add(inst);
  const cols = [0xfff6dc, 0xffeab8, 0xfff0c8, 0xffe0a0]; for (let i = 0; i < NP; i++) inst.setColorAt(i, new THREE.Color(cols[i % 4]));
  const rr = (i, k) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x) };
  const ts = []; for (let k = 0; k < NA; k++) ts.push((-9 + Math.sqrt(81 + 4.8 * k)) / 2.4 + .1);
  for (let k = NA; k < NP; k++) ts.push(8.62 + (k - NA) / (NP - NA) * .5);
  const dm = new THREE.Object3D(); const burst = burstSprites(24, 0xfff0c0);
  return (u) => {
    const t = CURT;
    // tubs
    const l1 = io(seg(t, 5.2, 8.4)), tilt = sstep(8.45, 8.95, t);
    tubL.position.set(lerp(2.7, -.2, l1), 0, lerp(-2.0, -.55, l1)); const sL = lerp(1, 1.3, l1); tubL.scale.setScalar(sL); tubL.rotation.set(tilt * 1.35 + .02 * Math.sin(t * 20) * l1, 0, 0);
    const shrink = sstep(4.0, 6.0, t); tubM.scale.setScalar(1 - .2 * shrink); tubM.rotation.z = .1 * shrink; tubS.position.x = -2.3 + .0 * shrink;
    tL.position.set(tubL.position.x, 3.2 * sL + .6 + 1.2 * l1, tubL.position.z); tM.position.set(0, 2.2, -1.9); tS.position.set(-2.3, 1.45, -1.7); tM.scale.setScalar(1 - .2 * shrink); tL.visible = tM.visible = tS.visible = t < 8.4;
    // man: reaches for the small tub with his little cup, then looks up in horror
    f.userData.update(t, 'stand', {}); const up = sstep(6.2, 7.4, t), br = sstep(8.3, 8.6, t);
    const reach = sstep(1.8, 2.8, t); RJ(J.rSh, -1.0 * reach - .3, 0, -.1); RJ(J.rEl, -1.1 - .1 * Math.sin(t * 3)); RJ(J.lSh, .15, 0, .12); RJ(J.head, .1 - .6 * up, .15 * Math.sin(t * 1.2) * (1 - up), 0);
    f.rotation.y = lerp(.0, -.25, sstep(2.8, 3.8, t)) + (t < 2.8 ? 0 : 0); f.position.x = -1.1 + .35 * sstep(2.5, 3.6, t) - .0;
    if (br > 0) { RJ(J.rSh, -.9, 0, -.5); RJ(J.lSh, -.9, 0, .5); RJ(J.rEl, -.9); RJ(J.lEl, -.9); RJ(J.spine, .3 * br, 0, 0); RJ(J.rKn, .5 * br); RJ(J.lKn, .5 * br); RJ(J.rHp, -.4 * br, 0, 0); RJ(J.lHp, -.4 * br, 0, 0); J.hips.position.y = .98 - .16 * br; J.head.rotation.x = -.5 }
    f.updateMatrixWorld(true); cup.position.copy(palm(f, -1)).add(new V3(0, .02, 0)); cup.visible = t < 9.2; cup.scale.setScalar(1);
    // popcorn
    const top = (tubL.position.clone()).add(new V3(0, 3.2 * sL, 0));
    for (let i = 0; i < NP; i++) {
      const t0 = ts[i]; const e = t - t0; if (e < 0) { dm.position.set(0, -50, 0); dm.scale.setScalar(.001); dm.updateMatrix(); inst.setMatrixAt(i, dm.matrix); continue }
      // spawn from L tub mouth (position frozen at spawn time), toward the man/camera
      const tt = Math.min(t0, 8.4); const l1s = io(seg(tt, 5.2, 8.4)); const sc = lerp(1, 1.3, l1s); const tp = new V3(lerp(2.7, -.2, l1s), 3.2 * sc + .1, lerp(-2.0, -.55, l1s));
      const a = rr(i, 1) * 6.28, rd = rr(i, 2) * .8 * sc; const av = i >= NA; const sp = av ? 2 + rr(i, 3) * 3 : 0;
      const p0 = [tp.x + Math.cos(a) * rd, tp.y, tp.z + Math.sin(a) * rd]; const v0 = av ? [-.5 + (rr(i, 4) - .5) * 3, 1.5 + rr(i, 5) * 3, 3.5 + rr(i, 6) * 3.5] : [(rr(i, 4) - .55) * 3.2, 3.8 + rr(i, 5) * 3.2, 1.4 + rr(i, 6) * 2.6];
      const o = bounce(p0, v0, e, { fy: .09, e: .35, fr: .7, g: av ? 9.8 : 5.5 });
      const sc2 = Math.min(1, e * 8) * (.8 + rr(i, 7) * .9); dm.position.set(o[0], o[1], o[2]); dm.rotation.set(e * (2 + rr(i, 8) * 4), e * (3 + rr(i, 9) * 3), i); dm.scale.setScalar(sc2 * 1.15); dm.updateMatrix(); inst.setMatrixAt(i, dm.matrix);
    }
    inst.instanceMatrix.needsUpdate = true;
    updBurst(burst, new V3(-.2, 1.3, .6), t, 8.95, 8, 2.2, 1.0);
    // camera
    camPath([[0, .6, .35, 3.4, 2.0, 2.4, -2.0, 54], [1.4, 1.2, .8, 4.6, .4, 1.5, -1.0, 52], [2.8, 2.6, 1.3, 4.6, 0, 1.2, -.3, 50], [4.4, .0, 1.3, 4.8, -.2, 1.2, -.5, 50], [6.0, -2.4, 1.3, 4.4, -.2, 1.5, -1.0, 52], [7.4, -3.4, 1.4, 3.6, -.3, 1.6, -.6, 54], [8.6, -3.8, 1.5, 3.0, -.4, 1.7, -.3, 52], [9.4, -3.6, 1.4, 2.6, -.4, 1.2, .2, 50], [10.12, -3.4, 1.4, 2.4, -.4, 1.2, .2, 48]], t);
    if (t > 8.9) { const e = t - 8.9, sh = .12 * Math.exp(-e * 2.5) * Math.sin(t * 100); CAM.position.x += sh; CAM.position.y += sh }
    finishFlash(t, 8.95);
  };
};
})();
