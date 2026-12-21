(() => {
const V3 = THREE.Vector3;
const mat = (c, r = .5, m = 0, x = {}) => new THREE.MeshStandardMaterial(Object.assign({ color: c, roughness: r, metalness: m }, x));
const add = (par, geo, m, pos = [0, 0, 0], rot = [0, 0, 0], sc = [1, 1, 1]) => { const o = new THREE.Mesh(geo, m); o.position.set(...pos); o.rotation.set(...rot); o.scale.set(...sc); o.castShadow = o.receiveShadow = true; par.add(o); return o };
const lathe = (pr, seg = 40) => new THREE.LatheGeometry(pr.map(p => new THREE.Vector2(p[0], p[1])), seg);
const mix = (a, b, k) => new THREE.Color(a).lerp(new THREE.Color(b), cl(k));
const sm = (a, b, x) => { const k = seg(x, a, b); return k * k * (3 - 2 * k) };
function stage(o = {}) {
  S.background = new THREE.Color(0x0d3fa8); S.fog = null; S.environmentIntensity = .55; R.toneMappingExposure = 1.0;
  gridRoom(); const key = new THREE.DirectionalLight(0xffffff, 2.6); key.position.set(4, 12, 9); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  const sc = key.shadow.camera; sc.left = -9; sc.right = 9; sc.top = 9; sc.bottom = -22; sc.far = 50; key.target.position.set(0, 0, -6); S.add(key, key.target);
  S.add(new THREE.HemisphereLight(0xcfe4ff, 0x1c3a8a, .9)); const rim = new THREE.DirectionalLight(0x7fd2ff, 2.2); rim.position.set(-6, 6, -10); S.add(rim);
  const rim2 = new THREE.DirectionalLight(0xffd0a0, 1.2); rim2.position.set(8, 4, 6); S.add(rim2); S.userData.bloom = { strength: .42, radius: .65, threshold: .86 };
  const n = 220, pp = new Float32Array(n * 3); for (let i = 0; i < n; i++) { pp[i * 3] = (rnd() - .5) * 20; pp[i * 3 + 1] = rnd() * 12; pp[i * 3 + 2] = -24 + rnd() * 30 }
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pp, 3)); S.add(new THREE.Points(pg, new THREE.PointsMaterial({ color: 0xcfe6ff, size: .07, transparent: true, opacity: .7, depthWrite: false })));
  return key;
}
// continuous camera through keyframes [t,[pos],[look],fov] (Catmull-Rom, no cuts)
function rig(K) {
  const cr = (a, b, c, d, k) => .5 * (2 * b + (-a + c) * k + (2 * a - 5 * b + 4 * c - d) * k * k + (-a + 3 * b - 3 * c + d) * k * k * k);
  return t => {
    let i = 0; while (i < K.length - 2 && t >= K[i + 1][0]) i++;
    const k = cl((t - K[i][0]) / (K[i + 1][0] - K[i][0])), g = j => K[Math.max(0, Math.min(K.length - 1, j))];
    const f = (idx, c) => cr(g(i - 1)[idx][c], g(i)[idx][c], g(i + 1)[idx][c], g(i + 2)[idx][c], k);
    CAM.position.set(f(1, 0), f(1, 1), f(1, 2)); CAM.lookAt(f(2, 0), f(2, 1), f(2, 2));
    CAM.fov = cr(g(i - 1)[3], g(i)[3], g(i + 1)[3], g(i + 2)[3], k); CAM.updateProjectionMatrix();
  };
}
const sparks = (n, col = 0xffd27a, size = .35) => { const a = []; for (let i = 0; i < n; i++) { const s = glow(col, size, 0); s.visible = false; S.add(s); a.push(s) } return a };
const whiteout = t => { S.userData.whiteFlash = seg(t, 9.55, 10.08) };
const vtxBend = (g, f) => { const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const v = f(p.getX(i), p.getY(i), p.getZ(i)); p.setXYZ(i, v[0], v[1], v[2]) } g.computeVertexNormals(); return g };
const txt = (lines, w = 512, h = 512, bg = '#f4f1e8', fg = '#222', font = 'bold 90px Arial') => { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); g.fillStyle = bg; g.fillRect(0, 0, w, h); g.fillStyle = fg; g.font = font; g.textAlign = 'center'; g.textBaseline = 'middle'; lines.forEach((l, i) => g.fillText(l, w / 2, h / 2 + (i - (lines.length - 1) / 2) * 100)); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t };
function longHair(m, c = 0x5a2d12) { const hm = mat(c, .45, .05); const h = m.userData.J.head;
  add(h, new THREE.SphereGeometry(.1, 24, 18), hm, [0, .0, -.05], [0, 0, 0], [1.1, 2.2, .95]); add(h, new THREE.SphereGeometry(.07, 16, 12), hm, [.095, .05, .01], [0, 0, 0], [.6, 1.6, .9]); add(h, new THREE.SphereGeometry(.07, 16, 12), hm, [-.095, .05, .01], [0, 0, 0], [.6, 1.6, .9]); }
