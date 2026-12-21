(() => {
// ---- shared helpers for v37-v43 (inlined per file, wrapped in an IIFE) ----
if (!ENVS['undefined']) ENVS['undefined'] = ENVS.hall;   // stunt templates have no env mapping in scenes2.js
const V3 = THREE.Vector3, PI = Math.PI;
const sstep = (a, b, x) => { x = cl((x - a) / (b - a)); return x * x * (3 - 2 * x) };
function baseRoom(o = {}) {
  S.background = new THREE.Color(o.bg ?? 0x0d3fa8); S.fog = null; S.environmentIntensity = .55; R.toneMappingExposure = 1.0;
  gridRoom();
  const key = new THREE.DirectionalLight(0xffffff, o.key ?? 2.6); key.position.set(o.kx ?? 4, 12, o.kz ?? 9); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  const sc = key.shadow.camera; sc.left = -9; sc.right = 9; sc.top = 9; sc.bottom = -22; sc.far = 50; key.target.position.set(0, 0, -4); S.add(key, key.target);
  S.add(new THREE.HemisphereLight(0xcfe4ff, 0x1c3a8a, .9));
  const rim = new THREE.DirectionalLight(0x7fd2ff, 2.2); rim.position.set(-6, 6, -10); S.add(rim);
  const rim2 = new THREE.DirectionalLight(0xffd0a0, 1.2); rim2.position.set(8, 4, 6); S.add(rim2);
  S.userData.bloom = { strength: .42, radius: .65, threshold: .86 };
  const n = 260, pp = new Float32Array(n * 3); for (let i = 0; i < n; i++) { pp[i * 3] = (rnd() - .5) * 20; pp[i * 3 + 1] = rnd() * 12; pp[i * 3 + 2] = -24 + rnd() * 30 }
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pp, 3)); S.add(new THREE.Points(pg, new THREE.PointsMaterial({ color: 0xcfe6ff, size: .07, transparent: true, opacity: .7, depthWrite: false })));
  return { key };
}
const MAT = (c, r = .5, m = .05, x = {}) => new THREE.MeshStandardMaterial(Object.assign({ color: c, roughness: r, metalness: m }, x));
function add(g, m, p, castS = true) { if (p) m.position.set(p[0], p[1], p[2]); m.castShadow = castS; m.receiveShadow = true; g.add(m); return m }
const BOX = (w, h, d, c, r, m) => new THREE.Mesh(new THREE.BoxGeometry(w, h, d), MAT(c, r, m));
const CYL = (r0, r1, h, c, r, m, seg = 28) => new THREE.Mesh(new THREE.CylinderGeometry(r0, r1, h, seg), MAT(c, r, m));
const SPH = (r, c, rr, m) => new THREE.Mesh(new THREE.SphereGeometry(r, 36, 24), MAT(c, rr, m));
// continuous camera path: keys [t, px,py,pz, lx,ly,lz, fov]; C1 Hermite so the camera never "cuts"
function camVals(keys, t) {
  const n = keys.length; t = cl(t, keys[0][0], keys[n - 1][0]); let i = 0; while (i < n - 2 && t > keys[i + 1][0]) i++;
  const k0 = keys[i], k1 = keys[i + 1], dt = k1[0] - k0[0], u = cl((t - k0[0]) / dt); const km = keys[Math.max(0, i - 1)], kp = keys[Math.min(n - 1, i + 2)];
  const h00 = 2 * u ** 3 - 3 * u ** 2 + 1, h10 = u ** 3 - 2 * u ** 2 + u, h01 = -2 * u ** 3 + 3 * u ** 2, h11 = u ** 3 - u ** 2; const o = [];
  for (let c = 1; c <= 7; c++) { const m0 = (k1[c] - km[c]) / Math.max(1e-3, k1[0] - km[0]), m1 = (kp[c] - k0[c]) / Math.max(1e-3, kp[0] - k0[0]); o.push(h00 * k0[c] + h10 * dt * m0 + h01 * k1[c] + h11 * dt * m1) }
  return o;
}
function camPath(keys, t) { const o = camVals(keys, t); CAM.position.set(o[0], o[1], o[2]); CAM.lookAt(o[3], o[4], o[5]); CAM.fov = o[6]; CAM.updateProjectionMatrix() }
// camera in a moving subject's frame: keys give [side, up, fwd] for position and look point; yaw/origin of the subject
function camFollow(keys, t, org, yaw) { const o = camVals(keys, t); const F = new V3(Math.sin(yaw), 0, Math.cos(yaw)), Sd = new V3(Math.cos(yaw), 0, -Math.sin(yaw)); const w = (a, b, c) => org.clone().addScaledVector(Sd, a).addScaledVector(F, c).add(new V3(0, b, 0)); CAM.position.copy(w(o[0], o[1], o[2])); CAM.lookAt(w(o[3], o[4], o[5])); CAM.fov = o[6]; CAM.updateProjectionMatrix() }
const RJ = (j, x = 0, y = 0, z = 0) => j.rotation.set(x, y, z);
// bouncing ballistic point: returns [pos, vel] at time t (starts at t=0 with p0,v0), floor at fy, restitution e
function bounce(p0, v0, t, o = {}) {
  const g = o.g ?? 9.8, e = o.e ?? .5, fy = o.fy ?? 0, fr = o.fr ?? .85; let x = p0[0], y = p0[1], z = p0[2], vx = v0[0], vy = v0[1], vz = v0[2], tt = 0; const dt = 1 / 120;
  while (tt < t - 1e-9) { const h = Math.min(dt, t - tt); vy -= g * h; x += vx * h; y += vy * h; z += vz * h; if (y < fy) { y = fy; if (Math.abs(vy) < 1.1) vy = 0; else vy = -vy * e; vx *= fr; vz *= fr } tt += h }
  return [x, y, z, vx, vy, vz];
}
// stretch a unit cylinder (along y) between two points
const _up = new V3(0, 1, 0), _d = new V3();
function link(m, a, b, r) { _d.subVectors(b, a); const L = _d.length(); m.position.copy(a).addScaledVector(_d, .5); if (L > 1e-5) m.quaternion.setFromUnitVectors(_up, _d.multiplyScalar(1 / L)); m.scale.set(r, L, r) }
function unitCyl(c, o = {}) { const m = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 1, 8), MAT(c, o.r ?? .3, 0, o.x || {})); m.castShadow = true; return m }
function palm(f, side) { const j = f.userData.J[side < 0 ? 'rWr' : 'lWr']; return j.localToWorld(new V3(0, -.09, .03)) }
function wristW(f, side) { const j = f.userData.J[side < 0 ? 'rWr' : 'lWr']; return j.localToWorld(new V3(0, 0, 0)) }
function burstSprites(n, color, add_ = true) { const a = []; for (let i = 0; i < n; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: GT, color, transparent: true, depthWrite: false, blending: add_ ? THREE.AdditiveBlending : THREE.NormalBlending, opacity: 0 })); s.visible = false; S.add(s); a.push(s) } return a }
// radial burst at point P starting at time t0 (sprites)
function updBurst(a, P, t, t0, sp = 6, size = 1.6, life = 1.2) { const e = t - t0; a.forEach((s, i) => { s.visible = e > 0 && e < life; if (!s.visible) return; const th = i * 2.399, ph = Math.acos(1 - 2 * ((i * .618) % 1)); const d = sp * (1 - Math.exp(-e * 3)) / 3 * (.5 + (i % 5) * .15); s.position.set(P.x + Math.sin(ph) * Math.cos(th) * d, P.y + Math.cos(ph) * d * .8 + Math.max(0, e - .3) * -1.5, P.z + Math.sin(ph) * Math.sin(th) * d); s.scale.setScalar(size * (.5 + .5 * Math.min(1, e * 4)) * (1 - e / life * .4)); s.material.opacity = Math.max(0, 1 - e / life) * .9 }) }
function finishFlash(t, hit) { S.userData.whiteFlash = seg(t, 9.55, 10.08) + (t > hit && t < hit + .12 ? .55 : 0) }

