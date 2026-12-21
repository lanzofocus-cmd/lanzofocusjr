(() => {
// ---- shared helpers (self-contained, wrapped in IIFE) ----
const V3 = THREE.Vector3, sm = x => { x = cl(x); return x * x * (3 - 2 * x) };
const Mt = (c, r = .5, m = 0, x = {}) => new THREE.MeshStandardMaterial(Object.assign({ color: c, roughness: r, metalness: m }, x));
const mk = (par, geo, mat, p = [0, 0, 0], r = [0, 0, 0], s = [1, 1, 1]) => { const m = new THREE.Mesh(geo, mat); m.position.set(...p); m.rotation.set(...r); m.scale.set(...s); m.castShadow = true; m.receiveShadow = true; if (par) par.add(m); return m };
const grp = (par, p = [0, 0, 0]) => { const g = new THREE.Group(); g.position.set(...p); if (par) par.add(g); return g };
function room(o = {}) {
  S.background = new THREE.Color(o.bg ?? 0x0d3fa8); S.fog = null; S.environmentIntensity = .55; R.toneMappingExposure = 1.0;
  gridRoom(); const key = new THREE.DirectionalLight(0xffffff, o.key ?? 2.6); key.position.set(4, 12, 9); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  const sc = key.shadow.camera; sc.left = -10; sc.right = 10; sc.top = 10; sc.bottom = -14; sc.far = 50; key.target.position.set(0, 0, -3); S.add(key, key.target);
  S.add(new THREE.HemisphereLight(0xcfe4ff, 0x1c3a8a, .9)); const rim = new THREE.DirectionalLight(0x7fd2ff, 2.2); rim.position.set(-6, 6, -10); S.add(rim); const rim2 = new THREE.DirectionalLight(0xffd0a0, 1.2); rim2.position.set(8, 4, 6); S.add(rim2);
  S.userData.bloom = { strength: .42, radius: .65, threshold: .86 };
  const n = 220, pp = new Float32Array(n * 3); for (let i = 0; i < n; i++) { pp[i * 3] = (rnd() - .5) * 20; pp[i * 3 + 1] = rnd() * 11; pp[i * 3 + 2] = -22 + rnd() * 28 }
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pp, 3)); S.add(new THREE.Points(pg, new THREE.PointsMaterial({ color: 0xcfe6ff, size: .06, transparent: true, opacity: .6, depthWrite: false })));
  return { key, rim };
}
// camera rig: keys [[t,[px,py,pz],[lx,ly,lz],fov],...] -> smooth hermite (continuous velocity), no cuts
function rig(keys) {
  const hm = (a, b, ma, mb, k) => { const k2 = k * k, k3 = k2 * k; return (2 * k3 - 3 * k2 + 1) * a + (k3 - 2 * k2 + k) * ma + (-2 * k3 + 3 * k2) * b + (k3 - k2) * mb };
  const val = k => [...k[1], ...k[2], k[3]];
  return t => {
    let i = 0; while (i < keys.length - 2 && t > keys[i + 1][0]) i++;
    const k0 = keys[i], k1 = keys[i + 1], km = keys[i - 1] || k0, kp = keys[i + 2] || k1, dt = k1[0] - k0[0], u = cl((t - k0[0]) / dt);
    const a = val(k0), b = val(k1), am = val(km), bp = val(kp), o = [];
    for (let j = 0; j < 7; j++) { const m0 = (i > 0 ? (b[j] - am[j]) / (k1[0] - km[0]) : (b[j] - a[j]) / dt) * dt, m1 = (i < keys.length - 2 ? (bp[j] - a[j]) / (kp[0] - k0[0]) : (b[j] - a[j]) / dt) * dt; o.push(hm(a[j], b[j], m0, m1, u)) }
    CAM.position.set(o[0], o[1], o[2]); CAM.lookAt(o[3], o[4], o[5]); CAM.fov = o[6];
  };
}
function shakeAt(t, t0, amp, dec = 5, f = 70) { if (t < t0) return; const e = t - t0, a = amp * Math.exp(-e * dec); CAM.position.x += a * Math.sin(e * f); CAM.position.y += a * .8 * Math.cos(e * f * 1.3) }
function finish(t) { CAM.updateProjectionMatrix(); S.userData.whiteFlash = seg(t, 9.5, 10.05) }
// deterministic bounce physics (fixed step)
function ball(y0, vy, t, g = 9.8, e = .45, floor = 0) { let y = y0, v = vy, s = 0; const dt = 1 / 240; while (s < t) { v -= g * dt; y += v * dt; if (y < floor) { y = floor; v = Math.abs(v) * e; if (v < .3) v = 0 } s += dt } return [y, v] }
// confetti / debris burst, analytic
function bursts(n, colors, size = .1) {
  const geo = new THREE.BoxGeometry(size, size * .25, size * .6), im = new THREE.InstancedMesh(geo, Mt(0xffffff, .5, 0, {}), n); im.castShadow = false; im.frustumCulled = false; const d = new THREE.Object3D();
  const D = []; for (let i = 0; i < n; i++) { D.push({ a: rnd() * 6.283, sp: .4 + rnd(), up: .5 + rnd(), sx: rnd() * 8, rx: rnd() * 9, ry: rnd() * 9, dr: .3 + rnd() * .7 }); im.setColorAt(i, new THREE.Color(colors[i % colors.length])) }
  im.visible = false; S.add(im);
  return { im, set(e, o, spd = 5, up = 6, g = 7, spread = 1) { im.visible = e > 0; if (e <= 0) return; for (let i = 0; i < n; i++) { const q = D[i]; const vx = Math.cos(q.a) * q.sp * spd * spread, vz = Math.sin(q.a) * q.sp * spd * spread, vy = q.up * up; const drag = 1 - Math.exp(-e * 1.4 * q.dr) ; let y = o[1] + vy * e - .5 * g * e * e * q.dr; const ee = e; let x = o[0] + vx * (1 - Math.exp(-ee * 1.6)) / 1.6, z = o[2] + vz * (1 - Math.exp(-ee * 1.6)) / 1.6; const fl = y < .03; if (fl) y = .03; d.position.set(x, y, z); d.rotation.set(fl ? 1.57 : q.rx + e * q.sx, q.ry + e * q.sx * .5, 0); d.updateMatrix(); im.setMatrixAt(i, d.matrix) } im.instanceMatrix.needsUpdate = true } };
}
function texPlane(w, h, draw, opts = {}) { const c = document.createElement('canvas'); c.width = opts.cw || 512; c.height = Math.round(c.width * h / w); const g = c.getContext('2d'); draw(g, c.width, c.height); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t }
function person(o = {}) { const m = humanMan(o); m.userData.JJ = m.userData.J; return m }
const rot = (j, x = 0, y = 0, z = 0) => j.rotation.set(x, y, z);
// walk cycle on top of update(): ph = phase, amp 0..1
function walkPose(m, ph, amp = 1) { const J = m.userData.J, s = Math.sin(ph) * .6 * amp, c = Math.cos(ph);
  rot(J.rHp, s, 0, -.03); rot(J.lHp, -s, 0, .03); rot(J.rKn, .1 + Math.max(0, -Math.cos(ph)) * .7 * amp); rot(J.lKn, .1 + Math.max(0, Math.cos(ph)) * .7 * amp); m.userData.J.hips.position.y = .98 - .02 * amp + Math.abs(Math.sin(ph)) * .03 * amp }
