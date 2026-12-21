// v05 stunt (generated from shared prelude + body)
(() => {
// ---- shared helpers (inlined per stunt; scoped inside an IIFE so nothing leaks) ----
const V3 = THREE.Vector3;
const MAT = (c, r = .5, m = .05, x = {}) => new THREE.MeshStandardMaterial(Object.assign({ color: c, roughness: r, metalness: m }, x));
function room(o = {}) {
  S.background = new THREE.Color(o.bg ?? 0x0d3fa8); S.fog = null; S.environmentIntensity = .55; R.toneMappingExposure = 1.0;
  gridRoom();
  const key = new THREE.DirectionalLight(0xffffff, o.key ?? 2.6); key.position.set(4, 12, 9); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  const sc = key.shadow.camera; sc.left = -10; sc.right = 10; sc.top = 10; sc.bottom = -16; sc.far = 50; key.target.position.set(0, 0, -4); S.add(key, key.target);
  S.add(new THREE.HemisphereLight(0xcfe4ff, 0x1c3a8a, .9));
  const rim = new THREE.DirectionalLight(0x7fd2ff, 2.2); rim.position.set(-6, 6, -10); S.add(rim);
  const rim2 = new THREE.DirectionalLight(0xffd0a0, 1.2); rim2.position.set(8, 4, 6); S.add(rim2);
  S.userData.bloom = { strength: .42, radius: .65, threshold: .86 };
  const n = 220, pp = new Float32Array(n * 3); for (let i = 0; i < n; i++) { pp[i * 3] = (rnd() - .5) * 20; pp[i * 3 + 1] = rnd() * 12; pp[i * 3 + 2] = -22 + rnd() * 28 }
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pp, 3));
  S.add(new THREE.Points(pg, new THREE.PointsMaterial({ color: 0xcfe6ff, size: .06, transparent: true, opacity: .6, depthWrite: false })));
  return key;
}
// camera keyframes [t, px,py,pz, lx,ly,lz, fov] -> smooth Catmull-Rom, continuous, no cuts
function camAt(K, t) {
  let i = 0; while (i < K.length - 2 && t >= K[i + 1][0]) i++;
  const a = K[i], b = K[i + 1], p0 = K[Math.max(0, i - 1)], p3 = K[Math.min(K.length - 1, i + 2)];
  const k = cl((t - a[0]) / (b[0] - a[0])), k2 = k * k, k3 = k2 * k, out = [];
  for (let j = 1; j < 8; j++) {
    const m1 = (b[j] - p0[j]) / (b[0] - p0[0]) * (b[0] - a[0]) * .5 * (p0 === a ? 2 : 1), m2 = (p3[j] - a[j]) / (p3[0] - a[0]) * (b[0] - a[0]) * .5 * (p3 === b ? 2 : 1);
    out.push((2 * k3 - 3 * k2 + 1) * a[j] + (k3 - 2 * k2 + k) * m1 + (-2 * k3 + 3 * k2) * b[j] + (k3 - k2) * m2);
  }
  return out;
}
function setCam(K, t, shake = 0) {
  const c = camAt(K, t); CAM.fov = c[6]; CAM.position.set(c[0] + shake * Math.sin(t * 150), c[1] + shake * .8 * Math.sin(t * 131), c[2]); CAM.lookAt(c[3], c[4], c[5]); CAM.updateProjectionMatrix();
}
const smooth = x => { x = cl(x); return x * x * (3 - 2 * x) };
function setJ(f, o) { const J = f.userData.J; for (const k in o) { const v = o[k]; J[k].rotation.set(v[0] || 0, v[1] || 0, v[2] || 0) } }
function whiteout(t, extra = 0) { S.userData.whiteFlash = seg(t, 9.55, 10.08) + extra }
// physical burst: fireball glows, debris with gravity, shockwave ring, point light
function mkBurst(pos, o = {}) {
  const cols = o.cols || [0xffb347, 0xff6a1e, 0xfff0c0], dcols = o.dcols || [0xff9a2a, 0x333333];
  const gl = []; for (let i = 0; i < 14; i++) { const s = glow(cols[i % cols.length], 1, 1); S.add(s); gl.push(s) }
  const deb = []; const n = o.n || 70, dg = o.geo || new THREE.BoxGeometry(.12, .12, .03);
  for (let i = 0; i < n; i++) { const m = new THREE.Mesh(dg, MAT(dcols[i % dcols.length], .5, .1, { emissive: o.emis ?? 0, emissiveIntensity: .6 })); m.castShadow = false; S.add(m); deb.push(m) }
  const L = new THREE.PointLight(cols[0], 0, 30); S.add(L); L.position.copy(pos);
  const ring = new THREE.Mesh(new THREE.RingGeometry(.9, 1, 64), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, side: THREE.DoubleSide })); ring.position.copy(pos); S.add(ring);
  return e => {
    const on = e > 0; L.intensity = on ? Math.max(0, (o.light ?? 120) * Math.exp(-e * 3)) : 0;
    gl.forEach((s, i) => { s.visible = on && e < 1.6; if (!s.visible) return; const r = (.8 + e * 6) * (.6 + (i % 7) * .12), a = i * 2.4; s.position.set(pos.x + Math.cos(a) * r * .35, pos.y + Math.sin(i * 1.7) * r * .3, pos.z + Math.sin(a) * r * .3); s.scale.setScalar(r * (o.gs ?? .55)); s.material.opacity = Math.max(0, 1 - e / 1.2) * .8 });
    deb.forEach((m, i) => { m.visible = on; if (!on) return; const a = i * 2.39996, sp = (2.5 + (i * 7 % 11) * .5) * (o.speed || 1), up = (3 + (i % 5) * 1.3) * (o.speed || 1); let y = pos.y + up * e - 4.9 * e * e; const gnd = (o.floor ?? .06); if (y < gnd) y = gnd + Math.abs(Math.sin(e * 6 + i)) * .12 * Math.exp(-e * 1.3); m.position.set(pos.x + Math.cos(a) * sp * e * (o.flat ? 1 : .8), y, pos.z + Math.sin(a) * sp * e * .8); m.rotation.set(e * (i % 5 + 2), e * 3 + i, i) });
    ring.material.opacity = on && e < .5 ? (1 - e / .5) * .9 : 0; ring.scale.setScalar(1 + Math.max(0, e) * 14); ring.rotation.x = -Math.PI / 2 * (o.ringFlat ? 1 : 0); ring.lookAt(o.ringFlat ? new V3(pos.x, pos.y + 5, pos.z) : CAM.position);
  };
}
// quick sprite smoke/dust puff pool
function mkPuffs(n, color = 0xdddddd, additive = false) {
  const a = []; for (let i = 0; i < n; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: GT, color, transparent: true, depthWrite: false, opacity: 0, blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending })); s.visible = false; S.add(s); a.push(s) }
  return a;
}
T.v05 = (P) => {
  const key = room({ key: 1.9 }); S.userData.bloom = { strength: .22, radius: .5, threshold: .97 }; S.userData.blurN = t => (t > 7.2 && t < 9.4) ? 4 : 1;
  // checker table
  const cc = document.createElement('canvas'); cc.width = cc.height = 256; { const g = cc.getContext('2d'); for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) { g.fillStyle = (i + j) % 2 ? '#d8d0c4' : '#b02a26'; g.fillRect(i * 32, j * 32, 32, 32) } }
  const ct = new THREE.CanvasTexture(cc); ct.wrapS = ct.wrapT = THREE.RepeatWrapping; ct.repeat.set(3, 2); ct.colorSpace = THREE.SRGBColorSpace;
  const TY = .72, PZ = -2.85, PX = -.5;
  const table = new THREE.Mesh(new THREE.BoxGeometry(8, .26, 3.0), MAT(0xffffff, .85, 0, { map: ct })); table.position.set(0, TY - .13, -1.9); table.castShadow = table.receiveShadow = true; S.add(table);
  for (const [x, z] of [[-3.7, -.5], [3.7, -.5], [-3.7, -3.3], [3.7, -3.3]]) { const l = new THREE.Mesh(new THREE.CylinderGeometry(.14, .14, TY - .2, 14), MAT(0x6a4a2a, .6, 0)); l.position.set(x, (TY - .2) / 2, z); l.castShadow = true; S.add(l) }
  const plate = new THREE.Mesh(new THREE.CylinderGeometry(1.0, .75, .12, 48), MAT(0xa8aec0, .3, .1)); plate.position.set(PX, TY + .06, PZ); plate.castShadow = plate.receiveShadow = true; S.add(plate);
  const prim = new THREE.Mesh(new THREE.TorusGeometry(.99, .05, 10, 56), MAT(0xa8aec0, .3, .1)); prim.rotation.x = Math.PI / 2; prim.position.set(PX, TY + .12, PZ); S.add(prim);
  // marshmallow (rounded cylinder)
  const mmGeo = () => { const pr = []; const r = .5, h = .8, rr = .2; pr.push([0, 0]); pr.push([r - rr, 0]); for (let i = 1; i <= 8; i++) { const a = i / 8 * Math.PI / 2; pr.push([r - rr + Math.sin(a) * rr, rr - Math.cos(a) * rr]) } pr.push([r + .01, h - rr]); for (let i = 1; i <= 8; i++) { const a = i / 8 * Math.PI / 2; pr.push([r - rr + Math.cos(a) * rr + .01, h - rr + Math.sin(a) * rr]) } pr.push([0, h]); const g = new THREE.LatheGeometry(pr.map(p => new THREE.Vector2(p[0], p[1])), 48); g.computeVertexNormals(); return g };
  const mmMat = () => new THREE.MeshPhysicalMaterial({ color: 0xd9aeb8, roughness: .7, metalness: 0 });
  const mm1 = new THREE.Mesh(mmGeo(), mmMat()); mm1.castShadow = mm1.receiveShadow = true; const g1 = new THREE.Group(); g1.add(mm1); g1.position.set(PX, TY + .12, PZ); S.add(g1);
  const g2 = new THREE.Group(); const mm2 = new THREE.Mesh(mmGeo(), mmMat()); mm2.castShadow = true; g2.add(mm2); S.add(g2); const LANDX = 1.6, LANDZ = -1.7;
  // timer board
  const tc = document.createElement('canvas'); tc.width = 512; tc.height = 256; const tt = new THREE.CanvasTexture(tc);
  const board = new THREE.Mesh(new THREE.PlaneGeometry(5.2, 2.6), new THREE.MeshBasicMaterial({ map: tt, transparent: true })); board.position.set(-3.8, 3.4, -6); board.rotation.y = .45; S.add(board);
  const bframe = new THREE.Mesh(new THREE.BoxGeometry(5.5, 2.9, .2), MAT(0x1a1f33, .4, .5)); bframe.position.set(-3.8, 3.4, -6.15); bframe.rotation.y = .45; S.add(bframe);
  const drawTimer = (sec, flash) => { const g = tc.getContext('2d'); g.fillStyle = '#05070f'; g.fillRect(0, 0, 512, 256); const m = Math.floor(sec / 60), s = Math.floor(sec % 60); const txt = String(m).padStart(2, '0') + ':' + String(s).padStart(2, '0'); g.font = '800 190px "Courier New", monospace'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.shadowColor = '#ff3030'; g.shadowBlur = 30; g.fillStyle = flash ? '#ffffff' : '#ff4a3a'; g.fillText(txt, 256, 140); g.shadowBlur = 0; g.fillStyle = '#9aa4c8'; g.font = '700 34px Arial'; g.fillText('WAIT', 256, 28); tt.needsUpdate = true };
  // kid
  const kid = humanMan({ skin: 0xe0ac86, hair: 0x5a3418, cloth: 0xf2c230, pants: 0x2a4a8a, shoe: 0xd8352f, stubble: false }); kid.scale.setScalar(.85); kid.position.set(.4, 0, -3.85); kid.rotation.y = -.5; S.add(kid);
  const KJ = kid.userData.J; KJ.head.scale.setScalar(1.5);
  const reach = [2.0, 3.5, 4.7, 5.7, 6.6, 7.4, 8.0]; // creeping hand attempts
  const burst = mkBurst(new V3(LANDX, TY + .6, LANDZ), { cols: [0xffffff, 0xffb6d0, 0xffe08a], dcols: [0xff5a8a, 0xffffff, 0xffd23a, 0x5ac8ff, 0x7aff8a], n: 110, speed: 1.3, light: 14, floor: TY + .15, flat: true, emis: 0x333333 });
  const crumbs = [];
  const K = [[0, .1, 1.5, -.3, -.1, 1.3, PZ - .6, 36], [1.6, 1.2, 1.9, .6, .0, 1.2, -2.8, 42], [3.2, -2.6, 2.0, .6, 0, 1.2, -2.8, 46], [4.8, -1.0, 2.1, 1.0, -2.8, 2.3, -5.5, 48], [6.2, 2.4, 1.9, .2, 0, 1.2, -2.8, 44], [7.6, .6, 2.1, 2.6, .5, 1.1, -2.4, 44], [8.6, .2, 2.2, 3.4, 1.0, 1.0, -2.3, 46], [9.4, .2, 2.0, 2.6, 1.0, .9, -2.3, 42], [10.2, .3, 1.9, 2.2, 1.0, 1.0, -2.3, 40]];
  const FALLT = 8.65, H0 = 13; const fy = t => t < FALLT ? TY + .12 + H0 - 4.9 * Math.pow(Math.max(0, t - (FALLT - Math.sqrt(2 * H0 / 9.8))), 2) : TY + .12;
  return (u) => {
    const t = CURT, s = Math.sin;
    // timer: 15:00 -> 00:00 by 8.5
    const sec = Math.max(0, 900 * (1 - seg(t, .3, 8.5))); drawTimer(sec, t > 8.5 && ((t * 8 | 0) % 2 === 0));
    // kid
    kid.userData.update(t, 'stand'); KJ.head.scale.setScalar(1.5);
    let ra = 0, hn = 0; reach.forEach((r, i) => { const d = t - r, w = .55 - i * .02; if (d > 0 && d < w + .4) { ra = Math.max(ra, d < w * .5 ? smooth(d / (w * .5)) : 1 - smooth((d - w * .5) / (w * .5 + .4))); if (d > w * .5) hn = Math.max(hn, Math.sin(Math.min(1, (d - w * .5) / .6) * Math.PI)) } });
    const tw = .5 + .5 * s(t * 7), sq = Math.min(1, t / 2);
    const win = t > FALLT;
    setJ(kid, { rSh: [-1.55 * ra - .3 * (1 - ra), .1, .35 * (1 - ra)], lSh: [-.3 - .2 * s(t * 3) * sq, 0, -.3], rEl: [-.2 * ra - .8 * (1 - ra)], lEl: [-.9], spine: [.35 + .25 * ra + .06 * s(t * 4) * sq, 0, 0], neck: [.1, 0, 0], head: [.12, .35 * s(t * 14) * hn, 0], rHp: [-.1, 0, -.04], lHp: [-.1, 0, .04], rKn: [.1], lKn: [.1] });
    if (win) { const q = t - FALLT; setJ(kid, { rSh: [-.4, 0, 2.7], lSh: [-.4, 0, -2.7], rEl: [-.2], lEl: [-.2], spine: [-.1, 0, 0], head: [-.25, 0, 0], neck: [-.1, 0, 0] }); kid.position.y = Math.max(0, 1.1 * (1 - Math.pow(q / .55 - 1, 2))) * (q < 1.1 ? 1 : .0) + Math.abs(s(q * 7)) * .12 * (q > 1.1 ? 1 : 0) }
    // marshmallow 1: jelly fidgets when the hand nears + landing impact
    let sx = 1, sy = 1, tilt = 0; reach.forEach(r => { const d = t - r; if (d > .2 && d < 1) { const w = Math.exp(-(d - .2) * 5) * s((d - .2) * 24); sy += .05 * w; sx -= .03 * w } });
    const hit = t - FALLT; if (hit > 0 && hit < 1.2) { const w = Math.exp(-hit * 4.5) * s(hit * 26); sy += .08 * w; sx -= .05 * w; tilt = -.05 * w }
    g1.scale.set(sx, sy, sx); g1.rotation.z = tilt; g1.position.y = TY + .12; plate.position.y = TY + .06 - (hit > 0 && hit < .3 ? .03 * s(hit / .3 * 3.14) : 0);
    // marshmallow 2 fall + squash-bounce
    const y2 = fy(t); g2.position.set(LANDX, y2, LANDZ); let sq2 = 1, sh2 = 1;
    if (t >= FALLT) { const q = t - FALLT; const w = Math.exp(-q * 5) * Math.cos(q * 22); sh2 = 1 - .35 * w * (q < .6 ? 1 : 0); sq2 = 1 + .22 * w * (q < .6 ? 1 : 0); const hop = q < .5 ? Math.abs(s(q * 14)) * .5 * Math.exp(-q * 5) : 0; g2.position.y += hop }
    g2.scale.set(sq2, sh2, sq2); g2.rotation.set(t < FALLT ? t * 1.4 : 0, t < FALLT ? t * 2.3 : 0, t < FALLT ? .5 * s(t * 3) : 0); g2.visible = t > FALLT - 1.6;
    burst(t - FALLT);
    setCam(K, t, hit > 0 && hit < .7 ? .12 * Math.exp(-hit * 3) : 0);
    whiteout(t, hit > 0 && hit < .1 ? .3 : 0);
  };
};
})();
