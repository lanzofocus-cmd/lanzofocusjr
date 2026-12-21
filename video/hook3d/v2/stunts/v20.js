// v20 stunt (generated: shared prelude + body). Registers T.v20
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
T.v20 = (P) => {
  room({ tz: -1 }); S.userData.blurN = t => (t > 8.6 && t < 9.7) ? 4 : 1;
  const f = person({ skin: 0xb98660, hair: 0x120d0a, cloth: 0xb8862b, pants: 0x2a2f3a, shoe: 0x20242c }); f.position.set(-.1, 0, 1.25);
  const white = MS(0xd9d4c6, .3, .02), gold = MS(0xffc454, .25, .9, { emissive: 0x6a4000, emissiveIntensity: .5 });
  const mugMesh = (m) => { const g = new THREE.Group(); g.add(mk(new THREE.CylinderGeometry(.5, .45, .85, 40, 1, true), m, [0, .45, 0])); g.add(mk(new THREE.CylinderGeometry(.45, .45, .05, 40), m, [0, .03, 0])); g.add(mk(new THREE.TorusGeometry(.26, .06, 12, 24, Math.PI * 1.15), m, [.52, .45, 0], [0, 0, -Math.PI * .58])); g.add(mk(new THREE.CylinderGeometry(.49, .49, .03, 40), MS(0x4a2a14, .15, .1), [0, .82, 0])); return g };
  const his = mugMesh(white); f.add(his); his.position.set(0, .86, .36); his.scale.setScalar(.5);
  const aura = glow(0xffc454, 2.4, .9); S.add(aura); const halo = mk(new THREE.TorusGeometry(.38, .025, 10, 48), gold); S.add(halo);
  const sparks = []; for (let i = 0; i < 18; i++) { const s = glow(0xffe6a0, .22, .9); S.add(s); sparks.push(s) }
  // scale
  const PX = 0, PY = 5.0, PZ = -1.2, L = 1.25, DROP = 1.75;
  S.add(mk(new THREE.CylinderGeometry(.14, .22, PY, 20), MS(0x9aa3b8, .3, .9), [PX, PY / 2, PZ])); S.add(mk(new THREE.CylinderGeometry(.9, 1.0, .2, 32), MS(0x2a3550, .4, .6), [PX, .1, PZ]));
  const beam = new THREE.Group(); beam.position.set(PX, PY, PZ); S.add(beam); beam.add(mk(new THREE.BoxGeometry(L * 2 + .3, .16, .2), MS(0xc9a24a, .25, .9))); beam.add(mk(new THREE.SphereGeometry(.2, 20, 14), MS(0xc9a24a, .25, .9)));
  const mkPan = () => { const g = new THREE.Group(); g.add(mk(new THREE.CylinderGeometry(.62, .5, .1, 40), MS(0xc9a24a, .25, .9))); g.add(mk(new THREE.TorusGeometry(.62, .03, 8, 40), MS(0xe0be6a, .2, .9), [0, .05, 0], [Math.PI / 2, 0, 0])); for (const a of [0, 2.094, 4.19]) { const c = mk(new THREE.CylinderGeometry(.012, .012, DROP + .1, 6), MS(0xdcdcdc, .3, .9), [Math.cos(a) * .3, (DROP + .1) / 2, Math.sin(a) * .3]); g.add(c) } return g };
  const panL = mkPan(), panR = mkPan(); S.add(panL, panR); const mugL = mugMesh(white); mugL.scale.setScalar(.72); S.add(mugL);
  const theta = (t) => { const m = coinCount(t); return .3 * Math.tanh((m - 24) / 16) };
  // coins
  const NC = 96, coins = [], cmat = MS(0xffc454, .22, .95, { emissive: 0x5a3a00, emissiveIntensity: .4 }); const ts0 = i => .5 + Math.pow(i / NC, .85) * 7.6; const TFALL = .85;
  function coinCount(t) { let n = 0; for (let i = 0; i < NC; i++) if (t > ts0(i) + TFALL) n++; return n }
  for (let i = 0; i < NC; i++) { const c = mk(new THREE.CylinderGeometry(.2, .2, .045, 20), cmat); S.add(c); coins.push({ c, i, dx: (rnd() - .5) * .75, dz: (rnd() - .5) * .75, spin: 4 + rnd() * 8, lay: Math.floor(i / 7) }) }
  const BRK = 8.6;
  const floorCoins = burst(70, i => mk(new THREE.CylinderGeometry(.2, .2, .045, 16), cmat)); const shards = burst(30, i => new THREE.Mesh(new THREE.BoxGeometry(.08, .08, .08), new THREE.MeshBasicMaterial({ color: 0xffe6a0 })));
  const panPos = (t, side) => { const th = theta(t); return new V3(PX + side * L * Math.cos(th), PY - side * L * Math.sin(th) * 1 * -1 * -1 - DROP, PZ) };
  return (u) => {
    const t = CURT; const sT = Math.min(t, BRK); let th = theta(sT);
    // after break: beam recoils toward left, damped
    const eb = t - BRK; if (eb > 0) th = theta(BRK) * Math.exp(-eb * 2) * Math.cos(eb * 7) - .22 * (1 - Math.exp(-eb * 5)) * Math.exp(-eb * .6) + .0;
    beam.rotation.z = -th;  // positive th: right side down
    const ly = PY + L * Math.sin(th) - DROP, ry = PY - L * Math.sin(th) - DROP, lx = PX - L * Math.cos(th), rx = PX + L * Math.cos(th);
    panL.position.set(lx, ly, PZ); mugL.position.set(lx, ly + .05, PZ);
    let ryy = ry, rxx = rx, rz = PZ; let rrot = 0;
    if (eb > 0) { ryy = ballY(eb, ry, -.5, .1, 12, .25); rxx = rx + .5 * (1 - Math.exp(-eb * 2)); rz = PZ + .8 * (1 - Math.exp(-eb * 2)); rrot = Math.min(eb * 2.2, .9) }
    panR.position.set(rxx, ryy, rz); panR.rotation.set(0, 0, rrot);
    // chains follow beam ends: handled by pan chains up (pan child cylinders of length DROP point straight up; fine)
    // coins
    coins.forEach(k => { const e = t - ts0(k.i); const lt = ts0(k.i) + TFALL; if (e < 0) { k.c.visible = false; return } k.c.visible = true; const th2 = theta(Math.min(lt, BRK)); const tyL = PY - L * Math.sin(th2) - DROP, txL = PX + L * Math.cos(th2);
      const relY = .1 + k.lay * .05 + Math.abs(k.dx * k.dz) * .15; if (t < BRK) { if (e < TFALL) { const q = e / TFALL; const cx = txL + k.dx * .6, cz = PZ + k.dz * .6; k.c.position.set(cx, lerp(9.5, ry + relY, q * q), cz); k.c.rotation.set(e * k.spin, 0, e * k.spin * .7) } else { k.c.position.set(rx + k.dx * .6, ry + relY, PZ + k.dz * .6); k.c.rotation.set(0, k.i, 0) } }
      else { const cl2 = new V3(rxx + k.dx * .6 * Math.cos(rrot), ryy + relY + k.dx * .6 * Math.sin(rrot) * -1, rz + k.dz * .6); const e2 = eb; if (t >= ts0(k.i) + TFALL) { k.c.position.set(cl2.x + (k.dx * 3) * (1 - Math.exp(-e2 * 1.4)), ballY(e2, cl2.y, 3 + k.lay * .15, .04, 9.8, .35), cl2.z + k.dz * 3 * (1 - Math.exp(-e2 * 1.4))); k.c.rotation.set(e2 * k.spin, 0, e2 * 2) } else { k.c.visible = t > BRK ? false : true } } });
    floorCoins.update(t, BRK + .45, new V3(rx + .5, .3, PZ + .8), { v: 5.5, size: 1, life: 4, rest: .45 }); shards.update(t, BRK + .45, new V3(rx + .5, .6, PZ + .8), { v: 7, size: 1, life: 2 });
    // man: hugging his mug
    f.userData.update(t, 'stand', {}); const J = f.userData.J; reach(f, -1, .36, 1.12, -.1); reach(f, 1, .36, 1.12, -.1); J.spine.rotation.x = .12 + .03 * Math.sin(t * 2); J.head.rotation.x = .12; J.head.rotation.y = .32 * Math.sin(t * 4.4) * sm(seg(t, 1.5, 3)); J.head.rotation.z = .06 * Math.sin(t * 4.4);
    his.rotation.y = .0; his.updateWorldMatrix(true, false); const hw = new V3(0, .8, 0).applyMatrix4(his.matrixWorld); aura.position.set(hw.x, hw.y, hw.z - .6); aura.material.opacity = .4 + .15 * Math.sin(t * 3); halo.position.set(hw.x, hw.y + .8, hw.z); halo.rotation.set(Math.PI / 2 + .35 * Math.sin(t * 1.5), t * 1.2, 0);
    sparks.forEach((s, i) => { const a = t * (.8 + (i % 3) * .3) + i * 1.9; s.position.set(hw.x + Math.cos(a) * (.8 + .15 * Math.sin(a * 2)), hw.y + Math.sin(a * 1.3 + i) * .9, hw.z + Math.sin(a) * .5); s.material.opacity = .5 + .4 * Math.sin(t * 6 + i) });
    camKeys([[0, [1.5, 1.4, 3.8], [0, 1.4, 1.2], 46], [1.8, [-1.3, 2.3, 6.4], [0, 3.1, -.3], 50], [3.8, [2.0, 4.1, 7.0], [.4, 4.0, -1.0], 50], [5.8, [-1.7, 3.5, 7.0], [0, 3.5, -.7], 50], [7.6, [.2, 3.2, 7.4], [.4, 3.3, -.8], 50], [8.6, [.9, 2.3, 6.2], [.9, 2.0, -.5], 50], [9.3, [.4, 1.3, 5.6], [.8, .6, .0], 52], [10.12, [.3, 1.4, 5.4], [.8, .5, .2], 52]], t);
    const sh = shake(t, BRK + .45, .2, .6); CAM.position.x += sh; CAM.position.y += sh * .8; CAM.updateProjectionMatrix();
    S.userData.whiteFlash = whiteOut(t, BRK + .45);
  };
};
})();
