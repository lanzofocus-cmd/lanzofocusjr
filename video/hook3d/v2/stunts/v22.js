// v22 stunt (generated: shared prelude + body). Registers T.v22
(() => {
// ---- shared helpers (self-contained per stunt file) ----
const V3 = THREE.Vector3;
function room(o = {}) {
  S.background = new THREE.Color(0x0d3fa8); S.fog = null; S.environmentIntensity = .55; R.toneMappingExposure = 1.0;
  gridRoom(); const key = new THREE.DirectionalLight(0xffffff, 2.6); key.position.set(4, 12, 9); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  const sc = key.shadow.camera; sc.left = -9; sc.right = 9; sc.top = 9; sc.bottom = -22; sc.far = 50; key.target.position.set(0, 0, o.tz ?? -4); S.add(key, key.target);
  S.add(new THREE.HemisphereLight(0xcfe4ff, 0x1c3a8a, .9)); const rim = new THREE.DirectionalLight(0x7fd2ff, 2.2); rim.position.set(-6, 6, -10); S.add(rim); const rim2 = new THREE.DirectionalLight(0xffd0a0, 1.2); rim2.position.set(8, 4, 6); S.add(rim2);
  S.userData.bloom = { strength: .42, radius: .65, threshold: .86 };
  const n = 260, pp = new Float32Array(n * 3); for (let i = 0; i < n; i++) { pp[i * 3] = (rnd() - .5) * 20; pp[i * 3 + 1] = rnd() * 12; pp[i * 3 + 2] = -24 + rnd() * 30 }
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pp, 3)); S.add(new THREE.Points(pg, new THREE.PointsMaterial({ color: 0xcfe6ff, size: .07, transparent: true, opacity: .7, depthWrite: false })));
}
const Rj = (j, x = 0, y = 0, z = 0) => j.rotation.set(x, y, z);
const sm = x => { x = cl(x); return x * x * (3 - 2 * x) };
function ballY(e, y0, vy = 0, fy = 0, g = 9.8, rest = .4) {
  if (e <= 0) return y0; let y = y0, v = vy, t = e;
  for (let k = 0; k < 10; k++) { const th = (v + Math.sqrt(v * v + 2 * g * (y - fy))) / g; if (t < th) return y + v * t - .5 * g * t * t; t -= th; v = (g * th - v) * rest; y = fy; if (v < .4) return fy }
  return fy;
}
// camera along keyframes [t,[pos],[look],fov] (Catmull-Rom => continuous, no cuts)
function camKeys(keys, t) {
  let i = 0; while (i < keys.length - 2 && t > keys[i + 1][0]) i++;
  const k0 = keys[Math.max(0, i - 1)], k1 = keys[i], k2 = keys[i + 1], k3 = keys[Math.min(keys.length - 1, i + 2)];
  const u = cl((t - k1[0]) / (k2[0] - k1[0])), u2 = u * u, u3 = u2 * u;
  const cr = (a, b, c, d) => .5 * ((2 * b) + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u2 + (-a + 3 * b - 3 * c + d) * u3);
  const p = [0, 1, 2].map(j => cr(k0[1][j], k1[1][j], k2[1][j], k3[1][j])), l = [0, 1, 2].map(j => cr(k0[2][j], k1[2][j], k2[2][j], k3[2][j]));
  CAM.fov = cr(k0[3], k1[3], k2[3], k3[3]); CAM.position.set(p[0], p[1], p[2]); CAM.lookAt(l[0], l[1], l[2]);
}
function shake(t, t0, amp, dur = .5, fr = 90) { const e = t - t0; if (e < 0 || e > dur) return 0; return amp * (1 - e / dur) * Math.sin(t * fr) }
// particle burst: n bits flung from an origin, ballistic with floor bounce
function burst(n, mk) {
  const g = new THREE.Group(); S.add(g); const it = [];
  for (let i = 0; i < n; i++) { const m = mk(i); g.add(m); const a = rnd() * 6.283, el = .25 + rnd() * .9, sp = .5 + rnd(); it.push({ m, dx: Math.cos(a) * Math.cos(el) * sp, dy: Math.sin(el) * sp, dz: Math.sin(a) * Math.cos(el) * sp, sp: 1 + rnd() * 1.4, spin: (rnd() - .5) * 14, s: .6 + rnd() * .8 }) }
  return { g, update(t, t0, org, o = {}) {
    const e = t - t0, v = o.v ?? 6, fy = o.floor ?? .06, gr = o.g ?? 9.8, life = o.life ?? 9;
    it.forEach((p, i) => { p.m.visible = e > 0 && e < life; if (!p.m.visible) return;
      const x = org.x + p.dx * v * p.sp * e * (o.sx ?? 1), z = org.z + p.dz * v * p.sp * e * (o.sz ?? 1); const y = ballY(e, org.y, p.dy * v * p.sp, fy, gr, o.rest ?? .35);
      p.m.position.set(x, y, z); p.m.rotation.set(e * p.spin, e * p.spin * .7, i); const sc = (o.size ?? 1) * p.s * (o.grow ? (.3 + e * o.grow) : 1) * (o.fade ? Math.max(0, 1 - e / life) : 1); p.m.scale.setScalar(sc); if (p.m.material && p.m.material.opacity !== undefined && o.fade) p.m.material.opacity = Math.max(0, 1 - e / life) * (o.op ?? 1) }) } };
}
function person(o = {}) { const f = humanMan(o); f.traverse(m => { if (m.isMesh) m.castShadow = true }); S.add(f); return f }
const flashAt = (t, t0) => (t > t0 && t < t0 + .12 ? .6 : 0);
const whiteOut = (t, t0 = 9.0) => seg(t, 9.55, 10.08) + flashAt(t, t0);
const TX = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); draw(g, w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t };
const MS = (c, r = .5, mt = .05, ex = {}) => new THREE.MeshStandardMaterial(Object.assign({ color: c, roughness: r, metalness: mt }, ex));
const cast = m => { m.castShadow = true; m.receiveShadow = true; return m };
const mk = (geo, mat, p = [0, 0, 0], r = [0, 0, 0]) => { const m = new THREE.Mesh(geo, mat); m.position.set(...p); m.rotation.set(...r); m.castShadow = true; m.receiveShadow = true; return m };
// ---- /shared ----
// two-link planar arm reach (sagittal): target (tz forward, ty up) in the figure's local frame; tx = outward spread
function reach(f, side, tz, ty, tx = 0) {
  const J = f.userData.J, sh = side < 0 ? J.rSh : J.lSh, el = side < 0 ? J.rEl : J.lEl, L1 = .29, L2 = .38;
  const dz = tz, dy = ty - 1.47; let d = Math.min(Math.hypot(dz, dy), L1 + L2 - .01); d = Math.max(d, .15);
  const b = Math.PI - Math.acos(cl((L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2), -1, 1));
  const phi = Math.atan2(dz, -dy) - Math.atan2(L2 * Math.sin(b), L1 + L2 * Math.cos(b));
  sh.rotation.set(-phi, 0, side < 0 ? -tx : tx); el.rotation.set(-b, 0, 0);
}
T.v22 = (P) => {
  room({ tz: 0 }); S.userData.blurN = t => (t > 8.3 && t < 9.6) ? 4 : 1;
  const f = person({ skin: 0xe0ae8a, hair: 0x3b2a1e, cloth: 0xd9a21b, pants: 0x35507a, shoe: 0x6a4a2a }); f.position.set(-.6, 0, 1.05);
  const wood = MS(0x9a6a3a, .8, 0), wood2 = MS(0x7a4e28, .85, 0), nail = MS(0xcfd6e6, .3, .9);
  // pedestal, plaque, ropes
  S.add(mk(new THREE.BoxGeometry(1.7, .8, 1.7), MS(0xa9a8a6, .55, .05), [0, .4, 0])); S.add(mk(new THREE.BoxGeometry(1.85, .06, 1.85), MS(0x8d8b85, .5, .1), [0, .83, 0]));
  const plq = TX(512, 128, (g, w, h) => { g.fillStyle = '#1b1b20'; g.fillRect(0, 0, w, h); g.strokeStyle = '#d6a93c'; g.lineWidth = 6; g.strokeRect(6, 6, w - 12, h - 12); g.fillStyle = '#e8c15a'; g.font = 'bold 66px Georgia, serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('PRICELESS', w / 2, h / 2 + 4) });
  S.add(mk(new THREE.PlaneGeometry(1.4, .35), new THREE.MeshBasicMaterial({ map: plq }), [0, .42, .86]));
  const goldM = MS(0xe0b040, .25, .95); const posts = [[-1.7, 1.5], [1.7, 1.5], [1.7, -1.4], [-1.7, -1.4]]; posts.forEach(p => { S.add(mk(new THREE.CylinderGeometry(.05, .07, 1.15, 14), goldM, [p[0], .58, p[1]])); S.add(mk(new THREE.SphereGeometry(.11, 14, 10), goldM, [p[0], 1.2, p[1]])); S.add(mk(new THREE.CylinderGeometry(.24, .26, .05, 20), goldM, [p[0], .03, p[1]])) });
  for (let i = 0; i < 4; i++) { const a = posts[i], b = posts[(i + 1) % 4]; if (i === 3) continue; const pts = []; for (let k = 0; k <= 20; k++) { const s = k / 20; pts.push(new V3(lerp(a[0], b[0], s), 1.05 - Math.sin(s * Math.PI) * .22, lerp(a[1], b[1], s))) } S.add(mk(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 30, .045, 8), MS(0xa01822, .8, 0))) }
  // chair parts (local to chair group at pedestal top)
  const chair = new THREE.Group(); chair.position.set(0, .86, 0); chair.scale.setScalar(.66); S.add(chair);
  const box = (w, h, d, m, p, r) => mk(new THREE.BoxGeometry(w, h, d), m, p, r), cyl = (r, l, m, p, r2) => mk(new THREE.CylinderGeometry(r, r * .9, l, 12), m, p, r2);
  const parts = []; const addPart = (g, vx, vz, vy, sp) => { chair.add(g); parts.push({ g, vx, vz, vy, sp, w0: new V3(), q0: new THREE.Quaternion() }); return g };
  { const g = new THREE.Group(); g.add(box(1.6, .16, 1.45, wood, [0, 0, 0], [.04, 0, .07])); g.add(box(1.5, .05, .1, wood2, [0, .1, .3], [0, 0, .07])); g.add(mk(new THREE.SphereGeometry(.03, 8, 6), nail, [.5, .09, .0])); g.position.set(0, 1.15, 0); addPart(g, .5, 1.2, 3.2, 4) }
  const legs = [[[-.62, .56, .55], 1.15, .1, -.12], [[.62, .5, .5], 1.0, -.2, .05], [[-.6, .62, -.55], 1.28, -.12, .18]];
  legs.forEach((l, i) => { const g = new THREE.Group(); g.add(cyl(.09, l[1], wood2, [0, 0, 0], [0, 0, 0])); g.add(mk(new THREE.SphereGeometry(.035, 8, 6), nail, [0, l[1] * .3, .09])); g.position.set(...l[0]); g.rotation.set(l[2], 0, l[3]); addPart(g, (i - 1) * 1.6 - .2, .6 + i * .5, 2.2 + i, 6 + i * 3) });
  { const g = new THREE.Group(); g.add(box(.45, .32, .35, MS(0x5a7a9a, .6), [0, 0, 0], [0, .4, .1])); g.add(box(.4, .12, .3, MS(0x9a5a3a, .6), [.02, .22, 0], [.05, -.3, 0])); g.position.set(.62, .17, -.55); addPart(g, 1.4, -.8, 1.8, 3) }
  { const g = new THREE.Group(); const p1 = cyl(.075, 1.9, wood2, [-.55, .95, 0], [.08, 0, .1]), p2 = cyl(.075, 1.7, wood2, [.58, .85, 0], [-.05, 0, -.14]); g.add(p1, p2); for (let i = 0; i < 3; i++) g.add(box(1.25, .17, .06, i % 2 ? wood : wood2, [.02 * i, .5 + i * .45, 0], [0, 0, (i - 1) * .1 + .06])); g.add(box(1.5, .2, .1, wood, [0, 1.85, 0], [0, 0, -.17])); g.position.set(0, 1.2, -.6); addPart(g, -.4, -1.2, 3.4, 3) }
  chair.traverse(m => { if (m.isMesh) m.castShadow = true });
  // spotlight
  const sp = new THREE.SpotLight(0xfff0d0, 34, 30, .32, .5, 1.2); sp.position.set(0, 11, 1.5); sp.target.position.set(0, 1.5, 0); sp.castShadow = true; sp.shadow.mapSize.set(1024, 1024); S.add(sp, sp.target);
  const shaft = new THREE.Mesh(new THREE.ConeGeometry(3.3, 11, 40, 1, true), new THREE.MeshBasicMaterial({ color: 0xfff0d0, transparent: true, opacity: .05, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending })); shaft.position.set(0, 5.6, .8); shaft.rotation.x = -.12; S.add(shaft);
  // hammer
  const ham = new THREE.Group(); ham.add(cyl(.03, .6, wood, [0, -.1, 0], [0, 0, 0])); ham.add(box(.3, .12, .12, MS(0x777c88, .3, .9), [0, .22, 0])); f.userData.J.lWr.add(ham); ham.position.set(0, -.12, .04); ham.rotation.set(-1.3, 0, 0);
  const chips = burst(60, i => new THREE.Mesh(new THREE.BoxGeometry(.14, .05, .1), MS(i % 2 ? 0xb07a45 : 0x8a5a30, .7))); const dust = burst(36, i => new THREE.Mesh(new THREE.SphereGeometry(.26, 10, 8), new THREE.MeshBasicMaterial({ color: 0xf1ede2, transparent: true, opacity: .5, depthWrite: false })));
  const TC = 8.55, TK = [2.8, 4.9, 6.7];
  const chairPose = t => { let rz = .035 * Math.sin(t * 5.3) * seg(t, .4, 2.5) + .02 * Math.sin(t * 2.1), rx = .025 * Math.sin(t * 4.1 + 1) * seg(t, .4, 2.5); TK.forEach((tk, i) => { const k = seg(t, tk, tk + .7); if (k > 0 && k < 1) rz -= (.36 + i * .04) * Math.sin(Math.PI * k) * (k < .5 ? 1 : 1) }); if (t > 7.6) { const a = seg(t, 7.6, TC); rz += .5 * a * a * Math.sin(t * 20) * .3 + .0; rx += -.1 * a * a } return [rx, rz] };
  { const [rx, rz] = chairPose(TC); chair.rotation.set(rx, 0, rz); S.updateMatrixWorld(true); parts.forEach(p => { p.g.getWorldPosition(p.w0); p.g.getWorldQuaternion(p.q0) }); chair.rotation.set(0, 0, 0) }
  const reachW = (f, wp, lh) => { f.updateMatrixWorld(true); const v = f.worldToLocal(wp.clone()), J = f.userData.J; const th = Math.atan2(v.x, v.z); J.spine.rotation.y = th * .75; const h = Math.hypot(v.x, v.z); reach(f, -1, h - .1, v.y, 0); if (lh) reach(f, 1, h - .1, v.y - .1, 0) };
  const SP = [.95, .4, -.6]; let wasBroken = false;
  return (u) => {
    const t = CURT; const [rx, rz] = chairPose(Math.min(t, TC)); const broken = t >= TC;
    if (!broken) { chair.rotation.set(rx, 0, rz); chair.position.y = .86; parts.forEach(p => { if (p.g.parent !== chair) { chair.add(p.g); p.g.scale.setScalar(1) } }) }
    else { const e = t - TC; parts.forEach((p, i) => { if (p.g.parent !== S) { S.add(p.g); p.g.scale.setScalar(.66) } const x = p.w0.x + p.vx * (1 - Math.exp(-e * 1.2)) * 1.2, z = p.w0.z + p.vz * (1 - Math.exp(-e * 1.2)) * 1.2, y = ballY(e, p.w0.y, p.vy, .12, 9.8, .3); p.g.position.set(x, y, z); const k = Math.min(e, 1.1) * p.sp * .3; p.g.quaternion.copy(p.q0).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(k * (i % 2 ? 1 : -.6), k * .5, k * (i % 3 ? .8 : -1)))) }) }
    // man
    f.userData.update(t, 'stand', {}); const J = f.userData.J; f.rotation.y = .75; f.position.set(-.6, 0, 1.05);
    let near = 0; TK.forEach(tk => { near = Math.max(near, Math.sin(Math.PI * seg(t, tk + .05, tk + .75))) });
    Rj(J.lSh, .2, 0, -.2); Rj(J.lEl, -.3);
    if (t < TC) { if (near > .01) { const wp = new V3(-.38, 1.05, .4); reachW(f, wp, near > .4); J.spine.rotation.x = .15 * near; const k = near; ['rSh', 'rEl'].forEach(n => { }); }
      else { Rj(J.rSh, .1, 0, -.75); Rj(J.rEl, -1.7); Rj(J.lSh, .1, 0, .75); Rj(J.lEl, -1.7); J.head.rotation.set(.0, .5, 0) }
      J.head.rotation.y = .5 - .3 * near; if (near < .01) { J.head.rotation.x = -.05 + .03 * Math.sin(t * 2) } }
    else { const q = sm(seg(t, TC, TC + .3)); reach(f, -1, .02, 1.72, 1.15 * q); reach(f, 1, .02, 1.72, 1.15 * q); J.head.rotation.set(-.2 * q, .5 * Math.sin(t * 8) * (1 - seg(t, TC + .3, TC + 1.4) * .5), 0); J.rKn.rotation.x = .3 * q; J.lKn.rotation.x = .3 * q; f.position.z = 1.05 + .05 * q }
    ham.visible = t < TC + .05;
    chips.update(t, TC + .25, new V3(0, 1.4, .0), { v: 4.4, size: 1.3, life: 5, rest: .35 }); dust.update(t, TC + .35, new V3(0, .5, 0), { v: 2.6, size: 1.3, grow: 2.5, life: 1.6, fade: true, op: .5, g: 1, floor: .5, sx: 1.3, sz: 1.3 });
    sp.intensity = 34 * (t < TC ? 1 : Math.max(.4, 1 - (t - TC) * .6));
    camKeys([[0, [1.9, 1.5, 3.4], [-.05, 1.75, .2], 48], [1.8, [-1.6, 2.0, 4.0], [0, 1.7, .2], 48], [3.8, [1.6, 1.9, 4.2], [-.2, 1.7, .3], 50], [5.8, [-1.3, 2.5, 4.5], [0, 1.7, .3], 50], [7.5, [.5, 1.7, 4.4], [0, 1.8, .3], 48], [8.6, [.3, 1.8, 3.6], [0, 1.7, .3], 46], [9.2, [.3, 1.1, 4.6], [0, .6, .8], 50], [10.12, [.2, 1.3, 5.2], [0, .6, .9], 52]], t);
    const sh = shake(t, TC, .2, .7); CAM.position.x += sh; CAM.position.y += sh * .8; CAM.updateProjectionMatrix();
    S.userData.whiteFlash = whiteOut(t, TC + .0);
  };
};
})();
