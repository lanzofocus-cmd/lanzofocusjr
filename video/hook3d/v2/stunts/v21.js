// v21 stunt (generated: shared prelude + body). Registers T.v21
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
T.v21 = (P) => {
  room({ tz: -1 }); S.userData.blurN = t => (t > 8.7 && t < 9.5) ? 3 : 1;
  const mkP = (o, x, z) => { const p = person(o); p.position.set(x, 0, z); return p };
  const hero = mkP({ skin: 0xf0c8a8, hair: 0xb07a30, cloth: 0x6a4fd0, pants: 0x20262e, shoe: 0xf2f2f2 }, 0, .5);
  const b1 = mkP({ skin: 0x8d5a3b, hair: 0x0c0907, cloth: 0xe86fb0, pants: 0x3a3a44, shoe: 0xdddddd }, -1.15, -.25), b2 = mkP({ skin: 0xd9a47e, hair: 0x3a2314, cloth: 0x2fa86a, pants: 0x2a3550, shoe: 0x20242c }, 1.15, -.3);
  b1.rotation.y = .3; b2.rotation.y = -.3;
  // giant speaker
  const SZ = -1.7, black = MS(0x16181d, .45, .3);
  S.add(mk(new THREE.BoxGeometry(2.5, 4.6, 1.2), black, [0, 2.3, SZ - .6]));
  const woofer = new THREE.Group(); woofer.position.set(0, 1.55, SZ + .02); S.add(woofer);
  woofer.add(mk(new THREE.TorusGeometry(.95, .1, 14, 48), MS(0x2a2c33, .5, .3))); const cone = mk(new THREE.CylinderGeometry(.9, .32, .38, 48, 1, true), MS(0x2b2e36, .5, .4), [0, 0, -.1], [Math.PI / 2, 0, 0]); cone.material.side = THREE.DoubleSide; woofer.add(cone); woofer.add(mk(new THREE.SphereGeometry(.3, 24, 16, 0, Math.PI * 2, 0, Math.PI / 2), MS(0x5a5e6c, .3, .8), [0, 0, -.02], [Math.PI / 2, 0, 0]));
  const tw = new THREE.Group(); tw.position.set(0, 3.35, SZ + .02); S.add(tw); tw.add(mk(new THREE.TorusGeometry(.5, .07, 12, 40), MS(0x2a2c33, .5, .3))); tw.add(mk(new THREE.SphereGeometry(.3, 24, 14, 0, Math.PI * 2, 0, Math.PI / 2), MS(0xcdd2e0, .25, .9), [0, 0, -.04], [Math.PI / 2, 0, 0]));
  S.add(mk(new THREE.BoxGeometry(2.5, .06, .04), MS(0xff3b3b, .3, 0, { emissive: 0xff3b3b, emissiveIntensity: .8 }), [0, .35, SZ + .02]));
  const led = glow(0xff3b3b, .6, .9); led.position.set(1.0, 4.1, SZ + .05); S.add(led);
  // waves
  const rings = []; for (let i = 0; i < 14; i++) { const m = new THREE.Mesh(new THREE.RingGeometry(.92, 1, 56), new THREE.MeshBasicMaterial({ color: 0xff3b3b, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending })); S.add(m); rings.push(m) }
  const conf = burst(110, i => { const m = new THREE.Mesh(new THREE.BoxGeometry(.12, .02, .18), new THREE.MeshBasicMaterial({ color: [0xff3b6b, 0xffd23b, 0x3bd0ff, 0x6bff8a, 0xb06bff][i % 5] })); return m });
  const BEAT = .5, DROP = 8.8;
  const JN = ['rSh', 'lSh', 'rEl', 'lEl', 'head', 'spine', 'rKn', 'lKn', 'rHp', 'lHp', 'neck'];
  const snap = f => { const o = {}; JN.forEach(n => o[n] = f.userData.J[n].rotation.toArray().slice(0, 3)); return o };
  const lerpPose = (a, b, k) => { const o = {}; JN.forEach(n => o[n] = [0, 1, 2].map(i => lerp(a[n][i], b[n][i], k))); return o };
  const put = (f, o) => JN.forEach(n => f.userData.J[n].rotation.set(...o[n]));
  const poses = (f, t, ph) => { // 3 phases for figure f at local time t
    const J = f.userData.J, bt = t * Math.PI * 2 / BEAT; f.userData.update(t, 'stand', {}); const out = {};
    // A: hands clamped on ears, wincing
    reach(f, -1, .02, 1.72, 1.15); reach(f, 1, .02, 1.72, 1.15); J.head.rotation.set(.1, 0, .12 * Math.sin(t * 30) * .3); J.spine.rotation.x = .1; J.rKn.rotation.x = .25; J.lKn.rotation.x = .25; J.rHp.rotation.x = -.12; J.lHp.rotation.x = -.12; out.A = snap(f);
    // B: hands down, nodding with the beat
    f.userData.update(t, 'stand', {}); J.head.rotation.x = .12 + .2 * Math.sin(bt); J.spine.rotation.x = .06 + .07 * Math.sin(bt); J.rSh.rotation.x = .15 + .15 * Math.sin(bt); J.lSh.rotation.x = .15 - .15 * Math.sin(bt); J.rEl.rotation.x = -.5; J.lEl.rotation.x = -.5; out.B = snap(f);
    // C: full dance, arms pumping
    f.userData.update(t, 'stand', {}); const s2 = Math.sin(bt), c2 = Math.cos(bt); J.rSh.rotation.set(-2.5 + .5 * s2, 0, -.5 + .3 * c2); J.lSh.rotation.set(-2.5 - .5 * s2, 0, .5 - .3 * c2); J.rEl.rotation.x = -.6 + .3 * s2; J.lEl.rotation.x = -.6 - .3 * s2; J.head.rotation.set(.1 * s2, .3 * c2, .15 * s2); J.spine.rotation.set(.12 * s2, .25 * c2, .08 * s2); J.rKn.rotation.x = .3 + .25 * Math.abs(s2); J.lKn.rotation.x = .3 + .25 * Math.abs(s2); J.rHp.rotation.x = -.15 * Math.abs(s2); J.lHp.rotation.x = -.15 * Math.abs(s2); out.C = snap(f);
    return out };
  const drive = (f, t, tB, tC, dy) => { const o = poses(f, t, 0); const k1 = sm(seg(t, tB, tB + .6)), k2 = sm(seg(t, tC, tC + .5)); put(f, lerpPose(lerpPose(o.A, o.B, k1), o.C, k2)); const bt = t * Math.PI * 2 / BEAT; f.position.y = k2 * Math.abs(Math.sin(bt)) * .12 + k1 * (1 - k2) * .015 * Math.abs(Math.sin(bt)) };
  return (u) => {
    const t = CURT;
    drive(hero, t, 3.6, 6.2); drive(b1, t + .15, 4.4, 6.6); drive(b2, t + .3, 4.9, 6.9); b1.position.y = Math.max(0, b1.position.y); 
    // speaker pulse + waves
    const beatK = Math.pow(Math.max(0, Math.cos((t % BEAT) / BEAT * Math.PI * 2)), 4); const amp = .35 + .35 * sm(seg(t, 0, 8)); const big = t > DROP ? Math.exp(-(t - DROP) * 3) * 1.6 : 0;
    woofer.scale.setScalar(1 + (amp * .06 + big * .1) * beatK); woofer.position.z = SZ + .02 + (beatK * amp * .12 + big * .3); cone.position.z = -.1 + beatK * amp * .18; tw.scale.setScalar(1 + .08 * beatK);
    led.material.opacity = .5 + .5 * beatK;
    rings.forEach((m, i) => { const per = BEAT * 1.0, k = ((t - i * per * .5) % (per * 7)) ; const e = t - Math.floor((t + 100 * per - i * per * .5) / (per * 7)) * per * 7 ; let ee = (t - i * per * .5) % (per * 7); if (t < i * per * .5) ee = -1; m.visible = ee >= 0 && ee < 2.2; if (!m.visible) return; const tint = sm(seg(t, 2.8, 6.0)); m.material.color.setRGB(lerp(1, .23, tint), lerp(.23, .88, tint), lerp(.23, .75, tint)); m.position.set(0, 1.9, SZ + .4 + ee * 5.5); m.scale.setScalar(.3 + ee * 1.1 * (1 + .3 * tint)); m.material.opacity = (1 - ee / 2.2) * (.35 + .5 * amp) })
    // drop shockwave
    const ed = t - DROP; if (ed > 0 && ed < 1.2) { const m = rings[0]; m.visible = true; m.material.color.setRGB(.9, 1, 1); m.position.set(0, 1.9, SZ + .4 + ed * 9); m.scale.setScalar(.5 + ed * 5); m.material.opacity = (1 - ed / 1.2) }
    conf.update(t, DROP, new V3(0, 3.0, .6), { v: 6.5, size: 2.0, life: 5, g: 3.5, rest: .2, floor: .05 });
    camKeys([[0, [.8, 1.76, 2.5], [0, 1.7, .5], 38], [1.8, [-1.0, 1.7, 4.2], [0, 1.65, 0], 46], [3.8, [-2.1, 2.5, 5.3], [0, 2.0, -.8], 48], [5.8, [1.7, 1.9, 5.6], [0, 1.9, -.5], 48], [7.4, [.2, 1.2, 5.8], [0, 2.2, -1.1], 50], [8.6, [0, 1.5, 4.8], [0, 2.4, -1.4], 52], [9.3, [0, 1.8, 3.4], [0, 2.9, -1.4], 56], [10.12, [0, 1.9, 2.8], [0, 3.0, -1.4], 60]], t);
    const sh = shake(t, DROP, .18, .8, 70) + .01 * beatK * amp * Math.sin(t * 80); CAM.position.x += sh; CAM.position.y += sh * .8; CAM.updateProjectionMatrix();
    S.userData.whiteFlash = whiteOut(t, DROP);
  };
};
})();
