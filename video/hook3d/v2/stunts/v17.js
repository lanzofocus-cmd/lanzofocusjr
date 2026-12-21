// v17 stunt (generated: shared prelude + body). Registers T.v17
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
T.v17 = (P) => {
  room({ tz: 0 }); S.userData.blurN = t => (t > 6.6 && t < 9.4) ? 3 : 1;
  const f = person({ skin: 0xe4b99a, hair: 0x5a3b22, cloth: 0xc2562d, pants: 0x2a3550, shoe: 0xf0f0f0 });
  // giant drawing board on an easel
  const BX = .8, BY = 2.05, BW = 3.7, BH = 2.5; const CW = 1024, CH = Math.round(1024 * BH / BW);
  const strokes = []; const circ = (cx, cy, r, a0 = 0, n = 40) => { const p = []; for (let i = 0; i <= n; i++) { const a = a0 + i / n * 6.4; p.push([cx + Math.cos(a) * r * (1 + .03 * Math.sin(a * 3)), cy + Math.sin(a) * r * (1 + .03 * Math.cos(a * 2))]) } return p };
  const line = (a, b, n = 14) => { const p = []; for (let i = 0; i <= n; i++) { const k = i / n; p.push([lerp(a[0], b[0], k) + .015 * Math.sin(i * 1.7), lerp(a[1], b[1], k) + .015 * Math.cos(i * 1.3)]) } return p };
  const RW = [-.15, 1.55], FW = [1.95, 1.55], RR = .55;
  const PART = [ // [kind, points-for-stroke, extra]
    ['wheel', circ(RW[0], RW[1], RR)], ['wheel', circ(FW[0], FW[1], RR, 1)],
    ['tube', line(RW, [.45, 2.7])], ['tube', line([.45, 2.7], [1.95, 2.45])], ['tube', line([1.95, 2.45], [1.4, 1.2])], ['tube', line(RW, [1.4, 1.2])],
    ['seat', line([.2, 2.82], [.75, 2.82])], ['bars', line([-.15, 2.35], [-.55, 2.8])], ['tube', line([-.55, 2.8], [-.15, 2.35])],
    ['crank', circ(FW[0], FW[1], .22, 0, 22)], ['tube', line([.45, 2.7], FW)]
  ];
  // stroke timing
  const lens = PART.map(p => { let L = 0; for (let i = 1; i < p[1].length; i++) L += Math.hypot(p[1][i][0] - p[1][i - 1][0], p[1][i][1] - p[1][i - 1][1]); return L });
  const T_START = .35, T_END = 6.15; const gap = .12; const totL = lens.reduce((a, b) => a + b, 0), avail = T_END - T_START - gap * PART.length; const t0s = [], t1s = []; let tt = T_START;
  PART.forEach((p, i) => { t0s.push(tt); tt += avail * lens[i] / totL; t1s.push(tt); tt += gap });
  const cv = document.createElement('canvas'); cv.width = CW; cv.height = CH; const g = cv.getContext('2d'); const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
  const bpx = (x, y) => [(x - (BX - BW / 2)) / BW * CW, (1 - (y - (BY - BH / 2)) / BH) * CH];
  let lastN = -1;
  const paint = (t) => {
    g.fillStyle = '#f0ecdc'; g.fillRect(0, 0, CW, CH); g.strokeStyle = 'rgba(80,110,170,.18)'; g.lineWidth = 2; for (let i = 0; i < 40; i++) { g.beginPath(); g.moveTo(0, i * 30); g.lineTo(CW, i * 30); g.stroke() }
    g.lineCap = 'round'; g.lineJoin = 'round'; g.strokeStyle = '#b8100c'; g.lineWidth = 15;
    PART.forEach((p, i) => { const k = cl((t - t0s[i]) / (t1s[i] - t0s[i])); if (k <= 0) return; const pts = p[1]; const n = Math.floor(k * (pts.length - 1)); g.beginPath(); const s0 = bpx(...pts[0]); g.moveTo(s0[0], s0[1]); for (let j = 1; j <= n; j++) { const q = bpx(...pts[j]); g.lineTo(q[0], q[1]) } if (n < pts.length - 1) { const fr = k * (pts.length - 1) - n, a = pts[n], b = pts[n + 1]; const q = bpx(lerp(a[0], b[0], fr), lerp(a[1], b[1], fr)); g.lineTo(q[0], q[1]) } g.stroke() });
    tex.needsUpdate = true;
  };
  const board = mk(new THREE.BoxGeometry(BW, BH, .08), MS(0xffffff, .4, 0, { map: tex }), [BX, BY, 0]); S.add(board);
  board.material = [MS(0xd8d8d8), MS(0xd8d8d8), MS(0xd8d8d8), MS(0xd8d8d8), MS(0x8e8c86, .9, 0, { map: tex }), MS(0xd8d8d8)];
  const wood = MS(0x9a6a3a, .6); for (const sx of [-1, 1]) S.add(mk(new THREE.BoxGeometry(.12, 3.4, .12), wood, [BX + sx * (BW / 2 - .15), 1.6, -.2], [.0, 0, sx * .05]));
  S.add(mk(new THREE.BoxGeometry(BW + .3, .1, .3), wood, [BX, BY - BH / 2 - .1, .05]));
  S.add(mk(new THREE.BoxGeometry(.1, 2.6, .1), wood, [BX, 1.3, -.8], [-.3, 0, 0]));
  // marker
  const marker = new THREE.Group(); marker.add(mk(new THREE.CylinderGeometry(.045, .045, .42, 14), MS(0xd4231f, .3), [0, -.0, 0])); marker.add(mk(new THREE.CylinderGeometry(.045, .015, .1, 14), MS(0x222222, .3), [0, -.26, 0])); f.userData.J.rWr.add(marker); marker.position.set(0, -.12, .03); marker.rotation.set(-1.45, 0, 0);
  // 3D parts built from the drawing
  const steel = MS(0xd9dfe9, .25, .9), red = MS(0xd4231f, .3, .3), blk = MS(0x1a1a1c, .6, .1);
  const parts = [];
  const tubeBetween = (a, b, r = .05, mat = red) => { const A = new V3(a[0], a[1], 0), B = new V3(b[0], b[1], 0), len = A.distanceTo(B); const gg = new THREE.Group(); const m = mk(new THREE.CylinderGeometry(r, r, len, 12), mat); m.rotation.z = Math.atan2(B.y - A.y, B.x - A.x) - Math.PI / 2; gg.add(m); gg.userData.c = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, len]; m.position.set(0, 0, 0); gg.position.set((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, .08); return gg };
  const mkWheel = (c) => { const gg = new THREE.Group(); const w = new THREE.Group(); w.add(mk(new THREE.TorusGeometry(RR, .09, 14, 40), blk)); w.add(mk(new THREE.TorusGeometry(RR - .06, .02, 8, 40), steel)); for (let i = 0; i < 10; i++) { const s = mk(new THREE.CylinderGeometry(.008, .008, RR * 2 - .1, 4), steel); s.rotation.z = i / 10 * Math.PI; w.add(s) } w.add(mk(new THREE.CylinderGeometry(.07, .07, .16, 12), steel, [0, 0, 0], [Math.PI / 2, 0, 0])); gg.add(w); gg.userData.w = w; gg.position.set(c[0], c[1], .08); return gg };
  const tubes = [[RW, [.45, 2.7]], [[.45, 2.7], [1.95, 2.45]], [[1.95, 2.45], [1.4, 1.2]], [RW, [1.4, 1.2]], [[-.55, 2.8], [-.15, 2.35]], [[.45, 2.7], FW]];
  parts.push({ g: mkWheel(RW), tf: 7.0, kind: 'wheel', vz: 2.2, vx: -.6 }); parts.push({ g: mkWheel(FW), tf: 7.5, kind: 'wheel', vz: 3.0, vx: .8 });
  tubes.forEach((tb, i) => parts.push({ g: tubeBetween(tb[0], tb[1], .055, i % 2 ? red : steel), tf: 6.75 + i * .22, kind: 'tube', vz: 1.5 + i * .25, vx: (i - 2.5) * .35 }));
  { const sd = new THREE.Group(); sd.add(mk(new THREE.BoxGeometry(.55, .12, .24), blk)); sd.position.set(.48, 2.82, .08); parts.push({ g: sd, tf: 7.9, kind: 'tube', vz: 1.8, vx: -.5 }); }
  { const br = tubeBetween([-.15, 2.35], [-.55, 2.8], .04, steel); parts.push({ g: br, tf: 8.15, kind: 'tube', vz: 2.2, vx: -1 }); }
  { const cr = new THREE.Group(); cr.add(mk(new THREE.TorusGeometry(.2, .03, 8, 24), steel)); cr.add(mk(new THREE.BoxGeometry(.5, .06, .06), steel)); cr.add(mk(new THREE.BoxGeometry(.18, .05, .12), blk, [.3, 0, 0])); cr.position.set(FW[0], FW[1], .09); parts.push({ g: cr, tf: 8.35, kind: 'crank', vz: 2.8, vx: 1.2 }) }
  parts.forEach(p => { p.g.visible = false; S.add(p.g); p.c0 = p.g.position.clone(); p.q0 = p.g.children[0] && p.g.children[0].rotation.z });
  const dust = burst(40, i => { const m = new THREE.Mesh(new THREE.SphereGeometry(.18, 10, 8), new THREE.MeshBasicMaterial({ color: 0xf2f4fa, transparent: true, opacity: .6, depthWrite: false })); return m });
  const sparks = burst(30, i => new THREE.Mesh(new THREE.BoxGeometry(.05, .05, .05), new THREE.MeshBasicMaterial({ color: 0xffd36a })));
  const TH = 8.78;
  const lastTip = [0, 1.55];
  return (u) => {
    const t = CURT; paint(t);
    // current tip along strokes
    let tip = null; for (let i = 0; i < PART.length; i++) { if (t >= t0s[i] && t <= t1s[i] + .0) { const pts = PART[i][1], k = (t - t0s[i]) / (t1s[i] - t0s[i]), fi = k * (pts.length - 1), n = Math.min(pts.length - 2, Math.floor(fi)), fr = fi - n; tip = [lerp(pts[n][0], pts[n + 1][0], fr), lerp(pts[n][1], pts[n + 1][1], fr), i]; lastTip[0] = tip[0]; lastTip[1] = tip[1]; break } }
    const drawing = t < T_END + .2; const tx = lastTip[0], ty = lastTip[1];
    const mx = drawing ? tx - .6 : lerp(lastTip[0] - .6, -1.3, sm((t - 6.4) / 1.0));
    const mov = Math.hypot((mx - (f.userData.px ?? mx)), 0); f.userData.px = mx;
    f.position.set(mx, 0, .5); f.rotation.y = drawing ? 1.95 : lerp(1.95, 2.9, sm((t - 6.4) / 1.2));
    f.userData.update(t, 'stand', {}); const J = f.userData.J; f.updateMatrixWorld(true);
    if (drawing) { const v = f.worldToLocal(new V3(tx, ty, .26)); const rel = new V3(v.x + .2, 0, v.z); const th = Math.atan2(rel.x, rel.z); J.spine.rotation.y = th * .8; const h = Math.hypot(rel.x, rel.z); reach(f, -1, h - .06, v.y + .12, 0); Rj(J.lSh, .15, 0, -.25); Rj(J.lEl, -.5); J.head.rotation.y = th * .6 - .2; J.head.rotation.x = .08 }
    else { const q = sm((t - 6.4) / .6); reach(f, -1, lerp(.5, .3, q), lerp(1.7, 1.95, q), .5 * q); reach(f, 1, .3 * q, 1.9 * q + 1.0 * (1 - q), .5 * q); J.head.rotation.x = -.2 * q; J.head.rotation.y = .3 * Math.sin(t * 6) * q }
    marker.visible = drawing;
    // walking legs
    const ph = mx * 5; if (drawing) { J.rHp.rotation.x = .3 * Math.sin(ph) * Math.min(1, Math.abs(tx - (f.userData.pt ?? tx)) * 30 + .0); }
    f.userData.pt = tx;
    // 3D parts
    parts.forEach((p, i) => { const e = t - p.tf; p.g.visible = t > 6.15; if (!p.g.visible) return; const c = p.c0;
      if (e <= 0) { p.g.position.set(c.x, c.y + .03 * Math.sin(t * 25 + i) * (t > p.tf - .4 ? 1 : 0), c.z + .02 * i * (t > 6.15 ? 1 : 0)); p.g.rotation.set(0, 0, 0); return }
      const fl = p.kind === 'wheel' ? RR + .09 : .09; const y = ballY(e, c.y, 0, fl, 11, .38), z = c.z + p.vz * (1 - Math.exp(-e * 1.4)) , x = c.x + p.vx * (1 - Math.exp(-e * 1.3));
      p.g.position.set(x, y, z);
      if (p.kind === 'wheel') { p.g.rotation.set(0, sm(e / .5) * Math.PI / 2 * (p.vx > 0 ? 1 : 1), 0); p.g.userData.w.rotation.z = e * 6 * Math.sign(p.vz) }
      else { p.g.rotation.set(Math.min(e, .8) * (2.5 + i * .3) * 1.0, 0, Math.min(e, .8) * (i % 2 ? 1.5 : -1.2)); if (y <= fl + .01) { p.g.rotation.set(Math.PI / 2, 0, e * .5 * 0) } } });
    dust.update(t, TH, new V3(0, .3, 2.2), { v: 3.2, size: 1.2, grow: 2.4, life: 1.6, fade: true, op: .6, g: 1.5, floor: .4, sx: 1.3, sz: 1 });
    sparks.update(t, TH, new V3(0, .6, 2.2), { v: 5, size: 1, life: 2 });
    camKeys([[0, [1.0, 1.9, 3.3], [-.2, 1.8, .1], 44], [1.6, [2.2, 1.6, 4.0], [.4, 1.9, .0], 46], [3.6, [-1.0, 2.1, 5.4], [.9, 2.0, .2], 50], [5.5, [3.2, 2.2, 5.9], [.9, 1.9, .3], 52], [6.6, [.7, 2.2, 6.9], [.8, 1.9, .5], 52], [7.7, [-.4, 2.2, 6.6], [.8, 1.0, 1.6], 52], [8.6, [.4, 1.0, 6.2], [.4, .6, 2.1], 50], [9.4, [.5, 1.1, 5.9], [-.2, .9, 1.7], 50], [10.12, [.5, 1.2, 5.7], [-.2, .9, 1.7], 50]], t);
    const sh = shake(t, TH, .2, .6); CAM.position.x += sh; CAM.position.y += sh * .7; CAM.updateProjectionMatrix();
    S.userData.whiteFlash = whiteOut(t, TH);
  };
};
})();