// walking pose applied after f.userData.update(): phase in radians, amp 0..1
function walkPose(f, ph, amp = 1) { const J = f.userData.J, s = Math.sin(ph) * amp, c = Math.cos(ph) * amp;
  RJ(J.rHp, .55 * s, 0, -.03); RJ(J.lHp, -.55 * s, 0, .03); RJ(J.rKn, .1 + .85 * Math.max(0, -Math.sin(ph + 1.0)) * amp); RJ(J.lKn, .1 + .85 * Math.max(0, Math.sin(ph + 1.0)) * amp);
  RJ(J.rAn, -.1 * s); RJ(J.lAn, .1 * s); RJ(J.rSh, -.5 * s, 0, .1); RJ(J.lSh, .5 * s, 0, -.1); RJ(J.rEl, -.35 - .25 * Math.max(0, -s)); RJ(J.lEl, -.35 - .25 * Math.max(0, s));
  J.hips.position.y = .98 - .035 * Math.abs(c) * amp; J.hips.rotation.y = .1 * s; J.spine.rotation.y = -.1 * s; }
T.v41 = (P) => {
  baseRoom({ kx: 0, kz: 9 });
  S.userData.blurN = t => ((t > 8.4 && t < 9.5)) ? 4 : 1;
  const OPT = [{ skin: 0xe2b08a, hair: 0x3a2412, cloth: 0xc4412f, pants: 0x2a3550 }, { skin: 0x8a5a3c, hair: 0x120c08, cloth: 0x2f6fb8, pants: 0x3a3a3a }, { skin: 0xf0c8a4, hair: 0xc89a4a, cloth: 0x4a9a5a, pants: 0x2a2a44 }, { skin: 0xc58c63, hair: 0x2a1a10, cloth: 0xe0b030, pants: 0x30405a }, { skin: 0xe8bc98, hair: 0x5a3a24, cloth: 0x7a58b0, pants: 0x223030 }, { skin: 0x7a4a2f, hair: 0x1a120d, cloth: 0xd8d8d8, pants: 0x3a3030 }];
  const N = OPT.length, X0 = -3.2, DX = 1.3, men = OPT.map((o, i) => { const m = humanMan(o); m.rotation.order = 'YXZ'; m.rotation.y = -PI / 2; m.position.set(X0 + i * DX, 0, 0); S.add(m); return m });
  const CRATE_X = -7.4, ry = 1.05;
  const crate = new THREE.Group(); { const lc = document.createElement('canvas'); lc.width = 256; lc.height = 256; const g = lc.getContext('2d'); g.fillStyle = '#3a4150'; g.fillRect(0, 0, 256, 256); g.fillStyle = '#f2a31a'; for (let i = -2; i < 6; i++) { g.save(); g.translate(i * 64, 0); g.rotate(.5); g.fillRect(0, -50, 30, 420); g.restore() } g.fillStyle = '#1a1e28'; g.fillRect(30, 80, 196, 96); g.fillStyle = '#fff'; g.font = '800 54px Arial'; g.textAlign = 'center'; g.fillText('TEAM', 128, 144); const tx = new THREE.CanvasTexture(lc); tx.colorSpace = THREE.SRGBColorSpace;
    const sideM = MAT(0x4a5262, .5, .6); const ms = [sideM, sideM, sideM, sideM, new THREE.MeshStandardMaterial({ map: tx, roughness: .5, metalness: .4 }), sideM]; const b = new THREE.Mesh(new THREE.BoxGeometry(2.2, 2.2, 2.2), ms); b.position.y = 1.1; b.castShadow = true; b.receiveShadow = true; crate.add(b);
    const ring = new THREE.Mesh(new THREE.TorusGeometry(.28, .06, 12, 24), MAT(0xb8b8c0, .3, .9)); ring.position.set(1.12, 1.05, 0); ring.rotation.y = PI / 2; ring.castShadow = true; crate.add(ring); }
  crate.position.set(CRATE_X, 0, 0); S.add(crate);
  const NS = 40, links = []; for (let i = 0; i < NS; i++) { const m = unitCyl(0xc8a060, { r: .8 }); S.add(m); links.push(m) }
  const phone = BOX(.09, .005, .17, 0x111118, .3, .5); phone.visible = false; const scr = new THREE.Mesh(new THREE.PlaneGeometry(.075, .15), new THREE.MeshBasicMaterial({ color: 0x9fd8ff })); scr.rotation.x = -PI / 2; scr.position.y = .004; phone.add(scr); S.add(phone);
  const burst = burstSprites(30, 0xffe0a0); const dust = burstSprites(14, 0xd8d0c0, false);
  const sparks = []; 
  return (u) => {
    const t = CURT; const ALL = sstep(8.35, 8.75, t); const dead = t > 8.75;
    // crate: stays put (anchor) until everyone pulls, then rips loose toward the team
    let cx = CRATE_X; if (t > 8.6) { const e = t - 8.6; cx = CRATE_X + 1.2 * e * e * 9 * (e < 1 ? 1 : 1) }
    crate.position.x = cx; crate.rotation.z = t > 8.6 ? -.15 * sstep(8.6, 9.0, t) : 0; crate.position.y = t > 8.6 ? .3 * Math.max(0, Math.sin((t - 8.6) * 7)) : 0;
    const hands = [];
    men.forEach((m, i) => {
      m.userData.update(t + i * .7, 'stand', {}); const J = m.userData.J; const x = X0 + i * DX; m.rotation.x = 0;
      const lead = i === 0; let lean = 0, shake = 0;
      if (lead || t > 8.35) { const k = lead ? 1 : ALL; lean = -.32 * k; const w = Math.sin(t * 18 + i) * .02 * k; m.rotation.x = lean + w; RJ(J.rSh, -.85, 0, -.1); RJ(J.lSh, -.85, 0, .1); RJ(J.rEl, -.55); RJ(J.lEl, -.55); RJ(J.head, .5 * k + .15, 0, 0); RJ(J.rHp, -.5 * k, 0, -.05); RJ(J.lHp, .15 * k, 0, .05); RJ(J.rKn, .5 * k + .06); RJ(J.lKn, .25 * k + .06) }
      else {
        const hold = (side) => { RJ(side < 0 ? J.rSh : J.lSh, -.8, 0, side < 0 ? -.05 : .05); RJ(side < 0 ? J.rEl : J.lEl, -.5) };
        RJ(J.rHp, -.05, 0, -.05); RJ(J.lHp, .05, 0, .05);
        if (i === 1) { hold(1); RJ(J.rSh, -1.55, .3, -.15); RJ(J.rEl, -1.7); RJ(J.head, .5, 0, 0); phone.visible = true }                       // texting
        else if (i === 2) { hold(1); RJ(J.rSh, -2.7, 0, -.45 + .12 * Math.sin(t * 7)); RJ(J.rEl, -1.9); RJ(J.head, -.1, .2, .12) }         // scratching head
        else if (i === 3) { RJ(J.rSh, -.1, 0, -.15); RJ(J.lSh, -1.0, 0, .05); RJ(J.lEl, -.35); RJ(J.head, -.25, -.5 * Math.sin(t * .8), 0) }  // looking around
        else if (i === 4) { RJ(J.rSh, -.9, .2, -.1); RJ(J.rEl, -1.9); RJ(J.lSh, -1.0, 0, .05); RJ(J.lEl, -.35); RJ(J.head, .35, 0, 0) }      // checking watch
        else { hold(1); RJ(J.rSh, .1, 0, -.1); RJ(J.head, -.45, 0, 0); m.rotation.x = .05 * Math.sin(t) }                                  // yawning / staring up
      }
      if (dead) { const e = t - 8.75; const fall = Math.min(1, e * 1.8); m.rotation.x = -.32 - 1.2 * fall; m.position.set(x + .3 * fall + e * e * 2 * (i * .1), .55 * Math.sin(Math.min(1, e * 1.2) * PI * .5) * .0 + (1 - fall) * 0, 0) } else m.position.set(x, 0, 0);
      m.updateMatrixWorld(true); const hw = palm(m, -1).add(palm(m, 1)).multiplyScalar(.5); hands.push(hw);
    });
    // phone in man1's right hand
    { const m = men[1]; m.updateMatrixWorld(true); const p = palm(m, -1); phone.position.copy(p).add(new V3(0, .02, 0)); phone.rotation.set(0, PI / 2, 0); phone.visible = t < 8.4 }
    // rope: crate ring -> hands. sag between idle hands, straight when taut
    const pts = []; const rp = new V3(cx + 1.4, 1.05, 0); pts.push(rp);
    for (let i = 0; i < N; i++) { const h = hands[i].clone(); h.z = 0; h.y = Math.max(.8, h.y); pts.push(h) }
    const ropeY = (a, b, k, tension) => { const sag = (1 - tension) * (.1 + .12 * (b.x - a.x) / 1.0); return a.y + (b.y - a.y) * k - sag * 4 * k * (1 - k) };
    let li = 0; for (let s = 0; s < pts.length - 1; s++) { const a = pts[s], b = pts[s + 1]; const ten = s === 0 ? 1 : (s === 1 ? 1 : (t > 8.35 ? ALL : .05)); const per = Math.floor(NS / (pts.length - 1)) + 1; for (let k = 0; k < per && li < NS; k++, li++) { const k0 = k / per, k1 = (k + 1) / per; const p0 = new V3(lerp(a.x, b.x, k0), ropeY(a, b, k0, ten), 0), p1 = new V3(lerp(a.x, b.x, k1), ropeY(a, b, k1, ten), 0); links[li].visible = true; link(links[li], p0, p1, .035) } }
    for (; li < NS; li++) links[li].visible = false;
    updBurst(burst, new V3(-1.2, 1.2, 0), t, 8.8, 10, 2.0, 1.0); updBurst(dust, new V3(cx + 1.2, .4, 0), t, 8.6, 6, 2.4, 1.3);
    camPath([[0, -2.0, 1.3, 2.9, -3.2, 1.15, 0, 44], [1.6, -.4, 1.5, 3.6, -3.0, 1.25, 0, 46], [3.2, 1.6, 1.4, 4.2, 1.0, 1.1, 0, 46], [5.0, 3.8, 1.1, 4.6, 2.6, 1.15, 0, 46], [6.6, -.4, 1.9, 8.0, -.4, 1.1, 0, 54], [8.0, -3.6, 1.5, 6.6, -1.8, 1.1, 0, 54], [8.8, -2.6, 1.4, 5.4, -1.4, 1.1, 0, 52], [9.5, -1.6, 1.5, 4.4, -.8, 1.0, 0, 48], [10.12, -1.4, 1.5, 4.0, -.8, 1.0, 0, 46]], t);
    if (t > 8.6) { const e = t - 8.6, sh = .09 * Math.exp(-e * 2) * Math.sin(t * 100); CAM.position.x += sh; CAM.position.y += sh }
    finishFlash(t, 8.8);
  };
};
})();
