// v18 stunt (generated: shared prelude + body). Registers T.v18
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
T.v18 = (P) => {
  room({ tz: 0 }); S.userData.blurN = t => (t > 8.0 && t < 9.5) ? 4 : 1;
  const hero = person({ skin: 0x7a4a30, hair: 0x15100c, cloth: 0x2a8f86, pants: 0x3c4150, shoe: 0xf4f4f4 });
  const crowdDef = [[-2.0, .9, 0xe4b99a, 0x5a3b22, 0xd8452f, 0x2a3550], [-3.1, .1, 0xc58c63, 0x1a120d, 0xf2c230, 0x3a3a44], [2.0, 1.1, 0xf0c8a8, 0xb07a30, 0x6a4fd0, 0x20262e], [3.1, .2, 0x9a6a48, 0x0c0907, 0xe86fb0, 0x2a3550], [-1.1, 2.0, 0xd9a47e, 0x2a1a10, 0x4fa0e0, 0x30343c], [1.2, 2.1, 0xe8c4a0, 0x201510, 0xffffff, 0x3c3226]];
  const crowd = crowdDef.map((c, i) => { const p = person({ skin: c[2], hair: c[3], cloth: c[4], pants: c[5], shoe: i % 2 ? 0x222 : 0xdddddd }); p.position.set(c[0], 0, c[1]); p.userData.base = c; p.userData.ph = i * 1.3; return p });
  // anvil
  const AY = 4.0; const anvil = new THREE.Group(); const iron = MS(0x3a3d46, .32, .85);
  anvil.add(mk(new THREE.BoxGeometry(2.0, .45, 1.1), iron, [0, .22, 0])); anvil.add(mk(new THREE.BoxGeometry(1.0, .7, .8), iron, [0, .8, 0])); anvil.add(mk(new THREE.BoxGeometry(2.8, .5, 1.25), MS(0x4a4e5a, .2, .9), [0, 1.4, 0]));
  { const horn = mk(new THREE.ConeGeometry(.62, 1.5, 28), MS(0x4a4e5a, .2, .9), [-2.05, 1.4, 0], [0, 0, Math.PI / 2]); anvil.add(horn) }
  anvil.add(mk(new THREE.TorusGeometry(.3, .07, 10, 24), MS(0x9a9fae, .3, .9), [0, 1.82, 0], [0, Math.PI / 2, 0]));
  anvil.add(mk(new THREE.BoxGeometry(.5, .08, .02), MS(0xd4231f, .3), [0, .45, .56])); S.add(anvil);
  // rope: 3 twisted strands from ceiling to anvil ring
  const RTOP = 13.9, RBOT = AY + 1.82 + .3; const strands = [];
  for (let k = 0; k < 3; k++) { const pts = []; for (let i = 0; i <= 160; i++) { const s = i / 160, ph = s * 45 + k * 2.094; pts.push(new V3(Math.cos(ph) * .075, lerp(RBOT, RTOP, s), Math.sin(ph) * .075)) } const m = mk(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 400, .075, 8), MS(0xc9a96a + k * 0x050403, .85, 0)); S.add(m); strands.push(m) }
  const SN = [3.4, 5.7, 8.1];
  const sprs = burst(24, i => new THREE.Mesh(new THREE.BoxGeometry(.03, .22, .03), MS(0xe6cf9a, .9)));
  const sprs2 = burst(24, i => new THREE.Mesh(new THREE.BoxGeometry(.03, .22, .03), MS(0xe6cf9a, .9))), sprs3 = burst(24, i => new THREE.Mesh(new THREE.BoxGeometry(.03, .22, .03), MS(0xe6cf9a, .9)));
  const FY = 8.3; // fray point height
  const rubble = burst(46, i => new THREE.Mesh(new THREE.BoxGeometry(.2, .14, .18), MS(i % 3 ? 0x8a8f9c : 0xcfd6e6, .6, .2)));
  const dust = burst(44, i => new THREE.Mesh(new THREE.SphereGeometry(.28, 10, 8), new THREE.MeshBasicMaterial({ color: 0xeaf0ff, transparent: true, opacity: .55, depthWrite: false })));
  const ringFx = new THREE.Mesh(new THREE.RingGeometry(.95, 1, 64), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, side: THREE.DoubleSide })); ringFx.rotation.x = -Math.PI / 2; ringFx.position.y = .05; S.add(ringFx);
  const crater = new THREE.Mesh(new THREE.CircleGeometry(1, 40), new THREE.MeshBasicMaterial({ color: 0x0a1e55, transparent: true, opacity: .75 })); crater.rotation.x = -Math.PI / 2; crater.position.y = .02; S.add(crater);
  const TS = SN[2], FALLT = Math.sqrt(2 * (AY - 0) / 9.8) * .0 + .0; const impactT = TS + Math.sqrt(2 * AY / 11);
  return (u) => {
    const t = CURT; const nb = SN.filter(s => t > s).length;
    // anvil height + sag
    let ay = AY; let sag = 0; SN.slice(0, 2).forEach(s => { const e = t - s; if (e > 0) sag += (.1 * Math.exp(-e * 2.5) * Math.cos(e * 18)) - 0 }); const stretch = .02 * seg(t, 0, 3.4) + .04 * seg(t, 3.4, 5.7) + .08 * seg(t, 5.7, 8.1);
    ay = AY - stretch - sag * 1; const e2 = t - TS;
    if (e2 > 0) { ay = Math.max(.0, AY - stretch - .5 * 11 * e2 * e2); if (ay <= 0) { const b = e2 - impactT + TS; ay = Math.abs(Math.sin(b * 11)) * .22 * Math.exp(-b * 4) } }
    const sw = t < TS ? .035 * Math.sin(t * 1.8) * (1 + t * .08) : 0; anvil.position.set(sw * 4, ay, 0); anvil.rotation.set(0, t * .15 * (t < TS ? 1 : 0) + .4, t < TS ? sw : 0);
    // rope + strands
    strands.forEach((m, k) => { m.visible = t < SN[k] || (k === 2 && false); m.position.set(sw * 4 * (1 - 0), 0, 0); m.rotation.z = 0; m.scale.y = 1; m.position.x = 0; const frayed = t > SN[k] - .6; const tension = 1; m.material.emissive = new THREE.Color(t > SN[k] - 1.2 && t < SN[k] ? 0x331a00 : 0x000000) });
    // keep strands attached: shear them toward anvil position by skewing bottom (approx: rotate about top)
    strands.forEach(m => { m.position.set(sw * 4 * .0, 0, 0); m.scale.y = (RTOP - (ay + 2.12)) / (RTOP - RBOT); m.position.y = RTOP * (1 - m.scale.y) });
    sprs.update(t, SN[0], new V3(0, FY, 0), { v: 1.6, floor: 5, g: 2, life: 1.8, fade: true }); sprs2.update(t, SN[1], new V3(0, FY, 0), { v: 2.0, floor: 5, g: 2, life: 1.8, fade: true }); sprs3.update(t, SN[2], new V3(0, FY - 2, 0), { v: 2.4, floor: 5, g: 2, life: 1.8, fade: true }); // first snap puffs
    // crowd
    crowd.forEach((p, i) => { const c = p.userData.base; p.userData.update(t, 'stand', {}); const J = p.userData.J; p.lookAt(0, 0, 3); p.rotation.x = 0; p.rotation.z = 0;
      const panic = sm(seg(t, 2.5, 8.0)); const wob = Math.sin(t * (5 + i) + i) * .03 * panic; J.head.rotation.x = -.55 - .1 * panic; J.head.rotation.y = Math.sin(t * 1.5 + i) * .1;
      const side = c[0] < 0 ? -1 : 1; const pt = i % 3; if (pt === 0 || nb >= 1) { reach(p, i % 2 ? -1 : 1, .55, 2.35 + wob, .15); } if (i % 2 === 0) { reach(p, 1, .3, 1.9 + .3 * panic, .6) } else { J.lSh.rotation.set(-.4, 0, -.7) }
      p.position.y = (t > TS - .3 && t < TS + .3) ? 0 : 0; if (t > TS) { const q = seg(t, TS, TS + .5); reach(p, -1, .3, lerp(2.3, 1.9, q), .8); reach(p, 1, .3, lerp(2.3, 1.9, q), .8); J.head.rotation.x = lerp(-.55, .2, q) } });
    // hero: stands under it, then dives out
    let hx = 0, hy = 0, hz = 0, mode = 'stand'; const dv = t - (TS + .12);
    hero.position.set(0, 0, 0); hero.rotation.set(0, 0, 0);
    if (dv > 0) { hz = 2.0 * (1 - Math.exp(-dv * 2.2)); hy = ballY(dv, 0, 4.5, 0, 14, .1); hero.rotation.x = Math.min(dv * 5, 1.2) * (hy > .02 ? 1 : 0) - (hy <= .02 ? 0 : 0); hero.position.set(.4 * dv, hy, hz) }
    hero.userData.update(t, 'stand', {}); const HJ = hero.userData.J;
    if (dv > 0) { reach(hero, -1, .6, 1.9, .3); reach(hero, 1, .6, 1.9, .3); HJ.rKn.rotation.x = .9; HJ.lKn.rotation.x = .4; HJ.rHp.rotation.x = -.7; HJ.lHp.rotation.x = -.2 }
    else { HJ.head.rotation.x = -.15 + .05 * Math.sin(t * .7); Rj(HJ.rSh, .1, 0, .05); Rj(HJ.lSh, .1, 0, -.05); hero.rotation.y = .25 * Math.sin(t * .5) }
    // impact
    const ei = t - impactT - TS + TS; const IT = TS + Math.sqrt(2 * AY / 11);
    rubble.update(t, IT, new V3(0, .3, 0), { v: 4.8, size: 1.2, life: 6 }); dust.update(t, IT, new V3(0, .4, 0), { v: 3.0, size: 1.3, grow: 3.2, life: 1.7, fade: true, op: .55, g: 1.0, floor: .5, sx: 1.4, sz: 1.4 });
    ringFx.material.opacity = (t > IT && t < IT + .5) ? (1 - (t - IT) / .5) * .9 : 0; ringFx.scale.setScalar(.5 + Math.max(0, t - IT) * 14); crater.visible = t > IT; crater.scale.setScalar(.01 + 1.5 * ease((t - IT) / .15));
    camKeys([[0, [2.3, 1.0, 7.6], [0, 3.5, 0], 52], [1.8, [-2.6, 2.0, 7.9], [0, 3.3, 0], 52], [3.6, [-4.2, 3.4, 5.9], [0, 4.6, 0], 50], [5.4, [3.5, 6.0, 5.2], [0, 7.2, 0], 50], [6.7, [2.3, 8.4, 4.4], [0, 8.3, 0], 46], [7.6, [3.8, 3.9, 7.6], [0, 3.2, 0], 52], [8.4, [1.8, 1.4, 7.2], [0, 2.4, .3], 50], [8.9, [.9, 1.0, 7.0], [0, .9, .8], 50], [10.12, [.6, 1.2, 6.5], [0, 1.0, .9], 52]], t);
    const sh = shake(t, IT, .25, .7); CAM.position.x += sh; CAM.position.y += sh * .8; CAM.updateProjectionMatrix();
    S.userData.whiteFlash = whiteOut(t, IT);
  };
};
})();
