// Real-time 3D hook scenes (three.js) rendered frame by frame from Playwright. window.setup(job) / window.draw(u, T)
const GOLD = 0xffc454, WARM = 0xffcc96;
let R, S, CAM, cur, W = 720, H = 1280;
const lerp = (a, b, t) => a + (b - a) * t, cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const ease = x => { x = cl(x); return 1 - Math.pow(1 - x, 3) }, io = x => { x = cl(x); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2 };
const seg = (u, a, b) => cl((u - a) / (b - a));

function glowTex() {
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d');
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(.25, 'rgba(255,255,255,.45)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c);
}
let GT;
function glow(color, size, op = 1) {
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: GT, color, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, opacity: op }));
  s.scale.set(size, size, 1); return s;
}
function label(text, color = '#ffc454', size = 64) {
  const c = document.createElement('canvas'); c.width = 768; c.height = 192; const t = new THREE.CanvasTexture(c);
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthWrite: false }));
  sp.scale.set(3.2, .8, 1); sp.visible = false; sp.userData.set = (txt, a = 1) => {
    const g = c.getContext('2d'); g.clearRect(0, 0, 768, 192);
    g.font = `800 ${size}px Inter, Arial, sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.shadowColor = color; g.shadowBlur = 18; g.fillStyle = color; g.fillText(txt, 384, 96); t.needsUpdate = true; sp.material.opacity = a;
  }; sp.userData.set(text); return sp;
}
const M = (c, r = .5, e = 0, ec = 0) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: .05, emissive: ec || 0x000000, emissiveIntensity: e });

const SHIRTS = [0xd8352f, 0x2f6fd8, 0xf2c230, 0x2fa86a, 0xe86fb0, 0xf2f2f2, 0xff7a2f], SKINS = [0xf0c8a0, 0xc68a5e, 0x8a5a3a, 0xe0b090, 0x5e3a28];
function mannequin(color = 0xf0f0f0, opt = {}) {
  const g = new THREE.Group(); const shirt = M(opt.shirt || SHIRTS[Math.floor(rnd() * SHIRTS.length)], .7), skin = M(opt.skin || SKINS[Math.floor(rnd() * SKINS.length)], .6), pants = M(opt.pants || 0x23283a, .8), hair = M(opt.hair || 0x20160f, .6), mat = shirt;
  const mk = (geo, x, y, z, mt) => { const m = new THREE.Mesh(geo, mt || shirt); m.position.set(x, y, z); m.castShadow = true; m.receiveShadow = true; return m };
  const torso = mk(new THREE.CapsuleGeometry(.27, .55, 6, 16), 0, 1.3, 0);
  const head = mk(new THREE.SphereGeometry(.2, 28, 18), 0, 1.98, 0, skin);
  const cap = new THREE.Mesh(new THREE.SphereGeometry(.215, 24, 14, 0, Math.PI * 2, 0, Math.PI * .55), hair); cap.position.set(0, .03, -.01); cap.rotation.x = -.25; cap.castShadow = true; head.add(cap);
  for (const ex of [-.07, .07]) { const ey = new THREE.Mesh(new THREE.SphereGeometry(.022, 8, 6), new THREE.MeshBasicMaterial({ color: 0x111111 })); ey.position.set(ex, .02, .185); head.add(ey) }
  const neck = mk(new THREE.CylinderGeometry(.07, .09, .12, 10), 0, 1.78, 0, skin);
  const limb = (len, r, x, y, mt, hand) => { const p = new THREE.Group(); p.position.set(x, y, 0); const m = new THREE.Mesh(new THREE.CapsuleGeometry(r, len, 4, 10), mt); m.position.y = -len / 2 - r; m.castShadow = true; p.add(m); if (hand) { const h = new THREE.Mesh(new THREE.SphereGeometry(r * 1.1, 10, 8), skin); h.position.y = -len - r * 1.6; p.add(h) } else { const sh = new THREE.Mesh(new THREE.BoxGeometry(r * 2.2, r * 1.2, r * 3.4), M(0x181818, .5)); sh.position.set(0, -len - r * 1.7, r * .6); sh.castShadow = true; p.add(sh) } return p };
  const armL = limb(.55, .075, -.38, 1.62, shirt, true), armR = limb(.55, .075, .38, 1.62, shirt, true);
  const legL = limb(.7, .1, -.15, .92, pants), legR = limb(.7, .1, .15, .92, pants);
  [torso, head, neck, armL, armR, legL, legR].forEach(m => g.add(m));
  g.userData = { torso, head, armL, armR, legL, legR }; return g;
}
const ENVS = {
  desert: { top: '#3a2d6b', mid: '#e8765a', hor: '#ffc27a', fog: 0xf0a070, fogd: .028, ground: '#c9985a', sun: 0xffb070, sunI: 3.2, hemi: [0xffd2a8, 0x4a3050, .9], exp: 1.15, sunPos: [-9, 3, -14] },
  dusk: { top: '#0c1f4a', mid: '#2f5fa8', hor: '#f4a672', fog: 0x4a6a9a, fogd: .03, ground: '#3a3f4a', sun: 0xffa868, sunI: 2.6, hemi: [0x9ab8ff, 0x20202a, .8], exp: 1.2, sunPos: [10, 2, -16] },
  meadow: { top: '#2f7fd8', mid: '#8fc6f0', hor: '#ffe8c0', fog: 0xcfe0e8, fogd: .02, ground: '#4f8a3a', sun: 0xfff0c8, sunI: 3.4, hemi: [0xbfdfff, 0x3a5a2a, 1.0], exp: 1.05, sunPos: [8, 5, -14] },
  beach: { top: '#2a74c8', mid: '#7fc0ee', hor: '#fff0d0', fog: 0xd8e8f0, fogd: .018, ground: '#e3cfa0', sun: 0xfff0d0, sunI: 3.6, hemi: [0xcfe8ff, 0x8a7a5a, 1.0], exp: 1.05, sunPos: [-8, 5, -16] },
  night: { top: '#07051a', mid: '#2a1450', hor: '#c8508a', fog: 0x2a1840, fogd: .03, ground: '#15131f', sun: 0xff7ac8, sunI: 2.2, hemi: [0x6a7aff, 0x100820, .7], exp: 1.25, sunPos: [0, 3, -18] },
  hall: { top: '#17181c', mid: '#2a2a32', hor: '#6a5a4a', fog: 0x1a1a20, fogd: .035, ground: '#55535a', sun: 0xffd9a8, sunI: 2.6, hemi: [0xb0b8d0, 0x202024, .8], exp: 1.2, sunPos: [0, 4, -10] },
};
let ENV;
function skyTex(e) {
  const c = document.createElement('canvas'); c.width = 4; c.height = 512; const g = c.getContext('2d'); const gr = g.createLinearGradient(0, 0, 0, 512);
  gr.addColorStop(0, e.top); gr.addColorStop(.55, e.mid); gr.addColorStop(.72, e.hor); gr.addColorStop(1, e.hor);
  g.fillStyle = gr; g.fillRect(0, 0, 4, 512); const t = new THREE.CanvasTexture(c); return t;
}
function groundTex(base) {
  const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d'); g.fillStyle = base; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 9000; i++) { const v = Math.random(); g.fillStyle = v > .5 ? `rgba(255,255,255,${.05 * Math.random()})` : `rgba(0,0,0,${.1 * Math.random()})`; g.fillRect(Math.random() * 512, Math.random() * 512, 2 + Math.random() * 6, 1 + Math.random() * 3) }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(24, 24); t.anisotropy = 4; return t;
}
function lights() {
  const e = ENV; S.add(new THREE.HemisphereLight(e.hemi[0], e.hemi[1], e.hemi[2] * 1.6));
  const k = new THREE.DirectionalLight(e.sun, e.sunI); k.position.set(-e.sunPos[0] * .6 + 3, 6, 8); k.castShadow = true; k.shadow.mapSize.set(2048, 2048); k.shadow.bias = -.0004; k.shadow.radius = 4;
  Object.assign(k.shadow.camera, { left: -12, right: 12, top: 12, bottom: -12, near: 1, far: 40 }); S.add(k);
  const r = new THREE.DirectionalLight(0x8fb0ff, 1.1); r.position.set(e.sunPos[0], 5, e.sunPos[2]); S.add(r);
  const sg = glow(e.sun, 22, .85); sg.position.set(e.sunPos[0] * 2.2, e.sunPos[1] + 2, e.sunPos[2] * 2.2); S.add(sg);
}
function floor(size = 90) {
  const m = new THREE.Mesh(new THREE.CircleGeometry(size, 64), new THREE.MeshStandardMaterial({ map: groundTex(ENV.ground), roughness: .85, metalness: 0 }));
  m.rotation.x = -Math.PI / 2; m.receiveShadow = true; S.add(m);
  for (let i = 0; i < 40; i++) { const r = new THREE.Mesh(new THREE.DodecahedronGeometry(.1 + rnd() * .25, 0), M(0x7a7066, .9)); r.position.set((rnd() - .5) * 40, .08, -rnd() * 24 + 4); r.castShadow = true; S.add(r) }
}
function dust(n = 120, spread = 14) {
  const g = new THREE.BufferGeometry(), p = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { p[i * 3] = (Math.random() - .5) * spread * 2; p[i * 3 + 1] = Math.random() * 7; p[i * 3 + 2] = (Math.random() - .5) * spread * 2 }
  g.setAttribute('position', new THREE.BufferAttribute(p, 3));
  const pt = new THREE.Points(g, new THREE.PointsMaterial({ color: 0xffe2b0, size: .05, transparent: true, opacity: .6, depthWrite: false })); S.add(pt); return pt;
}
let seed = 1; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

// ------------------------------------------------ templates
const T = {};
T.projectile = (P) => {
  lights(); floor(); const dp = dust(); const G = new THREE.Group(); G.rotation.y = Math.PI / 2; S.add(G);
  const f = mannequin(); f.position.set(-2.6, 0, 0); f.rotation.y = Math.PI / 2; G.add(f);
  const tube = new THREE.Mesh(new THREE.CylinderGeometry(.13, .15, 1.6, 20), M(0x2a2a2e, .4)); tube.rotation.z = Math.PI / 2; tube.castShadow = true;
  const flare = new THREE.Mesh(new THREE.CylinderGeometry(.19, .13, .3, 20), M(GOLD, .3, .6, GOLD)); flare.position.y = .85; tube.add(flare);
  const lau = new THREE.Group(); lau.add(tube); lau.position.set(-2.35, 1.62, 0); G.add(lau);
  // upright trampoline: frame ring, bouncy mat (deforms), legs
  const tr = new THREE.Group(); tr.position.set(9, 1.9, 0); tr.scale.setScalar(1.7); G.add(tr);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(1.7, .1, 16, 64), M(0xd8352f, .35)); ring.rotation.y = Math.PI / 2; ring.castShadow = true; tr.add(ring);
  const matG = new THREE.CircleGeometry(1.62, 48, 0, Math.PI * 2); const base = matG.attributes.position.array.slice();
  const mat = new THREE.Mesh(matG, new THREE.MeshStandardMaterial({ color: 0x1d3f8a, roughness: .55, side: THREE.DoubleSide })); mat.rotation.y = Math.PI / 2; tr.add(mat);
  for (const sz of [-1.2, 1.2]) { const lg = new THREE.Mesh(new THREE.CylinderGeometry(.08, .08, 2, 10), M(0x303030)); lg.position.set(.2, -.95, sz); tr.add(lg) }
  const rocket = new THREE.Group(); const rb = new THREE.Mesh(new THREE.CapsuleGeometry(.14, .55, 6, 14), M(0xe8e8e8, .3)); rb.rotation.z = Math.PI / 2; rocket.add(rb);
  const tail = glow(0xff8a2a, 1.8, .95); tail.position.x = -.6; rocket.add(tail); G.add(rocket);
  const flashS = glow(0xfff2c8, 3, 0); G.add(flashS); const ringFx = new THREE.Mesh(new THREE.RingGeometry(.9, 1, 48), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, side: THREE.DoubleSide })); ringFx.rotation.y = Math.PI / 2; ringFx.position.set(8.9, 1.9, 0); ringFx.scale.setScalar(1); G.add(ringFx);
  const lab = label('TRAMPOLINE', '#cfcfcf', 48); lab.position.set(3, 4.0, 0); G.add(lab); lab.userData.set(P.target || 'THE WALL', 1);
  const imp = new THREE.Vector3(8.7, 1.9, 0);
  return u => {
    const aim = io(seg(u, 0, .3)); lau.rotation.z = lerp(-.25, .05, aim);
    f.userData.armR.rotation.x = -1.4; f.userData.armR.rotation.z = 0; f.userData.armL.rotation.x = -1.1; f.userData.torso.rotation.z = 0;
    f.userData.armR.position.y = 1.62; f.userData.armR.rotation.y = 0;
    const fire = seg(u, .3, .46), ret = seg(u, .56, .92), hit = seg(u, .46, .58);
    const muzzle = new THREE.Vector3(-2.35 + .95 * Math.cos(lau.rotation.z), 1.62 + .95 * Math.sin(lau.rotation.z), 0);
    f.position.x = -2.6 - .25 * Math.sin(cl(seg(u, .3, .4)) * Math.PI);  // recoil
    lau.position.x = -2.35 + (f.position.x + 2.6);
    let rp;
    if (u < .3) { rocket.visible = false } else if (u < .56) { rocket.visible = true; rp = muzzle.clone().lerp(imp, ease(fire)); rocket.position.copy(rp); rocket.rotation.z = 0 }
    else { rocket.visible = true; const camP = new THREE.Vector3(-4.6, 2.1, 1.1); const k = ease(ret); rp = imp.clone().lerp(camP, k); rp.y += Math.sin(k * Math.PI) * .6; rocket.position.copy(rp); rocket.rotation.y = Math.PI; rocket.rotation.z = -.05; rocket.scale.setScalar(1 + 1.4 * k * k) }
    const p = matG.attributes.position.array;
    const bow = Math.sin(cl(hit) * Math.PI) * (u < .58 ? 1 : 0) + (u >= .58 ? Math.exp(-(u - .58) * 18) * Math.cos((u - .58) * 90) * .25 : 0);
    for (let i = 0; i < p.length; i += 3) { const r = Math.hypot(base[i], base[i + 1]) / 1.62; p[i + 2] = base[i + 2] + bow * 1.1 * (1 - r * r) }
    matG.attributes.position.needsUpdate = true; matG.computeVertexNormals();
    flashS.position.copy(muzzle); flashS.material.opacity = cl(1 - Math.abs(u - .31) * 40) ;
    ringFx.material.opacity = hit > 0 && hit < 1 ? (1 - hit) * .9 : 0; ringFx.scale.setScalar(1 + hit * 4);
    dp.rotation.y = u * .4;
    const sh = (hit > 0 && hit < .7) ? (.08 * Math.sin(u * 220)) * (1 - hit) : 0;
    CAM.position.set(lerp(1.0, 1.4, u) + sh, lerp(2.0, 2.2, u) + sh, lerp(5.8, 4.8, u)); CAM.lookAt(lerp(0, .3, u), 2.0, -6);
    if (u > .88) { S.userData.whiteFlash = seg(u, .88, .95) }
  };
};
T.crowd = (P) => {
  lights(); floor(); const dp = dust();
  const crowd = [];
  for (let row = 0; row < 5; row++) for (let i = -4; i <= 4; i++) {
    const m = mannequin(0x8a8a90); m.position.set(i * 1.25 + (row % 2) * .6, 0, -2.2 - row * 1.8); m.rotation.y = (rnd() - .5) * .5; S.add(m);
    m.userData.head.rotation.x = .6; m.userData.armL.rotation.x = -1.0; m.userData.armR.rotation.x = -1.0;
    const ph = new THREE.Mesh(new THREE.BoxGeometry(.2, .3, .03), new THREE.MeshBasicMaterial({ color: 0x5ea0ff })); ph.position.set(0, 1.35, .38); m.add(ph);
    const g2 = glow(0x4a7cff, .9, .45); g2.position.set(0, 1.4, .5); m.add(g2); crowd.push(m);
  }
  const hero = mannequin(0, { shirt: 0xff3b3b }); hero.position.set(0, 0, 1.2); S.add(hero);
  const kind = P.prop || 'crescent', pm = M(GOLD, .3, .8, 0xaa6a00); let prop;
  if (kind === 'crescent') { prop = new THREE.Mesh(new THREE.TorusGeometry(.5, .1, 16, 40, Math.PI * 1.1), pm); prop.rotation.z = Math.PI * .95; prop.position.set(0, 2.45, 0) }
  else if (kind === 'cone') { prop = new THREE.Mesh(new THREE.ConeGeometry(.28, .9, 24), pm); prop.position.set(0, 2.5, 0) }
  else if (kind === 'crown') { prop = new THREE.Mesh(new THREE.CylinderGeometry(.34, .26, .35, 6, 1, true), pm); prop.position.set(0, 2.32, 0) }
  else { prop = new THREE.Mesh(new THREE.BoxGeometry(.7, .55, .5), pm); prop.position.set(0, 2.36, 0) }
  prop.castShadow = true; hero.add(prop);
  const spot = new THREE.SpotLight(0xffd79a, 7, 30, .28, .5); spot.position.set(0, 9, 4); spot.castShadow = true; S.add(spot); S.add(spot.target);
  const shaft = new THREE.Mesh(new THREE.ConeGeometry(2.4, 10, 32, 1, true), new THREE.MeshBasicMaterial({ color: GOLD, transparent: true, opacity: .07, side: THREE.DoubleSide, depthWrite: false })); S.add(shaft);
  return u => {
    const sw = io(seg(u, .45, .8)), tx = lerp(0, -4.5, sw), tz = lerp(1.2, -5, sw);
    spot.target.position.set(tx, 1, tz); spot.target.updateMatrixWorld(); spot.position.set(lerp(0, tx * .5, sw), 9, 4);
    shaft.position.set(spot.position.x * .5 + tx * .5, 4.5, spot.position.z * .5 + tz * .5); shaft.lookAt(tx, 0, tz); shaft.rotateX(Math.PI / 2); shaft.scale.setScalar(1 + sw * .3);
    hero.userData.armL.rotation.x = 0; hero.userData.armR.rotation.x = 0; hero.position.y = .04 * Math.abs(Math.sin(u * 40));
    hero.userData.head.rotation.y = Math.sin(u * 9) * .5;
    crowd.forEach((m, i) => { m.userData.head.rotation.x = .6 + .05 * Math.sin(u * 12 + i) });
    CAM.position.set(lerp(-.4, .6, u) + Math.sin(u * 1.2) * .6, lerp(1.8, 2.3, u), lerp(6.2, 3.8, ease(u))); CAM.lookAt(0, 1.9, -1);
  };
};
T.repeat = (P) => {
  lights(); floor(); const dp = dust();
  const f = mannequin(); f.position.set(-1.3, 0, .2); f.rotation.y = Math.PI * .35; S.add(f);
  const shov = new THREE.Group(); const sh = new THREE.Mesh(new THREE.CylinderGeometry(.04, .04, 1.6, 8), M(0x6a4a2a)); sh.position.y = -.2; const bl = new THREE.Mesh(new THREE.BoxGeometry(.4, .5, .05), M(0x9a9a9a, .3)); bl.position.y = -1.0; shov.add(sh); shov.add(bl); shov.position.set(0, 0, .2); f.userData.armR.add(shov);
  const grp = new THREE.Group(); grp.position.set(1.3, 0, 0); S.add(grp);
  const kind = P.object || 'seed', gm = M(0xf2f2f2, .4), am = M(GOLD, .3, .5, 0xaa6a00);
  const plinth = new THREE.Mesh(new THREE.CylinderGeometry(.9, 1.0, .35, 32), M(0x1a1a1e, .4)); plinth.position.y = .17; plinth.receiveShadow = true; grp.add(plinth);
  let sprout = null;
  if (kind === 'mug') { const b = new THREE.Mesh(new THREE.CylinderGeometry(.5, .45, .9, 32), gm); b.position.y = .85; b.castShadow = true; grp.add(b); const h = new THREE.Mesh(new THREE.TorusGeometry(.3, .07, 12, 24, Math.PI), gm); h.position.set(.55, .85, 0); h.rotation.z = -Math.PI / 2; grp.add(h) }
  else if (kind === 'door') { const dm = new THREE.Mesh(new THREE.BoxGeometry(1.1, 2.0, .12), gm); dm.position.y = 1.35; dm.castShadow = true; grp.add(dm); const kb = new THREE.Mesh(new THREE.SphereGeometry(.07, 12, 8), am); kb.position.set(.38, 1.3, .1); grp.add(kb) }
  else if (kind === 'coin') { const c = new THREE.Mesh(new THREE.CylinderGeometry(.8, .8, .12, 48), am); c.rotation.x = Math.PI / 2; c.position.y = 1.2; c.castShadow = true; grp.add(c); grp.userData.spin = c }
  else if (kind === 'clock') { const c = new THREE.Mesh(new THREE.CylinderGeometry(.85, .85, .2, 48), gm); c.rotation.x = Math.PI / 2; c.position.y = 1.3; c.castShadow = true; grp.add(c); const hand = new THREE.Mesh(new THREE.BoxGeometry(.06, .6, .04), am); hand.position.set(0, 1.3, .13); hand.geometry.translate(0, .3, 0); grp.add(hand); grp.userData.hand = hand }
  else { const mound = new THREE.Mesh(new THREE.SphereGeometry(.7, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), M(0x3a2a1a, .9)); mound.position.y = .35; grp.add(mound); sprout = new THREE.Mesh(new THREE.CylinderGeometry(.03, .04, 1, 8), am); sprout.geometry.translate(0, .5, 0); sprout.position.y = 1.0; grp.add(sprout) }
  const cnt = label('ATTEMPT 1'); cnt.position.set(0, 4.2, 0); S.add(cnt);
  const sun = glow(0xfff0c0, 2.2, .9); S.add(sun);
  const sunM = new THREE.Mesh(new THREE.SphereGeometry(.28, 16, 12), new THREE.MeshBasicMaterial({ color: 0xffe9b0 })); S.add(sunM);
  return u => {
    const sw = Math.sin(u * 60);
    f.userData.armR.rotation.x = -1.2 + .9 * sw; f.userData.armL.rotation.x = -.8 + .4 * sw; f.userData.torso.rotation.x = .08 * sw;
    const n = Math.floor(1 + u * 28); cnt.userData.set('ATTEMPT ' + n);
    const ang = Math.PI * (.1 + .8 * ((u * 3) % 1)); sunM.position.set(Math.cos(Math.PI - ang) * 6, 1.5 + Math.sin(ang) * 5, -3); sun.position.copy(sunM.position);
    if (grp.userData.spin) grp.userData.spin.rotation.z = u * 12; if (grp.userData.hand) grp.userData.hand.rotation.z = -u * 40;
    if (sprout) sprout.scale.y = .1 + .5 * u;
    const z = lerp(6.8, 4.6, ease(u)); CAM.position.set(lerp(-.8, .6, u), lerp(1.7, 2.1, u), z); CAM.lookAt(lerp(-.1, .7, u), 1.5, 0);
  };
};
T.tower = (P) => {
  lights(); floor(); const dp = dust();
  const blocks = []; const N = 14;
  for (let i = 0; i < N; i++) { const b = new THREE.Mesh(new THREE.BoxGeometry(2.6 - i * .1, .42, 1.6 - i * .05), M(i % 2 ? 0xf2f2f2 : 0xe0c98f, .5)); b.castShadow = b.receiveShadow = true; b.position.set(1.6, .22 + i * .44, 0); S.add(b); blocks.push(b) }
  const f = mannequin(); f.position.set(-2.2, 0, 1); f.rotation.y = Math.PI * .3; S.add(f);
  const cb = new THREE.Mesh(new THREE.BoxGeometry(.4, .5, .04), M(GOLD, .4, .5, 0xaa6a00)); cb.position.set(0, -.3, .2); f.userData.armR.add(cb); f.userData.armR.rotation.x = -.9;
  const lab = label(P.target || 'ALMOST DONE', '#cfcfcf', 52); lab.position.set(1.6, 7.2, 0); S.add(lab);
  const wg = new THREE.PlaneGeometry(26, 10, 60, 24); const wb = wg.attributes.position.array.slice();
  const water = new THREE.Mesh(wg, new THREE.MeshStandardMaterial({ color: 0x2a5cc8, roughness: .2, metalness: .2, transparent: true, opacity: .82, emissive: 0x0a2a70, emissiveIntensity: .8, side: THREE.DoubleSide })); water.rotation.x = -Math.PI / 2; water.position.set(0, -2, 1); S.add(water);
  return u => {
    const grow = ease(seg(u, 0, .5)), wk = seg(u, .5, .9), fall = io(seg(u, .55, .95));
    blocks.forEach((b, i) => { b.visible = i < 1 + Math.floor(grow * (N - 1)); b.position.x = 1.6 + fall * (i * .22) * (i % 2 ? 1 : -.6); b.position.y = .22 + i * .44 - fall * fall * i * .045; b.rotation.z = fall * i * .035 * (i % 2 ? 1 : -1); b.rotation.y = fall * i * .02 });
    const p = wg.attributes.position.array; const lvl = lerp(-2, 1.3, ease(wk));
    for (let i = 0; i < p.length; i += 3) p[i + 2] = Math.sin(p[i] * .5 + u * 40) * .22 + Math.cos(p[i + 1] * .8 + u * 30) * .15;
    wg.attributes.position.needsUpdate = true; wg.computeVertexNormals(); water.position.y = lvl;
    f.userData.armL.rotation.x = -.2 + .1 * Math.sin(u * 25);
    CAM.position.set(lerp(-1.2, 1.0, u), lerp(2.4, 3.6, u), lerp(11, 8.6, ease(u))); CAM.lookAt(1.2, lerp(2.6, 3.4, u), 0);
  };
};
T.gauge = (P) => {
  lights(); floor(); const dp = dust();
  const f = mannequin(); f.rotation.y = Math.PI / 2; S.add(f);
  const pack = new THREE.Mesh(new THREE.BoxGeometry(.3, .9, .6), M(0x1c1c20, .4)); pack.position.set(-.38, 1.35, 0); pack.castShadow = true; f.add(pack);
  const fillM = new THREE.MeshStandardMaterial({ color: GOLD, emissive: GOLD, emissiveIntensity: .9 });
  const fillB = new THREE.Mesh(new THREE.BoxGeometry(.08, .8, .5), fillM); fillB.geometry.translate(0, .4, 0); fillB.position.set(-.56, .95, 0); f.add(fillB);
  const lab = label('', '#ffc454', 56); lab.position.set(0, 3.3, 0); f.add(lab);
  const lamps = []; for (let i = 0; i < 12; i++) { const l = new THREE.Group(); const pole = new THREE.Mesh(new THREE.CylinderGeometry(.05, .06, 3.2, 8), M(0x2a2a30)); pole.position.y = 1.6; l.add(pole); const g = glow(WARM, 2.4, .8); g.position.y = 3.3; l.add(g); l.position.set(-30 + i * 6, 0, -3); S.add(l); lamps.push(l) }
  const drain = (P.mode || 'drain') === 'drain', name = P.meter || 'ENERGY';
  return u => {
    const v = drain ? 1 - u : u, ph = u * 70, slump = drain ? ease(seg(u, .7, 1)) : 0;
    f.position.set(lerp(-3, 2.2, u), -.02 + .05 * Math.abs(Math.sin(ph)), 0); f.rotation.z = -.0; f.userData.torso.rotation.z = slump * .35;
    f.userData.legL.rotation.z = Math.sin(ph) * (.7 - .4 * slump); f.userData.legR.rotation.z = -Math.sin(ph) * (.7 - .4 * slump);
    f.userData.armL.rotation.z = -Math.sin(ph) * .5; f.userData.armR.rotation.z = Math.sin(ph) * .5; f.userData.head.position.y = 1.98 - slump * .2;
    fillB.scale.y = Math.max(.02, v); fillM.color.setHex(v > .3 ? GOLD : 0xff4a5a); fillM.emissive.setHex(v > .3 ? GOLD : 0xff4a5a);
    lab.userData.set(name + ' ' + Math.round(v * 100) + '%', 1); lab.material.color.setHex(v > .3 ? 0xffffff : 0xff6a7a);
    lamps.forEach((l, i) => { l.position.x = -30 + ((i * 6 + u * 34) % 72) - 6 * 3 });
    CAM.position.set(f.position.x + 1.1, lerp(1.2, 1.9, u), 4.4 - .9 * u); CAM.lookAt(f.position.x + .5, 1.4, 0);
  };
};
T.doors = (P) => {
  lights(); floor(); const dp = dust();
  const n = P.n || 3, doors = [];
  const wall = new THREE.Mesh(new THREE.BoxGeometry(24, 7, .4), M(0xb8b0a4, .85)); wall.position.set(0, 3.5, -4); wall.receiveShadow = true; S.add(wall);
  for (let i = 0; i < n; i++) {
    const x = (i - (n - 1) / 2) * 3.0, lit = i === Math.floor(n / 2);
    const fr = new THREE.Mesh(new THREE.BoxGeometry(1.9, 3.5, .5), M(lit ? GOLD : 0x888890, .4, lit ? .5 : 0, lit ? 0xaa6a00 : 0)); fr.position.set(x, 1.75, -3.9); fr.castShadow = true; S.add(fr);
    const light = new THREE.Mesh(new THREE.BoxGeometry(1.6, 3.3, .1), new THREE.MeshBasicMaterial({ color: lit ? 0xffe2a0 : 0x050505 })); light.position.set(x, 1.75, -3.62); S.add(light);
    const pv = new THREE.Group(); pv.position.set(x - .8, 0, -3.5); const dl = new THREE.Mesh(new THREE.BoxGeometry(1.6, 3.3, .1), M(lit ? 0xf8f0e0 : 0x3a3a40, .5)); dl.position.set(.8, 1.75, 0); dl.castShadow = true; pv.add(dl); S.add(pv);
    doors.push({ pv, lit, x, light });
  }
  const litD = doors.find(d => d.lit); const beam = glow(0xffd88a, 9, 0); beam.position.set(litD.x, 1.8, -3.2); S.add(beam);
  const pl = new THREE.PointLight(0xffd88a, 0, 18); pl.position.set(litD.x, 2.0, -2); S.add(pl);
  const f = mannequin(); f.position.set(0, 0, 2.5); f.rotation.y = Math.PI; f.scale.setScalar(1.15); S.add(f);
  if (P.tag) { const t = label(P.tag, '#ffc454', 60); t.position.set(litD.x, 4.6, -3.5); S.add(t) }
  return u => {
    const op = io(seg(u, .4, .72)); doors.forEach(d => { if (d.lit) d.pv.rotation.y = -op * 1.55 });
    beam.material.opacity = op * .9; pl.intensity = op * 14; litD.light.material.color.setHex(0xfff0c0);
    const wk = seg(u, 0, .35), turn = P.leave ? io(seg(u, .72, .98)) : 0;
    f.position.set(lerp(0, P.leave ? 2.2 : 0, turn), 0, lerp(2.5, .8, ease(wk)) - (P.leave ? 0 : .6 * io(seg(u, .72, 1))));
    f.rotation.y = Math.PI - turn * 1.2; const ph = u * 40 * (wk > 0 && wk < 1 ? 1 : 0);
    f.userData.legL.rotation.z = Math.sin(ph) * .5; f.userData.legR.rotation.z = -Math.sin(ph) * .5; f.userData.head.rotation.x = .1 * Math.sin(u * 8);
    CAM.position.set(lerp(-.6, .4, u), lerp(2.0, 1.9, u), lerp(6.4, 4.6, ease(u))); CAM.lookAt(0, 1.8, -3);
  };
};

window.setup = (job) => {
  W = job.w; H = job.h; seed = 1;
  if (!R) { R = new THREE.WebGLRenderer({ canvas: document.createElement('canvas'), antialias: true, preserveDrawingBuffer: true }); document.body.appendChild(R.domElement); GT = glowTex(); R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap; R.toneMapping = THREE.ACESFilmicToneMapping; R.setPixelRatio(1); R.toneMappingExposure = 1.15; R.outputEncoding = THREE.sRGBEncoding }
  R.setSize(W, H, true); document.body.style.margin = 0; R.domElement.style.display = 'block'; S = new THREE.Scene();
  ENV = ENVS[job.env || ({ projectile: 'desert', crowd: 'dusk', repeat: 'meadow', tower: 'beach', gauge: 'night', doors: 'hall' })[job.template]]; R.toneMappingExposure = ENV.exp;
  S.background = skyTex(ENV); S.fog = new THREE.FogExp2(ENV.fog, ENV.fogd);
  { const es = new THREE.Scene(); const sph = new THREE.Mesh(new THREE.SphereGeometry(50, 32, 16), new THREE.MeshBasicMaterial({ map: skyTex(ENV), side: THREE.BackSide })); es.add(sph);
    const sunb = new THREE.Mesh(new THREE.SphereGeometry(6, 16, 12), new THREE.MeshBasicMaterial({ color: ENV.sun })); sunb.position.set(ENV.sunPos[0] * 3, ENV.sunPos[1] * 3 + 6, ENV.sunPos[2] * 3); es.add(sunb);
    const pm = new THREE.PMREMGenerator(R); S.environment = pm.fromScene(es, .02).texture; pm.dispose(); }
  CAM = new THREE.PerspectiveCamera(70, W / H, .1, 120);
  cur = T[job.template](job.params || {});
  window.ready = true;
};
window.draw = (u, t) => { S.userData.whiteFlash = 0; cur(cl(u)); const hx = .035 * (Math.sin(t * 1.7) + .6 * Math.sin(t * 3.9 + 1)), hy = .03 * (Math.sin(t * 2.3 + 2) + .5 * Math.sin(t * 5.1)); CAM.position.x += hx; CAM.position.y += hy; R.render(S, CAM); return S.userData.whiteFlash || 0; };
