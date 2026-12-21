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
T.v23 = (P) => {
  const key = roomSetup(); key.intensity = 2.2;
  S.userData.blurN = t => (t > 8.7 && t < 9.5) ? 4 : 1;
  const f = humanMan({ skin: 0xe6b894, hair: 0x241a14, cloth: 0x5b6a86, pants: 0x232a36, shoe: 0x2a2a2e, stubble: true }); f.position.set(0, 0, 0); S.add(f);
  // giant steel bucket with ice water
  const armPose = () => { const j = J(f); rot(j.spine, .3, 0, .03); rot(j.rSh, -.35, 0, -.5); rot(j.rEl, -.1); rot(j.rKn, .4); rot(j.lKn, .4); rot(j.rHp, -.25, 0, -.08); rot(j.lHp, -.25, 0, .08); j.hips.position.y = .9 };
  f.userData.update(0, 'stand'); armPose(); f.updateMatrixWorld(true); const hp = new V3(0, -.1, 0); J(f).rWr.localToWorld(hp);
  const BR = .95, WL = hp.y + .1, BH = WL + .14, BX = hp.x - .72, BZ = hp.z;
  const steel = new THREE.MeshStandardMaterial({ color: 0xc9d2de, roughness: .22, metalness: .95 });
  const bucket = new THREE.Group(); bucket.position.set(BX, 0, BZ); S.add(bucket);
  const glass = new THREE.MeshStandardMaterial({ color: 0xa8d8ee, roughness: .05, metalness: .2, transparent: true, opacity: .22, side: THREE.DoubleSide, depthWrite: false }); const wall = mesh(new THREE.CylinderGeometry(BR, BR * .82, BH, 48, 1, true), steel, 0, BH / 2, 0, true); wall.material = steel.clone(); wall.material.side = THREE.DoubleSide; bucket.add(wall);
  { const r = mesh(new THREE.TorusGeometry(BR, .045, 12, 48), steel, 0, BH, 0); r.rotation.x = Math.PI / 2; bucket.add(r) }
  const base = mesh(new THREE.CylinderGeometry(BR * .82, BR * .82, .05, 48), steel, 0, .03, 0); bucket.add(base);
  const water = new THREE.Mesh(new THREE.CircleGeometry(BR * .97, 48), new THREE.MeshStandardMaterial({ color: 0x69c4ef, roughness: .05, metalness: .1, transparent: true, opacity: .82, emissive: 0x1a6aa0, emissiveIntensity: .25 })); water.rotation.x = -Math.PI / 2; water.position.set(0, WL, 0); bucket.add(water);
  const ice = new THREE.MeshPhysicalMaterial({ color: 0x8fcdf0, roughness: .1, metalness: 0, transparent: true, opacity: .55, emissive: 0x0a3a66, emissiveIntensity: .3, envMapIntensity: .25 });
  const cubes = []; for (let i = 0; i < 26; i++) { const s = .2 + rnd() * .16; const c = mesh(new THREE.BoxGeometry(s, s, s), ice, 0, 0, 0, false); let x, z; do { x = (rnd() - .5) * 1.8; z = (rnd() - .5) * 1.8 } while (Math.hypot(x, z) > .86 || Math.hypot(x - (hp.x - BX), z - (hp.z - BZ)) < .3); c.userData = { x, z, p: rnd() * 6, r: [rnd() * 3, rnd() * 3, rnd() * 3] }; bucket.add(c); cubes.push(c) }
  // giant ice blocks at the sides
  const blocks = [[-3.4, .7, -1.5, 1.4], [-4.4, .5, .5, 1.0], [3.4, .6, -3, 1.2], [-2.8, .45, -4, .9]]; blocks.forEach(b => { const m = mesh(new THREE.BoxGeometry(b[3], b[3] * 1.2, b[3]), ice, b[0], b[3] * .6, b[2]); m.rotation.y = b[0]; S.add(m) });
  // steam / mist
  const mist = []; for (let i = 0; i < 16; i++) { const g = glow(0xbfe4ff, 1.8, .22); S.add(g); mist.push(g) }
  // giant stopwatch
  const SW = new THREE.Group(); SW.position.set(2.6, 0, -2.2); SW.rotation.y = -.5; S.add(SW);
  const fc = document.createElement('canvas'); fc.width = fc.height = 512; { const g = fc.getContext('2d'); g.fillStyle = '#f4f6fa'; g.fillRect(0, 0, 512, 512); g.strokeStyle = '#222'; for (let i = 0; i < 60; i++) { const a = i / 60 * 6.283, l = i % 5 ? 16 : 40; g.lineWidth = i % 5 ? 3 : 8; g.beginPath(); g.moveTo(256 + Math.sin(a) * 236, 256 - Math.cos(a) * 236); g.lineTo(256 + Math.sin(a) * (236 - l), 256 - Math.cos(a) * (236 - l)); g.stroke() }
    g.fillStyle = '#ff3a3a'; g.beginPath(); g.arc(256, 256, 14, 0, 7); g.fill(); g.fillStyle = '#222'; g.font = 'bold 54px Arial'; g.textAlign = 'center'; for (const [n, a] of [['60', 0], ['15', 90], ['30', 180], ['45', 270]]) { const r = a / 180 * Math.PI; g.fillText(n, 256 + Math.sin(r) * 170, 256 - Math.cos(r) * 170 + 18) } }
  const ft = new THREE.CanvasTexture(fc); ft.colorSpace = THREE.SRGBColorSpace;
  const SR = 1.55, SY = 1.9; const faceM = mesh(new THREE.CircleGeometry(SR * .93, 64), new THREE.MeshStandardMaterial({ map: ft, roughness: .3 }), 0, SY, .17); SW.add(faceM);
  const rim = mesh(new THREE.TorusGeometry(SR, .14, 16, 64), new THREE.MeshStandardMaterial({ color: 0xd8dde6, roughness: .2, metalness: .9 }), 0, SY, 0); SW.add(rim);
  { const c = mesh(new THREE.CylinderGeometry(SR, SR, .3, 64), new THREE.MeshStandardMaterial({ color: 0xaab2c0, roughness: .3, metalness: .8 }), 0, SY, 0); c.rotation.x = Math.PI / 2; SW.add(c) }
  const knob = mesh(new THREE.CylinderGeometry(.16, .16, .3, 16), new THREE.MeshStandardMaterial({ color: 0xd8dde6, roughness: .2, metalness: .9 }), 0, SY + SR + .2, 0); SW.add(knob);
  const foot = mesh(new THREE.CylinderGeometry(.35, .6, SY - SR + .1, 24), new THREE.MeshStandardMaterial({ color: 0x333a48, roughness: .5, metalness: .4 }), 0, (SY - SR) / 2, -.05); SW.add(foot);
  const hand = new THREE.Group(); hand.position.set(0, SY, .2); SW.add(hand); hand.add(mesh(new THREE.BoxGeometry(.07, SR * .82, .04), new THREE.MeshStandardMaterial({ color: 0xff3a3a, roughness: .4, emissive: 0x661010 }), 0, SR * .3, 0, false));
  const ring = new THREE.Mesh(new THREE.RingGeometry(.5, 1, 48), new THREE.MeshBasicMaterial({ color: 0xdff6ff, transparent: true, opacity: 0, side: THREE.DoubleSide })); ring.position.set(BX, .8, BZ); ring.rotation.x = -Math.PI / 2; S.add(ring);
  const shards = Burst(90, i => mesh(new THREE.OctahedronGeometry(.07 + rnd() * .12, 0), i % 3 ? ice : emis(0xffffff, .8, .2), 0, 0, 0, false), { sp: 10, up: .95, spread: .5, g: 8, bounce: .3 });
  const flare = glow(0xbfe8ff, 6, 0); S.add(flare);
  const CK = [[0, -.1, 2.1, 2.4, -.75, .85, -.1, 44], [1.6, -.4, 2.0, 2.0, -.75, .85, -.1, 40], [3.0, -1.8, 1.9, 3.6, -.6, 1.0, -.1, 42], [4.8, -2.6, 1.7, 3.4, .5, 1.3, -1.0, 44], [7.0, -.6, 1.65, 3.1, -.1, 1.5, .1, 38], [8.5, .15, 1.65, 1.9, -.1, 1.55, 0, 34], [8.9, .15, 1.65, 1.9, -.1, 1.55, 0, 34], [9.5, .6, 1.9, 4.8, -.5, 1.3, 0, 46], [10.2, .8, 2.1, 5.8, -.6, 1.3, 0, 50]];
  return u => {
    const t = CURT, shiv = Math.sin(t * 61) * .5 + Math.sin(t * 43 + 1) * .5, cold = .6 + .4 * sstep(0, 8, t), e = t - 8.8;
    f.userData.update(t, 'stand'); const j = J(f);
    // shivering, arm into the bucket
    f.position.set(.008 * shiv * cold, 0, 0); rot(j.spine, .3 + .04 * shiv * cold, 0, .03); rot(j.neck, .14, .05 * shiv * cold, .03 * shiv);
    rot(j.rSh, -.35, 0, -.5); rot(j.rEl, -.1); rot(j.rWr, 0, 0, .0);
    rot(j.lSh, -.55, .2, -.1); rot(j.lEl, -1.9); rot(j.lWr, .4, 0, 0);   // clenched, held at chest
    rot(j.rKn, .4 + .03 * shiv); rot(j.lKn, .4 - .03 * shiv); rot(j.rHp, -.25, 0, -.08); rot(j.lHp, -.25, 0, .08); j.hips.position.y = .9;
    j.head.rotation.x = .05; j.head.rotation.y = .12 * Math.sin(t * .9) - .1; j.head.rotation.z = .05 * shiv * cold;
    if (t > 8.65) { const k = sstep(8.65, 8.95, t); rot(j.rSh, lerp(-.35, -1.0, k), 0, lerp(-.5, -.35, k)); rot(j.rEl, -.9 * k); j.spine.rotation.x = .3 - .6 * k; rot(j.neck, -.3 * k) }
    // bucket contents
    cubes.forEach(c => { const d = c.userData; c.position.set(d.x + .04 * Math.sin(t * 1.3 + d.p), WL + .04 * Math.sin(t * 2.1 + d.p) , d.z + .04 * Math.cos(t * 1.1 + d.p)); c.rotation.set(d.r[0] + t * .1, d.r[1] + t * .15, d.r[2]); c.visible = e < 0 });
    water.position.y = WL + .01 * Math.sin(t * 5); water.visible = true;
    mist.forEach((g, i) => { const k = (t * .12 + i / 16) % 1; g.position.set(BX + Math.sin(i * 2.3 + t * .4) * .6, 1.0 + k * 2.2, BZ + Math.cos(i * 1.7) * .6); g.material.opacity = .25 * Math.sin(k * Math.PI) * (1 + .4 * sstep(8.6, 9, t)); g.scale.setScalar(1.6 + k * 2.4) });
    // stopwatch: one fast sweep per 3 s, accelerating into the payoff
    hand.rotation.z = -(t * 2.1 + .4 * Math.pow(t / 8.8, 3) * 6.28 * 2);
    knob.position.y = SY + SR + .2 - (e > 0 ? .1 : 0);
    // payoff
    shards(e, new THREE.Vector3(BX, 1.0, BZ)); ring.material.opacity = e > 0 && e < .6 ? (1 - e / .6) * .9 : 0; ring.scale.setScalar(1 + Math.max(0, e) * 6); flare.position.set(BX, 1.4, BZ + .3); flare.material.opacity = e > 0 ? Math.max(0, 1 - e * 1.6) : 0; flare.visible = e > 0;
    camApply(CK, t, e > 0 ? .14 * Math.exp(-e * 2.5) : .004);
    whiteOut(t); if (e > 0 && e < .1) S.userData.whiteFlash = Math.max(S.userData.whiteFlash, .45);
  };
};
})();
