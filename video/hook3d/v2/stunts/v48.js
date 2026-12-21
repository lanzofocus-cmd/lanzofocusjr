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
T.v48 = (P) => {
  stage(); S.userData.blurN = t => ((t > 8.7 && t < 9.5)) ? 4 : 1;
  const EX = -2.0, HX = 1.7, BZ = -3.3, g = 9.8;
  const man = humanMan({ skin: 0xd9a47e, hair: 0x15110e, cloth: 0xe8e8ee, pants: 0x1b1f2e, shoe: 0x22252e, stubble: false }); man.position.set(EX, 0, -1.4); man.rotation.y = Math.PI; S.add(man);
  { const h = man.userData.J.head, gm = mat(0x111111, .3, .6); for (const sx of [-1, 1]) add(h, new THREE.TorusGeometry(.03, .004, 8, 24), gm, [sx * .037, .145, .108]); add(h, new THREE.CylinderGeometry(.003, .003, .02, 6), gm, [0, .148, .108], [0, 0, Math.PI / 2]) }
  const kid = humanMan({ skin: 0xeab08c, hair: 0x5a3416, cloth: 0xff7a2f, pants: 0x2a4a9a, shoe: 0xe8e8e8, stubble: false }); kid.position.set(HX, 0, -1.3); kid.scale.setScalar(.64); kid.rotation.y = Math.PI; S.add(kid);
  { const h = kid.userData.J.head, hm = mat(0x5a3416, .5); for (let i = 0; i < 7; i++) add(h, new THREE.SphereGeometry(.045, 10, 8), hm, [Math.cos(i * .9) * .08, .22 + Math.sin(i * 1.7) * .02, Math.sin(i * .9) * .06], [0, 0, 0], [1.2, .8, 1.2]) }
  const lab = (text, col) => { const c = document.createElement('canvas'); c.width = 512; c.height = 160; const x = c.getContext('2d'); x.fillStyle = 'rgba(8,12,30,.85)'; x.fillRect(0, 0, 512, 160); x.strokeStyle = col; x.lineWidth = 8; x.strokeRect(6, 6, 500, 148); x.fillStyle = col; x.font = 'bold 110px Arial'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.shadowColor = col; x.shadowBlur = 20; x.fillText(text, 256, 84); const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; return tx };
  // boards
  const boardM = mat(0x1d2a52, .6, .2); const mkBoard = (x, w, h, cy, text, col) => { const b = new THREE.Group(); b.position.set(x, 0, BZ); S.add(b); add(b, new THREE.BoxGeometry(w + .3, h + .3, .12), boardM, [0, cy, 0]); add(b, new THREE.BoxGeometry(.2, cy - h / 2 - .1, .2), mat(0x8a93a8, .3, .8), [0, (cy - h / 2) / 2 - .02, -.15]); add(b, new THREE.BoxGeometry(1.6, .12, .6), mat(0x8a93a8, .3, .8), [0, .05, -.15]);
    const p = add(b, new THREE.PlaneGeometry(w * .9, w * .9 * .3125), new THREE.MeshBasicMaterial({ map: lab(text, col), toneMapped: false }), [0, cy + h / 2 + .55, .0]); p.castShadow = false; return b };
  mkBoard(EX, 1.7, 1.7, 1.75, 'EASY', '#5df08a'); mkBoard(HX, 2.7, 2.7, 2.15, 'HARD', '#ff5a4a');
  // pieces
  const star = ['00100', '00100', '11111', '01110', '11011']; // 5x5 bitmap
  const pieces = []; const SLOT = (b, i) => b === 0 ? new V3(EX + ((i % 2) - .5) * .83, 1.75 + (.5 - Math.floor(i / 2)) * .83, BZ + .1) : new V3(HX + ((i % 5) - 2) * .53, 2.15 + (2 - Math.floor(i / 5)) * .53, BZ + .1);
  const mkPiece = (b, i) => { const w = b === 0 ? .8 : .5; const lit = b === 1 && star[Math.floor(i / 5)][i % 5] === '1'; const m = add(S, new THREE.BoxGeometry(w, w, .1), mat(b === 0 ? 0x8fe3a8 : 0x4f86e8, .35, .1, { emissive: lit ? 0xffa010 : 0x000000, emissiveIntensity: 0 }), [0, 0, 0]); const knob = add(m, new THREE.SphereGeometry(w * .14, 12, 10), m.material, [w * .5, 0, 0]); return { m, b, i, w, lit, slot: SLOT(b, i) } };
  for (let i = 0; i < 4; i++) pieces.push(mkPiece(0, i)); for (let i = 0; i < 25; i++) pieces.push(mkPiece(1, i));
  // throws: [piece idx, t0, T, success]
  const throws = []; for (let k = 0; k < 4; k++) throws.push({ p: pieces[k], t0: .35 + k * .5, T: .55, ok: true, hand: 0 });
  const order = [...Array(25).keys()].sort((a, b) => ((a * 7 + 3) % 25) - ((b * 7 + 3) % 25)); let kk = 0; for (let q = 0; q < 6; q++, kk++) throws.push({ p: pieces[4 + order[kk]], t0: -3 + q * .1, T: .5, ok: true, hand: 2 }); for (let t0 = .3; t0 < 8.2 && kk < 22; t0 += .5, kk++) throws.push({ p: pieces[4 + order[kk]], t0, T: .5, ok: kk % 2 === 0, hand: 1 });
  throws.forEach((th, n) => { th.id = n; }); const hash = (i, s) => { const x = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return x - Math.floor(x) };
  const handPos = (hand, t) => hand ? new V3(HX + .25, 1.3, -1.9) : new V3(EX - .15, 1.7, -2.0);
  const sim = (th, t, snap) => { // returns [pos, rotZ, rotX, stuck]
    const p0 = handPos(th.hand), tg = th.p.slot.clone(); if (!th.ok) tg.set(tg.x + (hash(th.id, 1) - .5) * 1.0, tg.y - .2, tg.z + .02); const T = th.T; const v = new V3(tg.x - p0.x, tg.y - p0.y + .5 * g * T * T, tg.z - p0.z).multiplyScalar(1 / T);
    const p = p0.clone(); let tt = th.t0; const dt = 1 / 120; let rz = 0, ground = false, hit = false; const vv = v.clone(); const w = th.p.w;
    while (tt < t) { tt += dt; vv.y -= g * dt; p.addScaledVector(vv, dt); rz += dt * 6 * (1 + hash(th.id, 2));
      if (!th.ok && !hit && tt >= th.t0 + T) { hit = true; vv.set((hash(th.id, 3) - .5) * 2, 1.2, 1.4 + hash(th.id, 4)) }
      if (th.ok && tt >= th.t0 + T) { return [th.p.slot.clone(), 0, 0, true] }
      if (p.y < w * .5 + .02 && vv.y < 0) { p.y = w * .5 + .02; vv.y = -vv.y * .35; vv.x *= .6; vv.z *= .6; if (vv.y < .6) { vv.y = 0; ground = true } } }
    return [p, ground ? 0 : rz, ground ? -Math.PI / 2 : 0, false] };
  const flash = glow(0xffe08a, 8, 0); flash.position.set(HX, 2.15, BZ + .8); S.add(flash); const ring = add(S, new THREE.RingGeometry(.9, 1, 60), new THREE.MeshBasicMaterial({ color: 0xffe9a0, transparent: true, opacity: 0, side: THREE.DoubleSide }), [HX, 2.15, BZ + .3]); ring.castShadow = false;
  const sp = sparks(60, 0xffe08a, .35);
  const cam = rig([[-2, [.5, 2.0, 1.5], [1.7, 1.9, -3.5], 56], [0, [.5, 2.0, 1.5], [1.7, 1.9, -3.5], 56], [1.6, [-.2, 2.2, 2.4], [-1.2, 1.6, -3], 54], [2.6, [-1.2, 1.7, .6], [-1.9, 1.6, -2.8], 50], [3.6, [-3.6, 2.0, -.4], [-1.7, 1.3, -2.4], 52], [4.8, [0, 2.6, 5.4], [0, 1.6, -3], 62], [6.0, [3.6, 1.8, .6], [1.7, 1.5, -3], 56], [7.4, [1.6, 2.0, 3.0], [1.7, 1.8, -3.2], 52], [8.6, [.8, 2.3, 5.4], [1.0, 1.9, -3.4], 58], [9.4, [.7, 2.2, 4.6], [1.2, 2.2, -3.4], 60], [12, [.7, 2.2, 4.4], [1.2, 2.2, -3.4], 60]]);
  return (u) => {
    const t = CURT; whiteout(t); const e = t - 8.85;
    pieces.forEach(pc => { const th = throws.find(x => x.p === pc); const m = pc.m; m.visible = true; m.scale.setScalar(1);
      if (!th) { // never thrown: lies near the kid, then snaps at payoff
        const rest = new V3(HX + (hash(pc.i, 8) - .5) * 3.2, pc.w * .5 + .02, -1.0 + hash(pc.i, 9) * 1.6); const k = e > 0 ? ease(seg(e, 0, .45)) : 0; const p = rest.clone().lerp(pc.slot, k); p.y += Math.sin(k * Math.PI) * 1.2; m.position.copy(p); m.rotation.set(-Math.PI / 2 * (1 - k), 0, (hash(pc.i, 10) - .5) * 2 * (1 - k)); m.userData.s = k; return }
      if (t < th.t0 - .45) { const rest = new V3(pc.b ? HX + (hash(pc.i, 8) - .5) * 3 : EX + (hash(pc.i, 8) - .5) * 2, pc.w * .5 + .02, -1.0 + hash(pc.i, 9)); m.position.copy(rest); m.rotation.set(-Math.PI / 2, 0, (hash(pc.i, 10) - .5) * 2); return }
      if (t < th.t0) { const hp = handPos(th.hand); const k = (t - (th.t0 - .45)) / .45; const rest = new V3(pc.b ? HX + (hash(pc.i, 8) - .5) * 3 : EX + (hash(pc.i, 8) - .5) * 2, pc.w * .5 + .02, -1.0 + hash(pc.i, 9)); m.position.copy(rest.lerp(hp, ease(k))); m.position.y += Math.sin(k * Math.PI) * .6; m.rotation.set(-Math.PI / 2 * (1 - ease(k)), 0, 0); return }
      let [p, rz, rx, stuck] = sim(th, t); if (!th.ok && e > 0) { const k = ease(seg(e, 0, .45)); p = p.clone().lerp(pc.slot, k); p.y += Math.sin(k * Math.PI) * 1.2; rz *= 1 - k; rx *= 1 - k }
      m.position.copy(p); m.rotation.set(rx, 0, rz) });
    // emissive glow for the star pieces after snap
    pieces.forEach(pc => { if (pc.lit) pc.m.material.color.copy(mix(0x4f86e8, 0xffc43a, e / .5)); if (pc.lit) pc.m.material.emissiveIntensity = Math.max(0, e) > 0 ? Math.min(1.8, (e - .4) * 3 + .3) * (e > .4 ? 1 : 0) : 0 });
    flash.material.opacity = e > .4 && e < 1 ? 1 - (e - .4) / .6 : 0; flash.visible = flash.material.opacity > 0; flash.scale.setScalar(6 + (e - .4) * 14);
    ring.material.opacity = e > .4 && e < 1 ? (1 - (e - .4) / .6) * .9 : 0; ring.scale.setScalar(.5 + Math.max(0, e - .4) * 9);
    sp.forEach((s, i) => { const ee = e - .4; s.visible = ee > 0 && ee < 1.2; if (!s.visible) return; const a = i * 2.4, v = 2 + (i % 7) * .6; s.position.set(HX + Math.cos(a) * v * ee, 2.15 + Math.sin(a) * v * ee * .9 - 1.2 * ee * ee, BZ + .4 + (i % 4) * .4 * ee); s.material.opacity = 1 - ee / 1.2 });
    // humans
    const tw = (who, ths) => { let d = 9; ths.forEach(th => { const x = t - th.t0; if (Math.abs(x) < Math.abs(d)) d = x }); return d };
    const dk = tw(kid, throws.filter(x => x.hand === 1)), dm = tw(man, throws.filter(x => x.hand === 0));
    kid.userData.update(t, 'stand', {}); const Jk = kid.userData.J; const sw = d => d < -.45 ? 0 : d < 0 ? (d + .45) / .45 * -1 : d < .3 ? -1 + (d / .3) * 1.8 : 0.8 * Math.max(0, 1 - (d - .3) / .4);
    { const a = dk; const sk = a < -.4 ? .2 : a < 0 ? pk(.2, 1.2, (a + .4) / .4) : a < .25 ? pk(1.2, -2.3, a / .25) : pk(-2.3, .2, (a - .25) / .5); Jk.rSh.rotation.set(sk, 0, .1); Jk.rEl.rotation.set(-.5 + .0, 0, 0); Jk.lSh.rotation.set(-.5, 0, -.2); Jk.lEl.rotation.set(-.7, 0, 0); Jk.head.rotation.set(.15, Math.sin(t * 5) * .15, 0); Jk.spine.rotation.x = .1 + .05 * Math.sin(t * 9); kid.position.y = Math.max(0, Math.sin(t * 9)) * .02 }
    man.userData.update(t, 'stand', {}); const Jm = man.userData.J;
    { const a = dm; const flick = t < 2.6; const sk = flick ? (a < -.3 ? .3 : a < 0 ? pk(.3, 1.0, (a + .3) / .3) : a < .2 ? pk(1.0, -1.9, a / .2) : pk(-1.9, .2, (a - .2) / .4)) : .15; const bored = sm(2.4, 3.2, t); Jm.rSh.rotation.set(sk, 0, .1); Jm.rEl.rotation.set(flick ? -.5 : -.25, 0, 0);
      Jm.lSh.rotation.set(-.2 - 1.0 * bored, 0, -.1); Jm.lEl.rotation.set(-.3 - 1.7 * bored, 0, 0); Jm.head.rotation.set(.05 + .15 * bored, -.5 * bored + Math.sin(t * .8) * .05 * bored, 0); }
    cam(t);
  };
};
})();
