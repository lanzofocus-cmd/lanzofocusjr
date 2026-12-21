// ---- shared helpers (inlined per stunt file; all scoped inside the IIFE) ----
(() => {
ENVS.undefined = ENVS.hall;   // custom templates have no env entry in scenes2's lookup table
const V3 = THREE.Vector3;
const sstep = (a, b, x) => { x = cl((x - a) / (b - a)); return x * x * (3 - 2 * x) };
const roomSetup = (o = {}) => {
  S.background = new THREE.Color(o.bg ?? 0x0d3fa8); S.fog = null; S.environmentIntensity = .55; R.toneMappingExposure = 1.0;
  gridRoom();
  const key = new THREE.DirectionalLight(0xffffff, 2.6); key.position.set(4, 12, 9); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  const sc = key.shadow.camera; sc.left = -10; sc.right = 10; sc.top = 10; sc.bottom = -24; sc.far = 50; key.target.position.set(0, 0, -6); S.add(key, key.target);
  S.add(new THREE.HemisphereLight(0xcfe4ff, 0x1c3a8a, .9));
  const rim = new THREE.DirectionalLight(0x7fd2ff, 2.2); rim.position.set(-6, 6, -10); S.add(rim);
  const rim2 = new THREE.DirectionalLight(0xffd0a0, 1.2); rim2.position.set(8, 4, 6); S.add(rim2);
  S.userData.bloom = { strength: .42, radius: .65, threshold: .86 };
  { const n = 220, pp = new Float32Array(n * 3); for (let i = 0; i < n; i++) { pp[i * 3] = (rnd() - .5) * 20; pp[i * 3 + 1] = rnd() * 12; pp[i * 3 + 2] = -24 + rnd() * 30 }
    const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pp, 3)); S.add(new THREE.Points(pg, new THREE.PointsMaterial({ color: 0xcfe4ff, size: .05, transparent: true, opacity: .5, depthWrite: false }))); }
  return key;
};
// camera keyframes [t, px,py,pz, lx,ly,lz, fov] -> smooth Catmull-Rom hermite
const camKeys = (K, t) => {
  const n = K.length; if (t <= K[0][0]) return K[0].slice(1); if (t >= K[n - 1][0]) return K[n - 1].slice(1);
  let i = 0; while (i < n - 2 && t > K[i + 1][0]) i++;
  const a = K[i], b = K[i + 1], p0 = K[Math.max(0, i - 1)], p3 = K[Math.min(n - 1, i + 2)], h = b[0] - a[0], s = (t - a[0]) / h, s2 = s * s, s3 = s2 * s;
  const out = []; for (let c = 1; c < 8; c++) {
    const m1 = (b[c] - p0[c]) / (b[0] - p0[0] || 1) * h * (i === 0 ? .5 : 1), m2 = (p3[c] - a[c]) / (p3[0] - a[0] || 1) * h * (i + 2 >= n ? .5 : 1);
    out.push((2 * s3 - 3 * s2 + 1) * a[c] + (s3 - 2 * s2 + s) * m1 + (-2 * s3 + 3 * s2) * b[c] + (s3 - s2) * m2);
  } return out;
};
const camApply = (K, t, shake = 0) => {
  const c = camKeys(K, t); CAM.fov = c[6]; CAM.position.set(c[0] + shake * Math.sin(t * 131), c[1] + shake * .8 * Math.sin(t * 97 + 1), c[2]); CAM.lookAt(c[3], c[4], c[5]); CAM.updateProjectionMatrix();
};
// physical burst of small solids (confetti/cubes/paper), stepped analytically each frame
const Burst = (n, mk, o = {}) => {
  const it = []; for (let i = 0; i < n; i++) { const m = mk(i); m.castShadow = true; m.visible = false; S.add(m); it.push({ m, a: rnd() * 6.283, el: (o.up ?? .6) + rnd() * (o.spread ?? .6), sp: (o.sp ?? 5) * (.4 + rnd() * .9), r: [rnd() * 6, rnd() * 6, rnd() * 6], w: [(rnd() - .5) * 14, (rnd() - .5) * 14, (rnd() - .5) * 14] }) }
  const g = o.g ?? 9.8, bounce = o.bounce ?? .4, drag = o.drag ?? 0;
  return (e, org) => {
    it.forEach(q => { q.m.visible = e > 0; if (e <= 0) return; let x = org.x, y = org.y, z = org.z; let vx = Math.cos(q.a) * Math.cos(q.el) * q.sp * (o.dirx ?? 1), vy = Math.sin(q.el) * q.sp, vz = Math.sin(q.a) * Math.cos(q.el) * q.sp * (o.dirz ?? 1);
      const dt = 1 / 60; let rest = false; for (let s = 0; s < Math.min(e, 6) / dt; s++) { if (rest) break; vy -= g * dt; vx *= 1 - drag * dt; vz *= 1 - drag * dt; vy *= 1 - drag * dt * .5; x += vx * dt; y += vy * dt; z += vz * dt; const fl = o.floor ?? .06; if (y < fl) { y = fl; vy = Math.abs(vy) * bounce; vx *= .7; vz *= .7; if (vy < .4) { vy = 0; vx *= .9; vz *= .9 } } }
      q.m.position.set(x, y, z); q.m.rotation.set(q.r[0] + q.w[0] * Math.min(e, 2), q.r[1] + q.w[1] * Math.min(e, 2), q.r[2] + q.w[2] * Math.min(e, 2)); });
  };
};
const J = f => f.userData.J;
const rot = (j, x = 0, y = 0, z = 0) => j.rotation.set(x, y, z);
// running / walking cycle on a human (call AFTER f.userData.update); ph = phase (rad), amp 0..1, lean
const gait = (f, ph, amp = 1, lean = .2, arm = 1) => {
  const j = J(f); for (const [s, hp, kn, sh, el, an] of [[0, j.rHp, j.rKn, j.rSh, j.rEl, j.rAn], [1, j.lHp, j.lKn, j.lSh, j.lEl, j.lAn]]) {
    const p = ph + s * Math.PI; const sn = Math.sin(p), cs = Math.cos(p);
    rot(hp, -.95 * amp * sn, 0, s ? .03 : -.03); rot(kn, .12 + amp * (.2 + 1.25 * Math.max(0, cs * (sn > -.2 ? 1 : .2) + .1)) * (1), 0, 0); rot(an, -.1 + .3 * amp * sn);
    rot(sh, 1.0 * amp * sn * arm, 0, (s ? -.1 : .1)); rot(el, -.5 - 1.15 * amp * arm);
  }
  rot(j.spine, lean); rot(j.neck, -lean * .5); j.hips.position.y = .98 - .03 * amp + .05 * amp * Math.abs(Math.cos(ph)); j.hips.rotation.y = .12 * amp * Math.sin(ph); j.chest.rotation.y = -.15 * amp * Math.sin(ph);
};
const whiteOut = t => { S.userData.whiteFlash = Math.max(S.userData.whiteFlash || 0, seg(t, 9.55, 10.08)) };
const emis = (c, e = 1, r = .4) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: .05, emissive: c, emissiveIntensity: e });
const mesh = (g, m, x = 0, y = 0, z = 0, sh = true) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = sh; o.receiveShadow = true; return o };
T.v29 = (P) => {
  const key = roomSetup(); key.intensity = 2.2;
  S.userData.blurN = t => (t > 8.4 && t < 9.4) ? 4 : 1;
  const GZ = -23.4;
  // robot path
  const RS = 3.1, T0 = 1.5; const zAt = t => { if (t < T0) return 0; const a = t - T0; return -RS * (a - (1 - Math.exp(-a * 3)) / 3) };
  const tEnd = 8.8, zEnd = zAt(tEnd), sc = (GZ + .1) / zEnd; const zr = t => t > tEnd ? zAt(tEnd) * sc - 1.4 * (1 - Math.exp(-(t - tEnd) * 3)) : zAt(t) * sc;
  const robot = mannequin(0, { shirt: 0xe4ebf2 }); robot.rotation.y = Math.PI; robot.position.set(.4, 0, 0); S.add(robot); robot.scale.setScalar(1.0);
  const rl = new THREE.PointLight(0x5ad2ff, 14, 9); S.add(rl);
  // runway with the "line of code"
  const cv = document.createElement('canvas'); cv.width = 512; cv.height = 640; { const g = cv.getContext('2d'); g.fillStyle = '#071a3a'; g.fillRect(0, 0, 512, 640); g.fillStyle = 'rgba(90,210,255,.12)'; g.fillRect(0, 0, 512, 640); g.strokeStyle = '#5ad2ff'; g.lineWidth = 8; g.strokeRect(6, 6, 500, 628);
    g.fillStyle = '#7ee6ff'; g.shadowColor = '#5ad2ff'; g.shadowBlur = 24; g.textAlign = 'center'; g.font = 'bold 76px monospace'; g.fillText('IF 07:00', 256, 230); g.fillStyle = '#ffffff'; g.fillText('THEN', 256, 340); g.fillStyle = '#ffd166'; g.fillText('RUN();', 256, 450); g.font = 'bold 40px monospace'; g.fillStyle = '#5ad2ff'; g.fillText('>>> >>>', 256, 560) }
  const tex = new THREE.CanvasTexture(cv); tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.repeat.set(1, 4); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
  const run = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 5.6 * 4.3), new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: .92, toneMapped: false })); run.rotation.x = -Math.PI / 2; run.position.set(.4, .02, -11.7); S.add(run);
  const gates = []; for (let i = 0; i < 5; i++) { const g = mesh(new THREE.TorusGeometry(1.9, .05, 10, 60), new THREE.MeshBasicMaterial({ color: 0x7ee6ff, toneMapped: false }), .4, 1.9, -4 - i * 4.2, false); S.add(g); gates.push(g) }
  const fg = new THREE.Group(); fg.position.set(.4, 2.2, GZ); S.add(fg);
  fg.add(mesh(new THREE.TorusGeometry(2.3, .12, 16, 72), emis(0xffd166, 1.0, .3), 0, 0, 0, false)); const core = new THREE.Mesh(new THREE.CircleGeometry(2.25, 48), new THREE.MeshBasicMaterial({ color: 0xfff2c0, transparent: true, opacity: .0, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false })); fg.add(core);
  const fgl = glow(0xffd166, 9, .35); fg.add(fgl);
  const ringFx = new THREE.Mesh(new THREE.RingGeometry(.9, 1, 64), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, side: THREE.DoubleSide })); ringFx.position.set(.4, 2.0, GZ + .2); S.add(ringFx);
  const sparks = Burst(90, i => mesh(new THREE.BoxGeometry(.09, .09, .09), emis(i % 2 ? 0x7ee6ff : 0xffd166, 1.5, .4), 0, 0, 0, false), { sp: 11, up: .5, spread: .9, g: 6, drag: .6, bounce: .35 });
  // bed + sleeping human + giant alarm clock
  const bed = new THREE.Group(); bed.position.set(-1.9, 0, -.1); S.add(bed);
  bed.add(mesh(new THREE.BoxGeometry(1.7, .35, 2.5), new THREE.MeshStandardMaterial({ color: 0x4a3a2e, roughness: .6 }), 0, .18, 0)); bed.add(mesh(new THREE.BoxGeometry(1.6, .26, 2.4), new THREE.MeshStandardMaterial({ color: 0xe9ecf4, roughness: .9 }), 0, .5, 0));
  bed.add(mesh(new THREE.BoxGeometry(1.7, 1.1, .12), new THREE.MeshStandardMaterial({ color: 0x4a3a2e, roughness: .6 }), 0, .75, -1.3)); bed.add(mesh(new THREE.BoxGeometry(.8, .16, .45), new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .9 }), 0, .72, -.9));
  const duvet = mesh(new THREE.BoxGeometry(1.64, .22, 1.35), new THREE.MeshStandardMaterial({ color: 0x3b6fd0, roughness: .95 }), 0, .8, .55); bed.add(duvet);
  const hum = humanMan({ skin: 0xc9916a, hair: 0x1a120d, cloth: 0xa23a3a, pants: 0x2a2f3c, stubble: true }); hum.rotation.x = -Math.PI / 2; hum.position.set(-1.9, .82, .85); S.add(hum);
  const clk = new THREE.Group(); clk.position.set(-.55, 0, -.75); S.add(clk);
  clk.add(mesh(new THREE.BoxGeometry(.9, .5, .5), new THREE.MeshStandardMaterial({ color: 0x1b1d24, roughness: .4, metalness: .3 }), 0, .85, 0)); clk.add(mesh(new THREE.BoxGeometry(1.2, .6, 1.2), new THREE.MeshStandardMaterial({ color: 0x9a6a3e, roughness: .6 }), 0, .3, 0));
  const dc = document.createElement('canvas'); dc.width = 256; dc.height = 128; const dt = new THREE.CanvasTexture(dc); dt.colorSpace = THREE.SRGBColorSpace;
  const dm = new THREE.Mesh(new THREE.PlaneGeometry(.8, .4), new THREE.MeshBasicMaterial({ map: dt, toneMapped: false })); dm.position.set(0, .85, .26); clk.add(dm);
  const bells = []; for (const sx of [-1, 1]) { const b = mesh(new THREE.SphereGeometry(.17, 20, 12, 0, 6.283, 0, 1.6), emis(0xc9ccd6, .1, .25), sx * .27, 1.16, 0); b.material.metalness = .9; clk.add(b); bells.push(b) }
  const hammer = mesh(new THREE.BoxGeometry(.04, .2, .04), dark2(), 0, 1.22, 0); clk.add(hammer);
  function dark2() { return new THREE.MeshStandardMaterial({ color: 0x222222 }) }
  const wav = []; for (let i = 0; i < 4; i++) { const r = new THREE.Mesh(new THREE.RingGeometry(.9, .95, 40), new THREE.MeshBasicMaterial({ color: 0xff6a5a, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false })); r.position.set(-.55, 1.1, -.75); S.add(r); wav.push(r) }
  const drawClk = (alarm, t) => { const g = dc.getContext('2d'); g.fillStyle = alarm ? '#2a0606' : '#0a0e18'; g.fillRect(0, 0, 256, 128); g.font = 'bold 92px monospace'; g.textAlign = 'center'; g.fillStyle = alarm ? '#ff4a3a' : '#ff8a3a'; g.shadowColor = g.fillStyle; g.shadowBlur = 18; const on = !alarm || (Math.floor(t * 8) % 2 === 0 || t > 3.5); g.globalAlpha = on ? 1 : .35; g.fillText(alarm ? '07:00' : '06:59', 128, 98); dt.needsUpdate = true };
  const CK = [[0, -1.0, 2.5, 5.0, -.9, .8, 0, 58], [1.3, -.6, 2.0, 3.8, -.6, .9, -.3, 52], [2.5, -2.0, 2.3, 4.2, .2, 1.1, -4.0, 46], [5.0, 3.2, 1.6, 2.8, 0, 1.2, 0, 40], [7.0, 1.6, 1.4, 3.6, 0, 1.4, -3.0, 44], [8.8, .5, 1.5, 4.4, 0, 1.8, -3.0, 48]];
  return u => {
    const t = CURT, e = t - tEnd, alarm = t >= T0, z = zr(t), v = (zr(t + .03) - zr(t - .03)) / .06;
    drawClk(alarm, t);
    // robot
    robot.position.set(.4, 0, z); const run = t >= T0 + .1; pose(robot, run ? 'run' : 'idle', run ? .78 : 1); if (e > 0) pose(robot, 'idle', 1);
    rl.position.set(.4, 1.4, z + 1.2);
    // human: stirs, flails at the alarm, buries head
    const j = J(hum); hum.userData.update(t, 'stand'); const fl = alarm ? 1 : .0;
    rot(j.rSh, -1.7 + .5 * Math.sin(t * 6) * fl, 0, -.5 + .3 * Math.sin(t * 4.1) * fl); rot(j.rEl, -.6); rot(j.lSh, .2 * Math.sin(t * 3) , 0, .3); j.head.rotation.set(.0, .35 * Math.sin(t * 3.3) * fl, .1 * Math.sin(t * 5) * fl);
    if (t > 3.0) { rot(j.rSh, -2.4 + .08 * Math.sin(t * 5), 0, -.2); rot(j.rEl, -1.9); rot(j.lSh, -2.4, 0, .2); rot(j.lEl, -1.9); j.head.rotation.set(.3, 0, 0) } // hands over his face, ignoring
    hum.position.y = .84 + .01 * Math.sin(t * 1.9);
    // alarm clock rings
    const ring = alarm && t < 8.9 ? 1 : 0; clk.position.x = -.55 + .012 * Math.sin(t * 90) * ring; clk.rotation.z = .02 * Math.sin(t * 70) * ring; bells[0].position.y = bells[1].position.y = 1.16 + .02 * Math.sin(t * 90) * ring; hammer.position.x = .27 * Math.sin(t * 90) * ring;
    wav.forEach((w, i) => { const k = ((t * 1.6) + i / 4) % 1; w.visible = ring > 0; w.scale.setScalar(.5 + k * 2.2); w.material.opacity = (1 - k) * .55; w.lookAt(CAM.position) });
    // gates streaming past + final gate
    gates.forEach((g, i) => { g.material.color.setHex(0x7ee6ff); g.scale.setScalar(1) });
    const act = sstep(8.0, 8.7, t); core.material.opacity = .5 * act * (e > 0 ? Math.max(0, 1 - e * 3) : 1); fgl.material.opacity = .35 + .5 * act; fg.rotation.z = t * .3;
    // payoff
    sparks(e, new THREE.Vector3(.4, 2.0, GZ)); ringFx.material.opacity = e > 0 && e < .7 ? (1 - e / .7) * .9 : 0; ringFx.scale.setScalar(1 + Math.max(0, e) * 8);
    // camera: follows the robot, then holds in front of the gate
    const c = camKeys(CK, t), w = sstep(2.4, 3.2, t) ; const rz = Math.min(z, 0); const hold = t > 8.0 ? sstep(8.0, 8.5, t) : 0;
    const relPos = [c[0], c[1], c[2] + (t < 2.0 ? 0 : rz * w)], relLook = [c[3], c[4], c[5] + (t < 2.0 ? 0 : rz * w)];
    // cam keys 0-1.4 are absolute (robot still); after that keys are relative to robot z (blended in)
    let px = c[0], py = c[1], pz = c[2] + rz * w, lx = c[3], ly = c[4], lz = c[5] + rz * w;
    if (t > 8.0) { const zh = zr(8.0); pz = lerp(pz, GZ + 5.2, hold); lz = lerp(lz, GZ + (-.0), hold); px = lerp(px, .4, hold); lx = lerp(lx, .4, hold) }
    CAM.fov = c[6]; CAM.position.set(px + (e > 0 ? .15 * Math.exp(-e * 3) * Math.sin(t * 100) : 0), py, pz); CAM.lookAt(lx, ly, lz); CAM.updateProjectionMatrix();
    whiteOut(t); if (e > 0 && e < .1) S.userData.whiteFlash = Math.max(S.userData.whiteFlash, .5);
  };
};
})();
