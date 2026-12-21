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

T.v35 = (P) => {
  const lt = room({ key: 1.7 }); lt.rim.intensity = 1.2; S.userData.blurN = t => ((t > 8.6 && t < 9.6) ? 4 : 1); S.userData.bloom = { strength: .22, radius: .5, threshold: 1.05 };
  const DZ = -6, IMP = 8.8, MZ = -4.2;
  const steel = Mt(0x4e5c72, .95, .05), dark = Mt(0x252c3a, .5, .6), brass = Mt(0xc89a30, .55, .5), cyan = Mt(0x66e8ff, .2, .3, { emissive: 0x2ab8d8, emissiveIntensity: 1.2 });
  // light behind the door
  const lightPlane = mk(S, new THREE.PlaneGeometry(9, 9), new THREE.MeshBasicMaterial({ color: 0xffffff }), [0, 3.3, DZ - 3.2]); lightPlane.castShadow = false; lightPlane.receiveShadow = false;
  const rays = []; for (let i = 0; i < 9; i++) { const s = glow(0xfff4d8, 6, 0); s.position.set((i - 4) * .5, 3.2 + Math.sin(i) * .6, DZ - .4 + i * .02); S.add(s); rays.push(s) }
  const pl = new THREE.PointLight(0xfff0d0, 0, 40); pl.position.set(0, 3, DZ - 1.0); S.add(pl);
  // frame + door (hinged left)
  for (const [x, y, w, h] of [[-2.9, 3.4, .5, 7], [2.9, 3.4, .5, 7], [0, 6.85, 6.3, .5]]) mk(S, new THREE.BoxGeometry(w, h, .7), dark, [x, y, DZ - .05]);
  const hinge = grp(S, [-2.6, 0, DZ]); const door = grp(hinge, [2.6, 0, 0]);
  mk(door, new THREE.BoxGeometry(5.2, 6.6, .25), steel, [0, 3.3, 0]);
  for (let i = 0; i < 2; i++) for (let j = 0; j < 3; j++) mk(door, new THREE.BoxGeometry(2.1, 1.8, .1), Mt(0x3a4658, .9, .1), [(i - .5) * 2.4, 1.2 + j * 2.15, .15]);
  for (let i = 0; i < 18; i++) { const a = i / 18; mk(door, new THREE.SphereGeometry(.07, 10, 8), brass, [-2.4 + (i % 9) * .6, i < 9 ? .25 : 6.35, .16]) }
  for (let k = 0; k < 4; k++) mk(door, new THREE.BoxGeometry(.5, .9, .3), dark, [-2.55, .8 + k * 1.8, .1]);
  const hasp = mk(door, new THREE.BoxGeometry(.7, 1.5, .12), dark, [0, 1.95, .18]);
  const lockG = grp(door, [0, 1.55, .5]); mk(lockG, new THREE.BoxGeometry(1.5, 1.25, .55), brass, [0, 0, 0]); mk(lockG, new THREE.BoxGeometry(1.2, .9, .05), Mt(0xa8801f, .45, .7), [0, 0, .29]);
  const shackle = mk(lockG, new THREE.TorusGeometry(.5, .11, 14, 36, Math.PI), Mt(0xc8ccd8, .2, 1), [0, .62, 0]); shackle.castShadow = true;
  mk(lockG, new THREE.CylinderGeometry(.11, .11, .06, 20), Mt(0x050505, .5), [0, -.15, .31], [Math.PI / 2, 0, 0]); mk(lockG, new THREE.BoxGeometry(.07, .26, .06), Mt(0x050505, .5), [0, -.32, .31]);
  // keys
  const mkKey = (col, odd) => { const g = grp(null); const m = col; if (odd) { for (let i = 0; i < 5; i++) { const a = i / 5 * 6.283; mk(g, new THREE.SphereGeometry(.15, 14, 10), m, [Math.cos(a) * .26, Math.sin(a) * .26, 0]) } mk(g, new THREE.TorusGeometry(.26, .05, 10, 30), m) } else mk(g, new THREE.TorusGeometry(.2, .065, 12, 28), m); mk(g, new THREE.CylinderGeometry(.055, .055, .95, 12), m, [0, -.7, 0]); mk(g, new THREE.BoxGeometry(.28, .12, .07), m, [.14, -1.08, 0]); mk(g, new THREE.BoxGeometry(.2, .1, .07), m, [.1, -.9, 0]); if (!odd) mk(g, new THREE.BoxGeometry(.18, .09, .07), m, [.09, -1.22, 0]); return g };
  const guy = person({ skin: 0xc58c63, hair: 0x2a1a10, cloth: 0xb0482e, pants: 0x2a3040, shoe: 0x20201e }); guy.position.set(.15, 0, MZ); guy.rotation.y = Math.PI; S.add(guy);
  const NA = 8, TA = Array.from({ length: NA }, (_, n) => .45 + n * .95); TA.push(8.0);
  const keys = TA.map((t0, n) => { const k = mkKey(n === NA ? cyan : brass, n === NA); S.add(k); k.visible = false; k.scale.setScalar(.95); return { k, t0, lx: (rnd() - .5) * 3.2, lz: MZ + 1.0 + rnd() * 3.2, spin: (rnd() - .5) * 4, ry: rnd() * 6 } });
  // key ring in left hand
  const ring = grp(null); mk(ring, new THREE.TorusGeometry(.32, .03, 10, 30), Mt(0xc8ccd8, .2, 1), [0, 0, 0]); const rk = []; for (let i = 0; i < 6; i++) { const kg = mkKey(i === 5 ? cyan : brass, i === 5); kg.scale.setScalar(.5); const a = (i - 2.5) * .35; const holder = grp(ring, [Math.sin(a) * .3, -Math.cos(a) * .3 + .0, 0]); holder.add(kg); holder.rotation.z = a * .0; kg.position.y = -.0; rk.push(holder) } guy.userData.J.lWr.add(ring); ring.position.set(0, -.15, .05);
  const burst = bursts(200, [0xffffff, 0xfff0b0, 0x9ee8ff], .14); const ringFx = mk(S, new THREE.RingGeometry(.9, 1, 64), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, side: THREE.DoubleSide }), [0, 1.6, DZ + .4]); ringFx.castShadow = false;
  const cam = rig([[0, [3.4, .7, .6], [0, 1.4, -5.5], 56], [1.8, [1.8, 1.5, -.8], [0, 1.45, -5], 46], [3.6, [-2.5, 1.7, -1.4], [0, 1.5, -5.4], 44], [5.4, [-2.7, 1.4, -3.4], [.1, 1.5, -5.3], 38], [7.0, [2.3, 1.5, -3.2], [0, 1.55, -5.3], 34], [8.4, [.9, 1.55, -2.7], [0, 1.55, -5.6], 31], [9.2, [.4, 1.6, -2.1], [0, 1.6, -7], 44], [10.1, [.3, 1.6, -.8], [0, 1.6, -8], 52]]);
  const out = (e, t0, a, b) => seg(e, t0, a) * (1 - seg(e, a, b));
  return (u) => {
    const t = CURT, tt = t - IMP;
    // active attempt
    let act = -1, e = 0; for (let n = 0; n < TA.length; n++) { const ee = t - TA[n], dur = n === NA ? .9 : .92; if (ee >= 0 && ee < dur + (n === NA ? 9 : 0)) { act = n; e = ee } } 
    let reach = 0, twist = 0, toss = 0; if (act >= 0) { const dur = act === NA ? .8 : .9; reach = act === NA ? sm(e / .35) : Math.min(sm(e / .28), 1 - sm((e - .6) / .3)); twist = sm((e - .3) / .15) * (1 - sm((e - .5) / .12)); if (act === NA) { reach = sm(e / .35); twist = sm((e - .35) / .4) } toss = act === NA ? 0 : sm((e - .6) / .3) }
    guy.userData.update(t, 'stand'); const J = guy.userData.J;
    rot(J.rSh, -.6 - 1.0 * reach, -.1, -.1); rot(J.rEl, -1.0 + .85 * reach); rot(J.rWr, 0, 0, twist * 1.0 * (act === NA ? 1.5 : 1)); rot(J.spine, .06 * reach + (tt > 0 ? 0 : 0), .0, 0); rot(J.head, .05, .1 * Math.sin(t * 1.1), 0); rot(J.lSh, -.15, 0, .2); rot(J.lEl, -.5); rot(J.rHp, -.05 * reach); guy.position.z = MZ - .3 * reach * (act === NA ? 1 : .6);
    if (tt > 0) { rot(J.rSh, -1.7, 0, -.1); rot(J.rEl, -.2); const f = 1 - Math.exp(-tt * 5); guy.position.z = MZ - .3 + .15 * f; rot(J.lSh, -1.0 * f, 0, .8 * f); rot(J.head, -.2 * f, 0, 0) }
    ring.rotation.z = .25 * Math.sin(t * 4.0); ring.rotation.x = .2 * Math.sin(t * 3.1 + 1); rk.forEach((h, i) => { h.rotation.z = .15 * Math.sin(t * 5 + i * 1.3) });
    guy.updateMatrixWorld(true);
    keys.forEach((K, n) => { const k = K.k; const ee = t - K.t0; if (n === NA) { k.visible = ee > 0; if (ee <= 0) return; if (k.parent !== J.rWr) { J.rWr.add(k); k.position.set(0, -.08, .02); k.rotation.set(0, 0, 0); k.scale.setScalar(.95) } return }
      if (ee < 0) { k.visible = false; return } k.visible = true;
      if (ee < .76) { if (k.parent !== J.rWr) { J.rWr.add(k); k.position.set(0, -.08, .02); k.rotation.set(0, 0, 0) } }
      else { if (k.parent !== S) S.add(k); const f = ee - .76; const x0 = .4, z0 = MZ + .1, T = .55; const k1 = Math.min(1, f / T); const [yy] = ball(1.1, 2.5, f, 14, .35, .1); k.position.set(lerp(x0, K.lx, Math.min(1, f / .9)), yy, lerp(z0, K.lz, Math.min(1, f / .9))); k.rotation.set(Math.PI / 2 * Math.min(1, f * 3) + K.spin * f * .3 * (1 - k1), K.ry, K.spin * Math.min(f, .6)) } });
    // padlock
    const sh = keys.reduce((a, K, n) => n < NA ? a + (t > K.t0 + .45 && t < K.t0 + .45 + .5 ? Math.exp(-(t - K.t0 - .45) * 7) * Math.sin((t - K.t0) * 80) * .12 : 0) : a, 0); lockG.rotation.z = sh * 1.0; lockG.rotation.x = 0;
    const op = seg(tt, 0, .35); shackle.position.y = .62 + .35 * op; shackle.rotation.z = -op * 1.1; lockG.position.y = 1.55 - (tt > .1 ? Math.min(2.5, (tt - .1) * (tt - .1) * 12) : 0); lockG.rotation.x = tt > .2 ? (tt - .2) * 2 : lockG.rotation.x; if (tt > .1) lockG.position.z = .5 + (tt - .1) * 3;
    hinge.rotation.y = tt > .08 ? Math.min(2.0, Math.pow((tt - .08) * 2.6, 2) * 1.6) : 0;
    // light
    const L = tt > 0 ? Math.min(1, tt * 4) : 0; pl.intensity = 260 * L; rays.forEach((s, i) => { s.material.opacity = L * .9; s.scale.set(7 + i, 7 + i, 1) }); ringFx.material.opacity = tt > 0 ? .8 * (1 - seg(tt, 0, .6)) : 0; ringFx.scale.setScalar(.5 + (tt > 0 ? tt * 12 : 0));
    burst.set(tt > .3 ? tt - .3 : 0, [0, 1.8, DZ + .6], 4, 7, 8, 1);
    cam(t); keys.forEach((K, n) => shakeAt(t, K.t0 + .45, .02, 12, 90)); shakeAt(t, IMP, .12, 3.5, 80); finish(t);
  };
};

})();
