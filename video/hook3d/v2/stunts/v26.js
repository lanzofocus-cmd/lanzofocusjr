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
T.v26 = (P) => {
  const key = roomSetup({ bg: 0x0a1a3a }); key.intensity = 1.4; S.userData.bloom = { strength: .4, radius: .6, threshold: .92 };
  S.userData.blurN = t => (t > 8.3 && t < 9.5) ? 4 : 1;
  const SP = 4.8; // scroll speed
  // lava
  const lc = document.createElement('canvas'); lc.width = lc.height = 256; const lg = lc.getContext('2d');
  { lg.fillStyle = '#ff5a10'; lg.fillRect(0, 0, 256, 256); for (let i = 0; i < 90; i++) { const x = rnd() * 256, y = rnd() * 256, r = 10 + rnd() * 34; const g = lg.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, rnd() > .5 ? 'rgba(255,230,120,.9)' : 'rgba(120,20,0,.8)'); g.addColorStop(1, 'rgba(255,90,10,0)'); lg.fillStyle = g; lg.fillRect(x - r, y - r, 2 * r, 2 * r) } }
  const lt = new THREE.CanvasTexture(lc); lt.wrapS = lt.wrapT = THREE.RepeatWrapping; lt.repeat.set(5, 9); lt.colorSpace = THREE.SRGBColorSpace;
  const lavaM = new THREE.MeshStandardMaterial({ map: lt, emissiveMap: lt, emissive: 0xffffff, emissiveIntensity: .75, roughness: .6 });
  const lava = mesh(new THREE.PlaneGeometry(24, 34), lavaM, 0, .5, -10, false); lava.rotation.x = -Math.PI / 2; S.add(lava);
  const lglow = new THREE.PointLight(0xff6a1a, 8, 14); S.add(lglow);
  // platforms (scroll toward -x), man at x=0
  const stoneM = new THREE.MeshStandardMaterial({ color: 0x3a3430, roughness: .85, metalness: .05, emissive: 0x401000, emissiveIntensity: .4 });
  const topM = new THREE.MeshStandardMaterial({ color: 0x6b6258, roughness: .8 });
  const plats = []; const gapAt = i => (i % 3 === 1) ? 1.6 : .9; let xs = -11; const lens = [];
  for (let i = 0; i < 16; i++) { const L = 2.6 + (i * 37 % 5) * .35; plats.push({ x0: xs, L, z: 0 }); xs += L + gapAt(i) } const TOTALW = xs + 11;
  const pg = plats.map(p => { const g = new THREE.Group(); g.add(mesh(new THREE.BoxGeometry(p.L, 1.6, 2.6), stoneM, 0, 0, 0)); g.add(mesh(new THREE.BoxGeometry(p.L + .08, .08, 2.68), topM, 0, .82, 0)); S.add(g); return g });
  // embers
  const EN = 120, ep = new Float32Array(EN * 3), ev = []; for (let i = 0; i < EN; i++) { ev.push([rnd(), rnd(), rnd()]) }
  const eg = new THREE.BufferGeometry(); eg.setAttribute('position', new THREE.BufferAttribute(ep, 3)); const embers = new THREE.Points(eg, new THREE.PointsMaterial({ color: 0xffa040, size: .09, transparent: true, opacity: .9, depthWrite: false, blending: THREE.AdditiveBlending })); embers.frustumCulled = false; S.add(embers);
  // geysers
  const gey = []; for (let i = 0; i < 5; i++) { const g = new THREE.Mesh(new THREE.CylinderGeometry(.18, .5, 1, 14, 1, true), new THREE.MeshBasicMaterial({ color: 0xffa030, transparent: true, opacity: .8, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, depthWrite: false })); S.add(g); gey.push(g) }
  const bursts = Burst(70, i => mesh(new THREE.IcosahedronGeometry(.1 + rnd() * .12, 0), emis(0xff7a1a, 1.5, .5), 0, 0, 0, false), { sp: 11, up: .9, spread: .4, g: 8, bounce: .2, floor: .5 });
  const flare = glow(0xff8030, 14, 0); S.add(flare);
  const f = humanMan({ skin: 0xe2ad84, hair: 0x6a3a1c, cloth: 0xf2c230, pants: 0x2b2f3a, shoe: 0xffffff, stubble: false }); f.rotation.y = Math.PI / 2; S.add(f);
  // headphones
  { const j = J(f); const hm = new THREE.MeshStandardMaterial({ color: 0xff3a5a, roughness: .35, metalness: .3 }); const band = mesh(new THREE.TorusGeometry(.125, .012, 8, 32, Math.PI), hm, 0, .125, 0); band.rotation.set(0, Math.PI / 2, 0); j.head.add(band); band.rotation.y = 0; band.rotation.z = 0; band.rotation.set(0, 0, 0); band.position.set(0, .12, 0); band.rotation.x = 0;
    const b2 = mesh(new THREE.TorusGeometry(.118, .013, 8, 32, Math.PI), hm, 0, .13, 0); b2.rotation.set(0, Math.PI / 2, 0); b2.rotation.x = 0; j.head.add(b2); j.head.remove(band);
    for (const sx of [-1, 1]) { const c = mesh(new THREE.CylinderGeometry(.045, .045, .03, 20), hm, sx * .112, .12, 0); c.rotation.z = Math.PI / 2; j.head.add(c) } }
  const mouth = null;
  const jumpOf = (t) => { // returns hop height from gaps passing under the man (x=0)
    const sx = (t * SP) % TOTALW; let h = 0; plats.forEach((p, i) => { const a = p.x0 - sx, b = a + p.L, nxt = plats[(i + 1) % plats.length]; const ga = b, gb = b + gapAt(i); const w = 1.1; if (ga - w < 0 && gb + w > 0) { const k = cl((0 - (ga - w)) / (gb - ga + 2 * w)); h = Math.max(h, Math.sin(k * Math.PI) * .55) } }); return h };
  const phAt = t => t * 5.2 * Math.PI * 1.15;
  const CAMR = t => { const a = lerp(.5, 2.6, io(seg(t, 0, 8.6))) , r = lerp(4.6, 5.4, seg(t, 0, 8)), y = lerp(.9, 2.0, ease(seg(t, 0, 3))) ; return [Math.cos(a) * r, y, Math.sin(a) * r] };
  return u => {
    const t = CURT; const sx = (t * SP) % TOTALW; const surge = sstep(8.7, 9.6, t);
    plats.forEach((p, i) => { pg[i].position.set(p.x0 - sx + p.L / 2 + (p.x0 - sx + p.L / 2 < -11 ? TOTALW : 0), 0, 0); const x = pg[i].position.x; pg[i].position.y = 0 - (t > 8.7 ? Math.max(0, (t - 8.7 - (x < 0 ? 0 : x * .08))) * 1.2 : 0); pg[i].rotation.z = t > 8.8 ? Math.min(1, (t - 8.8) * .6) * .25 * (i % 2 ? 1 : -1) : 0 });
    lava.position.y = .5 + .12 * Math.sin(t * 1.3) + 1.8 * surge * surge; lt.offset.set(t * .05, t * .09); lglow.position.set(0, 1.2 + 1.8 * surge, 0); lglow.intensity = 8 + 2 * Math.sin(t * 17) + 40 * surge;
    const hop = jumpOf(t) + (t > 8.55 ? 1.6 * Math.sin(cl((t - 8.55) / 1.2) * Math.PI) : 0);
    f.userData.update(t, 'stand'); const j = J(f), ph = phAt(t); gait(f, ph, 1.0, .18, 1); f.position.set(0, .9 + hop * (hop > 0 ? 1 : 0), 0);
    j.head.rotation.x += .06 * Math.sin(ph * 2); j.head.rotation.z = .08 * Math.sin(ph); if (t > 8.55) { rot(j.rSh, -2.6, 0, -.5); rot(j.lSh, -2.6, 0, .5); rot(j.rKn, .9); rot(j.lKn, .9); rot(j.rHp, -.5); rot(j.lHp, -.2) } else if (hop > .15) { rot(j.rKn, .9); rot(j.lKn, .2); rot(j.rHp, -1.0); rot(j.lHp, .5) }
    if (t > 4.4 && t < 5.6) { rot(j.rSh, -2.7, 0, -.3); rot(j.rEl, -.5) }    // fist pump
    // embers
    const pa = embers.geometry.attributes.position.array; for (let i = 0; i < EN; i++) { const q = ev[i]; const cyc = (t * (.18 + q[2] * .2) + q[0]) % 1; pa[i * 3] = (q[1] - .5) * 9; pa[i * 3 + 1] = .6 + cyc * 6; pa[i * 3 + 2] = (q[0] - .5) * 7 - 1 + Math.sin(t + i) * .3 } embers.geometry.attributes.position.needsUpdate = true;
    gey.forEach((g, i) => { const per = 2.2 + i * .45, ph0 = (t + i * 1.3) % per, h = ph0 < .9 ? Math.sin(ph0 / .9 * Math.PI) * (1.6 + i * .3) : 0; g.visible = h > .05; g.scale.set(1, Math.max(.01, h), 1); const gx = -4 + i * 2.1 - ((i * 7) % 3) * .3; g.position.set(gx, .5 + h / 2, (i % 2 ? -1 : 1) * (1.9 + (i % 3) * .5)) });
    const e = t - 8.75; bursts(e, new THREE.Vector3(-.3, 1.0, -.8)); flare.position.set(-.3, 1.5, 0); flare.material.opacity = e > 0 ? Math.max(0, 1 - e * 1.4) : 0; flare.visible = e > 0;
    // camera: orbit around man
    const c = CAMR(t); const hy = 1.75 + hop * .8 + (t > 8.55 ? .4 : 0); CAM.fov = lerp(52, 42, ease(seg(t, 0, 2.5))) + (t > 8 ? 8 * sstep(8, 8.7, t) : 0);
    CAM.position.set(c[0], c[1] + (t > 8.6 ? 1.3 * sstep(8.6, 9.4, t) : 0), c[2]); CAM.lookAt(0, hy, 0); CAM.updateProjectionMatrix();
    if (t > 8.75) { CAM.position.x += .12 * Math.exp(-(t - 8.75) * 2.5) * Math.sin(t * 100) }
    whiteOut(t); if (t > 8.75 && t < 8.85) S.userData.whiteFlash = Math.max(S.userData.whiteFlash, .5);
  };
};
})();
