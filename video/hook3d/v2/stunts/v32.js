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

T.v32 = (P) => {
  room({}); S.userData.blurN = t => ((t > 8.5 && t < 9.5) ? 4 : 1);
  const V3 = THREE.Vector3; const BZ = -3, BW = 7, BH = 5.2, BD = 6.5; // box: front face z = BZ, depth back to BZ-BD
  const wrapTex = texPlane(2, 2, (g, w, h) => { g.fillStyle = '#a01830'; g.fillRect(0, 0, w, h); g.fillStyle = 'rgba(255,255,255,.12)'; for (let i = -h; i < w + h; i += 52) { g.save(); g.translate(i, 0); g.rotate(-.6); g.fillRect(0, -200, 22, 900); g.restore() } g.fillStyle = 'rgba(255,215,120,.45)'; for (let i = 0; i < 40; i++) { g.beginPath(); g.arc(rnd() * w, rnd() * h, 5, 0, 6.3); g.fill() } }, { cw: 256 });
  wrapTex.wrapS = wrapTex.wrapT = THREE.RepeatWrapping; wrapTex.repeat.set(3, 2);
  const paper = Mt(0xffffff, .5, 0, { map: wrapTex }), gold = Mt(0xf0c040, .3, .6, { emissive: 0x805010, emissiveIntensity: .3 });
  const panel = (w, h, d, withBand) => { const g = grp(S); mk(g, new THREE.BoxGeometry(w, h, d), paper, [0, h / 2, 0]); if (withBand) mk(g, new THREE.BoxGeometry(.9, h + .02, d + .06), gold, [0, h / 2, 0]); return g };
  const front = panel(BW, BH, .2, true), left = panel(BD, BH, .2, false), right = panel(BD, BH, .2, false), back = panel(BW, BH, .2, true), lid = grp(S);
  mk(lid, new THREE.BoxGeometry(BW + .4, .5, BD + .4), paper, [0, .25, 0]); mk(lid, new THREE.BoxGeometry(.9, .55, BD + .45), gold, [0, .27, 0]); mk(lid, new THREE.BoxGeometry(BW + .45, .55, .9), gold, [0, .27, 0]);
  for (const sx of [-1, 1]) { const lp = mk(lid, new THREE.TorusGeometry(.9, .26, 14, 40), gold, [sx * 1.0, 1.1, 0], [Math.PI / 2 - .3 * 0, 0, sx * .4], [1.2, 1, 1]); lp.rotation.set(0, 0, 0); lp.rotation.y = Math.PI / 2 * 0; lp.rotation.x = 0; lp.rotation.z = 0; lp.rotation.set(Math.PI / 2, sx * .5, 0) } mk(lid, new THREE.SphereGeometry(.38, 18, 14), gold, [0, 1.0, 0]);
  // mansion inside
  const man = grp(S, [0, 0, BZ - BD / 2]); const wall = Mt(0xb8ae9c, .7), roofM = Mt(0x4a3a4a, .5), winM = Mt(0xffe9a0, .3, 0, { emissive: 0xffc860, emissiveIntensity: .55 });
  mk(man, new THREE.BoxGeometry(6.6, 2.4, 3.2), wall, [0, 1.2, 0]); mk(man, new THREE.BoxGeometry(4.2, 2.0, 3.0), wall, [0, 3.4, 0]); mk(man, new THREE.BoxGeometry(6.9, .2, 3.4), roofM, [0, 2.45, 0]);
  { const r = mk(man, new THREE.ConeGeometry(3.3, 1.6, 4), roofM, [0, 5.3, 0], [0, Math.PI / 4, 0], [1.0, 1, .72]); r.scale.set(1.0, 1, .62) }
  for (let i = 0; i < 4; i++) { const x = -2.4 + i * 1.6; mk(man, new THREE.CylinderGeometry(.16, .18, 2.4, 14), Mt(0xffffff, .4), [x, 1.2, 1.75]) }
  mk(man, new THREE.BoxGeometry(.8, 1.5, .1), Mt(0x5a3318, .5), [0, .75, 1.62]);
  for (const x of [-2.5, -1.5, 1.5, 2.5]) mk(man, new THREE.BoxGeometry(.6, .9, .06), winM, [x, 1.5, 1.62]); for (const x of [-1.2, 0, 1.2]) mk(man, new THREE.BoxGeometry(.6, .8, .06), winM, [x, 3.6, 1.55]);
  mk(man, new THREE.BoxGeometry(.5, 1.2, .5), wall, [-2.4, 5.4, 0]); mk(man, new THREE.BoxGeometry(7.2, .05, 3.8), Mt(0x3a8a3a, .9), [0, .02, 0]);
  const mlight = new THREE.PointLight(0xffd890, 0, 30); mlight.position.set(0, 3, BZ + 1); S.add(mlight);
  // ribbon + man
  const ribbon = mk(S, new THREE.BoxGeometry(.14, .14, 1), Mt(0xf0c040, .3, .6, { emissive: 0x805010, emissiveIntensity: .3 })); ribbon.castShadow = false;
  const guy = person({ skin: 0xe0b090, hair: 0xb87a3a, cloth: 0x2f6a8a, pants: 0x3a3a4a, shoe: 0xc03a30 }); S.add(guy);
  // raining gifts
  const NG = 46, gM = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), Mt(0xffffff, .45), NG), gR = new THREE.InstancedMesh(new THREE.BoxGeometry(1.02, .2, 1.02), gold, NG), gR2 = new THREE.InstancedMesh(new THREE.BoxGeometry(.2, 1.02, 1.02), gold, NG); gM.castShadow = true; [gM, gR, gR2].forEach(m => { m.frustumCulled = false; S.add(m) });
  const GC = [0x2f6fd8, 0xf2c230, 0x2fa86a, 0xe86fb0, 0xff7a2f, 0x9a5fe0, 0xf2f2f2]; const G = [];
  for (let i = 0; i < NG; i++) { let x, z; do { x = (rnd() - .5) * 15; z = -2.2 + rnd() * 5.2 } while (Math.abs(x - 1.2) < 1.1 && Math.abs(z - 1.3) < 1.5 || (Math.abs(x) < BW / 2 + .3 && z < BZ + .3)); G.push({ x, z, s: .5 + rnd() * .7, t0: .15 + i * .15 + rnd() * .1, ry: rnd() * 3, rx: (rnd() - .5) * 5, rz: (rnd() - .5) * 5 }); gM.setColorAt(i, new THREE.Color(GC[i % GC.length])) }
  const d = new THREE.Object3D(); const conf = bursts(320, [0xff4a6a, 0xffd23a, 0x4ad0ff, 0x8aff6a, 0xffffff, 0xc07aff], .18);
  const cam = rig([[0, [4.2, .9, 7.5], [0, 2.3, -3], 60], [2.0, [1.0, 1.3, 7.0], [.6, 1.8, 0], 46], [3.8, [-2.6, 1.5, 5.5], [.9, 1.6, 1.2], 42], [5.6, [-1.0, 1.5, 4.9], [1.0, 1.6, 1.4], 34], [7.2, [.4, 1.6, 4.6], [1.0, 1.65, 1.4], 30], [8.6, [.8, 1.8, 6.0], [0, 2.6, -3.5], 48], [9.3, [0, 2.4, 7.5], [0, 2.6, -5], 60], [10.2, [0, 3, 7.5], [0, 2.6, -6], 66]]);
  const IMP = 8.8;
  return (u) => {
    const t = CURT, tt = t - IMP; const fe = (a, b) => ease(seg(t, a, b));
    // box parts
    const lidT = seg(t, IMP - .15, IMP + 1.2); lid.position.set(0, BH + 3.0 * lidT * 1 + 9 * lidT * lidT, BZ - BD / 2 + 1.5 * lidT); lid.rotation.set(-.5 * lidT * 3, .8 * lidT * 3, .6 * lidT * 3);
    front.position.set(0, 0, BZ); { const e = seg(t, IMP, IMP + .9); front.position.y = 16 * e * e * (1 + 0) } front.rotation.x = 0;
    const sideE = e => { const k = seg(t, IMP - .05, IMP + .75); return Math.min(1.5708, 3.1 * k * k * 1.0 + (k > .99 ? 0 : 0)) };
    const sk = sideE(); left.rotation.set(0, Math.PI / 2, 0); left.position.set(-BW / 2, 0, BZ - BD / 2); { const g = left; g.rotation.set(0, Math.PI / 2, 0); g.rotation.z = 0; }
    // hinged fall: rotate around the floor edge using parent trick via position offset
    const hinge = (g, x, z, nx, ang) => { g.rotation.order = 'YXZ'; g.position.set(x, 0, z) };
    left.rotation.order = right.rotation.order = 'YXZ'; left.rotation.set(0, Math.PI / 2, -sk * 1.0); right.rotation.set(0, Math.PI / 2, sk * 1.0); left.position.set(-BW / 2, 0, BZ - BD / 2); right.position.set(BW / 2, 0, BZ - BD / 2);
    back.rotation.set(sk, 0, 0); back.rotation.order = 'XYZ'; back.position.set(0, 0, BZ - BD); back.rotation.x = -sk * 1.0;
    mlight.intensity = 10 * seg(t, IMP, IMP + .5) * (1 - seg(t, 9.8, 10.1) * .5);
    // man tugging
    guy.position.set(1.0, 0, 1.5); guy.rotation.y = .5; guy.userData.update(t, 'stand'); const J = guy.userData.J; const pull = tt < 0 ? Math.max(0, Math.sin(t * 2.4)) : 0;
    const lean = tt < 0 ? .15 + .22 * pull : .05; rot(J.spine, lean, 0, 0); rot(J.rSh, .55 + .25 * pull, .1, -.15); rot(J.rEl, -.35); rot(J.lSh, -.3, 0, .2); rot(J.lEl, -.5); rot(J.rHp, -.2 - .2 * pull, 0, -.04); rot(J.lHp, .2, 0, .03); rot(J.rKn, .3); rot(J.lKn, .15); rot(J.head, -.05, -.15 + .08 * Math.sin(t * .9), 0);
    if (tt > 0) { rot(J.rSh, .1, 0, -.2); rot(J.lSh, -.2, 0, .3); rot(J.head, -.05, -.15, 0) }
    guy.updateMatrixWorld(true); const hp = new V3(); J.rWr.getWorldPosition(hp); const a = new V3(0, .22, BZ + .1), b = hp.clone(); b.y = Math.max(.3, b.y - .1); const len = a.distanceTo(b); ribbon.position.copy(a).lerp(b, .5); ribbon.scale.set(1, 1, len); ribbon.lookAt(b); ribbon.visible = tt < .3;
    // gifts
    G.forEach((g, i) => { const e = t - g.t0; let y = 30, rx = 0, ry = g.ry, rz = 0; if (e > 0) { const [yy] = ball(15, 0, e, 12, .38, g.s / 2); y = yy; const f = Math.min(1, e / 1.0); rx = g.rx * (1 - f) * 1.0; rz = g.rz * (1 - f) } d.position.set(g.x, y, g.z); d.rotation.set(rx, ry, rz); d.scale.setScalar(g.s); d.updateMatrix(); gM.setMatrixAt(i, d.matrix); gR.setMatrixAt(i, d.matrix); gR2.setMatrixAt(i, d.matrix) });
    [gM, gR, gR2].forEach(m => m.instanceMatrix.needsUpdate = true); if (gM.instanceColor) gM.instanceColor.needsUpdate = true;
    conf.set(tt > .05 ? tt - .05 : 0, [0, 2.0, BZ - 1], 5.0, 11, 7, 1.0);
    cam(t); shakeAt(t, IMP, .18, 3.5, 75); finish(t);
  };
};

})();
