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
T.v28 = (P) => {
  const key = roomSetup(); key.intensity = 2.4;
  S.userData.blurN = t => (t > 8.4 && t < 9.4) ? 4 : 1;
  const f = humanMan({ skin: 0xf0c4a0, hair: 0x6b3a1a, cloth: 0x2d5a45, pants: 0x3a3f4a, shoe: 0x7a5a3a, stubble: false }); S.add(f);
  const j0 = J(f);
  // Pinocchio nose, grows with each lie
  const noseM = new THREE.MeshStandardMaterial({ color: 0xf0c4a0, roughness: .5, emissive: 0x2a1408, emissiveIntensity: .25 });
  const nose = new THREE.Group(); nose.position.set(0, .087, .118); j0.head.add(nose);
  const nc = new THREE.Mesh(new THREE.CylinderGeometry(.006, .017, 1, 14), noseM); nc.geometry.translate(0, .5, 0); nc.rotation.x = Math.PI / 2; nc.castShadow = true; nose.add(nc);
  const tip = new THREE.Mesh(new THREE.SphereGeometry(.0105, 12, 10), noseM); nose.add(tip); tip.castShadow = true;
  const LIES = [1.0, 2.3, 3.7, 5.1, 6.5, 7.7];
  const noseLen = t => { let L = .015; LIES.forEach((a, i) => { L += (.1 + i * .02) * (1 - Math.pow(1 - sstep(a, a + .35, t), 3)) * 1.0 }); L += .28 * sstep(6.8, 8.6, t); return L };
  // giant dollar bill + rain
  const bc = document.createElement('canvas'); bc.width = 640; bc.height = 280; { const g = bc.getContext('2d'); g.fillStyle = '#7fbf86'; g.fillRect(0, 0, 640, 280); g.strokeStyle = '#2b6b3a'; g.lineWidth = 8; g.strokeRect(14, 14, 612, 252); g.lineWidth = 3; g.strokeRect(30, 30, 580, 220);
    g.fillStyle = '#2b6b3a'; g.font = 'bold 120px Georgia'; g.textAlign = 'center'; g.fillText('1', 90, 140); g.fillText('1', 550, 140); g.font = 'bold 34px Georgia'; g.fillText('THE UNITED STATES', 320, 70); g.fillText('ONE DOLLAR', 320, 232);
    g.beginPath(); g.ellipse(320, 140, 62, 72, 0, 0, 7); g.fillStyle = '#a8d8ae'; g.fill(); g.stroke(); g.fillStyle = '#2b6b3a'; g.beginPath(); g.arc(320, 118, 24, 0, 7); g.fill(); g.fillRect(286, 150, 68, 58) }
  const bt = new THREE.CanvasTexture(bc); bt.colorSpace = THREE.SRGBColorSpace; const billM = new THREE.MeshStandardMaterial({ map: bt, roughness: .6, side: THREE.DoubleSide });
  const big = new THREE.Mesh(new THREE.PlaneGeometry(3.6, 1.575, 24, 8), billM); big.castShadow = true; big.position.set(-1.8, 3.6, -1.2); S.add(big); const bp = big.geometry.attributes.position.array.slice();
  const RN = 60, rain = []; for (let i = 0; i < RN; i++) { const m = new THREE.Mesh(new THREE.PlaneGeometry(.5, .22), billM); m.userData = { x: (rnd() - .5) * 9, z: -4 + rnd() * 5.5, ph: rnd(), sp: .5 + rnd() * .7, r: [rnd() * 6, rnd() * 6, rnd() * 6], w: .8 + rnd() * 2 }; m.castShadow = true; S.add(m); rain.push(m) }
  // coins
  const cc = document.createElement('canvas'); cc.width = cc.height = 256; { const g = cc.getContext('2d'); g.fillStyle = '#e8b83a'; g.fillRect(0, 0, 256, 256); g.strokeStyle = '#a87a10'; g.lineWidth = 12; g.beginPath(); g.arc(128, 128, 112, 0, 7); g.stroke(); g.fillStyle = '#a87a10'; g.font = 'bold 130px Georgia'; g.textAlign = 'center'; g.fillText('$1', 128, 172) }
  const ct = new THREE.CanvasTexture(cc); ct.colorSpace = THREE.SRGBColorSpace; const gold = new THREE.MeshStandardMaterial({ color: 0xe8b83a, roughness: .28, metalness: .9 }); const goldTop = new THREE.MeshStandardMaterial({ map: ct, roughness: .3, metalness: .8 });
  const mkCoin = (r, h) => { const g = new THREE.Group(); g.add(mesh(new THREE.CylinderGeometry(r, r, h, 48), [gold, goldTop, goldTop])); return g };
  const coin = mkCoin(1.5, .26); S.add(coin);
  for (let i = 0; i < 9; i++) { const c = mkCoin(.42, .09); c.position.set(-3.2 + (i % 3) * .3, .05 + Math.floor(i / 3) * .1 + (i % 2) * .0, -.5 - (i % 3) * .5); c.rotation.y = i; S.add(c) }
  const coins = Burst(70, i => { const m = mkCoin(.18 + rnd() * .1, .05); return m }, { sp: 9, up: .9, spread: .5, g: 9, bounce: .45 });
  const bills = Burst(60, i => { const m = new THREE.Mesh(new THREE.PlaneGeometry(.5, .22), billM); m.material = billM; return m }, { sp: 7, up: .8, spread: .6, g: 4, drag: 1.6, bounce: .1 });
  const lie = label('IT WAS FUN!', '#ffffff', 74); lie.position.set(1.1, 2.35, .4); lie.scale.set(2.6, .65, 1); S.add(lie);
  const flare = glow(0xffe08a, 8, 0); S.add(flare); const sweat = [];
  for (let i = 0; i < 3; i++) { const d = new THREE.Mesh(new THREE.SphereGeometry(.014, 8, 8), new THREE.MeshStandardMaterial({ color: 0xbfe6ff, roughness: .1, transparent: true, opacity: .85 })); S.add(d); sweat.push(d) }
  const CK = [[0, .5, 1.55, 2.2, 0, 1.62, .35, 34], [1.6, 1.1, 1.65, 2.3, 0, 1.6, .5, 34], [3.2, 3.0, 1.7, 2.0, 0, 1.6, .0, 38], [5.0, 3.4, 1.55, 2.8, -.1, 1.55, .2, 40], [6.6, 2.6, 2.2, 4.6, 0, 1.5, .8, 40], [8.2, 1.6, 2.3, 5.8, 0, 1.6, .6, 42], [8.9, 1.4, 1.9, 4.5, 0, 1.5, .8, 40], [10.2, 1.8, 2.2, 6.2, 0, 1.4, .6, 46]];
  const COIN_T = 8.7, NOSE_Y = 1.64;
  return u => {
    const t = CURT, e = t - COIN_T;
    f.userData.update(t, 'stand'); const j = J(f); const L = noseLen(t);
    // nose: snaps at the coin hit
    nose.visible = true; const snapped = e > 0; const Lc = snapped ? Math.min(L, .62) : L; nc.scale.y = Lc; tip.position.set(0, 0, Lc); nc.scale.x = nc.scale.z = 1;
    nose.rotation.x = snapped ? .5 * Math.min(e * 4, 1) : -.01 * Math.sin(t * 6) * L; nose.rotation.z = snapped ? 0 : .01 * Math.sin(t * 3.1) * L;
    // body language: nervous talking, hand scratching neck, a little fidget
    j.head.rotation.y = .12 * Math.sin(t * 1.7) + .08 * Math.sin(t * 5.3); j.head.rotation.x = .04 * Math.sin(t * 4); rot(j.lSh, -.5, 0, .1); rot(j.lEl, -1.7); rot(j.lWr, .2, 0, 0); rot(j.rSh, -.1, 0, -.35); rot(j.rEl, -.7 + .15 * Math.sin(t * 3)); j.spine.rotation.x = -.02;
    LIES.forEach(a => { const k = t - a; if (k > 0 && k < .4) { j.head.rotation.x += .1 * Math.sin(k / .4 * Math.PI); rot(j.rSh, -.5 * Math.sin(k / .4 * Math.PI) - .1, 0, -.35) } });
    if (snapped) { const k = sstep(0, .2, e); j.head.rotation.x = -.35 * k; j.spine.rotation.x = -.2 * k; rot(j.rSh, -1.4 * k, 0, -.7 * k); rot(j.lSh, -1.4 * k, 0, .7 * k); rot(j.rEl, -.5); rot(j.lEl, -.5); f.position.z = -.1 * k }
    sweat.forEach((d, i) => { const k = (t * .35 + i * .33) % 1; d.visible = t > 3 && !snapped; d.position.set(.11 + i * .0 - .22 * (i % 2), 1.95 - k * .35, .12 - .02 * i); });
    // lie bubble pop
    let pop = 0, idx = -1; LIES.forEach((a, i) => { if (t > a) { idx = i; pop = Math.max(0, 1 - (t - a) * 2.5) } }); lie.visible = idx >= 0 && !snapped; lie.userData.set('IT WAS FUN!', 1); lie.scale.set(2.6 * (1 + .3 * pop), .65 * (1 + .3 * pop), 1); lie.position.set(1.15 + .05 * idx, 2.3 + .08 * Math.sin(t * 3), .4);
    // bills
    { const pa = big.geometry.attributes.position.array; for (let i = 0; i < pa.length; i += 3) pa[i + 2] = Math.sin(bp[i] * 1.4 + t * 2.4) * .12; big.geometry.attributes.position.needsUpdate = true; big.geometry.computeVertexNormals(); big.rotation.y = .35 + .1 * Math.sin(t * .8); big.position.y = 3.5 + .1 * Math.sin(t * 1.3) }
    rain.forEach(m => { const d = m.userData, k = (d.ph + t * .09 * d.sp * 1.6) % 1; m.position.set(d.x, 9 - k * 9, d.z); m.rotation.set(d.r[0] + t * d.w, d.r[1] + t * d.w * .7, d.r[2]); m.visible = Math.abs(d.x) > 1.4 || d.z < -1 });
    // giant coin falling onto the nose
    const fy = e < -1.0 ? 11 : (e < 0 ? lerp(11, NOSE_Y + .28, Math.pow((e + 1.0) / 1.0, 2)) : NOSE_Y + .28 + (e < .6 ? 0 : 0)); const cz = Lc * 1.12 + .15 - .0;
    coin.visible = e < .5; coin.position.set(0, fy, .62); coin.rotation.set(e < 0 ? .25 * Math.sin(t * 4) * (1 + e) : 0, t * 2, 0); if (e >= 0) { coin.position.y = NOSE_Y + .28 - e * e * 20; coin.rotation.x = e * 3 }
    coins(e, new THREE.Vector3(0, 1.8, .6)); bills(e, new THREE.Vector3(0, 1.8, .6)); flare.position.set(0, 1.8, .7); flare.material.opacity = e > 0 ? Math.max(0, 1 - e * 1.5) : 0; flare.visible = e > 0;
    camApply(CK, t, e > 0 ? .2 * Math.exp(-e * 2.6) : .004);
    whiteOut(t); if (e > 0 && e < .08) S.userData.whiteFlash = Math.max(S.userData.whiteFlash, .5);
  };
};
})();
