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


const SHIRTS = [0xd8352f, 0x2f6fd8, 0xf2c230, 0x2fa86a, 0xe86fb0, 0xf2f2f2, 0xff7a2f];
let XBOT = null, CURT = 0; const ACTORS = [];
const dummy = () => new THREE.Object3D();
function mannequin(color = 0, opt = {}) {
  const g = new THREE.Group(); const m = SkeletonUtils.clone(XBOT.scene); g.add(m);
  const tint = new THREE.Color(opt.shirt || SHIRTS[Math.floor(rnd() * SHIRTS.length)]);
  m.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false; if (o.material && o.material.name.indexOf('Surface') >= 0) { o.material = o.material.clone(); o.material.color.copy(tint).multiplyScalar(1.0); o.material.roughness = .45; o.material.metalness = .05 } } });
  const mixer = new THREE.AnimationMixer(m), acts = {};
  XBOT.animations.forEach(c => { const a = mixer.clipAction(c); a.play(); a.weight = 0; acts[c.name] = a });
  const bones = {}; m.traverse(o => { if (o.isBone) bones[o.name.replace('mixamorig', '')] = o });
  const A = { mixer, acts, bones, clip: 'idle', speed: 1, off: rnd() * 5, tweaks: null };
  g.userData = { torso: dummy(), head: dummy(), armL: dummy(), armR: dummy(), legL: dummy(), legR: dummy(), A }; ACTORS.push(A);
  return g;
}
function pose(f, name, speed = 1) { f.userData.A.clip = name; f.userData.A.speed = speed }
function tickActors() {
  ACTORS.forEach(A => {
    Object.values(A.acts).forEach(a => a.weight = 0); const a = A.acts[A.clip] || A.acts.idle; a.weight = 1; a.time = ((CURT * A.speed + A.off) % a.getClip().duration); A.mixer.update(0);
    if (A.tweaks) A.tweaks();
  });
}
function swingBone(group, bone, axisLocal, ang) {   // rotate a bone about an axis given in the actor's local frame
  group.updateWorldMatrix(true, true); const gq = new THREE.Quaternion(); group.getWorldQuaternion(gq);
  const ax = axisLocal.clone().applyQuaternion(gq).normalize(); const pq = new THREE.Quaternion(); bone.parent.getWorldQuaternion(pq);
  const q = new THREE.Quaternion().setFromAxisAngle(ax, ang); bone.quaternion.premultiply(pq.clone().invert().multiply(q).multiply(pq));
}
const ENVS = {
  desert: { hdr: 'venice_sunset', top: '#3a2d6b', mid: '#e8765a', hor: '#ffc27a', fog: 0xf0a070, fogd: .028, ground: '#c9985a', sun: 0xffb070, sunI: 3.2, hemi: [0xffd2a8, 0x4a3050, .9], exp: 1.15, sunPos: [-9, 3, -14] },
  dusk: { hdr: 'pedestrian_overpass', top: '#0c1f4a', mid: '#2f5fa8', hor: '#f4a672', fog: 0x4a6a9a, fogd: .03, ground: '#3a3f4a', sun: 0xffa868, sunI: 2.6, hemi: [0x9ab8ff, 0x20202a, .8], exp: 1.2, sunPos: [10, 2, -16] },
  meadow: { hdr: 'royal_esplanade', top: '#2f7fd8', mid: '#8fc6f0', hor: '#ffe8c0', fog: 0xcfe0e8, fogd: .02, ground: '#4f8a3a', sun: 0xfff0c8, sunI: 3.4, hemi: [0xbfdfff, 0x3a5a2a, 1.0], exp: 1.05, sunPos: [8, 5, -14] },
  beach: { hdr: 'blouberg_sunrise_2', top: '#2a74c8', mid: '#7fc0ee', hor: '#fff0d0', fog: 0xd8e8f0, fogd: .018, ground: '#e3cfa0', sun: 0xfff0d0, sunI: 3.6, hemi: [0xcfe8ff, 0x8a7a5a, 1.0], exp: 1.05, sunPos: [-8, 5, -16] },
  night: { hdr: 'moonless_golf', top: '#07051a', mid: '#2a1450', hor: '#c8508a', fog: 0x2a1840, fogd: .03, ground: '#15131f', sun: 0xff7ac8, sunI: 2.2, hemi: [0x6a7aff, 0x100820, .7], exp: 1.25, sunPos: [0, 3, -18] },
  hall: { hdr: 'quarry_01', top: '#17181c', mid: '#2a2a32', hor: '#6a5a4a', fog: 0x1a1a20, fogd: .035, ground: '#55535a', sun: 0xffd9a8, sunI: 2.6, hemi: [0xb0b8d0, 0x202024, .8], exp: 1.2, sunPos: [0, 4, -10] },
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
  const e = ENV; S.add(new THREE.HemisphereLight(e.hemi[0], e.hemi[1], .35));
  const k = new THREE.DirectionalLight(e.sun, e.sunI * .6); k.position.set(-e.sunPos[0] * .6 + 3, 6, 8); k.castShadow = true; k.shadow.mapSize.set(2048, 2048); k.shadow.bias = -.0004; k.shadow.radius = 5;
  Object.assign(k.shadow.camera, { left: -12, right: 12, top: 12, bottom: -12, near: 1, far: 40 }); S.add(k);
}
function floor() {
  const sh = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), new THREE.ShadowMaterial({ opacity: .45 })); sh.rotation.x = -Math.PI / 2; sh.position.y = .01; sh.receiveShadow = true; S.add(sh);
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
  const imp = new THREE.Vector3(8.7, 1.9, 0); const V3 = THREE.Vector3; f.userData.A.tweaks = () => { swingBone(f, f.userData.A.bones.RightArm, new V3(1, 0, 0), -1.5); swingBone(f, f.userData.A.bones.LeftArm, new V3(1, 0, 0), -1.25); };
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
  const V3 = THREE.Vector3; f.userData.A.tweaks = () => { swingBone(f, f.userData.A.bones.RightArm, new V3(1, 0, 0), -.9 + .8 * Math.sin(CURT * 7)); swingBone(f, f.userData.A.bones.LeftArm, new V3(1, 0, 0), -.7 + .5 * Math.sin(CURT * 7)); };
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
  const pack = new THREE.Mesh(new THREE.BoxGeometry(.6, .9, .3), M(0x1c1c20, .4)); pack.position.set(0, 1.3, -.28); pack.castShadow = true; f.add(pack);
  const fillM = new THREE.MeshStandardMaterial({ color: GOLD, emissive: GOLD, emissiveIntensity: .9 });
  const fillB = new THREE.Mesh(new THREE.BoxGeometry(.5, .8, .08), fillM); fillB.geometry.translate(0, .4, 0); fillB.position.set(0, .85, -.45); f.add(fillB);
  const lab = label('', '#ffc454', 56); lab.position.set(0, 3.3, 0); f.add(lab);
  const lamps = []; for (let i = 0; i < 12; i++) { const l = new THREE.Group(); const pole = new THREE.Mesh(new THREE.CylinderGeometry(.05, .06, 3.2, 8), M(0x2a2a30)); pole.position.y = 1.6; l.add(pole); const g = glow(WARM, 2.4, .8); g.position.y = 3.3; l.add(g); l.position.set(-30 + i * 6, 0, -3); S.add(l); lamps.push(l) }
  const drain = (P.mode || 'drain') === 'drain', name = P.meter || 'ENERGY';
  return u => {
    const v = drain ? 1 - u : u, slump = drain ? ease(seg(u, .7, 1)) : 0;
    f.position.set(lerp(-3, 2.2, u), 0, 0); pose(f, slump > .5 ? 'sad_pose' : 'walk', 1.0);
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
    f.rotation.y = Math.PI - turn * 1.2; pose(f, (wk > 0 && wk < 1) || (P.leave && turn > 0 && turn < 1) ? 'walk' : 'idle', .9);
    
    CAM.position.set(lerp(-.6, .4, u), lerp(2.0, 1.9, u), lerp(6.4, 4.6, ease(u))); CAM.lookAt(0, 1.8, -3);
  };
};

