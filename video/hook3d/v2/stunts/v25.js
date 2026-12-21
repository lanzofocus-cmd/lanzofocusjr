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
T.v25 = (P) => {
  const key = roomSetup(); key.intensity = 2.3;
  S.userData.blurN = t => (t > 8.5 && t < 9.4) ? 4 : 1;
  const f = humanMan({ skin: 0xd9a47c, hair: 0x2a1c12, cloth: 0xc2433a, pants: 0x2b3446, shoe: 0xf0f0f0, stubble: true }); f.rotation.y = Math.PI; f.position.set(0, 0, 0); S.add(f);
  const wood = new THREE.MeshStandardMaterial({ color: 0x9a6a3e, roughness: .55 }), dark = new THREE.MeshStandardMaterial({ color: 0x2a2f3c, roughness: .4, metalness: .6 });
  // chair (man faces -z, so the chair back is at +z)
  const chair = new THREE.Group(); S.add(chair);
  chair.add(mesh(new THREE.BoxGeometry(.62, .07, .6), wood, 0, .5, .0)); chair.add(mesh(new THREE.BoxGeometry(.62, .75, .06), wood, 0, .93, .3));
  for (const x of [-.26, .26]) for (const z of [-.24, .24]) chair.add(mesh(new THREE.BoxGeometry(.06, .5, .06), wood, x, .25, z));
  // table + giant laptop
  const table = new THREE.Group(); table.position.set(0, 0, -1.05); S.add(table);
  table.add(mesh(new THREE.BoxGeometry(2.4, .08, 1.1), wood, 0, .78, 0)); for (const x of [-1.1, 1.1]) for (const z of [-.45, .45]) table.add(mesh(new THREE.BoxGeometry(.08, .78, .08), wood, x, .39, z));
  const lap = new THREE.Group(); lap.position.set(0, .82, -.05); lap.scale.setScalar(1.35); table.add(lap);
  lap.add(mesh(new THREE.BoxGeometry(.62, .03, .42), dark, 0, .015, 0));
  { const kc = document.createElement('canvas'); kc.width = 256; kc.height = 128; const g = kc.getContext('2d'); g.fillStyle = '#15171f'; g.fillRect(0, 0, 256, 128); g.fillStyle = '#3a3f50'; for (let r = 0; r < 5; r++) for (let c = 0; c < 14; c++) g.fillRect(8 + c * 17.5, 8 + r * 22, 14, 18); const kt = new THREE.CanvasTexture(kc); const kb = new THREE.Mesh(new THREE.PlaneGeometry(.56, .3), new THREE.MeshBasicMaterial({ map: kt })); kb.rotation.x = -Math.PI / 2; kb.position.set(0, .032, .03); lap.add(kb) }
  const hinge = new THREE.Group(); hinge.position.set(0, .03, -.2); hinge.rotation.x = -.3; lap.add(hinge);   // screen leaning back, facing +z
  hinge.add(mesh(new THREE.BoxGeometry(.62, .42, .02), dark, 0, .21, -.011)); const sc = document.createElement('canvas'); sc.width = 512; sc.height = 340; const st = new THREE.CanvasTexture(sc); st.colorSpace = THREE.SRGBColorSpace;
  const scr = new THREE.Mesh(new THREE.PlaneGeometry(.58, .385), new THREE.MeshBasicMaterial({ map: st, toneMapped: false })); scr.position.set(0, .21, .002); hinge.add(scr);
  const scrGlow = glow(0x9fd0ff, 2.2, .35); scrGlow.position.set(0, .8, .0); hinge.add(scrGlow);
  const drawScr = (p, done) => { const g = sc.getContext('2d'); g.fillStyle = '#10182e'; g.fillRect(0, 0, 512, 340); g.fillStyle = '#1d2b52'; g.fillRect(0, 0, 512, 44); g.fillStyle = '#fff'; g.font = 'bold 26px Arial'; g.textAlign = 'left'; g.fillText('essay_final.doc', 18, 31);
    g.fillStyle = '#e8ecf8'; for (let i = 0; i < 9; i++) { const w = (i === 8 ? .45 : .6 + ((i * 37) % 30) / 100) * 440 * cl(p * 11 - i * .9, 0, 1); g.fillRect(36, 70 + i * 24, w, 10) }
    g.fillStyle = '#2a3a6a'; g.fillRect(36, 300, 440, 18); g.fillStyle = done ? '#3dff8a' : '#4aa8ff'; g.fillRect(36, 300, 440 * p, 18); g.fillStyle = '#fff'; g.font = 'bold 22px Arial'; g.textAlign = 'right'; g.fillText(done ? 'SUBMITTED!' : Math.floor(p * 100) + '%', 476, 292); st.needsUpdate = true };
  // giant clock + calendar page on the wall
  const clock = new THREE.Group(); clock.position.set(3.6, 4.6, -5.5); S.add(clock);
  clock.add(mesh(new THREE.CylinderGeometry(2.1, 2.1, .3, 64), new THREE.MeshStandardMaterial({ color: 0xf2f2f2, roughness: .35 }), 0, 0, 0)).children[0].rotation.x = Math.PI / 2;
  { const rim = mesh(new THREE.TorusGeometry(2.1, .14, 16, 64), new THREE.MeshStandardMaterial({ color: 0xc23a2f, roughness: .3, metalness: .4 }), 0, 0, .1); clock.add(rim); for (let i = 0; i < 12; i++) { const a = i / 12 * 6.283; const tk = mesh(new THREE.BoxGeometry(.12, .4, .05), new THREE.MeshBasicMaterial({ color: 0x222222 }), Math.sin(a) * 1.7, Math.cos(a) * 1.7, .18, false); tk.rotation.z = -a; clock.add(tk) } }
  const hH = new THREE.Group(), hM = new THREE.Group(); hH.position.z = hM.position.z = .22; clock.add(hH, hM);
  hH.add(mesh(new THREE.BoxGeometry(.16, 1.0, .06), new THREE.MeshBasicMaterial({ color: 0x111111 }), 0, .5, 0, false)); hM.add(mesh(new THREE.BoxGeometry(.1, 1.6, .05), new THREE.MeshBasicMaterial({ color: 0x111111 }), 0, .8, 0, false));
  // rope coils around chest + chair back
  const ropeM = new THREE.MeshStandardMaterial({ color: 0xc9a56a, roughness: .9 }); const coils = [];
  for (let i = 0; i < 7; i++) { const g = new THREE.TorusGeometry(1, .035, 8, 40); const c = mesh(g, ropeM, 0, 0, 0); c.rotation.x = Math.PI / 2; c.castShadow = true; S.add(c); coils.push(c) }
  const knot = mesh(new THREE.SphereGeometry(.07, 10, 8), ropeM, 0, 1.05, .3); S.add(knot); const tail = new THREE.Object3D();
  const papers = Burst(80, i => mesh(new THREE.PlaneGeometry(.35, .46), new THREE.MeshStandardMaterial({ color: 0xfafafa, roughness: .8, side: THREE.DoubleSide, emissive: 0x333333 }), 0, 0, 0, false), { sp: 9, up: .75, spread: .6, g: 4, drag: 1.8, bounce: .1 });
  const chk = label('DONE', '#3dff8a', 150); chk.scale.set(3.2, .8, 1); chk.position.set(0, 2.4, -1.0); S.add(chk); chk.userData.set('DONE', 1); chk.visible = false;
  const flare = glow(0x9fffc8, 9, 0); S.add(flare);
  const CK = [[0, -.9, 1.5, 2.1, 0, 1.0, -.7, 40], [1.8, -1.2, 1.45, 1.9, 0, 1.0, -.7, 40], [3.4, -2.4, 1.4, .0, 0, 1.0, -.6, 38], [5.0, -2.9, 1.9, -2.3, 0, 1.1, -.2, 38], [6.4, 2.9, 1.9, -2.1, 0, 1.1, -.2, 38], [7.8, 3.2, 2.0, 1.2, 0, 1.3, -1.0, 44], [8.7, 2.4, 1.9, 2.0, 0, 1.3, -1.0, 44], [10.2, 2.0, 1.9, 3.2, 0, 1.4, -1.0, 48]];
  return u => {
    const t = CURT, e = t - 8.75, prog = cl(t / 8.75, 0, 1);
    f.userData.update(t, 'stand'); const j = J(f);
    // seated, typing, straining against the rope
    f.position.set(0, 0, -.02); j.hips.position.y = .62; rot(j.rHp, -1.5, 0, -.05); rot(j.lHp, -1.5, 0, .05); rot(j.rKn, 1.5); rot(j.lKn, 1.5); rot(j.rAn, .1); rot(j.lAn, .1);
    const strain = .5 + .5 * Math.sin(t * 2.6), lurch = Math.max(0, Math.sin(t * 5.3 + 1)) * .5 * (1 - sstep(8.0, 8.7, t));
    rot(j.spine, .1 + .1 * lurch, 0, .0); rot(j.neck, .1 + .05 * strain); const ty = Math.sin(t * 17), ty2 = Math.sin(t * 17 + 2);
    rot(j.rSh, -.85 + .06 * ty, 0, -.12); rot(j.lSh, -.85 + .06 * ty2, 0, .12); rot(j.rEl, -1.25 + .1 * ty2); rot(j.lEl, -1.25 + .1 * ty); rot(j.rWr, .3, 0, 0); rot(j.lWr, .3, 0, 0);
    j.head.rotation.x = .12 + .08 * lurch; j.head.rotation.y = .06 * Math.sin(t * 1.3);
    if (e > 0) { const k = sstep(0, .25, e); rot(j.rSh, lerp(-.85, -2.7, k), 0, -.3 * k); rot(j.lSh, lerp(-.85, -2.7, k), 0, .3 * k); j.head.rotation.x = -.35 * k; j.spine.rotation.x = -.15 * k; f.position.z = .06 * k }
    chair.position.z = e > 0 ? .08 * Math.min(1, e * 6) : 0;
    // rope: coils appear one by one and cinch
    coils.forEach((c, i) => { const a = 1.0 + i * 1.15, k = sstep(a, a + .5, t); c.visible = k > 0; const y = .72 + i * .095, rx = lerp(.5, .255 + (i === 0 ? .06 : 0) - Math.min(.03, i * .004), k) + .006 * Math.sin(t * 2.6 + i) * strain, rz = lerp(.45, .2, k) + .02 * (i < 2 ? 1 : 0); c.position.set(0, y, .12); c.scale.set(rx, rz * 1.0, 1); c.rotation.set(Math.PI / 2, 0, 0) });
    knot.position.set(0, 1.0, .33 + .0); tail.position.set(0, .86, .38);
    // laptop screen progress
    drawScr(prog, e > 0); scrGlow.material.opacity = .3 + .2 * Math.sin(t * 3) + (e > 0 ? .5 : 0);
    // clock (time-lapse, speeds up)
    const ts = t + Math.pow(t / 8.8, 3) * 10; hM.rotation.z = -ts * 3.4; hH.rotation.z = -ts * .28;
    papers(e, new THREE.Vector3(0, 1.35, -1.1)); chk.visible = e > .08; const pk = e > 0 ? ease(seg(e, .08, .4)) : 0; chk.scale.set(4.2 * pk, 1.05 * pk, 1); chk.position.y = 2.6 + .1 * Math.sin(t * 5); chk.userData.set('DONE', Math.max(0, 1 - Math.max(0, e - .9) * 1.5));
    flare.position.set(0, 1.5, -1.0); flare.material.opacity = e > 0 ? Math.max(0, 1 - e * 1.6) : 0; flare.visible = e > 0;
    camApply(CK, t, e > 0 ? .18 * Math.exp(-e * 2.6) : .004);
    whiteOut(t); if (e > 0 && e < .08) S.userData.whiteFlash = Math.max(S.userData.whiteFlash, .5);
  };
};
})();