const pk = (a, b, k) => { k = cl(k); k = k * k * (3 - 2 * k); return a + (b - a) * k };
T.v50 = (P) => {
  stage(); S.userData.blurN = t => ((t > 8.2 && t < 9.7)) ? 4 : 1;
  const PY = 3.0, A = .025, SPD = 1.35, Z0 = 4.5, g = 9.8;
  const zAt = t => Z0 - SPD * t - A * t * t; const TE = 8.3, EDGE = zAt(TE);
  const water = mat(0x2a9be6, .08, .25, { transparent: true, opacity: .93, emissive: 0x0a4aa0, emissiveIntensity: .35 });
  // platform
  add(S, new THREE.BoxGeometry(5.4, PY, 18), mat(0x9fb0d0, .6, .1), [0, PY / 2, (8.0 + EDGE) / 2 - .2]).scale.set(1, 1, (8.0 - EDGE) / 18);
  const flowTex = (() => { const c = document.createElement('canvas'); c.width = 256; c.height = 512; const x = c.getContext('2d'); x.fillStyle = '#ffffff'; x.fillRect(0, 0, 256, 512); x.strokeStyle = 'rgba(80,150,220,.55)'; x.lineCap = 'round'; for (let i = 0; i < 60; i++) { x.lineWidth = 2 + (i % 4); const px = (i * 97) % 256, py = (i * 211) % 512, L = 40 + (i * 37) % 120; x.beginPath(); x.moveTo(px, py); x.lineTo(px + ((i % 5) - 2) * 3, py + L); x.stroke(); x.moveTo(px, py - 512); x.lineTo(px, py - 512 + L); x.stroke() } const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; return t })();
  const riverL = 8.0 - EDGE; const rM = new THREE.MeshStandardMaterial({ color: 0x2a9be6, map: flowTex, roughness: .08, metalness: .25, emissive: 0x0a4aa0, emissiveIntensity: .12, transparent: true, opacity: .95 }); flowTex.repeat.set(1, riverL / 3);
  const river = add(S, new THREE.PlaneGeometry(4.4, riverL), rM, [0, PY + .04, (8.0 + EDGE) / 2], [-Math.PI / 2, 0, 0]); river.castShadow = false;
  for (const sx of [-1, 1]) add(S, new THREE.BoxGeometry(.5, .5, riverL), mat(0xb8c8e6, .55, .1), [sx * 2.45, PY + .25, (8.0 + EDGE) / 2]);
  // waterfall
  const fMap = flowTex.clone(); fMap.needsUpdate = true; fMap.repeat.set(1, 1.2); const fM = new THREE.MeshStandardMaterial({ color: 0x5ab8f4, map: fMap, roughness: .1, emissive: 0x2a78d0, emissiveIntensity: .5, transparent: true, opacity: .8, side: THREE.DoubleSide });
  const fall = add(S, new THREE.PlaneGeometry(4.4, PY), fM, [0, PY / 2 + .04, EDGE - .18]); fall.castShadow = false; fall.rotation.x = -.06;
  const pool = add(S, new THREE.CylinderGeometry(1, 1, .06, 48), mat(0x5ab8f4, .1, .2, { transparent: true, opacity: .75 }), [0, .06, EDGE - 1.2]); pool.castShadow = false; pool.scale.set(2.6, 1, 1.6);
  const mist = []; for (let i = 0; i < 22; i++) { const s = glow(0xe8f6ff, 1, .5); s.material.blending = THREE.NormalBlending; S.add(s); mist.push(s) }
  // signs
  const sign = (z, x, text, col) => { const gp = new THREE.Group(); gp.position.set(x, PY, z); S.add(gp); add(gp, new THREE.CylinderGeometry(.07, .07, 2.6, 10), mat(0x8a93a8, .3, .8), [0, 1.3, 0]); const c = document.createElement('canvas'); c.width = 512; c.height = 256; const q = c.getContext('2d'); q.fillStyle = col; q.fillRect(0, 0, 512, 256); q.strokeStyle = '#fff'; q.lineWidth = 12; q.strokeRect(8, 8, 496, 240); q.fillStyle = '#fff'; q.font = 'bold 104px Arial'; q.textAlign = 'center'; q.textBaseline = 'middle'; q.fillText(text, 256, 132); const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; const b = add(gp, new THREE.BoxGeometry(1.9, .95, .08), new THREE.MeshBasicMaterial({ map: tx }), [0, 2.6, 0]); b.rotation.y = -x * .22 }; 
  sign(3.0, -2.75, 'DEFAULT', '#d8352f'); sign(-1.0, 2.75, 'AUTOPILOT', '#e8a21a'); sign(-4.8, -2.75, 'DRIFT', '#2f6fd8');
  // canoe
  const canoe = new THREE.Group(); S.add(canoe); const cg = new THREE.SphereGeometry(1, 40, 18, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2); vtxBend(cg, (x, y, z) => [x * (1 - .8 * z * z) * .62, y * .55 + .0, z * 1.8]);
  add(canoe, cg, new THREE.MeshStandardMaterial({ color: 0xd8352f, roughness: .35, metalness: .1, side: THREE.DoubleSide }), [0, .55, 0]);
  add(canoe, new THREE.TorusGeometry(.62, .035, 8, 40), mat(0xf4f4f4, .4), [0, .55, 0], [Math.PI / 2, 0, 0], [1, 2.9, 1]);
  add(canoe, new THREE.BoxGeometry(1.0, .06, .5), mat(0x8a5a2a, .6), [0, .22, .0]);
  const paddle = new THREE.Group(); canoe.add(paddle); add(paddle, new THREE.CylinderGeometry(.03, .03, 1.7, 10), mat(0xb98a4a, .5), [0, 0, 0], [0, 0, Math.PI / 2]); for (const sx of [-1, 1]) add(paddle, new THREE.BoxGeometry(.25, .04, .5), mat(0xb98a4a, .5), [sx * .95, 0, 0]); paddle.position.set(0, .62, .45); paddle.rotation.y = .1;
  const man = humanMan({ skin: 0xe2b08c, hair: 0x4a3018, cloth: 0xffb02a, pants: 0x28406a, shoe: 0xf2f2f2, stubble: true }); man.position.set(0, .22 - .65 + .32, .25); man.rotation.y = Math.PI; canoe.add(man); const J = man.userData.J;
  { const h = J.head, gm = mat(0x080808, .2, .6); for (const sx of [-1, 1]) add(h, new THREE.CylinderGeometry(.034, .034, .008, 20), gm, [sx * .038, .145, .108], [Math.PI / 2, 0, 0]); add(h, new THREE.BoxGeometry(.04, .006, .006), gm, [0, .15, .108]) }
  const spray = []; for (let i = 0; i < 70; i++) { const m = add(S, new THREE.SphereGeometry(.1, 8, 6), mat(0xcfeaff, .1, 0, { transparent: true, opacity: .85 })); m.castShadow = false; spray.push(m) }
  const burst = glow(0xffffff, 8, 0); S.add(burst); const ring = add(S, new THREE.RingGeometry(.9, 1, 60), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, side: THREE.DoubleSide }), [0, .1, 0], [-Math.PI / 2, 0, 0]); ring.castShadow = false;
  const bow = []; for (let i = 0; i < 14; i++) { const s = glow(0xe8f6ff, .5, .5); s.material.blending = THREE.NormalBlending; S.add(s); bow.push(s) }
  const vz0 = -(SPD + 2 * A * TE); const fallAt = (t) => { const e = t - TE; return { z: EDGE + vz0 * e, y: PY + .05 - .5 * g * e * e } };
  const canoeAt = (t) => { if (t < TE) return { p: new V3(0, PY + .04 + .03 * Math.sin(t * 1.7), zAt(t)), pitch: .0, roll: .025 * Math.sin(t * 1.1), yaw: .08 * Math.sin(t * .5) }; const f = fallAt(t); const e = t - TE; const hit = f.y <= .35; const ee = hit ? Math.sqrt(2 * (PY - .3) / g) : e; const ff = fallAt(TE + ee);
    return { p: new V3(0, hit ? .3 : f.y, hit ? ff.z : f.z), pitch: -(Math.min(1, e / .35) * .35 + Math.min(e, ee) * 1.5) * (1 - sm(ee, ee + .7, e) * 1.1), roll: .1 * Math.sin(e * 6), yaw: 0, hit, ee } };
  const kT = (t, off) => { const c = canoeAt(t).p; return [c.x + off[0], c.y + off[1], c.z + off[2]] };
  const K = (t, po, lo, fov) => [t, kT(t, po), kT(t, lo), fov];
  const cam = rig([K(-2, [1.4, .45, -3.0], [0, .9, .3], 50), K(0, [1.4, .45, -3.0], [0, .9, .3], 50), K(1.8, [2.8, 1.5, -1.2], [0, .9, 0], 50), K(3.4, [3.2, .9, 2.2], [0, .9, -.2], 52), K(4.8, [.2, 2.4, 3.8], [0, .8, -1.5], 54), K(6.2, [-2.6, 1.2, -1.8], [0, .8, 0], 50), K(7.4, [-3.2, 1.6, -3.6], [0, .6, 0], 50), [8.3, [-3.6, 2.8, EDGE - 3.2], [0, PY + .3, EDGE], 54], [9.0, [-3.0, 1.6, EDGE - 5.4], [0, .9, EDGE - 1.5], 54], [10.2, [-3.0, 2.4, EDGE - 7.6], [0, 1.0, EDGE - 1.9], 56], [12, [-3.0, 2.4, EDGE - 7.6], [0, 1.0, EDGE - 1.9], 56]]);
  return (u) => {
    const t = CURT; whiteout(t); const c = canoeAt(t); canoe.position.copy(c.p); canoe.rotation.set(c.pitch, c.yaw, c.roll, 'YXZ');
    flowTex.offset.y = -t * .55; fMap.offset.y = -t * 1.6;
    // man pose: lounging until the edge, flailing in the fall
    man.userData.update(t, 'stand', {}); const fl = sm(TE - .35, TE + .1, t), lean = 1 - fl;
    J.hips.rotation.x = -.0; J.rHp.rotation.set(-1.4, 0, -.12); J.lHp.rotation.set(-1.4, 0, .12); J.rKn.rotation.set(.35, 0, 0); J.lKn.rotation.set(.35, 0, 0); J.rAn.rotation.set(.2, 0, 0); J.lAn.rotation.set(.2, 0, 0);
    J.spine.rotation.x = -.18 * lean + .2 * fl; J.neck.rotation.x = -.15 * lean; J.head.rotation.set(-.2 * lean + Math.sin(t * .9) * .05 * lean, .0, 0);
    const wob = Math.sin(t * 20) * .3 * fl; J.rSh.rotation.set(pk(-.5, -2.9, fl) + wob, 0, pk(.12, .5, fl)); J.lSh.rotation.set(pk(-.5, -2.9, fl) - wob, 0, -pk(.12, .5, fl)); J.rEl.rotation.set(pk(-1.3, -.3, fl), 0, 0); J.lEl.rotation.set(pk(-1.3, -.3, fl), 0, 0);
    paddle.position.y = .62; paddle.visible = true;
    // bow wake
    bow.forEach((s, i) => { s.visible = t < TE; if (!s.visible) return; const age = ((t * 1.3 + i / 14) % 1), side = i % 2 ? 1 : -1; s.position.set(c.p.x + side * (.5 + age * 1.3), PY + .1, c.p.z - 1.3 + age * 1.8); s.scale.setScalar(.35 + age * .5); s.material.opacity = (1 - age) * .5 });
    // fall mist
    mist.forEach((s, i) => { const k = ((t * .8 + i / 22) % 1); s.position.set((i / 22 - .5) * 4.6 * (.6 + k * .6), .3 + k * 1.3, EDGE - .9 - k * .9); s.scale.setScalar(.9 + k * 1.8); s.material.opacity = (1 - k) * .55 });
    // impact
    const hitT = TE + Math.sqrt(2 * (PY - .3) / g); const e = t - hitT; const IP = new V3(0, .3, fallAt(hitT).z);
    spray.forEach((m, i) => { m.visible = e > 0 && e < 1.6; if (!m.visible) return; const a = i * 2.39996, r = .6 + (i % 7) * .6, vy = 4 + (i % 9) * .9; m.position.set(Math.cos(a) * r * e * 1.2, .3 + vy * e - 4.9 * e * e, IP.z + Math.sin(a) * r * e * 1.2 - .5); m.scale.setScalar(.7 + (i % 3) * .4); if (m.position.y < .12) m.visible = false });
    burst.position.set(0, .8, IP.z); burst.material.opacity = e > 0 && e < .5 ? 1 - e / .5 : 0; burst.visible = burst.material.opacity > 0; burst.scale.setScalar(5 + e * 18);
    ring.position.set(0, .1, IP.z); ring.material.opacity = e > 0 && e < .9 ? (1 - e / .9) * .9 : 0; ring.scale.setScalar(.5 + Math.max(0, e) * 9); pool.scale.set(2.6 + Math.max(0, e) * 3, 1, 1.6 + Math.max(0, e) * 2);
    cam(t);
    if (t > TE) { const tg = c.p; const w = sm(TE, TE + .5, t); const lk = new V3(); CAM.getWorldDirection(lk); const target = new V3(lerp(0, tg.x, w), lerp(PY + .3, tg.y + .3, w), lerp(EDGE, tg.z, w)); CAM.lookAt(target) }
  };
};
})();