// ---------------------------------------------------------------- GRID ROOM stunt films (reference style: blue wire-grid void, realistic man, giant props, fast cuts)
function gridTex(rep) {
  const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d');
  const gr = g.createLinearGradient(0, 0, 0, 512); gr.addColorStop(0, '#0e3a8f'); gr.addColorStop(1, '#061c55'); g.fillStyle = gr; g.fillRect(0, 0, 512, 512);
  g.strokeStyle = 'rgba(140,210,255,.9)'; g.lineWidth = 4; g.shadowColor = '#4fc3ff'; g.shadowBlur = 6; g.strokeRect(2, 2, 508, 508);
  g.lineWidth = 2; g.strokeStyle = 'rgba(110,180,255,.35)'; for (let i = 1; i < 4; i++) { g.beginPath(); g.moveTo(i * 128, 0); g.lineTo(i * 128, 512); g.moveTo(0, i * 128); g.lineTo(512, i * 128); g.stroke() }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep[0], rep[1]); t.anisotropy = 8; return t;
}
function gridRoom(w = 24, h = 14, z0 = -26, z1 = 8) {
  const L = z1 - z0, cz = (z0 + z1) / 2, rep = 2;
  const mk = (pw, ph, rx, ry) => new THREE.MeshBasicMaterial({ map: gridTex([pw / 4, ph / 4]), side: THREE.DoubleSide });
  const mir = new Reflector(new THREE.PlaneGeometry(w, L), { textureWidth: Math.round(W * .6), textureHeight: Math.round(H * .6), color: 0x5d8fe6, clipBias: .003 }); mir.rotation.x = -Math.PI / 2; mir.position.set(0, 0, cz); S.add(mir);
  { const gt = gridTex([w / 4, L / 4]); const f = new THREE.Mesh(new THREE.PlaneGeometry(w, L), new THREE.MeshBasicMaterial({ map: gt, transparent: true, opacity: .62, side: THREE.DoubleSide, depthWrite: false })); f.rotation.x = -Math.PI / 2; f.position.set(0, .006, cz); S.add(f) }
  const c = new THREE.Mesh(new THREE.PlaneGeometry(w, L), mk(w, L)); c.rotation.x = Math.PI / 2; c.position.set(0, h, cz); S.add(c);
  for (const sx of [-1, 1]) { const m = new THREE.Mesh(new THREE.PlaneGeometry(L, h), mk(L, h)); m.rotation.y = -sx * Math.PI / 2; m.position.set(sx * w / 2, h / 2, cz); S.add(m) }
  const b = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mk(w, h)); b.position.set(0, h / 2, z0); S.add(b);
  const b2 = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mk(w, h)); b2.rotation.y = Math.PI; b2.position.set(0, h / 2, z1); S.add(b2);
  const sh = new THREE.Mesh(new THREE.PlaneGeometry(w, L), new THREE.ShadowMaterial({ opacity: .45 })); sh.rotation.x = -Math.PI / 2; sh.position.set(0, .01, cz); sh.receiveShadow = true; S.add(sh);
}
function realMan(opt = {}) {
  const f = mannequin(0, opt); let mesh = null; f.traverse(o => { if (o.isMesh && o.isSkinnedMesh) mesh = o });
  mesh.geometry.computeBoundingBox(); const bb = mesh.geometry.boundingBox;
  const shirt = new THREE.Color(opt.shirt || 0x35527f), jeans = new THREE.Color(opt.jeans || 0x1d2740), skin = new THREE.Color(opt.skin || 0xa86a48), shoe = new THREE.Color(opt.shoe || 0x15151a);
  const mat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .72, metalness: 0 });
  mat.onBeforeCompile = sh => {
    sh.uniforms.yMin = { value: bb.min.y }; sh.uniforms.yRng = { value: bb.max.y - bb.min.y };
    sh.uniforms.cS = { value: shirt }; sh.uniforms.cJ = { value: jeans }; sh.uniforms.cK = { value: skin }; sh.uniforms.cO = { value: shoe };
    sh.vertexShader = 'varying float vNY; uniform float yMin; uniform float yRng;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vNY=(position.y-yMin)/yRng;');
    sh.fragmentShader = 'varying float vNY; uniform vec3 cS; uniform vec3 cJ; uniform vec3 cK; uniform vec3 cO;\n' + sh.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n vec3 cc = vNY>0.50 ? cS : cJ; cc = vNY>0.86 ? cK : cc; cc = vNY<0.045 ? cO : cc; diffuseColor.rgb = cc;');
  };
  f.traverse(o => { if (o.isMesh) { o.castShadow = true; if (o !== mesh) o.material = mat } }); mesh.material = mat; return f;
}
function addFace(f, o = {}) {
  let head = null; f.traverse(o => { if (o.isBone && /Head$/.test(o.name) && !head) head = o });
  f.updateWorldMatrix(true, true); const grp = new THREE.Group(); const ws = new THREE.Vector3(); head.getWorldScale(ws); grp.scale.setScalar(1 / ws.x);
  const qh = new THREE.Quaternion(), qf = new THREE.Quaternion(); head.getWorldQuaternion(qh); f.getWorldQuaternion(qf); grp.quaternion.copy(qh.clone().invert().multiply(qf)); head.add(grp);
  const skinM = new THREE.MeshStandardMaterial({ color: o.skin || 0xa86a48, roughness: .6 }), white = new THREE.MeshStandardMaterial({ color: 0xf4f4f4, roughness: .3 }), dark = new THREE.MeshStandardMaterial({ color: 0x15100c, roughness: .8 });
  const hairM = new THREE.MeshStandardMaterial({ color: o.hair || 0x1b1410, roughness: .55 });
  const hs = o.style || 'short';
  const hair = new THREE.Mesh(new THREE.SphereGeometry(.128, 28, 18, 0, Math.PI * 2, 0, Math.PI * (hs === 'beanie' ? .56 : hs === 'long' ? .66 : .6)), hs === 'beanie' ? new THREE.MeshStandardMaterial({ color: o.beanie || 0xc22b2b, roughness: .9 }) : hairM); hair.position.set(0, hs === 'beanie' ? .125 : .105, -.025); hair.scale.set(hs === 'swept' ? 1.06 : 1.02, hs === 'swept' ? 1.15 : 1.0, 1.08); grp.add(hair);
  if (hs === 'swept') { const q = new THREE.Mesh(new THREE.SphereGeometry(.07, 16, 12), hairM); q.position.set(.03, .25, .05); q.scale.set(1.4, .7, 1.2); grp.add(q) }
  if (hs === 'long') { const back = new THREE.Mesh(new THREE.CylinderGeometry(.115, .09, .34, 20, 1, true), hairM); back.material.side = THREE.DoubleSide; back.position.set(0, .0, -.06); back.scale.set(1, 1, .85); grp.add(back); const tail = new THREE.Mesh(new THREE.CapsuleGeometry(.04, .3, 6, 12), hairM); tail.position.set(0, -.16, -.12); grp.add(tail) }
  if (hs === 'bun') { const bun = new THREE.Mesh(new THREE.SphereGeometry(.06, 16, 12), hairM); bun.position.set(0, .26, -.07); grp.add(bun) }
  if (o.beard) { const bd = new THREE.Mesh(new THREE.SphereGeometry(.1, 20, 14, 0, Math.PI * 2, Math.PI * .45, Math.PI * .4), hairM); bd.position.set(0, .1, .005); bd.scale.set(.95, .9, .95); grp.add(bd) }
  if (o.glasses) { const gm = new THREE.MeshStandardMaterial({ color: 0x0c0c0e, roughness: .3, metalness: .6 }); for (const sx of [-1, 1]) { const rg = new THREE.Mesh(new THREE.TorusGeometry(.036, .0055, 8, 24), gm); rg.position.set(sx * .042, .12, .112); grp.add(rg) } const br2 = new THREE.Mesh(new THREE.BoxGeometry(.03, .005, .005), gm); br2.position.set(0, .125, .114); grp.add(br2) }
  const Z = .105;
  for (const sx of [-1, 1]) {
    const eye = new THREE.Mesh(new THREE.SphereGeometry(.02, 14, 10), white); eye.position.set(sx * .04, .12, Z); eye.scale.z = .5; grp.add(eye);
    const pu = new THREE.Mesh(new THREE.SphereGeometry(.011, 12, 8), dark); pu.position.set(sx * .04, .12, Z + .008); grp.add(pu);
    const br = new THREE.Mesh(new THREE.BoxGeometry(.05, .01, .012), dark); br.position.set(sx * .042, .15, Z); br.rotation.z = -sx * .12; grp.add(br);
  }
  const nose = new THREE.Mesh(new THREE.ConeGeometry(.014, .04, 10), skinM); nose.position.set(0, .09, Z + .01); nose.rotation.x = Math.PI / 2; grp.add(nose);
  const mouth = new THREE.Mesh(new THREE.BoxGeometry(.045, .007, .008), new THREE.MeshStandardMaterial({ color: 0x4a1d1a })); mouth.position.set(0, .055, Z - .005); grp.add(mouth);
  return grp;
}
function lathePts(a) { return a.map(p => new THREE.Vector2(p[0], p[1])) }
function rocketMesh() {
  const g = new THREE.Group();
  const paint = new THREE.MeshPhysicalMaterial({ color: 0xf3f3f6, roughness: .2, metalness: .15, clearcoat: 1, clearcoatRoughness: .08 });
  const red = new THREE.MeshPhysicalMaterial({ color: 0xd7231c, roughness: .26, metalness: .25, clearcoat: 1, clearcoatRoughness: .1 });
  const steel = new THREE.MeshStandardMaterial({ color: 0x9aa2b0, roughness: .28, metalness: 1 });
  const dark = new THREE.MeshStandardMaterial({ color: 0x1b1d24, roughness: .45, metalness: .8 });
  const bodyG = new THREE.LatheGeometry(lathePts([[0, -.95], [.13, -.95], [.19, -.9], [.205, -.8], [.208, -.5], [.208, .5], [.205, .6]]), 48); bodyG.computeVertexNormals();
  g.add(new THREE.Mesh(bodyG, paint));
  const np = []; for (let i = 0; i <= 24; i++) { const t = i / 24; np.push([.205 * Math.sqrt(Math.max(0, 1 - Math.pow(t, 1.8))), .6 + t * .72]) } np.reverse(); np.push([.205, .6]);
  const noseG = new THREE.LatheGeometry(lathePts(np.reverse()), 48); noseG.computeVertexNormals(); const nose = new THREE.Mesh(noseG, red); g.add(nose);
  const tor = (r, t, y, mat) => { const m = new THREE.Mesh(new THREE.TorusGeometry(r, t, 10, 48), mat); m.rotation.x = Math.PI / 2; m.position.y = y; g.add(m); return m };
  tor(.211, .018, .58, steel); tor(.211, .03, .28, red); tor(.211, .012, .2, dark); tor(.211, .03, -.55, red); tor(.211, .012, -.35, dark); tor(.211, .01, -.78, dark); tor(.2, .02, -.92, steel);
  // porthole facing +z (stays visible from the side camera)
  const ph = new THREE.Mesh(new THREE.TorusGeometry(.082, .018, 12, 32), steel); ph.position.set(0, .02, .208); g.add(ph);
  const gl = new THREE.Mesh(new THREE.SphereGeometry(.075, 20, 14, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.MeshPhysicalMaterial({ color: 0x1e5fd0, roughness: .05, metalness: .1, emissive: 0x2a7bff, emissiveIntensity: .8, clearcoat: 1 })); gl.rotation.x = Math.PI / 2; gl.position.set(0, .02, .2); gl.scale.z = .5; g.add(gl);
  // rivets
  for (let k = 0; k < 20; k++) { const a = k / 20 * Math.PI * 2; const rv = new THREE.Mesh(new THREE.SphereGeometry(.007, 6, 4), steel); rv.position.set(Math.cos(a) * .209, .35, Math.sin(a) * .209); g.add(rv) }
  // fins (swept, extruded)
  const fs = new THREE.Shape(); fs.moveTo(0, 0); fs.lineTo(.34, -.5); fs.lineTo(.34, -.95); fs.lineTo(0, -.72); fs.lineTo(0, 0);
  const fg = new THREE.ExtrudeGeometry(fs, { depth: .035, bevelEnabled: true, bevelSize: .008, bevelThickness: .008, bevelSegments: 2 });
  for (let i = 0; i < 4; i++) { const f = new THREE.Mesh(fg, red); f.position.set(0, 0, -.0175); const pv = new THREE.Group(); pv.rotation.y = i * Math.PI / 2; f.position.x = .19; pv.add(f); pv.position.y = -.0; g.add(pv) }
  // nozzle
  const nz = new THREE.Mesh(new THREE.LatheGeometry(lathePts([[.11, -.95], [.14, -1.05], [.19, -1.2], [.17, -1.2], [.1, -1.0]]), 32), dark); nz.material.side = THREE.DoubleSide; g.add(nz);
  const core = new THREE.Mesh(new THREE.CircleGeometry(.15, 24), new THREE.MeshBasicMaterial({ color: 0xffb060 })); core.rotation.x = Math.PI / 2; core.position.y = -1.18; g.add(core);
  g.traverse(m => { if (m.isMesh) m.castShadow = true });
  const wrap = new THREE.Group(); g.rotation.x = Math.PI / 2; wrap.add(g); wrap.userData.body = g; return wrap;
}
function launcherMesh() {
  const L = new THREE.Group();
  const olive = new THREE.MeshStandardMaterial({ color: 0x59673f, roughness: .5, metalness: .35 });
  const steel = new THREE.MeshStandardMaterial({ color: 0x848b98, roughness: .3, metalness: 1 });
  const dark = new THREE.MeshStandardMaterial({ color: 0x15171c, roughness: .5, metalness: .7 });
  const rub = new THREE.MeshStandardMaterial({ color: 0x0e0e10, roughness: .9 });
  const prof = lathePts([[.2, -.95], [.17, -.88], [.13, -.72], [.118, -.55], [.12, .4], [.138, .58], [.152, .76], [.14, .78]]);
  const tg = new THREE.LatheGeometry(prof, 48); tg.computeVertexNormals(); const tm = olive.clone(); tm.side = THREE.DoubleSide;
  const tube = new THREE.Mesh(tg, tm); tube.rotation.x = -Math.PI / 2; tube.position.z = -.25; L.add(tube);
  const ring = (y, r, t, mat) => { const m = new THREE.Mesh(new THREE.TorusGeometry(r, t, 10, 40), mat); m.rotation.x = Math.PI / 2; m.position.set(0, 0, -.25 - y); L.add(m) };
  ring(-.3, .124, .02, dark); ring(0, .122, .016, dark); ring(.34, .124, .02, dark); ring(.62, .142, .02, steel); ring(.76, .15, .012, steel);
  const stripe = new THREE.Mesh(new THREE.CylinderGeometry(.124, .124, .07, 40, 1, true), new THREE.MeshStandardMaterial({ color: 0xe8c22a, roughness: .5 })); stripe.rotation.x = Math.PI / 2; stripe.position.z = -.25 - .5; L.add(stripe);
  // sight rail + scope
  const rail = new THREE.Mesh(new THREE.BoxGeometry(.05, .035, .6), dark); rail.position.set(0, .16, -.3); L.add(rail);
  const scope = new THREE.Mesh(new THREE.CylinderGeometry(.038, .038, .3, 20), steel); scope.rotation.x = Math.PI / 2; scope.position.set(0, .22, -.3); L.add(scope);
  const lens = new THREE.Mesh(new THREE.CircleGeometry(.032, 20), new THREE.MeshBasicMaterial({ color: 0x66c8ff })); lens.position.set(0, .22, -.452); lens.rotation.y = Math.PI; L.add(lens);
  const lens2 = lens.clone(); lens2.position.z = -.148; lens2.rotation.y = 0; L.add(lens2);
  const led = new THREE.Mesh(new THREE.SphereGeometry(.011, 8, 6), new THREE.MeshBasicMaterial({ color: 0x3dff7a })); led.position.set(.07, .17, -.15); L.add(led);
  // grips
  const g1 = new THREE.Mesh(new THREE.CapsuleGeometry(.035, .16, 6, 12), rub); g1.position.set(0, -.2, -.0); g1.rotation.x = .18; L.add(g1);
  const g2 = new THREE.Mesh(new THREE.CapsuleGeometry(.035, .13, 6, 12), rub); g2.position.set(0, -.2, -.66); g2.rotation.x = -.1; L.add(g2);
  const tg2 = new THREE.Mesh(new THREE.TorusGeometry(.04, .006, 6, 16, Math.PI), dark); tg2.position.set(0, -.12, -.06); tg2.rotation.z = Math.PI; L.add(tg2);
  const pad = new THREE.Mesh(new THREE.CapsuleGeometry(.05, .06, 8, 14), rub); pad.rotation.z = Math.PI / 2; pad.position.set(0, -.13, .38); pad.scale.set(1, 1, 1.4); L.add(pad);
  L.traverse(m => { if (m.isMesh) m.castShadow = true });
  return L;
}

T.glbshow = (P) => {
  S.background = new THREE.Color(0x0d3fa8); S.fog = null; S.environmentIntensity = .7; R.toneMappingExposure = 1.0;
  gridRoom(); const key = new THREE.DirectionalLight(0xffffff, 2.6); key.position.set(3, 8, 9); S.add(key);
  S.add(new THREE.HemisphereLight(0xcfe4ff, 0x1c3a8a, 1.0)); const rim = new THREE.DirectionalLight(0x7fd2ff, 2.2); rim.position.set(-6, 6, -10); S.add(rim);
  const g = window.GLB.scene; g.updateMatrixWorld(true); const box = new THREE.Box3().setFromObject(g, true); const h = box.max.y - box.min.y; g.scale.setScalar((P.h || 1.75) / h); g.position.set(0, 0, -2); g.rotation.y = P.rot || 0; S.add(g);
  g.traverse(o => { if (o.isMesh) o.castShadow = true });
  const mx = new THREE.AnimationMixer(g); const clip = window.GLB.animations.find(a => /idle/i.test(a.name)) || window.GLB.animations[0]; if (clip) mx.clipAction(clip).play();
  return (u) => { mx.setTime(CURT); CAM.fov = 30; CAM.updateProjectionMatrix(); CAM.position.set(0, 1.45, 2.6); CAM.lookAt(0, 1.35, -2) };
};
T.humanshow = (P) => {
  S.background = new THREE.Color(0x0d3fa8); S.fog = null; S.environmentIntensity = .7; R.toneMappingExposure = 1.0;
  gridRoom(); const key = new THREE.DirectionalLight(0xffffff, 2.8); key.position.set(3, 8, 9); key.castShadow = true; S.add(key);
  S.add(new THREE.HemisphereLight(0xcfe4ff, 0x1c3a8a, 1.0)); const rim = new THREE.DirectionalLight(0x7fd2ff, 2.2); rim.position.set(-6, 6, -10); S.add(rim);
  const m = humanMan(P.o || {}); m.position.set(0, 0, -2); S.add(m); const w = P.close ? [0, 1.55, 1.9, 0, 1.5, -2] : [0, 1.1, 5.2, 0, .95, -2];
  return (u) => { m.userData.update(CURT, P.mode || 'stand'); CAM.fov = 30; CAM.updateProjectionMatrix(); CAM.position.set(w[0], w[1], w[2]); CAM.lookAt(w[3], w[4], w[5]) };
};
T.lineup = (P) => {
  S.background = new THREE.Color(0x0d3fa8); S.fog = null; S.environmentIntensity = .55; R.toneMappingExposure = 1.0;
  gridRoom(); const key = new THREE.DirectionalLight(0xffffff, 2.8); key.position.set(3, 8, 9); key.castShadow = true; S.add(key);
  S.add(new THREE.HemisphereLight(0xcfe4ff, 0x1c3a8a, 1.0)); const rim = new THREE.DirectionalLight(0x7fd2ff, 2.2); rim.position.set(-6, 6, -10); S.add(rim); S.userData.bloom = { strength: .3, radius: .6, threshold: .9 };
  const cs = P.chars || []; const n = cs.length; cs.forEach((c, i) => {
    const m = realMan({ shirt: c.shirt, jeans: c.jeans, skin: c.skin, shoe: c.shoe }); addFace(m, c); m.position.set((i - (n - 1) / 2) * 1.55, 0, -2); m.rotation.y = 0; m.scale.setScalar(c.h || 1); S.add(m);
  });
  return (u) => { CAM.fov = 30; CAM.updateProjectionMatrix(); CAM.position.set(0, 1.45, 2.6); CAM.lookAt(0, 1.35, -2) };
};
T.gridrocket = (P) => {
  S.background = new THREE.Color(0x0d3fa8); S.fog = null; S.environmentIntensity = .55; R.toneMappingExposure = 1.0;
  gridRoom(); const key = new THREE.DirectionalLight(0xffffff, 2.6); key.position.set(4, 12, 9); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); const sc = key.shadow.camera; sc.left = -9; sc.right = 9; sc.top = 9; sc.bottom = -22; sc.far = 50; key.target.position.set(0, 0, -6); S.add(key, key.target);
  S.add(new THREE.HemisphereLight(0xcfe4ff, 0x1c3a8a, .9)); { const rim = new THREE.DirectionalLight(0x7fd2ff, 2.2); rim.position.set(-6, 6, -10); S.add(rim); const rim2 = new THREE.DirectionalLight(0xffd0a0, 1.2); rim2.position.set(8, 4, 6); S.add(rim2) } S.userData.bloom = { strength: .42, radius: .65, threshold: .86 };
  S.userData.blurN = t => ((t > 1.9 && t < 3.7) || (t > 6.5 && t < 9.1)) ? 4 : 1;
  const V3 = THREE.Vector3, f = humanMan({}); f.position.set(-1.2, 0, 0); f.rotation.y = Math.PI; S.add(f);
  { const n = 260, pp = new Float32Array(n * 3); for (let i = 0; i < n; i++) { pp[i * 3] = (rnd() - .5) * 20; pp[i * 3 + 1] = rnd() * 12; pp[i * 3 + 2] = -24 + rnd() * 30 } const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pp, 3)); S.add(new THREE.Points(pg, new THREE.PointsMaterial({ color: 0xcfe6ff, size: .07, transparent: true, opacity: .7, depthWrite: false }))) }
  // launcher (man faces -z)
  const lau = launcherMesh(); lau.scale.setScalar(.78);
  lau.position.set(-1.02, 1.5, -.55); S.add(lau);
  // giant vertical trampoline wall
  const WZ = -17.5, WY = 6.2, RAD = 4.6; const tr = new THREE.Group(); tr.position.set(0, WY, WZ); S.add(tr);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(RAD + .35, .28, 20, 96), M(0xe23a2f, .3)); ring.castShadow = true; tr.add(ring);
  const geo = new THREE.CircleGeometry(RAD, 72, 0, Math.PI * 2), rings = 24; const base = geo.attributes.position.array.slice();
  const mc = document.createElement('canvas'); mc.width = mc.height = 1024; { const g = mc.getContext('2d'); g.fillStyle = '#17181f'; g.fillRect(0, 0, 1024, 1024); for (let k = 0; k < 40000; k++) { g.fillStyle = Math.random() > .5 ? 'rgba(255,255,255,.035)' : 'rgba(0,0,0,.12)'; g.fillRect(Math.random() * 1024, Math.random() * 1024, 2, 6) } g.strokeStyle = '#4a4e62'; g.lineWidth = 5; for (const r of [.92, .62, .32]) { g.beginPath(); g.arc(512, 512, r * 512, 0, 7); g.stroke() } g.lineWidth = 3; for (let a = 0; a < 24; a++) { g.beginPath(); g.moveTo(512 + Math.cos(a / 24 * 6.283) * .32 * 512, 512 + Math.sin(a / 24 * 6.283) * .32 * 512); g.lineTo(512 + Math.cos(a / 24 * 6.283) * .92 * 512, 512 + Math.sin(a / 24 * 6.283) * .92 * 512); g.stroke() } g.strokeStyle = '#d8352f'; g.lineWidth = 14; g.beginPath(); g.arc(512, 512, 60, 0, 7); g.stroke() }
  const membrane = new THREE.Mesh(geo, new THREE.MeshPhysicalMaterial({ map: new THREE.CanvasTexture(mc), roughness: .62, metalness: 0, sheen: .35, sheenColor: new THREE.Color(0x5a66b0), clearcoat: 0, envMapIntensity: .25, side: THREE.DoubleSide })); membrane.receiveShadow = true; tr.add(membrane);
  const spr = []; for (let i = 0; i < 28; i++) {
    const a = i / 28 * Math.PI * 2; const ca = Math.cos(a), sa = Math.sin(a), pts = []; for (let k = 0; k <= 80; k++) { const s = k / 80, ph = s * 11 * Math.PI * 2; pts.push(new V3(s * 1.0, Math.cos(ph) * .085, Math.sin(ph) * .085)) }
    const sp = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 160, .022, 6), new THREE.MeshStandardMaterial({ color: 0xcfd6e6, roughness: .2, metalness: .95 })); sp.castShadow = true;
    const hold = new THREE.Group(); hold.position.set(ca * (RAD + .3), sa * (RAD + .3), 0); hold.rotation.z = a; hold.add(sp); tr.add(hold); spr.push(hold)
  }
  const outer = new THREE.Mesh(new THREE.TorusGeometry(RAD + 1.35, .2, 16, 96), M(0x8a93a8, .3, 0)); tr.add(outer);
  { const steel = new THREE.MeshStandardMaterial({ color: 0x9aa2b0, roughness: .3, metalness: .95 }), pad = new THREE.MeshStandardMaterial({ color: 0x0f1014, roughness: .85 });
    const pr = new THREE.Mesh(new THREE.TorusGeometry(RAD + .35, .36, 14, 96), pad); pr.scale.z = .55; tr.add(pr);
    const led = new THREE.Mesh(new THREE.TorusGeometry(RAD + .05, .035, 8, 120), new THREE.MeshBasicMaterial({ color: 0xff5a4a })); led.position.z = .3; tr.add(led);
    for (const sx of [-1, 1]) { const leg = new THREE.Mesh(new THREE.CylinderGeometry(.22, .3, WY + 1.2, 16), steel); leg.position.set(sx * 3.6, -WY / 2 - .3, -.8); leg.rotation.z = sx * .12; leg.castShadow = true; tr.add(leg);
      const foot = new THREE.Mesh(new THREE.BoxGeometry(1.4, .22, 3.2), steel); foot.position.set(sx * 4.3, -WY - .8, -.8); tr.add(foot) }
    const brace = new THREE.Mesh(new THREE.CylinderGeometry(.14, .14, 8, 12), steel); brace.rotation.z = Math.PI / 2; brace.position.set(0, -WY * .6, -.8); tr.add(brace) }
  // rockets
  const rA = rocketMesh(), rB = rocketMesh(); S.add(rA, rB); const trailA = [], trailB = []; const smokeTex = GT;
  const mkTrail = (arr, n) => { for (let i = 0; i < n; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: GT, color: 0xdddddd, transparent: true, depthWrite: false, opacity: 0 })); S.add(s); arr.push(s) } };
  mkTrail(trailA, 22); mkTrail(trailB, 22); const flameA = glow(0xff9a3a, 1.6, 1), flameB = glow(0xff9a3a, 1.6, 1); S.add(flameA, flameB);
  const MUZ = new V3(-1.2, 1.64, -1.15), IMP = new V3(-.6, 5.0, WZ + .15), BACK = new V3(-.9, 2.3, 3.5);
  const GR = 3.6, GV = new V3(0, -GR, 0);
  const ballistic = (p0, p1, T, tau) => { const v0 = p1.clone().sub(p0).addScaledVector(GV, -.5 * T * T).multiplyScalar(1 / T); return p0.clone().addScaledVector(v0, tau).addScaledVector(GV, .5 * tau * tau) };
  const pathA = t => { // lob under gravity: launch 1.75 -> hit 3.45; bounced back, arcs down toward the man by 4.9
    if (t < 1.75) return MUZ.clone();
    if (t < 3.45) { const u = (t - 1.75) / 1.7, p = ballistic(MUZ, IMP, 1.7, t - 1.75); p.x += 2.6 * Math.sin(u * Math.PI) * (1 - u * .3) + .35 * Math.sin(u * 14) * u; p.y += 1.4 * Math.sin(u * Math.PI); return p }
    { const u = Math.min((t - 3.45) / 1.45, 1.1), p = ballistic(IMP, BACK, 1.45, Math.min(t - 3.45, 1.6)); p.x += -2.2 * Math.sin(u * Math.PI) + .3 * Math.sin(u * 12); p.y += 1.8 * Math.sin(Math.min(u, 1) * Math.PI); return p }
  };
  const IM2 = new V3(0, 5.6, WZ + .3), ST = new V3(0, 5.6, WZ + 9), END = new V3(-1.1, 1.7, -.6);
  const pathB = t => { // replay in profile: flies in 4.7->5.4, pressed 5.4->6.5, out 6.5->9.0 (ballistic)
    if (t < 4.7) return ST.clone(); if (t < 5.4) return ballistic(ST, IM2, .7, t - 4.7);
    if (t < 6.5) return IM2.clone().add(new V3(0, 0, -Math.sin(cl((t - 5.4) / 1.1) * Math.PI / 2) * 1.5));
    { const s = Math.min((t - 6.5) / 2.5, 1.02), z = -19.0 + 23.0 * s, y = 5.6 - 5.3 * s + 2.9 * s * (1 - s); return new V3(-1.5 + .45 * Math.sin(s * 8) * (1 - s) , y, z) }
  };
  const place = (rk, pos, dir, tr_, fl, t, show) => {
    rk.visible = show; fl.visible = show; if (!show) { tr_.forEach(s => s.visible = false); return }
    rk.position.copy(pos); rk.lookAt(pos.clone().add(dir)); rk.userData.body.rotation.y = t * 9; fl.position.copy(pos).addScaledVector(dir, -1.4);
  };
  const trail = (arr, path, t, t0) => arr.forEach((s, i) => { const tt = t - (i + 1) * .035; s.visible = tt > t0; if (!s.visible) return; const p = path(tt); s.position.copy(p); const a = i / arr.length; s.scale.setScalar(.5 + a * 2.2); s.material.opacity = (1 - a) * .5; s.material.color.setHex(a < .25 ? 0xffb060 : 0xcfcfcf) });
  // fireball + debris
  const FB = []; for (let i = 0; i < 16; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: GT, color: i < 8 ? 0xff7a1e : 0x2a2420, transparent: true, depthWrite: false, blending: i < 8 ? THREE.AdditiveBlending : THREE.NormalBlending })); S.add(s); FB.push(s) }
  const DEB = []; for (let i = 0; i < 40; i++) { const m = new THREE.Mesh(new THREE.BoxGeometry(.16, .16, .16), M(i % 2 ? 0xff9a2a : 0x333333, .5, i % 2 ? 1 : 0, 0xff6a10)); S.add(m); DEB.push(m) }
  const boom = new THREE.PointLight(0xff8a30, 0, 30); S.add(boom); const ringFx = new THREE.Mesh(new THREE.RingGeometry(.9, 1, 64), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, side: THREE.DoubleSide })); ringFx.position.set(0, WY, WZ + .5); S.add(ringFx);
  const muzzleFx = glow(0xfff0c0, 3.4, 0); S.add(muzzleFx);
  const bowAt = t => { let b = 0; const pulse = (a, m, e) => (t > a && t < e) ? Math.sin(Math.PI * (t < m ? .5 * (t - a) / (m - a) : .5 + .5 * (t - m) / (e - m))) : 0;
    b += pulse(3.4, 3.5, 4.3) * 1.0 * Math.exp(-Math.max(0, t - 3.5) * 1.5) * (t > 3.5 ? Math.cos((t - 3.5) * 9) : 1);
    if (t > 5.4 && t < 6.5) b = Math.max(b, Math.sin(cl((t - 5.4) / 1.1) * Math.PI / 2) * 1.5);
    if (t >= 6.5) b = Math.max(b, 1.5 * Math.exp(-(t - 6.5) * 7) * Math.cos((t - 6.5) * 22)); return b };
  return u => {
    const t = CURT;
    // man
    const tk = Math.max(0, t - 1.75); const dg = (t > 8.15 && t < 8.95) ? Math.pow(Math.sin(Math.PI * (t - 8.15) / .8), .6) : 0; let mz = t < 9.0 ? .5 * (1 - Math.exp(-tk * 40)) * Math.exp(-tk * 3.2) : 0, my = 0, tilt = t < 9.0 ? -.12 * Math.exp(-tk * 4) * (t > 1.75 ? 1 : 0) : 0, spin = 0;
    if (t >= 9.0) { let y = 0, vy = 4.6, z = 0, vz = -3.4, e2 = 0; const dt = 1 / 240; while (e2 < t - 9.0) { vy -= 9.8 * dt; y += vy * dt; z += vz * dt; if (y < 0) { y = 0; vy = Math.abs(vy) * .35; vz *= .7 } e2 += dt } mz = z; my = y; spin = -Math.min(t - 9.0, 1.2) * 5.0 }
    { const a = spin + tilt + dg * 1.22; f.position.set(-1.2, my + (1 - Math.cos(a)), mz - Math.sin(a)); f.rotation.x = a; } const fire = false; lau.position.z = -.55 + (t < 9 ? f.position.z : 0); lau.visible = t < 6.9;
    f.rotation.y = t < 6.9 ? Math.PI : Math.PI + .12 * Math.sin(t * 2) * (t < 9 ? 1 : 0); f.userData.update(t, t < 6.9 ? 'aim' : (t < 8.1 ? 'shake' : (t < 9 ? 'brace' : 'limp')), { recoil: t > 1.75 ? Math.exp(-(t - 1.75) * 5) : 0 });
    // rockets
    const pa = pathA(t), da = pathA(t + .03).sub(pathA(t - .03)).normalize(); const showA = t >= 1.7 && t < 4.95; place(rA, pa, da.lengthSq() ? da : new V3(0, 0, -1), trailA, flameA, t, showA); if (showA) trail(trailA, pathA, t, 1.7);
    const pb = pathB(t), db = pathB(t + .03).sub(pathB(t - .03)); const showB = t >= 4.7 && t < 9.05; if (db.lengthSq() < 1e-8) db.set(0, 0, -1); place(rB, pb, db.normalize(), trailB, flameB, t, showB); if (showB) trail(trailB, pathB, t, 4.7);
    rB.visible = showB; rA.visible = showA; flameA.visible = showA && !(t > 3.45 && t < 3.6); flameB.visible = showB && (t < 5.45 || t > 6.5);
    // membrane + springs
    const bw = bowAt(t), p = geo.attributes.position.array; for (let i = 0; i < p.length; i += 3) { const r = Math.hypot(base[i], base[i + 1]) / RAD; p[i + 2] = base[i + 2] - bw * 1.9 * (1 - r * r) } geo.attributes.position.needsUpdate = true; geo.computeVertexNormals();
    spr.forEach(h => { h.scale.x = 1 + Math.max(0, bw) * .16 });
    ringFx.material.opacity = (t > 3.45 && t < 3.9) ? (1 - (t - 3.45) / .45) * .9 : 0; ringFx.scale.setScalar(1 + Math.max(0, t - 3.45) * 12);
    muzzleFx.position.set(-1.2, 1.64, -1.9 + f.position.z); muzzleFx.material.opacity = t > 1.72 && t < 1.95 ? 1 - (t - 1.72) / .23 : 0; muzzleFx.visible = muzzleFx.material.opacity > 0;
    // explosion at the man
    const e = t - 9.0, EP = new V3(-1.1, .9, 4.0); const on = e > 0; boom.intensity = on ? Math.max(0, 140 * Math.exp(-e * 3)) : 0; boom.position.copy(EP);
    FB.forEach((s, i) => { s.visible = on; if (!on) return; const k = i % 8, fire = i < 8; const r = fire ? (1 + e * 9) * (.7 + k * .12) : (1.5 + e * 6) * (.8 + k * .1); const a = k / 8 * 6.28; s.position.set(EP.x + Math.cos(a) * r * .22, EP.y + Math.sin(k * 2.1) * r * .18 + (fire ? 0 : e * 1.2), EP.z + Math.sin(a) * r * .22); s.scale.setScalar(r * (fire ? 1.5 : 1.8)); s.material.opacity = fire ? Math.max(0, .85 - e * 2.2) : Math.min(.4, e * 5) * Math.max(0, 1 - e * 1.2) });
    DEB.forEach((m, i) => { m.visible = on; if (!on) return; const a = i * 2.4, sp = 4 + (i * 7 % 9) * .8; let yy = EP.y + (3 + i % 5) * e - 9.8 * .5 * e * e; if (yy < .1) yy = .1 + Math.abs(Math.sin(e * 5 + i)) * .25 * Math.exp(-e); m.position.set(EP.x + Math.cos(a) * sp * e, yy, EP.z + Math.sin(a) * sp * e); m.rotation.set(e * i, e * 3, i) });
    // camera shots
    const shot = (a, b, la, lb, k) => { CAM.position.set(lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)); CAM.lookAt(lerp(la[0], lb[0], k), lerp(la[1], lb[1], k), lerp(la[2], lb[2], k)) };
    let sh = 0;
    if (t < 1.7) { const kp = io(seg(t, .55, 1.7)), kl = io(seg(t, 1.05, 1.7)); CAM.fov = lerp(36, 58, kp); { const u1 = 1 - kp; const bz = (p0, p1, p2) => u1 * u1 * p0 + 2 * u1 * kp * p1 + kp * kp * p2; CAM.position.set(bz(-3.3, -.4, 2.6), bz(1.4, 1.9, 1.55), bz(-2.7, -4.6, -.6)) } CAM.lookAt(lerp(-1.2, -1.0, kl), lerp(1.58, 1.65, kl), lerp(-.1, -3.2, kl)) }
    else if (t < 2.7) { CAM.fov = 58; if (t < 1.95) { shot([2.6, 1.55, -.6], [2.9, 1.7, -1.4], [-1.0, 1.65, -3.2], [-1.0, 1.7, -4.5], seg(t, 1.7, 1.95)); sh = .06 * Math.sin(t * 150) } else { const pr = pathA(t); CAM.position.set(pr.x + 2.4, pr.y + .5, pr.z + 3.2); CAM.lookAt(pr.x, pr.y, pr.z - 1) } }
    else if (t < 3.7) { CAM.fov = 66; const pr = pathA(Math.min(t, 3.45)); CAM.position.set(pr.x + .7, pr.y + .5, Math.max(pr.z + 3.6, WZ + 3.6)); CAM.lookAt(pr.x, pr.y, pr.z - 3); if (t > 3.45) sh = .1 * Math.sin(t * 120) * (1 - (t - 3.45) / .25) }
    else if (t < 4.8) { CAM.fov = 60; shot([-.3, 5.4, WZ + 2.2], [-.1, 4.2, WZ + 5.5], [-1.1, 2.5, 2], [-1.1, 2.0, 0], seg(t, 3.7, 4.8)) }
    else if (t < 6.9) { CAM.fov = 48; shot([9.8, 6.4, WZ + 3.2], [5.2, 5.2, WZ + .6], [0, 5.5, WZ + 1.5], [0, 5.5, WZ - .6], io(seg(t, 4.8, 6.9))); if (t > 6.5 && t < 6.9) sh = .12 * Math.sin(t * 140) }
    else if (t < 8.0) { CAM.fov = 46; shot([-1.0, 1.35, -3.9], [-1.0, 1.55, -3.2], [-1.1, 1.6, 0], [-1.1, 1.62, 0], seg(t, 6.9, 8.0)) }
    else if (t < 9.0) { CAM.fov = 42; shot([3.6, 1.35, -1.2], [3.0, 1.45, .2], [-1.1, 1.3, -.6], [-1.1, 1.3, .6], seg(t, 8.0, 9.0)) }
    else { CAM.fov = 52; CAM.position.set(-2.4, 1.5, -5.2); CAM.lookAt(-1.1, 1.3 + f.position.y * .4, lerp(1.2, f.position.z * .6 + .8, ease(seg(e, .05, .6)))); sh = .22 * Math.exp(-e * 2) * Math.sin(t * 90) }
    CAM.position.x += sh; CAM.position.y += sh * .8; CAM.updateProjectionMatrix();
    S.userData.whiteFlash = seg(t, 9.55, 10.08) + (t > 9.0 && t < 9.12 ? .6 : 0);
  };
};

