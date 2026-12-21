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
T.v46 = (P) => {
  stage(); S.userData.blurN = t => ((t > 8.7 && t < 9.6)) ? 4 : 1;
  const MX = -.4, MZ = -3.2;
  const man = humanMan({ skin: 0xc58c63, hair: 0x1a120d, cloth: 0x384a6a, pants: 0x20222a, shoe: 0xb9bcc4, stubble: true }); man.position.set(-.95, 0, -1.7); man.rotation.y = Math.PI; S.add(man);
  const ast = humanMan({ skin: 0xc58c63, hair: 0x1a120d, cloth: 0x8d97ab, pants: 0x838da2, shoe: 0x9aa0ac, stubble: true }); ast.position.set(.15, 0, -3.85); S.add(ast);
  { const J = ast.userData.J; const hel = add(J.head, new THREE.SphereGeometry(.185, 36, 26), mat(0xcfe8ff, .03, .1, { transparent: true, opacity: .2 }), [0, .125, 0], [0, 0, 0], [1, 1.05, 1]); hel.castShadow = false;
    add(J.head, new THREE.SphereGeometry(.186, 36, 18, 0, Math.PI * 2, Math.PI * .28, Math.PI * .3), mat(0xffb84a, .08, .9, { transparent: true, opacity: .0 }), [0, .125, 0]);
    add(J.neck, new THREE.TorusGeometry(.12, .035, 12, 30), mat(0xdfe3ea, .4, .3), [0, .06, 0], [Math.PI / 2, 0, 0]); add(J.chest, new THREE.BoxGeometry(.42, .55, .24), mat(0xdfe3ea, .45, .1), [0, .0, -.22]); add(J.chest, new THREE.BoxGeometry(.16, .12, .04), mat(0xff5a3a, .3, .2, { emissive: 0xff3010, emissiveIntensity: .6 }), [.07, .12, .11]); }
  // mirror frame + pane
  const fm = mat(0x1a2442, .25, .85); const FW = 3.6, FH = 4.8, FY = 2.4; const frame = new THREE.Group(); frame.position.set(MX, 0, MZ); S.add(frame);
  add(frame, new THREE.BoxGeometry(.24, FH + .24, .3), fm, [-FW / 2 - .12, FY, 0]); add(frame, new THREE.BoxGeometry(.24, FH + .24, .3), fm, [FW / 2 + .12, FY, 0]); add(frame, new THREE.BoxGeometry(FW + .48, .24, .3), fm, [0, FY + FH / 2 + .12, 0]); add(frame, new THREE.BoxGeometry(FW + .48, .24, .3), fm, [0, FY - FH / 2 - .12, 0]);
  add(frame, new THREE.BoxGeometry(FW + .7, .05, .36), mat(0xffc454, .2, 1), [0, FY + FH / 2 + .27, 0]);
  const sc = document.createElement('canvas'); sc.width = 256; sc.height = 512; { const g = sc.getContext('2d'); g.fillStyle = 'rgba(180,215,255,.08)'; g.fillRect(0, 0, 256, 512); g.fillStyle = 'rgba(255,255,255,.28)'; g.beginPath(); g.moveTo(40, 0); g.lineTo(110, 0); g.lineTo(-10, 512); g.lineTo(-80, 512); g.fill(); g.fillStyle = 'rgba(255,255,255,.18)'; g.beginPath(); g.moveTo(150, 0); g.lineTo(175, 0); g.lineTo(60, 512); g.lineTo(35, 512); g.fill() }
  const paneM = new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(sc), transparent: true, depthWrite: false, side: THREE.DoubleSide }); const pane = add(frame, new THREE.PlaneGeometry(FW, FH), paneM, [0, FY, 0]); pane.castShadow = false;
  const back = add(S, new THREE.PlaneGeometry(FW + .2, FH + .2), mat(0x1d4fb0, .9, 0, { emissive: 0x143c90, emissiveIntensity: .35 }), [MX, FY, MZ - 1.9]); back.castShadow = false; back.receiveShadow = false;
  const pl = new THREE.PointLight(0x9fd0ff, 3, 9); pl.position.set(MX + .3, 2.6, MZ - 1.2); S.add(pl);
  // shards
  const NC = 7, NR = 9, shards = []; const shM = mat(0xe8f4ff, .05, .2, { transparent: true, opacity: .75, emissive: 0x6fb0ff, emissiveIntensity: .45 }); const IMPACT = new V3(.15 + .4, 1.55, MZ);
  for (let r = 0; r < NR; r++) for (let c = 0; c < NC; c++) { const w = FW / NC, h = FH / NR; const m = add(S, new THREE.BoxGeometry(w * .96, h * .96, .03), shM); m.castShadow = false; const x0 = MX - FW / 2 + (c + .5) * w, y0 = FY - FH / 2 + (r + .5) * h; const d = new V3(x0 - IMPACT.x, y0 - IMPACT.y, 0); const L = d.length() + .1;
    shards.push({ m, x0, y0, v: new V3(d.x / L * (2 + rnd() * 3), d.y / L * (2 + rnd() * 3) + 1.5, 1.5 + rnd() * 5.5 / (L * .5 + .6)), w: new V3(rnd() * 8 - 4, rnd() * 8 - 4, rnd() * 8 - 4) }) }
  const flashS = glow(0xffffff, 6, 0); S.add(flashS); flashS.position.copy(IMPACT);
  const spark = sparks(40, 0xdff0ff, .3);
  const cam = rig([[-2, [.9, 1.9, 2.6], [-.4, 1.7, -4], 50], [0, [.9, 1.9, 2.6], [-.4, 1.7, -4], 50], [1.8, [2.6, 2.0, 1.6], [-.4, 1.7, -3], 52], [3.4, [4.6, 1.7, -1.4], [-.4, 1.6, -2.8], 56], [5.0, [2.2, 1.6, 1.6], [-.4, 1.7, -3.2], 52], [6.6, [.5, 1.7, 2.6], [-.4, 1.7, -4], 50], [8.3, [1.1, 1.8, .9], [-.1, 1.75, -3.8], 46], [9.1, [1.9, 1.8, -.2], [0, 1.7, -4], 50], [10.2, [1.7, 1.8, -.6], [0, 1.7, -4.2], 52], [12, [1.7, 1.8, -.6], [0, 1.7, -4.2], 52]]);
  const R_ = (j, x = 0, y = 0, z = 0) => j.rotation.set(x, y, z); const hsh = (m, side, p, t) => { };
  const pose = (m, p, t, flip) => { const J = m.userData.J, j = Math.sin(t * 14) * .06 * p; // p=1 panic (hands to head, hunch) -> 0 calm
    R_(J.rSh, pk(-.2, -2.5, p) + j, 0, pk(.12, .55, p)); R_(J.lSh, pk(-.2, -2.5, p) - j, 0, -pk(.12, .55, p)); R_(J.rEl, pk(-.35, -2.1, p)); R_(J.lEl, pk(-.35, -2.1, p));
    R_(J.spine, .25 * p + Math.sin(t * 9) * .02 * p, 0, 0); R_(J.head, .12 * p, (flip ? -1 : 1) * Math.sin(t * 6.5) * .35 * p, 0); R_(J.rKn, .06 + .3 * p); R_(J.lKn, .06 + .3 * p); R_(J.rHp, -.25 * p); R_(J.lHp, -.25 * p); m.userData.J.chest.scale.setScalar(1 + .025 * p * Math.sin(t * 14)) };
  return (u) => {
    const t = CURT; whiteout(t);
    const pm = 1 - sm(5.0, 7.4, t), pa = 1 - sm(4.4, 5.6, t);
    man.userData.update(t, 'stand', {}); pose(man, pm, t, false); ast.userData.update(t, 'stand', {}); pose(ast, pa, t, true);
    const J = ast.userData.J; const rise = sm(6.8, 8.3, t), push = sm(8.2, 8.85, t);
    if (t > 6.8) { R_(J.rSh, pk(-.2, -1.45, rise) - push * .14, 0, .2); R_(J.rEl, pk(-.35, -.12, rise)); R_(J.rWr, -.2, 0, 0) }
    const Jm = man.userData.J; if (t > 7.4) { const r2 = sm(7.4, 8.5, t); R_(Jm.lSh, pk(-.2, -1.3, r2), 0, -.15); R_(Jm.lEl, pk(-.35, -.3, r2)) }
    ast.position.z = -3.85 + push * .1; man.updateMatrixWorld(true);
    const e = t - 8.85; const brk = e > 0;
    pane.visible = !brk; shards.forEach(s => { s.m.visible = brk; if (!brk) return; const g = 9.8; const x = s.x0 + s.v.x * e, z = MZ + s.v.z * e; let y = s.y0 + s.v.y * e - .5 * g * e * e; if (y < .05) y = .05 + Math.abs(Math.sin(e * 9 + s.x0)) * .1 * Math.exp(-e); s.m.position.set(x, y, z); s.m.rotation.set(s.w.x * e, s.w.y * e, s.w.z * e) });
    flashS.material.opacity = e > 0 && e < .35 ? 1 - e / .35 : 0; flashS.visible = flashS.material.opacity > 0; flashS.scale.setScalar(4 + e * 14);
    spark.forEach((s, i) => { s.visible = e > 0 && e < 1.1; if (!s.visible) return; const a = i * 2.4, sp = 2 + (i % 6); s.position.set(IMPACT.x + Math.cos(a) * sp * e, IMPACT.y + Math.sin(a * 1.7) * sp * e * .9 - 2 * e * e, MZ + 1 * e * (i % 3)); s.material.opacity = 1 - e / 1.1 });
    pl.intensity = 3 + (e > 0 ? 60 * Math.exp(-e * 4) : 0);
    cam(t);
  };
};
})();
