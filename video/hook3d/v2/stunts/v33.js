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

T.v33 = (P) => {
  const lt = room({ key: 2.8 }); S.userData.blurN = t => ((t > 8.6 && t < 9.5) ? 4 : 1); S.userData.bloom = { strength: .5, radius: .7, threshold: .88 };
  lt.key.color.set(0xfff0d0); lt.key.position.set(5, 12, 7);
  const sun = glow(0xffd890, 9, .55); sun.position.set(6, 9.5, -21); S.add(sun); const sun2 = glow(0xfff4d0, 3, .7); sun2.position.set(6, 9.5, -20.5); S.add(sun2);
  const guy = person({ skin: 0x8d5a3b, hair: 0x120c08, cloth: 0xf2c230, pants: 0x2a3550, shoe: 0x2a2a30 }); S.add(guy);
  // puddle
  const pud = mk(S, new THREE.CircleGeometry(1.5, 40), Mt(0x20407a, .05, .6), [0, .02, 0], [-Math.PI / 2, 0, 0]); pud.castShadow = false;
  // umbrella
  const umb = grp(S); const UR = 1.35;
  const ut = texPlane(1, 1, (g, w, h) => { for (let i = 0; i < 8; i++) { g.fillStyle = i % 2 ? '#f4f4f4' : '#d8283a'; g.fillRect(i * w / 8, 0, w / 8 + 1, h) } }, { cw: 256 }); ut.wrapS = THREE.RepeatWrapping;
  const can = mk(umb, new THREE.SphereGeometry(UR, 40, 16, 0, Math.PI * 2, 0, Math.PI * .36), Mt(0xffffff, .55, 0, { map: ut, side: THREE.DoubleSide }), [0, 1.0, 0], [0, 0, 0], [1, .55, 1]);
  mk(umb, new THREE.CylinderGeometry(.03, .03, 1.7, 10), Mt(0x888a92, .3, .8), [0, .85, 0]); mk(umb, new THREE.SphereGeometry(.05, 10, 8), Mt(0xd8b050, .3, .8), [0, 1.62, 0]); mk(umb, new THREE.CylinderGeometry(.045, .045, .4, 10), Mt(0x5a3318, .5), [0, .15, 0]);
  // clipboard forecast
  const clip = mk(guy, new THREE.BoxGeometry(.34, .44, .03), Mt(0xffffff, .6, 0, { map: texPlane(.5, .66, (g, w, h) => { g.fillStyle = '#c8c6bc'; g.fillRect(0, 0, w, h); g.fillStyle = '#222'; g.font = '800 54px Arial'; g.textAlign = 'center'; g.fillText('FORECAST', w / 2, 70); g.fillStyle = '#c8202e'; g.beginPath(); g.moveTo(150, 110); g.lineTo(100, 230); g.lineTo(135, 230); g.lineTo(110, 320); g.lineTo(175, 200); g.lineTo(140, 200); g.closePath(); g.fill(); g.font = '800 60px Arial'; g.fillText('STORM', w / 2, 300); g.fillStyle = '#222'; g.font = '700 44px Arial'; g.fillText('100%', w / 2, 360) }, { cw: 256 }) }));
  // cloud
  const cloud = grp(S, [0, 4.35, 0]); const CP = []; const cm = Mt(0x626b80, 1, 0, { emissive: 0x6080c0, emissiveIntensity: 0 });
  for (let i = 0; i < 26; i++) { const a = i / 26 * 6.283 * 2.3, r = .2 + (i % 6) * .36, rad = .45 + rnd() * .6; const m = mk(cloud, new THREE.SphereGeometry(1, 20, 16), cm, [Math.cos(a) * r, (i % 3) * .28 - .1 + (i > 10 ? .5 : 0), Math.sin(a) * r * .9], [0, 0, 0], [rad, rad * .78, rad]); CP.push({ m, a, r, rad, y: m.position.y, ph: rnd() * 6 }) }
  const clight = new THREE.PointLight(0xaac4ff, 0, 22); clight.position.set(0, 3.8, .8); S.add(clight);
  // rain
  const NR = 340, rm = new THREE.InstancedMesh(new THREE.CylinderGeometry(.008, .008, .5, 4), new THREE.MeshBasicMaterial({ color: 0xbfd8ff, transparent: true, opacity: .35 }), NR); rm.frustumCulled = false; S.add(rm);
  const RD = []; for (let i = 0; i < NR; i++) { const a = rnd() * 6.283, r = Math.sqrt(rnd()) * 1.75; RD.push({ x: Math.cos(a) * r, z: Math.sin(a) * r, p: rnd(), sp: 7 + rnd() * 3, r }) }
  const d = new THREE.Object3D();
  // bolts (prebuilt)
  const mkBolt = (from, to) => { const pts = []; const n = 12; for (let i = 0; i <= n; i++) { const k = i / n; pts.push(new V3(lerp(from.x, to.x, k) + (i && i < n ? (rnd() - .5) * .7 : 0), lerp(from.y, to.y, k), lerp(from.z, to.z, k) + (i && i < n ? (rnd() - .5) * .5 : 0))) } const m = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, false, 'catmullrom', .1), 40, .05, 5), new THREE.MeshBasicMaterial({ color: 0xe4eeff })); m.visible = false; m.frustumCulled = false; S.add(m); return m };
  const BOLTS = [[1.7, [1.6, 4, .4], [2.1, 0, 1.2]], [3.6, [-1.2, 4, -.4], [-2.6, 0, .4]], [5.0, [.8, 4, 1], [1.9, 0, 2.2]], [6.4, [-.5, 4, .3], [-1.9, 0, 1.8]], [6.55, [.3, 4, .3], [1.2, 0, 1.5]], [7.7, [1, 4, .2], [2.6, 0, -.6]], [8.8, [0, 4, 0], [0, 3.1, 0]]].map(([t, a, b]) => ({ t, m: mkBolt(new V3(...a), new V3(...b)) }));
  const ring = mk(S, new THREE.RingGeometry(.9, 1, 64), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, side: THREE.DoubleSide }), [0, 4.2, 0]); ring.castShadow = false;
  const puffs = []; for (let i = 0; i < 12; i++) { const s = glow(0xffffff, 1, 0); S.add(s); puffs.push(s) }
  const cam = rig([[0, [-2.4, .7, 5.0], [0, 2.5, 0], 58], [1.8, [1.8, 1.2, 4.5], [0, 2.4, 0], 52], [3.6, [3.5, 2.5, 2.4], [0, 2.7, 0], 46], [5.4, [1.2, 1.4, 3.1], [0, 1.8, 0], 36], [7.0, [-.7, 1.6, 2.8], [0, 1.7, 0], 31], [8.5, [-1.2, 1.5, 4.4], [0, 2.6, 0], 42], [9.2, [0, 1.9, 5.6], [0, 3, 0], 52], [10.1, [0, 2.2, 6.8], [0, 3.3, 0], 58]]);
  const IMP = 8.8;
  return (u) => {
    const t = CURT, tt = t - IMP;
    // man cowering under umbrella, looking up
    guy.userData.update(t, 'stand'); const J = guy.userData.J;
    const flinch = BOLTS.reduce((a, b) => Math.max(a, (t > b.t && t < b.t + .35) ? 1 - (t - b.t) / .35 : 0), 0);
    rot(J.rSh, -2.75 - .05 * flinch, 0, -.12); rot(J.rEl, -.45 + .2 * flinch); rot(J.lSh, -1.05, -.2, .2); rot(J.lEl, -1.5); rot(J.head, -.42 + .08 * flinch, .12 * Math.sin(t * 1.3), 0); rot(J.spine, .05 + .12 * flinch, 0, 0); rot(J.rKn, .15 + .2 * flinch); rot(J.lKn, .15 + .2 * flinch); rot(J.rHp, -.1 * flinch); rot(J.lHp, -.1 * flinch);
    guy.position.y = -.05 * flinch;
    guy.updateMatrixWorld(true); const wp = new V3(); J.rWr.getWorldPosition(wp); const lw = new V3(); J.lWr.getWorldPosition(lw); guy.worldToLocal(lw); clip.position.copy(lw).add(new V3(-.02, .1, .1)); clip.rotation.set(-.2, 0, 0);
    // umbrella: pops/inverts at strike
    umb.position.set(wp.x, wp.y - .3, wp.z); const pop = seg(t, IMP, IMP + .5); umb.rotation.set(0, t * 0, 0); can.scale.set(1, .55 * (1 - 1.6 * pop * (1 - 0)), 1); umb.position.y += 3 * pop * pop; umb.rotation.z = .8 * pop; umb.rotation.x = .5 * pop; umb.visible = t < IMP + 1.0;
    // cloud
    const cs = tt > 0 ? 1 + .35 * ease(seg(tt, 0, .2)) : 1, ca = tt > 0 ? 1 - seg(tt, .12, .4) : 1; cloud.visible = ca > .01; cloud.position.set(.15 * Math.sin(t * .8), 4.3 + .06 * Math.sin(t * 1.3), .1 * Math.cos(t * .6)); cloud.scale.setScalar(cs);
    CP.forEach(c => { c.m.position.y = c.y + .06 * Math.sin(t * 1.7 + c.ph); c.m.scale.set(c.rad * (1 + .04 * Math.sin(t * 2 + c.ph)), c.rad * .78, c.rad) }); cm.opacity = 1; cm.transparent = ca < 1; cm.opacity = ca;
    let fl = 0; BOLTS.forEach(b => { const e = t - b.t, on = e > 0 && e < .18 + (b.t > 8 ? .12 : 0); b.m.visible = on && ((Math.floor(e * 60) % 4) !== 1); if (on) fl = Math.max(fl, 1 - e / .22) }); cm.emissiveIntensity = fl * 1.6 + .08 * Math.sin(t * 30) * (fl > 0 ? 1 : 0); clight.intensity = fl * 90; sun.material.opacity = .55 + (tt > 0 ? 1.6 * Math.min(1, tt * 3) : 0);
    // rain
    RD.forEach((q, i) => { const topY = 3.9; const p = (q.p + t * q.sp / 4.2) % 1; let y = topY - p * (topY); const under = q.r < UR * .95; if (under && y < 3.05 + .0) y = 3.05 + (1 - p) * 0; const stop = under ? 3.05 : 0; let yy = topY - ((q.p + t * q.sp / 4.2) % 1) * (topY - stop); d.position.set(q.x + .08 * Math.sin(i), yy, q.z); d.rotation.set(0, 0, .08); d.scale.set(1, tt > .1 ? 0 : 1, 1); d.updateMatrix(); rm.setMatrixAt(i, d.matrix) }); rm.instanceMatrix.needsUpdate = true;
    ring.material.opacity = tt > 0 ? .9 * (1 - seg(tt, 0, .5)) : 0; ring.scale.setScalar(1 + (tt > 0 ? tt * 16 : 0)); ring.lookAt(CAM.position);
    puffs.forEach((s, i) => { s.visible = tt > 0; if (tt <= 0) return; const a = i / 12 * 6.283; s.position.set(Math.cos(a) * tt * 5, 4.3 + Math.sin(i * 2) * tt * 2, Math.sin(a) * tt * 5 * .6); s.scale.setScalar(2 + tt * 8); s.material.opacity = .8 * (1 - seg(tt, .1, .9)) });
    cam(t); shakeAt(t, IMP, .15, 4, 80); BOLTS.forEach(b => shakeAt(t, b.t, .02, 12, 90)); finish(t);
  };
};

})();
