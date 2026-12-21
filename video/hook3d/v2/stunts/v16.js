// v16 stunt (generated: shared prelude + body). Registers T.v16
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
T.v16 = (P) => {
  room({ tz: 0 }); S.userData.blurN = t => (t > 8.1 && t < 9.7) ? 4 : 1;
  const f = person({ skin: 0x8d5a3b, hair: 0x0c0907, cloth: 0x202228, pants: 0x121317, shoe: 0x0a0a0c, stubble: false });
  const tray = new THREE.Group(); tray.scale.setScalar(.62); f.add(tray);
  const silver = MS(0xdfe4ee, .18, .95);
  tray.add(mk(new THREE.CylinderGeometry(.95, .95, .05, 64), silver)); tray.add(mk(new THREE.TorusGeometry(.95, .035, 10, 64), silver, [0, .02, 0], [Math.PI / 2, 0, 0]));
  // giant cup + saucer
  const cupG = new THREE.Group(); const white = MS(0xf6f3ec, .28, .02);
  cupG.add(mk(new THREE.CylinderGeometry(.42, .27, .55, 40, 1, true), white, [0, .3, 0])); cupG.add(mk(new THREE.CylinderGeometry(.27, .27, .04, 40), white, [0, .03, 0]));
  cupG.add(mk(new THREE.TorusGeometry(.2, .05, 12, 24, Math.PI * 1.2), white, [.5, .32, 0], [0, 0, -Math.PI * .6]));
  const cof = new THREE.Mesh(new THREE.CylinderGeometry(.395, .395, .03, 40), MS(0x3a1f10, .15, .1)); cof.position.y = .5; cupG.add(cof);
  const sau = mk(new THREE.CylinderGeometry(.55, .38, .06, 48), white, [-.3, .055, .0]); tray.add(sau); cupG.position.set(-.3, .08, 0); tray.add(cupG);
  // teapot + plate stack
  const pot = new THREE.Group(); pot.add(mk(new THREE.SphereGeometry(.3, 28, 20), MS(0xc0392b, .25, .1), [0, .3, 0], [0, 0, 0])); pot.add(mk(new THREE.CylinderGeometry(.05, .09, .32, 12), MS(0xc0392b, .25, .1), [.34, .4, 0], [0, 0, -.9])); pot.add(mk(new THREE.SphereGeometry(.07, 12, 10), MS(0xffd36a, .3, .8), [0, .62, 0])); pot.position.set(.5, .03, -.2); tray.add(pot);
  for (let i = 0; i < 5; i++) tray.add(mk(new THREE.CylinderGeometry(.34, .3, .035, 32), MS(i % 2 ? 0xf2f2f2 : 0xe8e0c8, .3), [.15, .06 + i * .04, .5]));
  // steam
  const steam = []; for (let i = 0; i < 8; i++) { const s = glow(0xffffff, .5, .0); S.add(s); steam.push(s) }
  const coffee = burst(70, i => { const m = new THREE.Mesh(new THREE.SphereGeometry(.07, 10, 8), MS(0x3a1f10, .1, .2)); m.castShadow = true; return m });
  const puddle = new THREE.Mesh(new THREE.CircleGeometry(1, 40), new THREE.MeshBasicMaterial({ color: 0x24110a, transparent: true, opacity: .92 })); puddle.rotation.x = -Math.PI / 2; puddle.position.set(.4, .012, 1.6); S.add(puddle);
  const trail = []; for (let i = 0; i < 14; i++) { const s = new THREE.Mesh(new THREE.SphereGeometry(.09, 10, 8), MS(0x3a1f10, .1, .2)); S.add(s); trail.push(s) }
  const M12 = [[0, 1.2, .55, 0], [0, 1.55, .45, 0], [1.5, 1.55, .45, 0], [3.1, 1.0, .6, .18], [3.1, 1.95, .3, -.08], [4.7, 1.95, .3, 0], [6.28, 1.3, .55, .1], [6.28, .8, .6, .4], [7.8, 1.25, .55, 0], [9.4, 1.7, .4, 0], [11, 1.2, .55, .15], [12.566, 1.25, .55, 0]];
  const T0 = .5, DT = .62; const CX = 0, CZ = .55, FALL = 8.15;
  const CUP0 = new V3(-.3, 1.25 + .08, .55);
  return (u) => {
    const t = CURT; let y = 0, ty = 1.25, tz = .55, lean = 0, dtimes = (t - T0) / DT; const k = cl(Math.floor(dtimes), 0, 10), ph = sm(dtimes - Math.floor(dtimes)); let a = M12[k], b = M12[Math.min(11, k + 1)]; if (dtimes < 0) { a = b = M12[0]; } else if (dtimes > 11) { a = b = M12[11] }
    const L = (i) => lerp(a[i], b[i], ph); const yaw = L(0); ty = L(1); tz = L(2); lean = L(3);
    const slip = seg(t, FALL, FALL + .35); const back = -.35 * slip * (1 - seg(t, 9.0, 9.6) * .6);
    f.rotation.y = yaw; f.position.set(0, 0, 0); f.userData.update(t, 'stand', {});
    const J = f.userData.J; const fall = t > FALL;
    if (!fall) { reach(f, -1, tz * .6, ty - .04 + .2, .95); Rj(J.lSh, .45, 0, -.12); Rj(J.lEl, -.25); J.spine.rotation.x = lean; J.rHp.rotation.x = -lean * .5; J.lHp.rotation.x = -lean * .5; J.rKn.rotation.x = .06 + lean * .6; J.lKn.rotation.x = .06 + lean * .6 }
    else { const q = sm(slip); reach(f, -1, lerp(tz * .6, .35, q), lerp(ty + .16, 1.75, q), lerp(.95, .5, q)); reach(f, 1, .3 * q, lerp(1.0, 1.8, q), .6 * q); J.spine.rotation.x = -.3 * q; J.head.rotation.x = -.25 * q; J.rHp.rotation.x = -.2 * q; J.lHp.rotation.x = .25 * q; J.rKn.rotation.x = .06 + .5 * q; f.position.z = -.12 * q }
    tray.position.set(-.45, (fall ? lerp(ty + .2, 1.62, sm(slip)) : ty + .2), (fall ? lerp(tz * .75, .4, sm(slip)) : tz * .75)); tray.rotation.set(fall ? .75 * sm(slip) + .3 * seg(t, FALL, FALL + .12) : .03 * Math.sin(t * 3), 0, fall ? 0 : .02 * Math.sin(t * 2.2));
    // cup: rides tray until FALL, then flung forward in world space
    const e = t - FALL - .12;
    if (e <= 0) { cupG.position.set(-.3, .08, 0); if (cupG.parent !== tray) tray.add(cupG); cupG.rotation.set(0, 0, 0); cupG.scale.setScalar(1); }
    else { if (cupG.parent !== S) { S.add(cupG) } cupG.scale.setScalar(.62); const wx = -.6 + .7 * e, wz = .9 + 3.2 * e, wy = ballY(e, 1.6, 1.8, .0, 9.8, .3); cupG.position.set(wx, wy, wz); cupG.rotation.set(Math.min(e * 8, 4.1 + Math.max(0, Math.sin(e * 9) * .2)) * (e < 1 ? 1 : 1), 0, -e * 2.0); if (wy <= .02) cupG.rotation.set(Math.PI * .6, 0, -1) }
    // trail of coffee droplets behind the cup in flight
    trail.forEach((s, i) => { const te = e - (i + 1) * .028; s.visible = te > 0 && e < .72; if (!s.visible) return; s.position.set(-.6 + .7 * te + Math.sin(i) * .08, ballY(te, 1.6, 1.8, 0, 9.8, .3) + .1, .9 + 3.2 * te); s.scale.setScalar(.5 + (1 - i / 14) * .9) });
    const TL = FALL + .12 + .7; coffee.update(t, TL, new V3(-.1, .1, 2.8), { v: 5.5, size: 1.1, life: 3, fade: true, op: 1 }); puddle.scale.setScalar(.001 + 1.8 * sm((t - TL) / .5)); puddle.visible = t > TL;
    steam.forEach((s, i) => { const q = ((t * .5 + i / 8) % 1); tray.updateWorldMatrix(true, false); const w = new V3(-.3, .6, 0).applyMatrix4(tray.matrixWorld); s.position.set(w.x + Math.sin(i * 2) * .06, w.y + q * 1.0, w.z); s.material.opacity = t < FALL ? .25 * Math.sin(q * Math.PI) : 0; s.scale.setScalar(.4 + q * .8) });
    // camera
    camKeys([[0, [2.6, 1.1, 4.4], [-.2, 1.4, .3], 46], [1.8, [-1.6, 1.5, 4.8], [-.1, 1.4, .2], 44], [3.6, [-3.4, 2.0, 3.9], [-.2, 1.4, 0], 42], [5.4, [2.4, 1.1, 4.6], [-.2, 1.4, .2], 44], [7.4, [.6, 1.4, 4.4], [-.2, 1.4, .4], 40], [8.5, [1.4, 1.0, 4.6], [-.3, 1.3, 1.1], 44], [9.3, [1.9, .6, 6.2], [-.1, .4, 2.6], 48], [10.12, [1.6, .7, 6.6], [-.1, .4, 2.8], 50]], t);
    const sh = shake(t, TL, .16, .5); CAM.position.x += sh; CAM.position.y += sh * .8; CAM.updateProjectionMatrix();
    S.userData.whiteFlash = whiteOut(t, TL);
  };
};
})();
