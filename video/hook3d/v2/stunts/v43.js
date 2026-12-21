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
T.v43 = (P) => {
  baseRoom({ kx: -2 });
  S.userData.blurN = t => ((t < 1.8) || (t > 7.9 && t < 9.4)) ? 4 : 1;
  const f = humanMan({ skin: 0xb98660, hair: 0x2a1a12, cloth: 0xd8742a, pants: 0x28303c, shoe: 0xeeeeee, stubble: true }); f.position.set(-2.0, 0, 1.2); f.rotation.y = PI; S.add(f); const J = f.userData.J;
  const GOLD_ = 0xffc43a, GREY = 0x6e7684, N = 9, SZ = 1.1;
  const numTex = (n, gold) => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'); g.fillStyle = gold ? '#ffcf4a' : '#7a8394'; g.fillRect(0, 0, 256, 256); g.strokeStyle = gold ? '#fff2b8' : '#9aa2b4'; g.lineWidth = 14; g.strokeRect(10, 10, 236, 236); g.fillStyle = gold ? '#3a2a00' : '#c8cdd8'; g.font = '800 170px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(n, 128, 138); const t_ = new THREE.CanvasTexture(c); t_.colorSpace = THREE.SRGBColorSpace; return t_ };
  const goldIdx = i => i < 3 || i > 5;
  const cubes = []; for (let i = 0; i < N; i++) { const g = goldIdx(i); const mat = new THREE.MeshStandardMaterial({ map: numTex(i + 1, g), roughness: .35, metalness: .1, emissive: g ? 0x8a5a08 : 0x000000, emissiveIntensity: g ? .3 : 0, transparent: true }); const m = new THREE.Mesh(new THREE.BoxGeometry(SZ, SZ, SZ), mat); m.castShadow = true; m.receiveShadow = true; const hx = (i % 2 ? .35 : -.35); m.position.set(hx, SZ / 2, 2 - i * 2.2); S.add(m); cubes.push(m) }
  const gl = cubes.map((c, i) => { const s = glow(goldIdx(i) ? 0xffc43a : 0x8899bb, 3.2, 0); s.position.copy(c.position); S.add(s); return s });
  const dust = []; for (let i = 0; i < 40; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: GT, color: 0xaab4c8, transparent: true, depthWrite: false, opacity: 0 })); S.add(s); dust.push(s) }
  const burst = burstSprites(30, 0xffe08a); const burst2 = burstSprites(16, 0xffffff);
  const ZG = -6.8;
  return (u) => {
    const t = CURT;
    // pulses: first group at 2.0, last group at 3.4
    const pulse = (t0, i) => { const e = t - t0 - i * .12; return e > 0 && e < .6 ? Math.sin(e / .6 * PI) : 0 };
    const sl = sstep(7.4, 8.8, t); const slide = Math.pow(sl, 2.2) * 3.9; const hit = t > 8.8;
    cubes.forEach((c, i) => {
      const mid = !goldIdx(i); let y = SZ / 2, op = 1, sc = 1; const hx = (i % 2 ? .35 : -.35); let z = 2 - i * 2.2, x = hx;
      let p = 0; if (i < 3) p = pulse(2.0, i); else if (i > 5) p = pulse(3.4, i - 6);
      sc = 1 + .22 * p; y += .5 * p;
      if (mid) { const fade = sstep(4.4 + (i - 3) * .35, 6.4 + (i - 3) * .35, t); op = 1 - fade; y -= fade * 1.6; c.rotation.z = fade * .6 * (i % 2 ? 1 : -1); sc = 1 - .3 * fade; const fl = t > 3.8 && fade < .99 ? .5 + .5 * Math.sin(t * 22 + i) : 1; op *= (fade > 0 ? 1 : (t > 3.8 ? fl * .6 + .4 : 1)) }
      else { c.material.emissiveIntensity = .3 + .5 * p; if (i < 3) z -= slide; else z += slide }
      if (hit && !mid) { const e = t - 8.8; const dir = i < 3 ? 1 : -1; z += dir * (-.0) ; y += Math.abs(Math.sin(e * 6 + i)) * .5 * Math.exp(-e * 1.5); x += (i % 3 - 1) * e * 1.2; c.rotation.set(e * (i - 4) * .6, e * (i % 3 - 1), e * .5) }
      c.position.set(x, y, z); c.scale.setScalar(sc); c.material.opacity = Math.max(0, op); c.visible = op > .01;
      gl[i].position.set(c.position.x, y, z); gl[i].visible = !mid || op > .1; gl[i].material.opacity = (mid ? .0 : (.15 + .55 * p)) * 1;
    });
    // fading dust where the middle used to be
    dust.forEach((s, i) => { const k = (t * .35 + i / 40) % 1; const fade = sstep(4.4, 5.4, t) * (1 - sstep(7.2, 7.8, t)); s.visible = fade > 0; if (!s.visible) return; const ci = 3 + i % 3; s.position.set((ci % 2 ? .35 : -.35) + Math.sin(i * 7.1) * .6, .3 + k * 2.2, 2 - ci * 2.2 + Math.cos(i * 3.3) * .6); s.scale.setScalar(.5 + k * .8); s.material.opacity = (1 - k) * .45 * fade });
    // man: scratches head, then shakes it in disbelief, then braces
    f.userData.update(t, 'stand', {});
    const sc_ = sstep(4.6, 5.4, t) * (1 - sstep(6.8, 7.2, t)), shk = sstep(7.2, 7.6, t) * (1 - sstep(8.7, 8.8, t)), br = sstep(8.7, 9.0, t);
    RJ(J.rSh, -2.8 * sc_ + .06 * (1 - sc_), 0, -.45 * sc_ + .1 * (1 - sc_)); RJ(J.rEl, -1.9 * sc_ - .25 * (1 - sc_)); J.rSh.rotation.z += .12 * Math.sin(t * 9) * sc_;
    RJ(J.head, .05 + .0 * sc_, .45 * Math.sin(t * 5.5) * shk + .25 * Math.sin(t * .9) * (1 - shk), 0);
    if (shk > 0) { RJ(J.lSh, -.6 * shk, 0, -.5 * shk); RJ(J.lEl, -1.0 * shk) }
    if (br > 0) { RJ(J.rSh, -1.1, 0, -.4); RJ(J.lSh, -1.1, 0, .4); RJ(J.rEl, -1.4); RJ(J.lEl, -1.4); RJ(J.spine, .3 * br, 0, 0); RJ(J.head, .1, 0, 0) }
    updBurst(burst, new V3(0, 1.0, ZG), t, 8.8, 9, 2.2, 1.0); updBurst(burst2, new V3(0, 1.0, ZG), t, 8.8, 6, 1.5, .9);
    camPath([[0, 1.4, .6, 7.5, 0, .9, -4, 56], [1.6, 1.0, 1.0, 1.6, 0, .9, -9, 56], [3.0, -3.9, 1.6, 4.4, -.4, 1.0, -2.5, 56], [5.0, -4.2, 1.9, 3.2, -.4, 1.0, -4.5, 54], [6.8, -2.4, 2.0, 3.8, -.2, .9, -7.0, 52], [8.0, -2.0, 1.9, 2.4, 0, .9, -7.0, 50], [8.8, -1.6, 1.7, .6, 0, 1.0, -7.0, 46], [9.5, -1.0, 1.6, -.4, 0, 1.0, -7.0, 42], [10.12, -.8, 1.6, -.8, 0, 1.0, -7.0, 40]], t);
    if (t > 8.8) { const e = t - 8.8, sh = .13 * Math.exp(-e * 2.5) * Math.sin(t * 100); CAM.position.x += sh; CAM.position.y += sh }
    finishFlash(t, 8.8);
  };
};
})();
