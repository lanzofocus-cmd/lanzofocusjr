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
T.v27 = (P) => {
  const key = roomSetup({ bg: 0x0a2e7a }); key.intensity = 1.8; S.userData.bloom = { strength: .35, radius: .6, threshold: .95 }; R.toneMappingExposure = .72;
  S.userData.blurN = t => (t > 8.55 && t < 9.4) ? 4 : 1;
  const DZ = -5.2;
  // man path z(t) + gait
  const KZ = [[0, -1.0], [1.4, -1.0], [3.0, -3.5], [4.2, -3.5], [5.2, -2.5], [5.9, -2.5], [6.9, -3.55], [8.2, -3.55], [8.6, -3.35], [8.72, -3.35], [8.95, -2.6], [10.2, -2.2]];
  const zAt = t => { let i = 0; while (i < KZ.length - 2 && t > KZ[i + 1][0]) i++; const a = KZ[i], b = KZ[i + 1]; return lerp(a[1], b[1], sstep(a[0], b[0], t)) };
  const N = 1300, PT = new Float32Array(N + 1); { let ph = 0, p0 = zAt(0); for (let i = 0; i <= N; i++) { const t = i / 120, z = zAt(t); ph += Math.abs(z - p0) * 4.3; p0 = z; PT[i] = ph } }
  const pAt = t => { const x = cl(t * 120, 0, N - 1), i = Math.floor(x); return lerp(PT[i], PT[i + 1], x - i) };
  // doorway
  const frameM = new THREE.MeshStandardMaterial({ color: 0x2b2f3a, roughness: .5, metalness: .3 }), woodM = new THREE.MeshStandardMaterial({ color: 0x8a5a36, roughness: .55, metalness: .05 });
  const DW = 2.5, DH = 4.6; const door = new THREE.Group(); door.position.set(0, 0, DZ); S.add(door);
  door.add(mesh(new THREE.BoxGeometry(.4, DH + .4, .5), frameM, -DW / 2 - .2, (DH + .4) / 2, 0)); door.add(mesh(new THREE.BoxGeometry(.4, DH + .4, .5), frameM, DW / 2 + .2, (DH + .4) / 2, 0)); door.add(mesh(new THREE.BoxGeometry(DW + .8, .4, .5), frameM, 0, DH + .2, 0));
  const lightPlane = new THREE.Mesh(new THREE.PlaneGeometry(DW + .2, DH + .2), new THREE.MeshBasicMaterial({ color: 0xfff0c8, toneMapped: false })); lightPlane.position.set(0, DH / 2, -.4); door.add(lightPlane);
  const leafPivot = new THREE.Group(); leafPivot.position.set(-DW / 2, 0, .1); door.add(leafPivot);
  const leaf = mesh(new THREE.BoxGeometry(DW - .04, DH - .05, .14), woodM, (DW - .04) / 2, DH / 2, 0); leafPivot.add(leaf); { const kn = mesh(new THREE.SphereGeometry(.09, 12, 10), new THREE.MeshStandardMaterial({ color: 0xd8b24a, metalness: .9, roughness: .25 }), DW - .3, DH * .45, .1); leafPivot.add(kn); const pn = mesh(new THREE.BoxGeometry(DW * .6, DH * .35, .03), new THREE.MeshStandardMaterial({ color: 0x74482a, roughness: .6 }), DW / 2, DH * .72, .08, false); leafPivot.add(pn); const pn2 = pn.clone(); pn2.position.y = DH * .3; leafPivot.add(pn2) }
  const halo = glow(0xffc870, 7, .45); halo.position.set(0, DH * .5, DZ + .3); S.add(halo);
  const cone = new THREE.Mesh(new THREE.ConeGeometry(3.6, 11, 40, 1, true), new THREE.MeshBasicMaterial({ color: 0xffe3a0, transparent: true, opacity: .045, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending })); cone.rotation.x = -Math.PI / 2; cone.position.set(0, DH * .4, DZ + 5.4); S.add(cone);
  const doorLight = new THREE.PointLight(0xffd79a, 18, 18); doorLight.position.set(0, 2.4, DZ + .8); S.add(doorLight);
  const floorGlow = mesh(new THREE.PlaneGeometry(4, 9), new THREE.MeshBasicMaterial({ color: 0xffe3a0, transparent: true, opacity: .18, blending: THREE.AdditiveBlending, depthWrite: false }), 0, .03, DZ + 4.5, false); floorGlow.rotation.x = -Math.PI / 2; S.add(floorGlow);
  const barrier = mesh(new THREE.CircleGeometry(1.0, 40), new THREE.MeshBasicMaterial({ color: 0x9fe0ff, transparent: true, opacity: 0, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, depthWrite: false }), 0, 1.5, DZ + .85, false); S.add(barrier);
  const ripple = new THREE.Mesh(new THREE.RingGeometry(.2, .24, 48), new THREE.MeshBasicMaterial({ color: 0xcfeeff, transparent: true, opacity: 0, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, depthWrite: false })); S.add(ripple);
  const dust = Burst(70, i => mesh(new THREE.BoxGeometry(.1, .1, .1), emis(0xffe9c0, .6, .8), 0, 0, 0, false), { sp: 6, up: .3, spread: .5, g: 4, drag: 1.5, bounce: .2 });
  const f = humanMan({ skin: 0x8d5a3b, hair: 0x0f0b09, cloth: 0xd9d4c6, pants: 0x25303f, shoe: 0xe8e8e8, stubble: true }); f.rotation.y = Math.PI; S.add(f);
  const CK = [[0, .9, 1.1, 2.4, 0, 1.9, -5, 52], [2.2, 1.9, 1.3, .8, 0, 1.6, -4.2, 46], [3.8, 3.1, 1.45, -3.2, -.3, 1.5, -4.2, 38], [5.2, 1.8, 1.6, .4, 0, 1.5, -3.6, 42], [6.6, 2.4, 1.7, -.2, 0, 1.5, -3.9, 40], [8.2, -.7, 1.0, .5, 0, 1.9, -4.8, 50], [8.7, -.3, .95, .8, 0, 2.0, -5, 52], [10.2, 0, 1.3, 2.4, 0, 2.0, -5, 52]];
  return u => {
    const t = CURT, z = zAt(t), ph = pAt(t), v = Math.abs(zAt(t + .02) - zAt(t - .02)) / .04, e = t - 8.72;
    f.position.set(0, 0, z); f.userData.update(t, 'stand'); const j = J(f);
    gait(f, ph, cl(v * .5, 0, .8), .06 + cl(v * .05, 0, .1), .6);
    const reach = sstep(3.1, 3.7, t) * (1 - sstep(4.3, 4.6, t)) + sstep(7.0, 7.5, t) * (1 - sstep(7.9, 8.3, t)) * .8;
    if (reach > 0) { rot(j.rSh, -1.25 * reach, 0, -.05); rot(j.rEl, -.25 * reach - .1); rot(j.rWr, -.1 * reach); j.spine.rotation.x += .1 * reach }
    if (t > 4.6 && t < 5.6) { rot(j.rSh, -.5, 0, -.5); rot(j.lSh, -.5, 0, .5); rot(j.rEl, -1.1); rot(j.lEl, -1.1); j.head.rotation.y = .4 * Math.sin(t * 5.5) }   // recoil, hands up, head shake
    if (t > 8.2 && t < 8.72) { const k = sstep(8.2, 8.7, t); rot(j.rSh, -.8 * k, 0, -.4 * k); rot(j.lSh, -.8 * k, 0, .4 * k); rot(j.rEl, -.9 * k); rot(j.lEl, -.9 * k); j.head.rotation.x = -.15 * k }
    if (t > 8.72) { const k = sstep(0, .25, e); rot(j.rSh, -.3, 0, -1.0 * k); rot(j.lSh, -.3, 0, 1.0 * k); rot(j.rEl, -.4); rot(j.lEl, -.4); j.spine.rotation.x = -.35 * k; j.head.rotation.x = -.3 * k; rot(j.rKn, .45); rot(j.lKn, .45) }
    // barrier shimmer near the doorway
    const near = Math.max(reach, 0); barrier.material.opacity = (.12 * near) * (e < 0 ? 1 : 0); barrier.position.z = DZ + .85; barrier.scale.setScalar(1.3); barrier.position.y = 2.0;
    ripple.position.set(0, 1.5, DZ + .86); ripple.material.opacity = near > .3 && e < 0 ? .7 * (.5 + .5 * Math.sin(t * 26)) * near : 0; ripple.scale.setScalar(1 + ((t * 2.2) % 1) * 3);
    // door slam
    const open = e < 0 ? -1.72 + .02 * Math.sin(t * 2) : -1.72 * Math.max(0, 1 - e / .09); leafPivot.rotation.y = open;
    const closed = e > .05; lightPlane.visible = !closed; halo.visible = !closed; cone.visible = !closed; floorGlow.visible = !closed; doorLight.intensity = closed ? 3 : 18 + 2 * Math.sin(t * 7);
    halo.material.opacity = .55 + .06 * Math.sin(t * 3); cone.material.opacity = .045 + .015 * Math.sin(t * 2.3);
    dust(e, new THREE.Vector3(0, .6, DZ + .6));
    camApply(CK, t, e > 0 ? .22 * Math.exp(-e * 3) : 0);
    whiteOut(t); if (e > 0 && e < .1) S.userData.whiteFlash = Math.max(S.userData.whiteFlash, .55);
  };
};
})();
