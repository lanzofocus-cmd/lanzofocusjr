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

T.v30 = (P) => {
  room({}); S.userData.blurN = t => ((t > 8.4 && t < 9.4) ? 4 : 1);
  const woodTex = texPlane(2.2, 3.6, (g, w, h) => { g.fillStyle = '#7a4a26'; g.fillRect(0, 0, w, h); for (let i = 0; i < 700; i++) { g.fillStyle = `rgba(${40 + rnd() * 60},${20 + rnd() * 30},10,.10)`; g.fillRect(rnd() * w, rnd() * h, 1 + rnd() * 2, 20 + rnd() * 80) } g.lineWidth = 8; g.strokeStyle = 'rgba(30,15,5,.6)'; for (const [x, y, ww, hh] of [[.14, .06, .72, .38], [.14, .52, .72, .42]]) g.strokeRect(x * w, y * h, ww * w, hh * h) }, { cw: 384 });
  const mkDoor = () => { const g = grp(S); const body = mk(g, new THREE.BoxGeometry(2.2, 3.6, .16), [Mt(0x5a3318, .6), Mt(0x5a3318, .6), Mt(0x5a3318, .6), Mt(0x5a3318, .6), Mt(0xffffff, .55, 0, { map: woodTex }), Mt(0xffffff, .55, 0, { map: woodTex })]);
    for (const sz of [-1, 1]) mk(g, new THREE.SphereGeometry(.1, 20, 14), Mt(0xe0b040, .25, .9), [.82, -.1, sz * .16]); return g };
  const door = mkDoor(), door2 = mkDoor();
  const skins = [0xe8b896, 0x8d5a3b, 0xc58c63];
  const stranger = person({ skin: 0xd9a47a, hair: 0x3a2616, cloth: 0x4b6fa8, pants: 0x2a2f3a, shoe: 0xf0f0f0 }); stranger.position.set(-.62, 0, 0); S.add(stranger);
  const askers = [{ skin: 0xe8b896, hair: 0x1a120d, cloth: 0xc0392b, map: '#e9d9a8' }, { skin: 0x8d5a3b, hair: 0xd9b45a, cloth: 0x2e7d4f, map: '#bfe0c8', sc: 1.06 }, { skin: 0xf0c8a0, hair: 0x7a2a14, cloth: 0xf0c030, map: '#d6c8ee', sc: .96 }].map(a => {
    const m = person(a); m.scale.setScalar(a.sc || 1); S.add(m); const mp = mk(m, new THREE.BoxGeometry(.7, .5, .015), Mt(0xffffff, .8, 0, { map: texPlane(.7, .5, (g, w, h) => { g.fillStyle = a.map; g.fillRect(0, 0, w, h); g.strokeStyle = '#7a6a4a'; g.lineWidth = 4; g.beginPath(); for (let i = 0; i < 7; i++) { g.moveTo(rnd() * w, 0); g.lineTo(rnd() * w, h) } g.stroke(); g.strokeStyle = '#c0392b'; g.lineWidth = 6; g.beginPath(); g.moveTo(40, h - 40); g.lineTo(w * .5, h * .5); g.lineTo(w - 50, 50); g.stroke() }, { cw: 256 }) }), [0, 1.25, .3], [-.2, 0, 0]); return m });
  const WK = [{ hair: 0x4a2c16, skin: 0xe0ac86 }, { hair: 0x111111, skin: 0x7a4a30 }].map(o => { const m = person(Object.assign({ cloth: 0xff7a1a, pants: 0x3a3f4a, shoe: 0x7a5a2a }, o)); S.add(m); return m });
  const dustM = []; for (let i = 0; i < 14; i++) { const s = glow(0xcdd6e6, 1, 0); s.material.depthWrite = false; S.add(s); dustM.push(s) }
  const boom = new THREE.PointLight(0xffe0b0, 0, 30); S.add(boom); const conf = bursts(0, [0xffffff]);
  const cam = rig([[0, [2.8, 1.2, 7.2], [0, 1.45, 0], 50], [1.6, [1.6, 1.45, 5.6], [0, 1.5, 0], 46], [3.6, [-1.8, 1.4, 5.0], [0, 1.5, 0], 46], [5.6, [-2.2, 1.25, 4.4], [0, 1.5, 0], 44], [7.4, [-.9, 1.6, 3.9], [-.1, 1.6, 0], 40], [8.7, [.3, 1.55, 4.3], [0, 1.45, 0], 44], [9.5, [.4, 1.5, 4.8], [0, 1.0, 0], 46], [10.2, [.4, 1.6, 5.4], [0, 1.0, 0], 48]]);
  const c1 = t => -2.5 + 2.15 * t, c2 = t => 5.4 - 2.4 * (t - 4.2);
  let impact = 9.0;
  return (u) => {
    const t = CURT; const swap1 = (-1.5 + 2.2 * 1.1), t1 = 1.45, t2 = 6.2;
    const ai = t < t1 ? 0 : (t < t2 ? 1 : 2); askers.forEach((m, i) => m.visible = i === ai);
    // door 1 (t 0..3.0) then door 1 reused for pass 2 (3.9..8.1)
    let c = 99, dir = 1; if (t < 3.7) { c = c1(t) } else if (t > 4.2 && t < 8.3) { c = c2(t); dir = -1 }
    door.visible = c < 20; door.position.set(c, 1.75, 1.2); door.scale.setScalar(.82);
    WK.forEach((w, i) => { w.visible = c < 20; const sx = i ? 1 : -1; w.position.set(c + sx * 1.42, 0, 1.2); w.rotation.y = 0; w.userData.update(t, 'stand'); const J = w.userData.J; walkPose(w, c * 3.2, 1); const lean = sx; if (sx < 0) { rot(J.lSh, -.35, 0, 1.0); rot(J.lEl, -.5); rot(J.rSh, .2, 0, .1) } else { rot(J.rSh, -.35, 0, -1.0); rot(J.rEl, -.5); rot(J.lSh, .2, 0, -.1) } rot(J.head, 0, -sx * .5, 0) });
    // people
    const tt = Math.max(0, t - impact), ks = tt > 0 ? Math.exp(-tt * 2) : 0;
    stranger.rotation.y = Math.PI / 2 - .45 + (t > 6.5 ? .1 * Math.sin(t * 2) : 0); stranger.position.z = -.25 * (1 - Math.exp(-tt * 12)); stranger.position.x = -.62 - .15 * (1 - Math.exp(-tt * 12)); stranger.userData.update(t, tt > .05 ? 'brace' : 'stand'); { const J = stranger.userData.J; if (tt <= .05) { rot(J.rSh, -1.2 + .12 * Math.sin(t * 3.2), .5, .35); rot(J.rEl, -.5 + .2 * Math.sin(t * 3.2)); rot(J.head, .02, .25 * Math.sin(t * 1.1), 0); rot(J.lSh, .1, 0, -.15) } }
    const A = askers[ai]; A.position.set(.62 + (tt > 0 ? .15 * (1 - Math.exp(-tt * 12)) : 0), 0, tt > 0 ? -.25 * (1 - Math.exp(-tt * 12)) : 0); A.rotation.y = -Math.PI / 2 + .45; A.userData.update(t + ai * 1.3, tt > .05 ? 'brace' : 'stand'); if (tt <= .05) { const J = A.userData.J; rot(J.rSh, -.75, -.1, .15); rot(J.lSh, -.75, .1, -.15); rot(J.rEl, -1.55); rot(J.lEl, -1.55); rot(J.head, .03, .2 * Math.sin(t * 2.3 + ai), 0) }
    askers.forEach(m => { if (m.children.length) { } });
    // falling door2 (flat slab)
    let dy = 30, rx = 1.2, dz = 2.5; { const e = (t - 7.6) / 1.4; if (e > 0) { dy = Math.max(.08, 9 * (1 - Math.min(1, e) * Math.min(1, e))); rx = Math.PI / 2 - .5 * Math.max(0, 1 - e) } }
    door2.visible = t > 7.6; door2.position.set(0, dy, dz); door2.rotation.set(rx, 0, 0); door2.scale.setScalar(.82);
    const ie = t - impact; if (t > 7.3 && dy <= .1 && impact > 8) { }
    // dust + boom
    dustM.forEach((s, i) => { s.position.z = 0; s.visible = ie > 0; if (ie <= 0) return; const a = i / 14 * 6.283, r = ie * 5 * (.7 + (i % 3) * .2); s.position.set(Math.cos(a) * r, .3 + ie * 1.4, 2.5 + Math.sin(a) * r * .8); s.scale.setScalar(1.8 + ie * 5); s.material.opacity = .26 * Math.exp(-ie * 3.2) });
    boom.position.set(0, 1.5, 2); boom.intensity = ie > 0 ? 160 * Math.exp(-ie * 5) : 0;
    // camera
    cam(t); shakeAt(t, 3.0, .03, 6); shakeAt(t, impact, .22, 3.5, 85); finish(t);
  };
};

})();