const HDRS = {};
async function loadHdr(name) {
  if (HDRS[name]) return HDRS[name];
  const tex = await new Promise((res, rej) => new RGBELoader().load('./assets/' + name + '_1k.hdr', res, undefined, rej));
  tex.mapping = THREE.EquirectangularReflectionMapping; HDRS[name] = tex; return tex;
}
let COMP, BLOOM;
window.setup = async (job) => {
  W = job.w; H = job.h; window.TOT = job.total; window.TS = job.tscale || 1; seed = 1; ACTORS.length = 0;
  if (!XBOT) XBOT = await new Promise((res, rej) => new GLTFLoader().load('./assets/Xbot.glb', res, undefined, rej));
  if (!R) { R = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); document.body.appendChild(R.domElement); GT = glowTex(); R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap; R.toneMapping = THREE.ACESFilmicToneMapping; R.setPixelRatio(1); }
  document.body.style.margin = 0; R.setSize(W, H, true); R.domElement.style.display = 'block';
  S = new THREE.Scene(); ENV = ENVS[job.env || ({ humanshow: 'hall', glbshow: 'hall', lineup: 'hall', gridrocket: 'hall', projectile: 'desert', crowd: 'dusk', repeat: 'hall', tower: 'beach', gauge: 'night', doors: 'meadow' })[job.template] || 'hall']; R.toneMappingExposure = ENV.exp * .72;
  if (job.glb) window.GLB = await new Promise((res, rej) => new GLTFLoader().load('./assets/' + job.glb + '.glb', res, undefined, rej));
  const hdr = await loadHdr(ENV.hdr); ENV.skyTex = hdr;
  { const pm = new THREE.PMREMGenerator(R); S.environment = pm.fromEquirectangular(hdr).texture; pm.dispose(); }
  S.background = hdr; S.backgroundBlurriness = .02; S.backgroundIntensity = 1; S.environmentIntensity = ENV.ei || 1.0;
  S.fog = new THREE.FogExp2(ENV.fog, ENV.fogd * .35);
  CAM = new THREE.PerspectiveCamera(60, W / H, .1, 200);
  cur = T[job.template](job.params || {});
  COMP = new POST.EffectComposer(R); COMP.setSize(W, H); COMP.addPass(new POST.RenderPass(S, CAM));
  BLOOM = new POST.UnrealBloomPass(new THREE.Vector2(W, H), .2, .5, .95); COMP.addPass(BLOOM); COMP.addPass(new POST.OutputPass()); if (S.userData.bloom) Object.assign(BLOOM, S.userData.bloom);
  window.ready = true;
};
let ACC = null;
window.draw = (u, t) => {
  const N = S.userData.blurN ? S.userData.blurN(t * (window.TS || 1)) : 1;
  if (N <= 1) { if (ACC) ACC.style.display = 'none'; return draw1(u, t) }
  if (!ACC) { ACC = document.createElement('canvas'); ACC.style.cssText = 'position:fixed;left:0;top:0;'; document.body.appendChild(ACC) }
  ACC.width = W; ACC.height = H; ACC.style.display = 'block'; const g = ACC.getContext('2d'); let fl = 0;
  for (let k = 0; k < N; k++) { const tt = t + (k / (N - 1) - .5) * (1 / 30) * .9; fl = Math.max(fl, draw1(Math.min(1, tt / (window.TOT || 10)), tt)); g.globalAlpha = 1 / (k + 1); g.drawImage(R.domElement, 0, 0) }
  return fl;
};
function draw1(u, t) {
  S.userData.whiteFlash = 0; CURT = t * (window.TS || 1); cur(cl(u)); tickActors();
  const hx = .03 * (Math.sin(t * 1.7) + .6 * Math.sin(t * 3.9 + 1)), hy = .025 * (Math.sin(t * 2.3 + 2) + .5 * Math.sin(t * 5.1)); CAM.position.x += hx; CAM.position.y += hy;
  COMP.render(); return S.userData.whiteFlash || 0;
};
