// v19 stunt (generated: shared prelude + body). Registers T.v19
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
T.v19 = (P) => {
  room({ tz: 0 }); S.userData.blurN = t => (t > 8.3 && t < 9.9) ? 4 : 1;
  const SKIN = 0xd9a47e; const f = person({ skin: SKIN, hair: 0x2a1a10, cloth: 0x2a3a5a, pants: 0x20242c, shoe: 0x30343c }); f.position.set(0, 0, -.1);
  const skinMats = []; f.traverse(m => { if (m.isMesh && m.material && m.material.color && Math.abs(m.material.color.getHex() - SKIN) < 0x050505) skinMats.push(m.material) });
  const green = new THREE.Color(0x7fb04a), sk0 = new THREE.Color(SKIN);
  // table
  const cloth = MS(0x8f1822, .8, 0); S.add(mk(new THREE.BoxGeometry(3.4, .93, 1.1), cloth, [0, .465, .75])); S.add(mk(new THREE.BoxGeometry(3.5, .06, 1.2), MS(0xc9c3b2, .7), [0, .96, .75]));
  // plate + steak
  const plate = new THREE.Group(); plate.add(mk(new THREE.CylinderGeometry(.62, .46, .07, 48), MS(0xf8f8f4, .2))); plate.add(mk(new THREE.TorusGeometry(.5, .02, 8, 48), MS(0xd8d4c8, .3), [0, .04, 0], [Math.PI / 2, 0, 0]));
  const steak = mk(new THREE.SphereGeometry(.34, 28, 18), MS(0x7a3a1c, .55), [-.05, .16, .0]); steak.scale.set(.95, .5, .75); plate.add(steak);
  const peas = []; for (let i = 0; i < 6; i++) plate.add(mk(new THREE.SphereGeometry(.07, 10, 8), MS(0x4a8f2a, .5), [.28 + Math.cos(i * 2) * .12, .1, Math.sin(i * 2.4) * .2]));
  plate.position.set(-.1, .99, .72); S.add(plate);
  // fork (held)
  const fork = new THREE.Group(); const steel = MS(0xdfe4ee, .2, .95); fork.add(mk(new THREE.CylinderGeometry(.022, .022, .75, 10), steel, [0, -.1, 0]));
  for (let i = -1; i <= 1; i++) fork.add(mk(new THREE.CylinderGeometry(.009, .009, .28, 6), steel, [i * .045, -.58, 0])); fork.add(mk(new THREE.BoxGeometry(.13, .03, .03), steel, [0, -.45, 0]));
  const chunk = mk(new THREE.SphereGeometry(.13, 14, 10), MS(0x7a3a1c, .55), [0, -.6, 0]); chunk.scale.set(1, .7, .9); fork.add(chunk);
  f.userData.J.rWr.add(fork); fork.position.set(0, -.1, .0); fork.rotation.set(-1.3, 0, 0);
  // receipt
  const rc = TX(256, 512, (g, w, h) => { g.fillStyle = '#f7f3e6'; g.fillRect(0, 0, w, h); g.fillStyle = '#222'; g.font = 'bold 30px monospace'; g.textAlign = 'center'; g.fillText('RESTAURANT', 128, 54); g.font = '22px monospace'; ['STEAK        $120', 'WINE          $55', 'DESSERT       $25'].forEach((s, i) => g.fillText(s, 128, 110 + i * 34)); g.fillStyle = '#d4231f'; g.font = 'bold 72px monospace'; g.fillText('TOTAL', 128, 330); g.font = 'bold 110px monospace'; g.fillText('$200', 128, 440) });
  const receipt = mk(new THREE.PlaneGeometry(1.0, 2.0), new THREE.MeshBasicMaterial({ map: rc, side: THREE.DoubleSide }), [.55, 3.6, .3], [0, -.25, 0]); S.add(receipt);
  // plate tower
  const TXX = .8, TZ = -1.7, N = 14; const pl = []; const foodC = [0xc0392b, 0xe67e22, 0xf1c40f, 0x7a3a1c, 0x4a8f2a, 0xe8d0a0];
  for (let i = 0; i < N; i++) { const g = new THREE.Group(); g.add(mk(new THREE.CylinderGeometry(.62, .46, .07, 40), MS(0xf8f8f4, .2))); const fd = mk(new THREE.SphereGeometry(.3, 18, 12), MS(foodC[i % 6], .5), [0, .12, 0]); fd.scale.set(1.1, .5, 1); g.add(fd); g.visible = false; S.add(g); pl.push({ g, t0: .35 + i * .52, h: .1 + i * .24, rx: (rnd() - .5) * .08, rz: (rnd() - .5) * .08, vx: (i % 2 ? 1 : -1) * (1.3 + rnd() * 1.4), vz: .2 + rnd() * 1.2, spin: (rnd() - .5) * 8 }) }
  const shards = burst(70, i => new THREE.Mesh(new THREE.BoxGeometry(.2, .03, .14), MS(i % 4 ? 0xf8f8f4 : foodC[i % 6], .3)));
  const TT = 8.4, LAND = 8.9;
  return (u) => {
    const t = CURT; const q = seg(t, 0, 8.4);
    // greening skin
    skinMats.forEach(m => m.color.copy(sk0).lerp(green, sm(seg(t, .5, 8.0)) * .85));
    // bite cycle
    const bp = (t * 1.0) * Math.PI * 2 / 1.15; const k = .5 - .5 * Math.cos(bp); // 0=plate 1=mouth
    f.userData.update(t, 'stand', {}); const J = f.userData.J;
    reach(f, -1, lerp(.62, .2, k), lerp(1.05, 1.58, k) + (1 - k) * 0, lerp(.0, .1, k)); J.spine.rotation.x = .15 * (1 - k); J.head.rotation.x = -.12 * k + .1 * (1 - k); J.head.rotation.y = .18 * Math.sin(t * 3.2) * (.5 + .5 * sm(seg(t, 1, 5)));
    Rj(J.lSh, -.55, 0, -.25); Rj(J.lEl, -.95); // left hand resting on table edge
    fork.visible = true; chunk.visible = k < .55 || ((Math.floor(bp / 6.283) % 2) === 99);
    const fall = (i) => t - pl[i].t0;
    pl.forEach((p, i) => {
      const e = t - p.t0; p.g.visible = e > 0; if (e <= 0) return;
      let top = p.h; const topple = t - (TT + i * .035);
      const lean = .05 * Math.sin(t * 2.2 + i) * seg(t, 2, 8.4) * (i * .09) + sm(seg(t, 6.0, 8.4)) * .12 * (i / N) * 2;
      let x = TXX + lean * (p.h) * 1.0, y = ballY(e, p.h + 9, 0, top, 20, .12), z = TZ;
      if (e > 1.0 && t < TT) { /* settled */ }
      if (topple > 0) { const ee = topple; x += p.vx * ee * 1.3; z += p.vz * ee * 1.1; y = ballY(ee, top, p.vz * 0.5, .04, 9.8, .3); p.g.rotation.set(ee * p.spin, ee * p.spin * .6, ee * p.spin * .3); }
      else p.g.rotation.set(p.rx * sm(seg(t, 3, 8)), 0, p.rz * sm(seg(t, 3, 8)) + lean * .6);
      p.g.position.set(x, y, z);
    });
    shards.update(t, LAND, new V3(.5, .3, .2), { v: 4.2, size: 1.2, life: 6, rest: .3 });
    receipt.rotation.z = .04 * Math.sin(t * 1.5); receipt.position.y = 3.6 + .06 * Math.sin(t * 1.3);
    camKeys([[0, [-1.0, 1.6, 3.5], [0, 1.5, 0], 45], [2.0, [.9, 1.9, 4.6], [0, 1.9, -.3], 46], [4.0, [1.7, 2.6, 5.1], [0, 2.6, -.5], 48], [6.0, [-1.4, 3.4, 5.7], [0, 3.3, -.6], 50], [8.0, [-.3, 3.0, 6.5], [0, 2.9, -.6], 50], [8.9, [.7, 1.7, 5.9], [0, 1.4, .2], 50], [10.12, [.4, 1.6, 5.3], [0, 1.0, .5], 52]], t);
    const sh = shake(t, LAND, .2, .6); CAM.position.x += sh; CAM.position.y += sh * .8; CAM.updateProjectionMatrix();
    S.userData.whiteFlash = whiteOut(t, LAND);
  };
};
})();
