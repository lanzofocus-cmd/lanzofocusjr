// ---- shared helpers (inlined per stunt file; all scoped inside the IIFE) ----
(() => {
ENVS.undefined = ENVS.hall;   // custom templates have no env entry in scenes2's lookup table
const V3 = THREE.Vector3;
const sstep = (a, b, x) => { x = cl((x - a) / (b - a)); return x * x * (3 - 2 * x) };
const roomSetup = (o = {}) => {
  S.background = new THREE.Color(o.bg ?? 0x0d3fa8); S.fog = null; S.environmentIntensity = .55; R.toneMappingExposure = 1.0;
  gridRoom();
  const key = new THREE.DirectionalLight(0xffffff, 2.6); key.position.set(4, 12, 9); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  const sc = key.shadow.camera; sc.left = -10; sc.right = 10; sc.top = 10; sc.bottom = -24; sc.far = 50; key.target.position.set(0, 0, -6); S.add(key, key.target);
  S.add(new THREE.HemisphereLight(0xcfe4ff, 0x1c3a8a, .9));
  const rim = new THREE.DirectionalLight(0x7fd2ff, 2.2); rim.position.set(-6, 6, -10); S.add(rim);
  const rim2 = new THREE.DirectionalLight(0xffd0a0, 1.2); rim2.position.set(8, 4, 6); S.add(rim2);
  S.userData.bloom = { strength: .42, radius: .65, threshold: .86 };
  { const n = 220, pp = new Float32Array(n * 3); for (let i = 0; i < n; i++) { pp[i * 3] = (rnd() - .5) * 20; pp[i * 3 + 1] = rnd() * 12; pp[i * 3 + 2] = -24 + rnd() * 30 }
    const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pp, 3)); S.add(new THREE.Points(pg, new THREE.PointsMaterial({ color: 0xcfe4ff, size: .05, transparent: true, opacity: .5, depthWrite: false }))); }
  return key;
};
// camera keyframes [t, px,py,pz, lx,ly,lz, fov] -> smooth Catmull-Rom hermite
const camKeys = (K, t) => {
  const n = K.length; if (t <= K[0][0]) return K[0].slice(1); if (t >= K[n - 1][0]) return K[n - 1].slice(1);
  let i = 0; while (i < n - 2 && t > K[i + 1][0]) i++;
  const a = K[i], b = K[i + 1], p0 = K[Math.max(0, i - 1)], p3 = K[Math.min(n - 1, i + 2)], h = b[0] - a[0], s = (t - a[0]) / h, s2 = s * s, s3 = s2 * s;
  const out = []; for (let c = 1; c < 8; c++) {
    const m1 = (b[c] - p0[c]) / (b[0] - p0[0] || 1) * h * (i === 0 ? .5 : 1), m2 = (p3[c] - a[c]) / (p3[0] - a[0] || 1) * h * (i + 2 >= n ? .5 : 1);
    out.push((2 * s3 - 3 * s2 + 1) * a[c] + (s3 - 2 * s2 + s) * m1 + (-2 * s3 + 3 * s2) * b[c] + (s3 - s2) * m2);
  } return out;
};
const camApply = (K, t, shake = 0) => {
  const c = camKeys(K, t); CAM.fov = c[6]; CAM.position.set(c[0] + shake * Math.sin(t * 131), c[1] + shake * .8 * Math.sin(t * 97 + 1), c[2]); CAM.lookAt(c[3], c[4], c[5]); CAM.updateProjectionMatrix();
};
// physical burst of small solids (confetti/cubes/paper), stepped analytically each frame
const Burst = (n, mk, o = {}) => {
  const it = []; for (let i = 0; i < n; i++) { const m = mk(i); m.castShadow = true; m.visible = false; S.add(m); it.push({ m, a: rnd() * 6.283, el: (o.up ?? .6) + rnd() * (o.spread ?? .6), sp: (o.sp ?? 5) * (.4 + rnd() * .9), r: [rnd() * 6, rnd() * 6, rnd() * 6], w: [(rnd() - .5) * 14, (rnd() - .5) * 14, (rnd() - .5) * 14] }) }
  const g = o.g ?? 9.8, bounce = o.bounce ?? .4, drag = o.drag ?? 0;
  return (e, org) => {
    it.forEach(q => { q.m.visible = e > 0; if (e <= 0) return; let x = org.x, y = org.y, z = org.z; let vx = Math.cos(q.a) * Math.cos(q.el) * q.sp * (o.dirx ?? 1), vy = Math.sin(q.el) * q.sp, vz = Math.sin(q.a) * Math.cos(q.el) * q.sp * (o.dirz ?? 1);
      const dt = 1 / 60; let rest = false; for (let s = 0; s < Math.min(e, 6) / dt; s++) { if (rest) break; vy -= g * dt; vx *= 1 - drag * dt; vz *= 1 - drag * dt; vy *= 1 - drag * dt * .5; x += vx * dt; y += vy * dt; z += vz * dt; const fl = o.floor ?? .06; if (y < fl) { y = fl; vy = Math.abs(vy) * bounce; vx *= .7; vz *= .7; if (vy < .4) { vy = 0; vx *= .9; vz *= .9 } } }
      q.m.position.set(x, y, z); q.m.rotation.set(q.r[0] + q.w[0] * Math.min(e, 2), q.r[1] + q.w[1] * Math.min(e, 2), q.r[2] + q.w[2] * Math.min(e, 2)); });
  };
};
const J = f => f.userData.J;
const rot = (j, x = 0, y = 0, z = 0) => j.rotation.set(x, y, z);
// running / walking cycle on a human (call AFTER f.userData.update); ph = phase (rad), amp 0..1, lean
const gait = (f, ph, amp = 1, lean = .2, arm = 1) => {
  const j = J(f); for (const [s, hp, kn, sh, el, an] of [[0, j.rHp, j.rKn, j.rSh, j.rEl, j.rAn], [1, j.lHp, j.lKn, j.lSh, j.lEl, j.lAn]]) {
    const p = ph + s * Math.PI; const sn = Math.sin(p), cs = Math.cos(p);
    rot(hp, -.95 * amp * sn, 0, s ? .03 : -.03); rot(kn, .12 + amp * (.2 + 1.25 * Math.max(0, cs * (sn > -.2 ? 1 : .2) + .1)) * (1), 0, 0); rot(an, -.1 + .3 * amp * sn);
    rot(sh, 1.0 * amp * sn * arm, 0, (s ? -.1 : .1)); rot(el, -.5 - 1.15 * amp * arm);
  }
  rot(j.spine, lean); rot(j.neck, -lean * .5); j.hips.position.y = .98 - .03 * amp + .05 * amp * Math.abs(Math.cos(ph)); j.hips.rotation.y = .12 * amp * Math.sin(ph); j.chest.rotation.y = -.15 * amp * Math.sin(ph);
};
const whiteOut = t => { S.userData.whiteFlash = Math.max(S.userData.whiteFlash || 0, seg(t, 9.55, 10.08)) };
const emis = (c, e = 1, r = .4) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: .05, emissive: c, emissiveIntensity: e });
const mesh = (g, m, x = 0, y = 0, z = 0, sh = true) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = sh; o.receiveShadow = true; return o };
T.v24 = (P) => {
  const key = roomSetup();
  S.userData.blurN = t => (t > 5.5 && t < 9.4) ? 4 : 1;
  // precompute man's z + gait phase
  const N = 1300, ZT = new Float32Array(N + 1), PT = new Float32Array(N + 1); { let z = 0, ph = 0; for (let i = 0; i <= N; i++) { const t = i / 120; ZT[i] = z; PT[i] = ph;
    let v; if (t < 3) v = .5 * (.6 + .4 * Math.sin(t * 3.2)); else if (t < 4.5) v = 0; else if (t < 8.8) v = 1.0 + 5.6 * Math.pow((t - 4.5) / 4.3, 2); else v = 6.6 * Math.exp(-(t - 8.8) * 4.5);
    const w = t < 3 ? 3.2 : (t < 4.5 ? 0 : 6 + v * 1.9); z -= v / 120; ph += w / 120 } }
  const zAt = t => { const x = cl(t * 120, 0, N - 1), i = Math.floor(x); return lerp(ZT[i], ZT[i + 1], x - i) }, pAt = t => { const x = cl(t * 120, 0, N - 1), i = Math.floor(x); return lerp(PT[i], PT[i + 1], x - i) };
  const ZF = zAt(8.8) - .1;
  // track
  const lane = mesh(new THREE.PlaneGeometry(4.2, 40), new THREE.MeshStandardMaterial({ color: 0x1a2a4a, roughness: .85, metalness: 0 }), 0, .02, -10, false); lane.rotation.x = -Math.PI / 2; lane.receiveShadow = true; S.add(lane);
  for (const x of [-2.1, -.7, .7, 2.1]) { const l = mesh(new THREE.PlaneGeometry(.07, 40), new THREE.MeshBasicMaterial({ color: 0xffffff }), x, .03, -10, false); l.rotation.x = -Math.PI / 2; S.add(l) }
  for (let i = 0; i < 18; i++) { const m = mesh(new THREE.PlaneGeometry(4, .4), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: .25 }), 0, .03, 6 - i * 2.2, false); m.rotation.x = -Math.PI / 2; S.add(m) }
  // finish arch
  const arch = new THREE.Group(); arch.position.set(0, 0, ZF - .1); S.add(arch);
  const pm = new THREE.MeshStandardMaterial({ color: 0xb8bfd0, roughness: .35, metalness: .3, emissive: 0xffffff });
  for (const x of [-1.95, 1.95]) arch.add(mesh(new THREE.BoxGeometry(.4, 3.6, .4), pm, x, 1.8, 0));
  const ck = document.createElement('canvas'); ck.width = 512; ck.height = 128; { const g = ck.getContext('2d'); for (let i = 0; i < 16; i++) for (let j = 0; j < 4; j++) { g.fillStyle = (i + j) % 2 ? '#111' : '#fff'; g.fillRect(i * 32, j * 32, 32, 32) } }
  const ct = new THREE.CanvasTexture(ck); const beam = mesh(new THREE.BoxGeometry(4.3, .8, .5), new THREE.MeshStandardMaterial({ map: ct, roughness: .4, emissive: 0xffffff, emissiveMap: ct, emissiveIntensity: .0 }), 0, 3.8, 0); arch.add(beam);
  const lab = label('FINISH', '#ffffff', 80); lab.visible = true; lab.scale.set(3.4, .85, 1); lab.position.set(0, 4.6, .3); arch.add(lab);
  const hal = glow(0xffe9a0, 14, 0); hal.position.set(0, 3, .8); arch.add(hal);
  const spot = new THREE.PointLight(0xffe0a0, 0, 30); spot.position.set(0, 4.5, 1.5); arch.add(spot);
  // tape
  const tapeM = new THREE.MeshStandardMaterial({ color: 0xff3a3a, roughness: .5, emissive: 0x551010 });
  const tapeL = new THREE.Group(), tapeR = new THREE.Group(); tapeL.position.set(-1.8, 1.35, ZF); tapeR.position.set(1.8, 1.35, ZF); S.add(tapeL, tapeR);
  tapeL.add(mesh(new THREE.BoxGeometry(1.8, .09, .015), tapeM, .9, 0, 0, false)); tapeR.add(mesh(new THREE.BoxGeometry(1.8, .09, .015), tapeM, -.9, 0, 0, false));
  const cols = [0xff3a5a, 0xffd23a, 0x3affb0, 0x4a9aff, 0xffffff, 0xff8a2a];
  const conf = Burst(110, i => mesh(new THREE.BoxGeometry(.12, .02, .07), emis(cols[i % 6], .5, .6), 0, 0, 0, false), { sp: 9, up: .7, spread: .6, g: 6, drag: 1.2, bounce: .2 });
  const f = humanMan({ skin: 0xb77a55, hair: 0x15100c, cloth: 0xe8e8ea, pants: 0x1c2a4a, shoe: 0xff5a3a, stubble: true }); S.add(f); f.rotation.y = Math.PI;
  const glowM = glow(0xfff0c0, 6, 0); S.add(glowM);
  const CK = [ // relative to man z: [t, dx,dy,dz, lx,ly,lz, fov]
    [0, -1.1, 1.25, -2.7, 0, 1.15, 0, 44], [1.6, -1.7, 1.15, -2.3, 0, 1.1, 0, 44], [3.0, -2.7, 1.0, -.4, 0, 1.0, 0, 42], [4.4, -1.7, 1.45, 3.0, 0, 1.45, -1.2, 46],
    [5.6, -1.9, 1.3, 2.6, 0, 1.3, -1.5, 48], [6.6, -3.0, 1.25, .5, 0, 1.2, -.5, 50], [8.0, -3.4, 1.3, -2.6, 0, 1.2, 0, 52], [10.2, -3.4, 1.3, -2.6, 0, 1.2, 0, 52]];
  return u => {
    const t = CURT, mz = zAt(t); const sprint = sstep(4.5, 6.5, t), tired = 1 - sstep(3.9, 4.6, t);
    f.position.set(0, 0, mz); f.userData.update(t, 'stand');
    const j = J(f), ph = pAt(t);
    if (t < 3) { gait(f, ph, .28, .38, .35); rot(j.neck, .55 - .2 * Math.sin(t * 1.4)); rot(j.rSh, .1, 0, .12); rot(j.lSh, .1, 0, -.12); rot(j.rEl, -.2); rot(j.lEl, -.2); j.chest.rotation.z = .08 * Math.sin(ph) }
    else if (t < 4.5) { const k = sstep(3, 3.5, t);
      const pant = .06 * Math.sin(t * 9); rot(j.neck, .3 * tired - .6 * sstep(3.9, 4.3, t)); rot(j.rHp, -.5 * k, 0, -.04); rot(j.lHp, -.5 * k, 0, .04); rot(j.rKn, .5 * k); rot(j.lKn, .5 * k); rot(j.rSh, -.1 * k, 0, .1); rot(j.lSh, -.1 * k, 0, -.1); rot(j.rEl, -.2); rot(j.lEl, -.2); j.hips.position.y = .98 - .12 * k; const lift = sstep(3.9, 4.5, t); rot(j.spine, lerp(.95 * k + pant, .3, lift)) }
    else { gait(f, ph, .6 + .45 * sprint, .12 + .22 * sprint, .6 + .5 * sprint); rot(j.neck, -.08 - .1 * sprint) }
    if (t > 8.8) { const e = t - 8.8; const arms = sstep(.15, .6, e); gait(f, ph, Math.max(0, .6 * (1 - arms)) + .1, .05, 0); rot(j.rSh, -2.4 * arms, 0, -.75 * arms); rot(j.lSh, -2.4 * arms, 0, .75 * arms); rot(j.rEl, -.3); rot(j.lEl, -.3); rot(j.neck, -.2 * arms) }
    const on = sstep(3.9, 4.4, t); beam.material.emissiveIntensity = .5 * on; hal.material.opacity = .35 * on * (1 - sstep(9, 9.5, t)); spot.intensity = 40 * on; lab.userData.set('FINISH', on); lab.visible = on > 0; pm.emissive.setScalar(.04 + .16 * on);
    const e = t - 8.82, br = e > 0; tapeL.rotation.set(0, 0, 0); tapeR.rotation.set(0, 0, 0);
    if (br) { tapeL.position.set(-1.8 - e * 1.5, 1.35 - e * e * 4, ZF - e * 3.5); tapeL.rotation.set(e * 3, e * 5, e * 6); tapeR.position.set(1.8 + e * 1.5, 1.35 - e * e * 4, ZF - e * 3.5); tapeR.rotation.set(e * 4, -e * 5, -e * 5) } else { tapeL.position.set(-1.8, 1.35, ZF); tapeR.position.set(1.8, 1.35, ZF) }
    tapeL.position.y = Math.max(tapeL.position.y, .05); tapeR.position.y = Math.max(tapeR.position.y, .05);
    conf(e, new THREE.Vector3(0, 3.5, ZF - .3)); glowM.position.set(0, 1.5, ZF + .2); glowM.material.opacity = e > 0 ? Math.max(0, .8 - e * 2) : 0; glowM.visible = e > 0;
    const c = camKeys(CK, t), w = sstep(6.4, 7.9, t);
    const wx = 1.5, wy = 1.5, wz = ZF - 5.0 - 1.2 * sstep(8.8, 10.2, t);
    CAM.fov = lerp(c[6], 46, w); CAM.position.set(lerp(c[0], wx, w), lerp(c[1], wy, w), lerp(c[2] + mz, wz, w)); CAM.lookAt(lerp(c[3], 0, w), lerp(c[4], 1.7 + .3 * sstep(8.8, 9.4, t), w), lerp(c[5] + mz, mz, w)); CAM.updateProjectionMatrix();
    if (t > 8.8) CAM.position.x += .15 * Math.exp(-(t - 8.8) * 3) * Math.sin(t * 90);
    whiteOut(t); if (t > 8.8 && t < 8.9) S.userData.whiteFlash = Math.max(S.userData.whiteFlash, .35);
  };
};
})();
