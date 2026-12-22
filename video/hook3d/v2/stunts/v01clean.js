// v01 intro, clean daylight "3D explainer" style: one dead-straight rocket, a brick wall that stretches and turns out to be a trampoline.
T.v01clean = (P) => {
  // P.anchors = [[video s, scene s], ...] maps the narration onto the scene's own timeline
  const AN = P.anchors, warp = v => { if (!AN) return v; let i = 1; while (i < AN.length - 1 && v > AN[i][0]) i++; const [a, b] = [AN[i - 1], AN[i]]; return a[1] + (v - a[0]) / (b[0] - a[0]) * (b[1] - a[1]) };
  let NOW = 0;
  const V3 = THREE.Vector3;
  const cvs = (w, h, fn, rx = 1, ry = 1) => { const c = document.createElement('canvas'); c.width = w; c.height = h; fn(c.getContext('2d')); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rx, ry); t.anisotropy = 8; return t };
  const GRID = !!P.grid;
  S.background = cvs(8, 512, g => { const gr = g.createLinearGradient(0, 0, 0, 512); gr.addColorStop(0, '#0f5fd0'); gr.addColorStop(.45, '#55a8f5'); gr.addColorStop(.62, '#bfe0ff'); gr.addColorStop(1, '#bfe0ff'); g.fillStyle = gr; g.fillRect(0, 0, 8, 512) });
  S.fog = new THREE.Fog(0xb4d8ff, 50, 140); S.environmentIntensity = .3; R.toneMappingExposure = .74; S.userData.bloom = { strength: .18, radius: .5, threshold: .92 };
  const sun = new THREE.DirectionalLight(0xffe9c8, 2.4); sun.position.set(9, 14, 6); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -.0004; const sc = sun.shadow.camera; sc.left = -12; sc.right = 12; sc.top = 14; sc.bottom = -14; sc.far = 50; sun.target.position.set(0, 0, -7); S.add(sun, sun.target);
  S.add(new THREE.HemisphereLight(0xcfe6ff, 0x4a7a2a, .65)); const rim = new THREE.DirectionalLight(0xbfe0ff, 1.1); rim.position.set(-8, 6, -12); S.add(rim);
  const soft = (c, r = .9) => new THREE.MeshStandardMaterial({ color: c, roughness: r });
  const add = (geo, mat, x, y, z, par = S) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = true; m.receiveShadow = true; par.add(m); return m };
  if (GRID) { S.background = new THREE.Color(0x061c55); S.fog = null; R.toneMappingExposure = .72; S.environmentIntensity = .45; S.userData.bloom = { strength: .32, radius: .65, threshold: .86 }; gridRoom() } else {
  // ground + scenery
  const grass = cvs(512, 512, g => { g.fillStyle = '#3f8f22'; g.fillRect(0, 0, 512, 512); for (let i = 0; i < 9000; i++) { g.fillStyle = ['#357f1c', '#4ea02c', '#3a8820', '#59ab34'][i % 4]; g.fillRect(rnd() * 512, rnd() * 512, 3, 7) } }, 45, 45);
  const gnd = new THREE.Mesh(new THREE.PlaneGeometry(260, 260), new THREE.MeshStandardMaterial({ map: grass, roughness: .95 })); gnd.rotation.x = -Math.PI / 2; gnd.receiveShadow = true; S.add(gnd);
  const leaf = [soft(0x3f9a3a), soft(0x57ad3c), soft(0x2f8a46)], trunk = soft(0x7a5133), ball = new THREE.IcosahedronGeometry(1, 3);
  for (let i = 0; i < 46; i++) { const side = i % 2 ? 1 : -1, x = side * (10 + rnd() * 26), z = -42 + rnd() * 66, s = 1 + rnd() * 1.3; add(new THREE.CylinderGeometry(.18 * s, .28 * s, 1.8 * s, 10), trunk, x, .9 * s, z); add(ball, leaf[i % 3], x, 2.4 * s, z).scale.setScalar(1.25 * s); add(ball, leaf[(i + 1) % 3], x + .7 * s, 2.0 * s, z + .3).scale.setScalar(.8 * s) }
  for (let i = 0; i < 9; i++) { add(ball, soft(0x6fbf4e), -60 + i * 15, -5, -70 - (i % 3) * 6).scale.set(14, 11, 8) }
  const cloudM = new THREE.MeshBasicMaterial({ color: 0xffffff, fog: false }); for (let i = 0; i < 10; i++) { const x = -55 + rnd() * 110, y = 18 + rnd() * 14, z = -80 + (i % 2) * 130; for (let k = 0; k < 5; k++) { const m = new THREE.Mesh(ball, cloudM); m.position.set(x + k * 2.2 - 4, y + (k % 2) * .8, z); m.scale.set(2.4, 1.5 + (k % 3) * .4, 1.5); S.add(m) } }
  }
  // the "wall": a square trampoline mat wearing bricks
  const WZ = -14, CY = 2.7, HS = 2.6;
  const bricks = cvs(1024, 1024, g => { g.fillStyle = '#e9ddc9'; g.fillRect(0, 0, 1024, 1024); for (let r = 0; r < 16; r++) for (let c = -1; c < 8; c++) { g.fillStyle = ['#96301c', '#a63b25', '#862a18', '#b0462c'][(r * 3 + c * 5 + 40) % 4]; g.fillRect(c * 128 + (r % 2) * 64 + 5, r * 64 + 5, 118, 54) } });
  const weave = cvs(1024, 1024, g => { g.fillStyle = '#20222b'; g.fillRect(0, 0, 1024, 1024); g.strokeStyle = 'rgba(255,255,255,.08)'; for (let i = 0; i < 1024; i += 9) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 1024); g.moveTo(0, i); g.lineTo(1024, i); g.stroke() } g.strokeStyle = '#ffd23a'; g.lineWidth = 14; g.strokeRect(70, 70, 884, 884); g.strokeStyle = '#e23a2f'; g.lineWidth = 26; for (const r of [70, 170]) { g.beginPath(); g.arc(512, 620, r, 0, 7); g.stroke() } });
  const geo = new THREE.PlaneGeometry(HS * 2, HS * 2, 90, 90), base = geo.attributes.position.array.slice();
  const matB = new THREE.MeshStandardMaterial({ map: bricks, roughness: .85, side: THREE.DoubleSide }), matT = new THREE.MeshStandardMaterial({ map: weave, roughness: .7, side: THREE.DoubleSide, transparent: true, opacity: 0 });
  const wallB = add(geo, matB, 0, CY, WZ), wallT = add(geo, matT, 0, CY, WZ + .012); wallB.frustumCulled = wallT.frustumCulled = false;
  const cap = add(new THREE.BoxGeometry(HS * 2 + .3, .3, .5), soft(0xcfc6b8), 0, CY + HS + .12, WZ);
  const frame = new THREE.Group(); frame.position.set(0, CY, WZ); S.add(frame);
  const blue = new THREE.MeshStandardMaterial({ color: 0x1f6fe0, roughness: .35, metalness: .2 }), steel = new THREE.MeshStandardMaterial({ color: 0xd5dbe6, roughness: .25, metalness: .95 });
  const O = HS + .65; for (const [x, y, rz] of [[0, O, Math.PI / 2], [0, -O, Math.PI / 2], [O, 0, 0], [-O, 0, 0]]) { const b = add(new THREE.CapsuleGeometry(.24, O * 2, 8, 16), blue, x, y, 0, frame); b.rotation.z = rz }
  for (const sx of [-1, 1]) { add(new THREE.CylinderGeometry(.13, .13, CY, 12), steel, sx * O, -O - .1, 0, frame).scale.y = .3; add(new THREE.BoxGeometry(.4, .14, 2.6), steel, sx * O, -CY + .08, 0, frame) }
  const pts = []; for (let k = 0; k <= 90; k++) { const s = k / 90; pts.push(new V3(s * .65, Math.cos(s * 9 * Math.PI * 2) * .09, Math.sin(s * 9 * Math.PI * 2) * .09)) }
  const sg = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 180, .024, 6);
  for (let i = 0; i < 12; i++) { const c = -HS + .25 + i * (HS * 2 - .5) / 11; for (const [x, y, rz] of [[c, HS, Math.PI / 2], [c, -HS, -Math.PI / 2], [HS, c, 0], [-HS, c, Math.PI]]) add(sg, steel, x, y, 0, frame).rotation.z = rz }
  // a porta-potty behind him, for the payoff
  const loo = new THREE.Group(); loo.position.set(0, 0, 6.2); S.add(loo); const teal = soft(0x1693c9, .5), parts = [];
  const pc = (w, h, d, x, y, z, m = teal) => { const p = add(new THREE.BoxGeometry(w, h, d), m, x, y, z, loo); p.userData.p0 = p.position.clone(); parts.push(p); return p };
  pc(.1, 2.3, 1.2, -.6, 1.15, 0); pc(.1, 2.3, 1.2, .6, 1.15, 0); pc(1.3, 2.3, .1, 0, 1.15, .6); pc(1.45, .16, 1.45, 0, 2.38, 0, soft(0xf2f2f2)); pc(1.1, 2.1, .08, 0, 1.1, -.62, soft(0x21a9e6, .45)); pc(.36, .36, .03, 0, 1.75, -.68, soft(0xffffff)); pc(.08, .2, .08, .4, 1.1, -.7, soft(0xd0d4dc, .3));
  // man + launcher (faces the wall)
  const f = humanMan({}); f.position.set(-.18, 0, 0); f.rotation.y = Math.PI; S.add(f);
  const lau = launcherMesh(); lau.scale.setScalar(.78); lau.position.set(0, 1.5, -.55); S.add(lau);
  // rocket: perfectly straight, out and back
  const rk = rocketMesh(); S.add(rk); const flame = glow(0xffa53a, 1.0, 1); S.add(flame);
  const smoke = []; for (let i = 0; i < 26; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: GT, color: 0xffffff, transparent: true, depthWrite: false, opacity: 0 })); S.add(s); smoke.push(s) }
  const MZ = -1.55, HIT = WZ + 1.35, DEEP = WZ - 1.1;
  // CURT is video seconds (tscale 1), keyed to the narration: question ends 5.3, fire 5.9, twist 9.5, dodge 11.6
  const zAt = t => { if (t < 5.9) return MZ; if (t < 6.95) return lerp(MZ, HIT, (t - 5.9) / 1.05); if (t < 7.65) return lerp(HIT, DEEP, Math.sin(cl((t - 6.95) / .7) * Math.PI / 2)); if (t < 7.95) { const k = (t - 7.65) / .3; return lerp(DEEP, HIT, k * k) } if (t < 11.2) return lerp(HIT, -3.6, (t - 7.95) / 3.25); return -3.6 + (t - 11.2) * 8.5 };
  const yAt = z => NOW < 7.65 ? 1.5 : 1.5 + .62 * cl((z - HIT) / (0 - HIT));
  const bowZ = t => { if (t < 6.95) return 0; if (t < 7.95) return Math.max(0, WZ - (zAt(t) - 1.35)); const e = t - 7.95; return -.7 * Math.sin(e * 16) * Math.exp(-e * 4) };
  const fx = []; for (let i = 0; i < 22; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: GT, color: i < 12 ? 0xff8a1e : 0x55504a, transparent: true, depthWrite: false, blending: i < 12 ? THREE.AdditiveBlending : THREE.NormalBlending })); S.add(s); fx.push(s) }
  S.userData.blurN = v => { const t = warp(v); return ((t > 5.9 && t < 6.95) || (t > 7.7 && t < 8.2) || (t > 11.2 && t < 12.6)) ? 4 : 1 };
  const Z = () => zAt(NOW);
  const SHOTS = [
    [0, t => { const k = io(t / 3.2); return [[lerp(-6.5, -2.2, k), lerp(.7, 1.5, k), lerp(WZ + 12, WZ + 9, k)], [0, lerp(2.9, 2.5, k), WZ], 50] }],
    [3.2, t => { const k = io(seg(t, 3.2, 5.1)); return [[lerp(-3.0, -2.3, k), 1.65, lerp(-3.0, -2.2, k)], [-.1, 1.55, -.4], 40] }],
    [5.1, t => { const k = seg(t, 5.1, 5.9); return [[lerp(.6, .42, k), 2.2, lerp(4.0, 3.0, k)], [.05, 1.5, WZ], lerp(46, 40, k)] }],
    [5.9, t => [[3.9, 1.9, Z() + 1.6], [0, 1.45, Z() - .9], 46]],
    [6.75, t => [[lerp(8.2, 7.6, seg(t, 6.75, 8.2)), 2.6, WZ + 3.4], [0, 1.9, WZ - .1], 44]],
    [8.2, t => { const k = io(seg(t, 8.2, 10.2)); return [[lerp(5.5, 1.6, k), lerp(2.6, 3.4, k), lerp(WZ + 7, WZ + 13.5, k)], [0, lerp(2.0, 2.4, k), WZ], 54] }],
    [10.4, t => { const k = seg(t, 10.4, 11.25); return [[lerp(-1.9, -1.5, k), 1.7, lerp(-2.7, -2.2, k)], [-.18, 1.62, -.1], 34] }],
    [11.25, t => { const k = seg(t, 11.25, 12.3); return [[lerp(5.4, 4.8, k), 1.45, lerp(-.9, .3, k)], [-.1, 1.4, .1], 46] }],
    [12.35, t => [[-2.6, 1.9, -6.2], [0, 1.3, lerp(2.8, 1.2, seg(t, 12.6, 13.1))], 52]]];
  if (GRID) SHOTS.splice(5, 2, [8.2, t => [[3.6, 1.9, Z() - 1.8], [0, 1.6, Z() + .9], 50]]);
  return u => {
    const t = NOW = warp(CURT);
    // man
    const dg = (t > 11.3 && t < 12.1) ? Math.pow(Math.sin(Math.PI * (t - 11.3) / .8), .5) : 0, tk = Math.max(0, t - 5.9);
    let my = 0, mz = t > 5.9 && t < 12.35 ? .35 * (1 - Math.exp(-tk * 30)) * Math.exp(-tk * 2.5) : 0, spin = 0;
    if (t >= 12.35) { let y = 0, vy = 4.6, z = 0, vz = -3.6, e = 0; const dt = 1 / 240; while (e < t - 12.35) { vy -= 9.8 * dt; y += vy * dt; z += vz * dt; if (y < 0) { y = 0; vy = Math.abs(vy) * .3; vz *= .7 } e += dt } my = y; mz = z; spin = -Math.min(t - 12.35, 1.2) * 4.6 }
    const a = spin + dg * 1.3; f.position.set(-.18 - dg * .25, my + (1 - Math.cos(a)), mz - Math.sin(a)); f.rotation.x = a;
    f.userData.update(t, t < 8.0 ? 'aim' : (t < 11.3 ? 'shake' : (t < 12.35 ? 'brace' : 'limp')), { recoil: t > 5.9 ? Math.exp(-(t - 5.9) * 5) : 0 });
    lau.visible = t < 8.0; lau.position.z = -.55 + mz;
    // rocket
    const z = zAt(t), back = t >= 7.65, show = t >= 5.9 && t < 12.35; rk.visible = flame.visible = show; rk.position.set(0, yAt(z), z); rk.lookAt(0, yAt(z), z + (back ? 1 : -1)); rk.userData.body.rotation.y = t * 4;
    flame.position.set(0, yAt(z), z + (back ? -1.35 : 1.35)); flame.visible = show && !(t > 7.0 && t < 7.95); flame.scale.setScalar(.9 + .2 * Math.sin(t * 90));
    smoke.forEach((s, i) => { const tt = t - (i + 1) * (back ? .045 : .03), ok = show && ((t < 7.1 && tt > 5.92) || (t > 7.95 && tt > 7.95)); s.visible = ok; if (!ok) return; const k = i / smoke.length; s.position.set(Math.sin(i * 7) * .12 * k, yAt(z) + Math.cos(i * 5) * .12 * k + k * .15, zAt(tt) + (back ? -1.3 : 1.3)); s.scale.setScalar(.35 + k * 1.2); s.material.opacity = (1 - k) * .55 });
    // wall -> trampoline
    const b = bowZ(t), pos = geo.attributes.position.array, hy = 1.5 - CY;
    for (let i = 0; i < pos.length; i += 3) { const x = base[i], y = base[i + 1], edge = (1 - Math.pow(x / HS, 2)) * (1 - Math.pow(y / HS, 2)), d2 = x * x + (y - hy) * (y - hy); pos[i + 2] = -b * edge * Math.exp(-d2 / 1.5) * 1.27 }
    geo.attributes.position.needsUpdate = true; geo.computeVertexNormals();
    const rv = GRID ? 1 : seg(t, 9.55, 9.95); matT.opacity = rv; wallT.visible = rv > 0; wallB.visible = rv < 1; cap.visible = rv < .5 && !GRID; frame.visible = rv > 0; frame.scale.setScalar(rv > 0 ? 1 + .18 * Math.sin(Math.PI * seg(t, 9.55, 10.25)) * (1 - seg(t, 9.55, 10.25)) : 1);
    // blast
    const e = t - 12.35;
    parts.forEach((p, i) => { p.position.copy(p.userData.p0); p.rotation.set(0, 0, 0); if (e > 0) { const an = i * 2.3; p.position.x += Math.cos(an) * 3.5 * e; p.position.z += Math.sin(an) * 2.5 * e; p.position.y = Math.max(.1, p.position.y + (4 + i % 3 * 1.5) * e - 4.9 * e * e); p.rotation.set(e * (3 + i), e * 2, e * (i % 4)) } });
    fx.forEach((s, i) => { s.visible = e > 0; if (e <= 0) return; const fire = i < 12, an = i * 2.4, r = (fire ? 1.1 : 1.8) * (1 - Math.exp(-e * 5)); s.position.set(Math.cos(an) * r, 1.3 + Math.sin(an * 1.7) * r * .7 + (fire ? 0 : e * 1.5), 6.0 + Math.sin(an) * r * .5); s.scale.setScalar((fire ? 1.2 : 1.6) + e * 4 + (i % 4) * .3); s.material.opacity = fire ? Math.max(0, 1 - e * 1.5) : Math.min(.7, e * 4) * Math.max(0, 1 - e * .7) });
    // camera: moving shots, eased into each other
    let idx = 0; while (idx < SHOTS.length - 1 && t >= SHOTS[idx + 1][0]) idx++;
    let [p, l, fov] = SHOTS[idx][1](t); const w = (idx === 99) ? io(seg(t, SHOTS[idx][0], SHOTS[idx][0] + .3)) : 1;   // cuts between moving shots; blends only where safe
    if (idx > 0 && w < 1) { const [p2, l2, f2] = SHOTS[idx - 1][1](t); p = p.map((v, i) => lerp(p2[i], v, w)); l = l.map((v, i) => lerp(l2[i], v, w)); fov = lerp(f2, fov, w) }
    const sh = (t > 5.9 && t < 6.2 ? .05 * (6.2 - t) / .3 : 0) + (t > 6.95 && t < 7.3 ? .08 * (7.3 - t) / .35 : 0) + (e > 0 ? .2 * Math.exp(-e * 3) : 0);
    CAM.fov = fov; CAM.position.set(p[0] + sh * Math.sin(t * 130), p[1] + sh * Math.sin(t * 97), p[2]); CAM.lookAt(l[0], l[1], l[2]); CAM.updateProjectionMatrix();
    S.userData.whiteFlash = seg(t, 12.85, 13.15);
  };
};
