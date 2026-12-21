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

T.v36 = (P) => {
  const lt = room({ key: 2.2 }); S.userData.blurN = t => ((t > 8.6 && t < 9.5) ? 4 : 1); S.userData.bloom = { strength: .38, radius: .6, threshold: .95 };
  const IMP = 8.8, LINE_Y = 2.8;
  const skins = [0xf0c8a0, 0xc58c63, 0x8d5a3b, 0x5a3a28, 0xe8b896, 0xd9a47a, 0xa8714a, 0xf4d6b8, 0x704a30], hairs = [0x1a120d, 0x6a3a1a, 0xc8a050, 0x8a8a8a, 0x2a1a10, 0xa03a1a, 0x3a2a1a, 0xd8c070, 0x120c08];
  const cloths = [0xd8352f, 0x2f6fd8, 0xf2c230, 0x2fa86a, 0xe86fb0, 0xf2f2f2, 0xff7a2f, 0x7a4ad8, 0x222a38], pants = [0x1c2233, 0x3a3a46, 0x4a3a2a, 0x2a3a4a, 0x1c1c1c, 0x2a2a5a, 0x5a4a3a, 0x303a30, 0x4a2a2a];
  const POS = [[-4.4, -6, 3.7], [-2.2, -6, 4.5], [0, -6, 4.1], [2.2, -6, 4.8], [4.4, -6, 3.8], [-3.3, -9, 4.8], [-1.1, -9, 4.1], [1.1, -9, 5.0], [3.3, -9, 4.4]];
  const colHue = [0x3a7ad8, 0x2fa8a0, 0xe0803a, 0x8a5ad8, 0x3ab86a, 0xd8486a, 0x3a9ad8, 0xd8b83a, 0x5a6ad8];
  const colTex = texPlane(1, 1, (g, w, h) => { g.fillStyle = '#ffffff'; g.fillRect(0, 0, w, h); g.fillStyle = 'rgba(0,0,0,.10)'; for (let i = 0; i < 16; i++) g.fillRect(0, i * h / 16, w, 3) }, { cw: 128 });
  const P9 = POS.map((p, i) => {
    const col = grp(S, [p[0], 0, p[1]]); const body = mk(col, new THREE.BoxGeometry(1.3, 1, 1.3), Mt(colHue[i], .45, .1, { map: colTex }), [0, .5, 0]); mk(col, new THREE.BoxGeometry(1.36, .08, 1.36), Mt(0xffffff, .3, .2), [0, 0, 0]);
    const m = person({ skin: skins[i], hair: hairs[i], cloth: cloths[i], pants: pants[i], shoe: i % 2 ? 0xf0f0f0 : 0x20202a }); m.scale.setScalar(1.25); S.add(m); const cr = grp(S); const gold = Mt(0xffd04a, .2, .9, { emissive: 0x7a5000, emissiveIntensity: .4 });
    mk(cr, new THREE.CylinderGeometry(.13, .11, .09, 20, 1, true), Mt(0xffd04a, .2, .9, { side: THREE.DoubleSide, emissive: 0x7a5000, emissiveIntensity: .4 }), [0, .045, 0]); for (let k = 0; k < 5; k++) { const a = k / 5 * 6.283; mk(cr, new THREE.ConeGeometry(.034, .12, 8), gold, [Math.cos(a) * .12, .13, Math.sin(a) * .12]); mk(cr, new THREE.SphereGeometry(.018, 8, 6), Mt(0xff3a5a, .2, .1, { emissive: 0x801020, emissiveIntensity: .8 }), [Math.cos(a) * .12, .2, Math.sin(a) * .12]) } cr.scale.setScalar(1.9);
    return { col, body, m, cr, h: p[2], x: p[0], z: p[1], v: (rnd() - .5), ds: rnd() * .18, sp: [(rnd() - .5) * 4, 5 + rnd() * 3, 1 + rnd() * 3], i } });
  // average line + zone
  const lineM = new THREE.MeshBasicMaterial({ color: 0xff2a3a }); const line = mk(S, new THREE.BoxGeometry(17, .16, .16), lineM, [0, LINE_Y, -4.7]); line.castShadow = false;
  const zone = mk(S, new THREE.PlaneGeometry(17, 1), new THREE.MeshBasicMaterial({ color: 0xff2a3a, transparent: true, opacity: .16, depthWrite: false, side: THREE.DoubleSide }), [0, LINE_Y / 2, -4.7]); zone.scale.y = LINE_Y; zone.castShadow = false;
  const lab = new THREE.Mesh(new THREE.PlaneGeometry(3.4, .8), new THREE.MeshBasicMaterial({ map: texPlane(3.4, .8, (g, w, h) => { g.fillStyle = 'rgba(255,42,58,1)'; g.fillRect(0, 0, w, h); g.fillStyle = '#fff'; g.font = '800 120px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('AVERAGE', w / 2, h / 2 + 6) }, { cw: 512 }) })); lab.position.set(-5.6, LINE_Y + .6, -4.65); S.add(lab);
  const lg = glow(0xff4a5a, 7, .55); S.add(lg);
  const dust = []; for (let i = 0; i < 12; i++) { const s = glow(0xcdd6e6, 1, 0); S.add(s); dust.push(s) } const boom = new THREE.PointLight(0xffc890, 0, 30); S.add(boom);
  const cam = rig([[0, [-4.6, 1.6, 4.0], [0, 5.0, -6], 58], [1.8, [-1.6, 2.6, 3.4], [1.4, 5.3, -6], 52], [3.6, [4.4, 3.6, 3.0], [0, 5.3, -6], 48], [5.4, [3.0, 5.2, -.8], [.6, 5.8, -6.5], 40], [7.0, [.9, 5.9, -2.9], [0, 6.1, -6], 27], [8.4, [-.4, 4.6, 1.0], [0, 4.4, -6], 46], [9.3, [0, 3.8, 5.0], [0, 3.0, -6], 58], [10.1, [0, 3.8, 7.2], [0, 2.4, -6], 62]]);
  const d = new THREE.Object3D();
  return (u) => {
    const t = CURT, tt = t - IMP;
    P9.forEach((p, i) => {
      const e = Math.max(0, tt - p.ds), drop = e > 0 ? Math.min(p.h, 3.5 * e * e * 3.2) : 0; const y = p.h - drop;
      p.body.scale.y = Math.max(.01, y); p.body.position.y = y / 2; p.m.position.set(p.x + (e > 0 ? p.v * .4 * Math.min(e, 1) : 0), y, p.z); p.m.rotation.set(e > 0 ? Math.min(e * 1.2, 1.1) * p.v * 2 : 0, 0, e > 0 ? p.v * Math.min(e, 1) * 1.5 : 0);
      p.m.userData.update(t + i, 'stand'); const J = p.m.userData.J; const k = i === 2 ? 1 : (i % 2); const bob = Math.sin(t * 4 + i * 1.7);
      if (e > 0) { rot(J.rSh, -1.5 + 2 * Math.sin(e * 14), 0, -1.2); rot(J.lSh, -1.5 - 2 * Math.sin(e * 14 + 1), 0, 1.2); rot(J.rEl, -.3); rot(J.lEl, -.3); rot(J.head, .3, 0, 0) }
      else if (k) { rot(J.rSh, .2, 0, -.6); rot(J.lSh, .2, 0, .6); rot(J.rEl, -1.5); rot(J.lEl, -1.5); rot(J.head, -.25 + .04 * bob, .2 * Math.sin(t * .8 + i), 0); rot(J.spine, -.08, 0, 0) }
      else { rot(J.rSh, -2.6 + .25 * bob, 0, -.35); rot(J.lSh, -2.6 - .25 * bob, 0, .35); rot(J.rEl, -.25); rot(J.lEl, -.25); rot(J.head, -.12, .25 * Math.sin(t * 1.3 + i), 0); rot(J.hips, 0, 0, 0); p.m.userData.J.hips.position.y = .98 + .035 * Math.abs(bob) }
      p.m.updateMatrixWorld(true); const hw = new V3(); J.head.getWorldPosition(hw);
      if (tt <= 0) { p.cr.position.set(hw.x, hw.y + .33, hw.z); p.cr.rotation.set(0, 0, 0); p.cr.userData.p0 = hw.clone() } else { const p0 = p.cr.userData.p0 || hw; const ec = tt; p.cr.position.set(p0.x + p.sp[0] * ec, p0.y + .33 + p.sp[1] * ec - 5 * 9.8 * .5 * ec * ec * .2 * 1, p0.z + p.sp[2] * ec); if (p.cr.position.y < .1) p.cr.position.y = .1; p.cr.rotation.set(ec * 8, ec * 5, ec * 6) }
    });
    const ly = LINE_Y + (tt > 0 ? 5.5 * ease(seg(tt, 0, .7)) : 0); line.position.y = ly; zone.scale.y = ly; zone.position.y = ly / 2; lab.position.y = ly + .6; lg.position.set(0, ly, -4.6); lg.scale.set(14, 3, 1);
    dust.forEach((s, i) => { s.visible = tt > .1; if (tt <= .1) return; const e = tt - .1, a = (i / 12 - .5) * 11; s.position.set(a, .4 + e * 1.2, -6.5 + (i % 3) * 1.5); s.scale.setScalar(2.4 + e * 4); s.material.opacity = .4 * Math.exp(-e * 2.5) }); boom.position.set(0, 2.5, -4); boom.intensity = tt > .1 ? 90 * Math.exp(-(tt - .1) * 4) : 0;
    cam(t); shakeAt(t, IMP, .1, 3, 70); shakeAt(t, IMP + .35, .12, 3.5, 85); finish(t);
  };
};

})();