const sky = (p) => p;

T.v31 = (P) => {
  room({}); S.userData.bloom = { strength: .28, radius: .5, threshold: 1.0 }; S.userData.blurN = t => ((t > 8.5 && t < 9.5) ? 4 : 1);
  const ZMAN = -6, TIERS = 5, NZ = 30, Z0 = -24, DZ = 1.05, XS = 2.2, TH = 1.2;
  const glassM = Mt(0xbfe0ff, .1, 0, { transparent: true, opacity: .16, envMapIntensity: .8, depthWrite: false }), jamM = Mt(0xffffff, .25, 0, { emissive: 0x7a1010, emissiveIntensity: .6 }), lidM = Mt(0x9a7a30, .45, .4), labM = Mt(0xa8a292, .8);
  const N = 2 * TIERS * NZ; const mkI = (g, m, cast = true) => { const im = new THREE.InstancedMesh(g, m, N); im.castShadow = cast; im.frustumCulled = false; S.add(im); return im };
  const imGlass = mkI(new THREE.CylinderGeometry(.4, .4, .95, 28), glassM, false), imJam = mkI(new THREE.CylinderGeometry(.36, .36, .78, 24), jamM), imLid = mkI(new THREE.CylinderGeometry(.38, .38, .1, 24), lidM), imLab = mkI(new THREE.CylinderGeometry(.405, .405, .34, 24, 1, true), labM, false);
  const JC = [0xc4162a, 0xe2591a, 0x5a1f7a, 0x7a1a30, 0x3a7a2a, 0xe8a020]; const J = [];
  for (let s = 0; s < 2; s++) for (let k = 0; k < TIERS; k++) for (let i = 0; i < NZ; i++) { const idx = (s * TIERS + k) * NZ + i; const c = new THREE.Color(JC[(i * 3 + k * 5 + s) % JC.length]); imJam.setColorAt(idx, c); J.push({ side: s ? 1 : -1, k, z: Z0 + i * DZ, x: (s ? 1 : -1) * XS, y: .08 + k * TH + .475, spin: (rnd() - .5) * 6, vx: 1.8 + rnd() * 2.2 }) }
  for (const sx of [-1, 1]) { for (let k = 0; k <= TIERS; k++) mk(S, new THREE.BoxGeometry(1.2, .08, NZ * DZ + 2), Mt(0x4a5c86, .6), [sx * XS, k * TH + .04, Z0 + NZ * DZ / 2 - .5]); mk(S, new THREE.BoxGeometry(.12, TIERS * TH + .2, NZ * DZ + 2), Mt(0x2a3552, .5, .4), [sx * (XS + .62), TIERS * TH / 2, Z0 + NZ * DZ / 2 - .5]) }
  const d = new THREE.Object3D();
  const man = person({ skin: 0xb07a55, hair: 0x241a14, cloth: 0x3b7a6a, pants: 0x2a3b52, shoe: 0xe8e4da }); man.position.set(0, 0, ZMAN); S.add(man);
  const splash = bursts(120, JC, .22); const boom = new THREE.PointLight(0xff4a4a, 0, 30); S.add(boom);
  const cam = rig([[0, [.6, .5, 3.2], [0, 1.2, -9], 62], [1.8, [-.9, 1.1, -.5], [0, 1.45, ZMAN], 52], [3.6, [-1.5, 2.1, -2.6], [0, 1.5, ZMAN], 46], [5.4, [1.1, 1.5, -3.2], [0, 1.6, ZMAN], 40], [7.2, [.5, 1.55, -3.9], [0, 1.65, ZMAN], 34], [8.7, [.1, 1.5, -3.7], [0, 1.55, ZMAN], 36], [9.4, [-.2, 1.7, -3.2], [0, 1.2, ZMAN], 44], [10.2, [0, 2.2, -2.2], [0, .6, ZMAN], 50]]);
  const IMP = 8.6;
  return (u) => {
    const t = CURT; const tt = t - IMP;
    // man: indecisive head turns, hands out, shrug, brace
    man.rotation.y = 0; man.userData.update(t, 'stand'); const Jt = man.userData.J;
    if (tt < 0) {
      const sw = Math.sin(t * 1.7 + .5), ph = Math.floor(t / 1.2) % 2; rot(Jt.head, .02, sw * .7, 0); rot(Jt.spine, 0, sw * .2, 0);
      const reach = .5 + .5 * Math.sin(t * 1.7 + .5 - 1.2); rot(Jt.rSh, -.4 - .6 * Math.max(0, -sw), -.2, -.4 - .3 * Math.max(0, -sw)); rot(Jt.lSh, -.4 - .6 * Math.max(0, sw), .2, .4 + .3 * Math.max(0, sw)); rot(Jt.rEl, -.7); rot(Jt.lEl, -.7);
      if (t > 6.0) { const k = sm((t - 6) / .5); rot(Jt.rSh, -.5 * k, 0, -.9 * k); rot(Jt.lSh, -.5 * k, 0, .9 * k); rot(Jt.rEl, -1 * k); rot(Jt.lEl, -1 * k) }
    } else { man.userData.update(t, 'brace'); man.position.z = ZMAN - .25 * (1 - Math.exp(-tt * 9)); rot(Jt.head, .3, 0, 0) }
    // jars
    let n = 0;
    J.forEach((j, idx) => {
      let x = j.x, y = j.y, z = j.z, rz = 0, ry = 0, rx = 0; const dist = Math.abs(j.z - ZMAN); const ts = IMP + dist * .028 + (TIERS - j.k) * .035 + (j.z > ZMAN ? 0 : .04);
      if (t > ts && dist < 11) { const e = t - ts; const [yy] = ball(j.y, -.5 - e * 0, e, 9.8, .3, .475); x = j.x - j.side * Math.min(e * j.vx, j.vx * .9 + e * .3) * 1; y = yy; z = j.z + Math.sin(idx) * .3 * e; rz = -j.side * Math.min(e * 2.6, 1.6) + j.spin * Math.min(e, .4) * .3; rx = j.spin * e * .3 }
      d.position.set(x, y, z); d.rotation.set(rx, ry, rz); d.updateMatrix(); const mt = d.matrix; imGlass.setMatrixAt(idx, mt); imJam.setMatrixAt(idx, mt);
      const mt2 = new THREE.Matrix4().multiplyMatrices(mt, new THREE.Matrix4().makeTranslation(0, .5, 0));
      imLid.setMatrixAt(idx, mt2); imLab.setMatrixAt(idx, mt);
    });
    [imGlass, imJam, imLid, imLab].forEach(m => { m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true });
    splash.set(tt + .1 > .1 && tt > .35 ? tt - .35 : 0, [0, .1, ZMAN + .3], 5.5, 6, 9, 1); boom.position.set(0, 2, ZMAN + 1); boom.intensity = tt > .35 ? 120 * Math.exp(-(tt - .35) * 3) : 0;
    cam(t); shakeAt(t, IMP + .1, .06, 2.5, 60); shakeAt(t, IMP + .35, .16, 4, 80); finish(t);
  };
};

})();
