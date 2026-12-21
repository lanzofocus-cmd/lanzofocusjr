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

T.v34 = (P) => {
  const lt = room({}); S.userData.blurN = t => ((t > 8.4 && t < 9.5) || (t > 2.5 && t < 5.2)) ? 4 : 1; S.userData.bloom = { strength: .45, radius: .65, threshold: .9 };
  const WC = new V3(0, 0, -5), IMP = 8.8, NP = 37, TW = 1.1; const wheelA = t => 1.0 * t + .5;
  // table + wheel
  mk(S, new THREE.CylinderGeometry(3.7, 3.9, .6, 64), Mt(0x3a1410, .35, .1), [WC.x, .3, WC.z]); mk(S, new THREE.TorusGeometry(3.75, .13, 12, 80), Mt(0xe0b040, .25, .9), [WC.x, .62, WC.z], [Math.PI / 2, 0, 0]);
  mk(S, new THREE.RingGeometry(2.45, 3.45, 64), Mt(0x1a0a06, .25, .3, { side: THREE.DoubleSide }), [WC.x, .63, WC.z], [-Math.PI / 2, 0, 0]).castShadow = false;
  const wheel = grp(S, [WC.x, .66, WC.z]);
  for (let i = 0; i < NP; i++) { const a0 = i / NP * Math.PI * 2, col = i === 0 ? 0x0f8a3a : (i % 2 ? 0xb00020 : 0x16161c); const g = new THREE.RingGeometry(1.55, 2.45, 1, 1, a0, Math.PI * 2 / NP * .94); const m = mk(wheel, g, Mt(col, .35, .1, { side: THREE.DoubleSide, emissive: col, emissiveIntensity: i % 2 ? .12 : .02 }), [0, 0, 0], [-Math.PI / 2, 0, 0]); m.castShadow = false; m.receiveShadow = true; mk(wheel, new THREE.BoxGeometry(.9, .06, .035), Mt(0xe0b040, .25, .9), [Math.cos(a0) * 2.0, .03, -Math.sin(a0) * 2.0], [0, a0, 0]) }
  mk(wheel, new THREE.CylinderGeometry(.9, 1.5, .35, 40), Mt(0x5a2a1a, .3, .2), [0, .17, 0]); mk(wheel, new THREE.CylinderGeometry(.28, .5, .8, 24), Mt(0xe0b040, .22, .95), [0, .6, 0]); mk(wheel, new THREE.SphereGeometry(.22, 18, 14), Mt(0xe0b040, .2, 1), [0, 1.1, 0]);
  for (let k = 0; k < 4; k++) mk(wheel, new THREE.CapsuleGeometry(.05, .8, 4, 8), Mt(0xe0b040, .25, .95), [Math.cos(k * 1.5708) * .4, .6, Math.sin(k * 1.5708) * .4], [0, 0, 0]).rotation.set(Math.PI / 2, 0, k * 1.5708);
  const bm = Mt(0xffffff, .08, .2, { emissive: 0xffffff, emissiveIntensity: .25 }); const ballM = mk(S, new THREE.SphereGeometry(.24, 20, 16), bm); const bGlow = glow(0xffffff, .9, .6); S.add(bGlow);
  const RP = 17, BP = 12; const pang = i => i / NP * Math.PI * 2 + Math.PI * 2 / NP * .47;
  const wpos = (t, i, r) => { const a = wheelA(t) + pang(i); return new V3(WC.x + Math.cos(-a) * r * 1, .66, WC.z + Math.sin(-a) * r) };
  const ballAt = t => { const e = IMP - t; const ths = pang(RP) + wheelA(IMP) + 0; const ang = ths + (-(e * 2.6) - .32 * e * e) * -1; /* positive angles = wheel dir */
    const rr = lerp(3.0, 2.0, ease(seg(t, 7.0, IMP))); let y = .83; let hop = 0; if (t > 7.5) { const k = seg(t, 7.5, IMP); hop = .22 * Math.abs(Math.sin(k * Math.PI * 4.5)) * (1 - k * .85) } y = lerp(.83, .83, 0) - .16 * seg(t, 7.0, IMP) + hop; if (t >= IMP) { y = .83 - .16 - 0 + 0 }
    const a2 = ths - (-(e * 2.6) - .32 * e * e) * -1 * 0 + ((e * 2.6) + .32 * e * e) * 1; return new V3(WC.x + Math.cos(-a2) * rr, y, WC.z + Math.sin(-a2) * rr) };
  // red chips tower
  const chipTex = texPlane(1, 1, (g, w, h) => { g.fillStyle = '#c4162a'; g.fillRect(0, 0, w, h); g.fillStyle = '#f4f0e8'; for (let i = 0; i < 8; i++) { g.save(); g.translate(w / 2, h / 2); g.rotate(i * Math.PI / 4); g.fillRect(-18, -h / 2, 36, 60); g.restore() } g.beginPath(); g.arc(w / 2, h / 2, w * .3, 0, 6.3); g.strokeStyle = '#f4f0e8'; g.lineWidth = 10; g.stroke() }, { cw: 256 });
  const mkChip = (col) => { const g = grp(S); mk(g, new THREE.CylinderGeometry(.7, .7, .22, 40), [Mt(col === 'r' ? 0xc4162a : 0x16161c, .4), Mt(0xffffff, .4, 0, { map: chipTex, color: col === 'r' ? 0xffffff : 0x555560 }), Mt(0xffffff, .4, 0, { map: chipTex, color: col === 'r' ? 0xffffff : 0x555560 })]); return g };
  const reds = []; for (let i = 0; i < 5; i++) reds.push(mkChip('r')); const black = mkChip('b'); const CS = new V3(-.4, 0, 1.8);
  const man = person({ skin: 0xe8b896, hair: 0x8a6a3a, cloth: 0x2a2a38, pants: 0x4a4a58, shoe: 0xf0f0f0 }); man.position.set(.2, 0, -9.6); S.add(man);
  const fx = bursts(260, [0xd01830, 0x16161c, 0xe0b040, 0xffffff], .16), redL = new THREE.PointLight(0xff2a3a, 0, 30); S.add(redL); const ring = mk(S, new THREE.RingGeometry(.92, 1, 64), new THREE.MeshBasicMaterial({ color: 0xffd0d0, transparent: true, opacity: 0, side: THREE.DoubleSide }), [WC.x, .9, WC.z], [-Math.PI / 2, 0, 0]); ring.castShadow = false;
  const cam = rig([[0, [1.4, 3.4, 6.8], [-.2, .4, -2.2], 54], [1.8, [-2.0, 3.0, 5.4], [.1, .4, -3.2], 50], [3.6, [-4.4, 3.4, 1.8], [0, .5, -4.8], 46], [5.4, [-2.4, 3.8, -.8], [.2, 1.5, -9.3], 34], [7.0, [1.7, 2.6, -6.8], [.2, 1.65, -9.4], 30], [8.5, [1.5, 3.9, -2.3], [0, .7, -5.0], 44], [9.3, [.7, 4.8, .2], [0, .3, -5], 54], [10.1, [0, 6.2, 2], [0, 0, -5], 62]]);
  return (u) => {
    const t = CURT, tt = t - IMP; wheel.rotation.y = -wheelA(t) * 1;
    // chips drop on stack
    reds.forEach((c, i) => { const t0 = -.1 + i * .8, e = t - t0; const top = (.11 + i * .23) * 1.35; let y = 40, wob = 0; if (e > 0) { const [yy] = ball(8, 0, e, 14, .28, top); y = yy; wob = (1 - cl(e / 1.0)) * .18 * Math.sin(e * 22 + i) } c.position.set(CS.x + (i % 2 ? .05 : -.04), y, CS.z); c.rotation.set(wob, i, wob * .6); c.scale.setScalar(1.35) });
    // man
    man.userData.update(t, 'stand'); const J = man.userData.J, hold = t < 5.5;
    const thrown = seg(t, 5.5, 6.4); man.rotation.y = 0; rot(J.head, .05 + (t < 5.5 ? .02 : 0), -.35 * Math.sin(t * .9), 0);
    const tossK = t > 5.4 && t < 5.9 ? Math.sin((t - 5.4) / .5 * Math.PI) : 0;
    if (t < 5.9) { rot(J.rSh, -1.1 - .4 * tossK, -.1, -.08); rot(J.lSh, -1.1 - .4 * tossK, .1, .08); rot(J.rEl, -.9 + .5 * tossK); rot(J.lEl, -.9 + .5 * tossK) } else { rot(J.rSh, -.6, 0, -.25); rot(J.lSh, -.6, 0, .25); rot(J.rEl, -.5); rot(J.lEl, -.5); rot(J.head, -.1, 0, 0); if (tt > 0) { rot(J.rSh, -2.2, 0, -.7); rot(J.lSh, -2.2, 0, .7); rot(J.rEl, -.3); rot(J.lEl, -.3); rot(J.head, -.4, 0, 0) } }
    man.updateMatrixWorld(true); const hp = new V3(), hp2 = new V3(); J.rWr.getWorldPosition(hp); J.lWr.getWorldPosition(hp2); const hc = hp.add(hp2).multiplyScalar(.5); hc.z += .35; hc.y += .0;
    if (t < 5.5) { black.position.copy(hc); black.rotation.set(Math.PI / 2, 0, 0) }
    else { const T0 = 5.55, T1 = 6.5; const k = seg(t, T0, T1); const tgt = wpos(T1, BP, 2.0); tgt.y = .66 + .11; const p0 = hc.clone().set(0.2, 1.3, -9.0); const T = T1 - T0, e = Math.min(t - T0, T); const g = 9.8; const v0 = tgt.clone().sub(p0).multiplyScalar(1 / T); v0.y = (tgt.y - p0.y + .5 * g * T * T) / T; if (t < T1) { black.position.set(p0.x + v0.x * e, p0.y + v0.y * e - .5 * g * e * e, p0.z + v0.z * e); black.rotation.set(Math.PI / 2 - 1.4 * k, e * 9, 0) } else { const q = wpos(t, BP, 2.0); const b = (1 - cl((t - T1) / .5)) * .12 * Math.sin((t - T1) * 28); black.position.set(q.x, .77 + Math.max(0, b), q.z); black.rotation.set(b, 0, 0) } }
    // ball
    const bp = ballAt(Math.min(t, IMP)); const bq = t > IMP ? wpos(t, RP, 2.0) : bp; if (t > IMP) bq.y = .72; ballM.position.copy(bq); bGlow.position.copy(bq);
    // payoff
    fx.set(tt > 0 ? tt : 0, [wpos(t, RP, 2.0).x, .9, wpos(t, RP, 2.0).z], 4.8, 8, 9, 1); redL.position.set(WC.x, 2.2, WC.z); redL.intensity = tt > 0 ? 140 * Math.exp(-tt * 2.5) : 0; ring.material.opacity = tt > 0 ? .9 * (1 - seg(tt, 0, .8)) : 0; ring.scale.setScalar(.5 + (tt > 0 ? tt * 9 : 0));
    cam(t); shakeAt(t, IMP, .14, 3.5, 80); finish(t);
  };
};

})();
