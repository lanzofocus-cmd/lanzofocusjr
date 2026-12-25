// Low-poly story characters (YOU, JESUS), built from code. createCharacter(options) -> { root, joints, pose(seconds, act), talk(open), ... }
import * as THREE from 'three';

/* ---------- repeatable "random": same input, same output ---------- */
export function hash(n) {
  let x = Math.imul((n | 0) ^ 0x9e3779b9, 0x85ebca6b);
  x = Math.imul(x ^ (x >>> 13), 0xc2b2ae35);
  return ((x ^ (x >>> 16)) >>> 0) / 4294967296;
}

/* ---------- shape builder ------------------------------------------ *
 * Stacks 8-sided rings into a chunky solid.                            *
 * ring = [y, halfWidth, halfDepth, zOffset, cornerCut 0..1, xOffset]   */
export function loft(rings) {
  const loops = rings.map(([y, w, d, z = 0, cut = 0.4, x = 0]) => {
    const c = Math.min(w, d) * cut;
    return [[w, d - c], [w - c, d], [-w + c, d], [-w, d - c],
            [-w, -d + c], [-w + c, -d], [w - c, -d], [w, -d + c]]
      .map(([px, pz]) => [px + x, y, pz + z]);
  });
  const p = [], tri = (a, b, c) => p.push(...a, ...b, ...c);
  for (let r = 0; r < loops.length - 1; r++) {
    const A = loops[r], B = loops[r + 1];
    for (let i = 0; i < 8; i++) {
      const j = (i + 1) % 8;
      tri(A[i], B[i], B[j]); tri(A[i], B[j], A[j]);
    }
  }
  const lo = loops[0], hi = loops[loops.length - 1];
  for (let i = 1; i < 7; i++) { tri(lo[0], lo[i], lo[i + 1]); tri(hi[0], hi[i + 1], hi[i]); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  g.computeVertexNormals();           // no shared corners, so every face is flat
  return g;
}

export const DEFAULTS = {
  hairStyle: 'messy',                 // 'messy' | 'crop' | 'bob'
  skin: '#e6ad88', hair: '#4a3027', eyes: '#17131a',
  hoodie: '#353f63', hoodieTrim: '#29314c', strings: '#c9c2b4',
  trousers: '#2d303f', shoes: '#96503f', soles: '#ddd5c4',
  battery: '#ffc13d', batteryLevel: 1, batteryGlow: 1,   // level = lit bars, 0 to 3
  tiredness: 1,                       // 0 = fresh and upright, 1 = heavy lids and slouch
  outfit: 'hoodie',                   // 'hoodie' | 'robe'
  robe: '#dccfb2', shawl: '#27407c', shawlTrim: '#6f8ac2', rope: '#a9804f', sandals: '#7a4c30',   // robe outfit only
  beard: false, smile: 0, browTilt: 0, browSize: 1, lids: 0.08,
  headGlow: 0, headGlowColor: '#ffe3a3',                 // soft light behind the head, 0 = off
  height: 1,                          // overall size, feet stay on the floor
};

/* ---------- ready-made characters ---------- */
export const CHARACTERS = {
  YOU: {},
  JESUS: {
    outfit: 'robe', hairStyle: 'long', beard: true, tiredness: 0, height: 1.045,
    skin: '#b98258', hair: '#3b251c', eyes: '#352013',
    smile: 1, browTilt: 0.10, browSize: 0.78, lids: 0.20, headGlow: 1,
  },
};

/* ================================================================== *
 *  createCharacter(options) returns { root, joints, pose(seconds) }   *
 * ================================================================== */
export function createCharacter(options = {}) {
  const o = { ...DEFAULTS, ...options };
  const mat = (c) => new THREE.MeshStandardMaterial({ color: c, roughness: 1, metalness: 0 });
  const shade = (c, k) => new THREE.Color(c).multiplyScalar(k);
  const M = {
    skin: mat(o.skin), skinDark: mat(shade(o.skin, 0.76)), hair: mat(o.hair),
    lid: mat(shade(o.skin, 0.84)), eye: mat(o.eyes), mouth: mat(shade(o.skin, o.beard ? 0.16 : 0.30)),
    hoodie: mat(o.hoodie), trim: mat(o.hoodieTrim), inner: mat(shade(o.hoodieTrim, 0.62)),
    strings: mat(o.strings), trousers: mat(o.trousers), shoes: mat(o.shoes), soles: mat(o.soles),
    gold: new THREE.MeshStandardMaterial({ color: '#000000', emissive: o.battery, emissiveIntensity: o.batteryGlow, roughness: 1 }),
    robe: mat(o.robe), robeDark: mat(shade(o.robe, 0.42)), shawl: mat(o.shawl), shawlTrim: mat(o.shawlTrim), rope: mat(o.rope), sandals: mat(o.sandals),
    empty: mat(shade(o.hoodieTrim, 0.5)),
  };
  const joint = (name, parent, x, y, z) => {
    const g = new THREE.Group(); g.name = name; g.position.set(x, y, z);
    parent.add(g); J[name] = g; return g;
  };
  const add = (parent, rings, m, pos = [0, 0, 0], rot = [0, 0, 0]) => {
    const mesh = new THREE.Mesh(loft(rings), m);
    mesh.position.set(...pos); mesh.rotation.set(...rot);
    mesh.castShadow = mesh.receiveShadow = true;
    parent.add(mesh); return mesh;
  };
  // small block centred on its own position
  const block = (parent, w, h, d, m, pos, rot, cut = 0.25) => {
    const mesh = add(parent, [[-h / 2, w / 2, d / 2, 0, cut], [h / 2, w / 2, d / 2, 0, cut]], m, pos, rot);
    mesh.castShadow = false; return mesh;            // too small for clean shadows
  };

  const J = {}, root = new THREE.Group(), robed = o.outfit === 'robe', cloth = [], bars = [];
  root.scale.setScalar(o.height);
  const HIP_Y = 0.812, THIGH = 0.355, SHIN = 0.345, ANKLE_Y = 0.105, LEG_X = 0.088, FOOT_X = 0.112;

  /* ---- hips ---- */
  const hips = joint('hips', root, 0, HIP_Y, 0);
  if (!robed) {
  add(hips, [[-0.075, 0.070, 0.066], [-0.035, 0.150, 0.092], [0.02, 0.166, 0.104], [0.10, 0.158, 0.105]], M.trousers);
  add(hips, [[0.005, 0.176, 0.124], [0.02, 0.184, 0.131], [0.068, 0.184, 0.131], [0.08, 0.174, 0.122]], M.trim); // hem
  }

  /* ---- chest ---- */
  const chest = joint('chest', hips, 0, 0.12, 0);
  let glow = null;
  if (robed) buildRobe(); else {
  add(chest, [[-0.09, 0.158, 0.108], [-0.045, 0.192, 0.137, 0.002], [0.05, 0.190, 0.137, 0.004],
    [0.20, 0.204, 0.140, 0.002], [0.310, 0.206, 0.126, -0.004], [0.358, 0.188, 0.106, -0.010], [0.405, 0.120, 0.090, -0.012], [0.43, 0.07, 0.065, -0.012]], M.hoodie);
  // front pocket
  add(chest, [[-0.035, 0.128, 0.014], [0.03, 0.128, 0.014], [0.09, 0.082, 0.012]], M.trim, [0, 0, 0.137]);

  // hood: thick collar round the neck, with the empty hood hanging behind
  add(chest, [[0.335, 0.125, 0.105, -0.022], [0.375, 0.143, 0.128, -0.026], [0.425, 0.128, 0.116, -0.034], [0.452, 0.102, 0.092, -0.040]], M.hoodie);
  add(chest, [[0.449, 0.088, 0.078, -0.036], [0.4545, 0.088, 0.078, -0.038]], M.inner);
  add(chest, [[0.175, 0.045, 0.028, -0.150], [0.235, 0.108, 0.052, -0.150], [0.345, 0.140, 0.072, -0.128],
    [0.430, 0.128, 0.066, -0.106], [0.470, 0.092, 0.038, -0.100]], M.hoodie);
  for (const s of [-1, 1]) {
    add(chest, [[-0.115, 0.0065, 0.0065], [0, 0.0065, 0.0065]], M.strings, [s * 0.052, 0.372, 0.112], [-0.16, 0, s * 0.05]);
    block(chest, 0.019, 0.028, 0.019, M.strings, [s * 0.058, 0.252, 0.137], [-0.1, 0, s * 0.05]);
  }

  // battery: gold frame, tip, three bars
  const bat = new THREE.Group(); bat.position.set(0, 0.168, 0.146); bat.rotation.x = -0.01; chest.add(bat);
  const bw = 0.112, bh = 0.060, bt = 0.0095;
  for (const s of [-1, 1]) {
    block(bat, bw, bt, 0.014, M.gold, [0, s * (bh - bt) / 2, 0]);
    block(bat, bt, bh, 0.014, M.gold, [s * (bw - bt) / 2, 0, 0]);
  }
  block(bat, 0.012, 0.026, 0.014, M.gold, [bw / 2 + 0.006, 0, 0]);
  for (let i = 0; i < 3; i++)
    bars.push(block(bat, 0.022, 0.030, 0.012, i < o.batteryLevel ? M.gold : new THREE.MeshStandardMaterial({ color: M.empty.color, emissive: o.battery, emissiveIntensity: 0, roughness: 1 }), [(i - 1) * 0.0285, 0, 0]));
  glow = new THREE.Mesh(new THREE.PlaneGeometry(0.30, 0.24), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { c: { value: new THREE.Color(o.battery) }, k: { value: 0.3 } },
    vertexShader: 'varying vec2 u;void main(){u=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: 'varying vec2 u;uniform vec3 c;uniform float k;void main(){float a=max(0.,1.-length(u));gl_FragColor=vec4(c*a*a*k,1.);}',
  }));
  glow.position.z = 0.012; bat.add(glow);
  }

  /* ---- neck and head ---- */
  const neck = joint('neck', chest, 0, 0.40, -0.012);
  add(neck, [[-0.05, 0.056, 0.052], [0.10, 0.053, 0.050]], M.skin);
  const head = joint('head', neck, 0, 0.075, 0.006);
  add(head, [[-0.022, 0.058, 0.055, 0.045, 0.45], [0.018, 0.100, 0.100, 0.022, 0.4], [0.085, 0.128, 0.122, 0.010, 0.34],
    [0.215, 0.136, 0.130, 0.002, 0.34], [0.290, 0.126, 0.118, -0.004, 0.4], [0.325, 0.085, 0.080, -0.006, 0.45]], M.skin);
  for (const s of [-1, 1])
    add(head, [[-0.032, 0.012, 0.016], [0.004, 0.018, 0.026], [0.030, 0.015, 0.022]], M.skin, [s * 0.140, 0.140, -0.004], [0, 0, -s * 0.10]);
  add(head, [[-0.018, 0.017, 0.021], [-0.004, 0.020, 0.024], [0.040, 0.010, 0.008]], M.skin, [0, 0.118, 0.137]); // nose

  const FZ = 0.132, eyes = [], lids = [], brows = [];
  for (const s of [-1, 1]) {
    eyes.push(block(head, 0.027, 0.036, 0.010, M.eye, [s * 0.056, 0.150, FZ]));
    const lid = add(head, [[-0.040, 0.0185, 0.0085, 0, 0.2], [0, 0.0185, 0.0085, 0, 0.2]], o.tiredness > 0.3 ? M.skinDark : M.lid, [s * 0.056, 0.170, FZ + (o.tiredness > 0.3 ? 0.0005 : -0.0025)]);
    lid.castShadow = false; lids.push(lid);
    if (o.tiredness > 0.3) block(head, 0.036, 0.008, 0.006, M.skinDark, [s * 0.056, 0.121, FZ - 0.001], [0, 0, s * 0.10]);
    brows.push(block(head, 0.062, 0.019 * o.browSize, 0.020 * o.browSize, M.hair, [s * 0.058, 0.199, FZ + 0.002]));
  }
  const mouth = new THREE.Group(); mouth.position.set(0, 0.062, 0.129); mouth.rotation.x = 0.13; head.add(mouth);
  J.lips = block(mouth, o.beard ? 0.054 : 0.046, 0.011, 0.010, M.mouth, [0, 0, 0]);
  const corners = [-1, 1].map((s) => [s, block(mouth, 0.020, 0.009, 0.010, M.mouth, [0, 0, 0])]);
  const smile = (k) => corners.forEach(([s, m]) => {           // 0 = flat mouth, 1 = corners turned up
    m.visible = k > 0.02; m.scale.x = Math.min(1, 0.4 + k * 0.6);
    m.position.set(s * ((o.beard ? 0.032 : 0.029) - 0.006 * (1 - k)), 0.0065 * k, -0.0005); m.rotation.z = s * 0.62 * k;
  });
  smile(o.smile);
  if (o.beard) {
    add(head, [[-0.058, 0.044, 0.040, 0.066, 0.45], [-0.022, 0.080, 0.074, 0.048, 0.42], [0.018, 0.110, 0.106, 0.027, 0.38], [0.045, 0.121, 0.114, 0.021, 0.36]], M.hair);
    for (const s of [-1, 1]) {
      add(head, [[0.020, 0.012, 0.062, 0.040], [0.080, 0.013, 0.050, 0.034], [0.175, 0.010, 0.030, 0.022]], M.hair, [s * 0.125, 0, 0], [0, 0, -s * 0.07]);
      add(head, [[-0.040, 0.030, 0.016, -0.004], [-0.014, 0.019, 0.014], [0.026, 0.010, 0.011]], M.hair, [s * 0.063, 0.066, 0.126], [0, 0, s * 0.16]);           // joins moustache to beard
      block(head, 0.052, 0.017, 0.018, M.hair, [s * 0.025, 0.089, 0.137], [0, 0, -s * 0.13]);                            // moustache
    }
  }
  if (o.headGlow) {                                     // light that always sits behind the head, whatever the camera
    const halo = new THREE.Mesh(new THREE.PlaneGeometry(1.25, 1.25), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, 
      uniforms: { c: { value: new THREE.Color(o.headGlowColor) }, k: { value: 0.95 } },
      vertexShader: 'varying vec2 u;void main(){u=uv*2.-1.;vec4 m=modelViewMatrix*vec4(0.,0.,0.,1.);m.xyz*=1.+.32/length(m.xyz);m.xy+=position.xy;gl_Position=projectionMatrix*m;}',
      fragmentShader: 'varying vec2 u;uniform vec3 c;uniform float k;void main(){float a=max(0.,1.-length(u));gl_FragColor=vec4(c,min(1.,pow(a,2.1)*k*1.25));\n#include <colorspace_fragment>\n}',
    }));
    halo.frustumCulled = false; halo.position.set(0, 0.17, 0); head.add(halo); J.halo = halo;
  }
  J.mouth = mouth;

  buildHair(head, o.hairStyle, M.hair, add, joint);

  /* ---- arms ---- */
  for (const [side, s] of [['L', 1], ['R', -1]]) {
    const sh = joint('shoulder' + side, chest, s * 0.192, 0.300, -0.006);
    sh.rotation.order = 'ZXY';
    if (!robed) add(sh, [[-0.285, 0.036, 0.036], [-0.255, 0.054, 0.056], [-0.12, 0.059, 0.062], [-0.02, 0.068, 0.076], [0.030, 0.060, 0.068], [0.058, 0.036, 0.046]], M.hoodie);
    const el = joint('elbow' + side, sh, 0, -0.245, 0);
    if (!robed) {
    add(el, [[-0.215, 0.050, 0.053], [-0.12, 0.057, 0.060], [-0.015, 0.053, 0.056], [0.032, 0.036, 0.038]], M.hoodie);
    add(el, [[-0.240, 0.040, 0.043], [-0.232, 0.045, 0.048], [-0.198, 0.045, 0.048], [-0.190, 0.040, 0.043]], M.trim); // cuff
    } else {
      add(sh, [[-0.280, 0.040, 0.042], [-0.250, 0.056, 0.062], [-0.12, 0.060, 0.065], [-0.085, 0.062, 0.068]], M.robe);
      add(sh, [[-0.085, 0.062, 0.068], [-0.02, 0.066, 0.074], [0.030, 0.058, 0.066], [0.058, 0.036, 0.046]], M.shawl);   // under the shawl, same colour so nothing shows through
      add(el, [[-0.240, 0.026, 0.032], [0.02, 0.036, 0.040]], M.skin);
      const sl = joint('sleeve' + side, el, 0, 0, 0);     // wide sleeve, swings late
      add(sl, [[-0.196, 0.066, 0.094, -0.016], [-0.176, 0.066, 0.093, -0.015], [-0.09, 0.060, 0.076, -0.007], [-0.01, 0.056, 0.063], [0.034, 0.038, 0.042]], M.robe);
      add(sl, [[-0.1975, 0.056, 0.083, -0.016], [-0.19, 0.056, 0.083, -0.016]], M.robeDark);
    }
    const wr = joint('wrist' + side, el, 0, -0.232, 0);
    add(wr, [[-0.082, 0.024, 0.042], [-0.045, 0.027, 0.046], [0.022, 0.022, 0.030]], M.skin);
    const fingers = joint('fingers' + side, wr, 0, -0.074, 0);         // middle to little finger
    add(fingers, [[-0.058, 0.015, 0.022, 0.004], [-0.030, 0.021, 0.028, 0], [0.012, 0.021, 0.028, 0]], M.skin, [0, 0, -0.013]);
    const index = joint('index' + side, wr, 0, -0.074, 0.030);         // kept separate for "point"
    add(index, [[-0.062, 0.010, 0.010], [-0.030, 0.0135, 0.0135], [0.012, 0.0135, 0.0135]], M.skin);
    add(wr, [[-0.060, 0.005, 0.005], [-0.048, 0.011, 0.012], [-0.026, 0.014, 0.015], [0.014, 0.012, 0.014]], M.skin, [-s * 0.008, -0.022, 0.046], [-0.42, 0, 0]);
  }

  /* ---- legs ---- */
  for (const [side, s] of [['L', 1], ['R', -1]]) {
    const leg = joint('leg' + side, hips, s * LEG_X, -0.01, 0);
    leg.rotation.order = 'ZXY';
    if (!robed) add(leg, [[-THIGH - 0.040, 0.044, 0.046], [-THIGH, 0.064, 0.068], [-0.19, 0.073, 0.082], [-0.03, 0.082, 0.096], [0.05, 0.062, 0.072]], M.trousers);
    const kn = joint('knee' + side, leg, 0, -THIGH, 0);
    if (!robed) add(kn, [[-SHIN + 0.008, 0.062, 0.070], [-SHIN + 0.045, 0.071, 0.078], [-0.20, 0.064, 0.070], [-0.02, 0.066, 0.071], [0.042, 0.046, 0.050]], M.trousers);
    const an = joint('ankle' + side, kn, 0, -SHIN, 0);
    const y = -ANKLE_Y;
    if (robed) {
      add(leg, [[-THIGH - 0.03, 0.036, 0.038], [-THIGH, 0.047, 0.050], [-0.03, 0.060, 0.070], [0.03, 0.045, 0.052]], M.skin);
      add(kn, [[-SHIN - 0.02, 0.031, 0.036], [-SHIN + 0.06, 0.033, 0.038], [-0.14, 0.044, 0.050, -0.006], [0.03, 0.040, 0.044]], M.skin);
      add(an, [[y, 0.052, 0.122, 0.036, 0.6], [y + 0.022, 0.054, 0.124, 0.036, 0.6]], M.sandals);                          // sole
      add(an, [[y + 0.018, 0.045, 0.108, 0.034, 0.55], [y + 0.044, 0.044, 0.102, 0.030, 0.55], [y + 0.074, 0.037, 0.066, 0.004, 0.45], [y + 0.125, 0.031, 0.038, -0.008, 0.4]], M.skin);
      for (const x of [-0.026, -0.009, 0.009, 0.026])                                                                       // toes
        add(an, [[y + 0.020, 0.0080, 0.020], [y + 0.036, 0.0075, 0.017]], M.skin, [x, 0, 0.138 - Math.abs(x + s * 0.012) * 0.45]);
      add(an, [[y + 0.016, 0.049, 0.014, 0, 0.3], [y + 0.047, 0.048, 0.014, 0, 0.3], [y + 0.053, 0.040, 0.012, 0, 0.3]], M.sandals, [0, 0, 0.088]);   // front strap
      add(an, [[y + 0.016, 0.049, 0.013, 0, 0.3], [y + 0.066, 0.043, 0.013, 0, 0.3], [y + 0.075, 0.034, 0.012, 0, 0.3]], M.sandals, [0, 0, 0.040]);
      add(an, [[y + 0.078, 0.041, 0.052, 0.000, 0.4], [y + 0.096, 0.038, 0.047, -0.004, 0.4]], M.sandals);                  // ankle strap
      continue;
    }
    add(an, [[y, 0.066, 0.134, 0.040, 0.55], [y + 0.012, 0.073, 0.143, 0.040, 0.55], [y + 0.036, 0.072, 0.141, 0.040, 0.55]], M.soles);
    add(an, [[y + 0.030, 0.068, 0.136, 0.040, 0.55], [y + 0.066, 0.066, 0.126, 0.032, 0.55], [y + 0.092, 0.058, 0.092, 0.006, 0.45], [y + 0.128, 0.052, 0.062, -0.010, 0.4]], M.shoes);
    for (let i = 0; i < 2; i++)
      block(an, 0.062, 0.010, 0.013, M.strings, [0, y + 0.082 + i * 0.013, 0.122 - i * 0.026], [0.42, 0, 0]);
  }

  /* ---- robe: tunic, rope belt, shawl and the skirt that follows the legs ---- */
  function softMesh(positions, material, parent) {      // a mesh whose points can move every frame
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3)); g.computeVertexNormals();
    const mesh = new THREE.Mesh(g, material); mesh.castShadow = mesh.receiveShadow = true; mesh.frustumCulled = false;
    parent.add(mesh); return mesh;
  }
  function buildRobe() {
    add(chest, [[-0.075, 0.160, 0.112], [-0.010, 0.180, 0.130, 0.002], [0.05, 0.186, 0.134, 0.004], [0.20, 0.200, 0.136, 0.002],
      [0.310, 0.202, 0.122, -0.004], [0.358, 0.180, 0.102, -0.010], [0.400, 0.105, 0.082, -0.012], [0.418, 0.078, 0.070, -0.010]], M.robe);
    add(chest, [[0.398, 0.086, 0.080, -0.008], [0.424, 0.075, 0.069, -0.008]], M.rope);                                    // neckline
    // rope belt: two coils, a knot and two hanging ends
    for (const y of [0.098, 0.119])
      add(hips, [[y - 0.012, 0.181, 0.134], [y - 0.005, 0.188, 0.141], [y + 0.005, 0.188, 0.141], [y + 0.012, 0.181, 0.134]], M.rope);
    block(hips, 0.036, 0.046, 0.030, M.rope, [0.030, 0.107, 0.150], [0, 0, 0.25]);
    const ends = joint('ropeEnds', hips, 0.030, 0.095, 0.158);
    for (const [x, len, tilt] of [[-0.010, 0.215, -0.05], [0.012, 0.175, 0.09]]) {
      add(ends, [[-len, 0.0085, 0.0085], [0.012, 0.0085, 0.0085]], M.rope, [x, 0, 0], [-0.06, 0, tilt]);
      add(ends, [[-len - 0.034, 0.015, 0.015], [-len - 0.004, 0.010, 0.010], [-len + 0.010, 0.013, 0.013]], M.rope, [x, 0, 0], [-0.06, 0, tilt]);
    }

    // skirt: rings from waist to ankle; every point is tied to the hips, thigh and shin of its own side
    const R = [[0.925, 0.168, 0.122], [0.87, 0.183, 0.135], [0.79, 0.196, 0.146], [0.68, 0.201, 0.151], [0.56, 0.206, 0.154],
      [0.46, 0.211, 0.157], [0.36, 0.217, 0.161], [0.24, 0.227, 0.168], [0.135, 0.238, 0.176]], N = 16;
    const pt = (k, i) => {
      const [y, w, d] = R[k], a = (i % N + 0.5) / N * Math.PI * 2, c = Math.cos(a), n = Math.sin(a);
      const fold = 1 + (i % 2 ? 1 : -1) * 0.045 * Math.min(1, k / 6), p = (h) => Math.sign(h) * Math.abs(h) ** 0.82;
      return [p(c) * w * fold, y, p(n) * d * fold];
    };
    const rest = [];
    for (let k = 0; k < R.length - 1; k++) for (let i = 0; i < N; i++) {
      const a = pt(k, i), b = pt(k, i + 1), c = pt(k + 1, i), d = pt(k + 1, i + 1);
      rest.push(...a, ...b, ...c, ...b, ...d, ...c);
    }
    const m = mat(o.robe); m.side = THREE.DoubleSide;
    const skirt = softMesh(rest, m, root), st = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
    J.skirt = skirt;
    const P = new THREE.Vector3(), out = new THREE.Vector3(), T = new THREE.Vector3(), mats = {};
    cloth.push((lag) => {
      hips.updateMatrix(); mats.h = hips.matrix;
      for (const side of ['L', 'R']) {
        J['leg' + side].updateMatrix(); J['knee' + side].updateMatrix();
        mats['t' + side] = hips.matrix.clone().multiply(J['leg' + side].matrix);
        mats['s' + side] = mats['t' + side].clone().multiply(J['knee' + side].matrix);
      }
      const hipY = HIP_Y - 0.01, kneeY = hipY - THIGH, pos = skirt.geometry.attributes.position;
      for (let i = 0; i < pos.count; i++) {
        const x = rest[i * 3], y = rest[i * 3 + 1], z = rest[i * 3 + 2];
        const left = st(-0.045, 0.045, x), thigh = st(hipY + 0.07, hipY - 0.09, y), shin = st(kneeY + 0.07, kneeY - 0.07, y), hang = st(kneeY + 0.2, 0.12, y);
        out.set(0, 0, 0);
        const mix = (M4, w, ox, oy) => { if (w > 0) out.addScaledVector(T.copy(P.set(x - ox, y - oy, z)).applyMatrix4(M4), w); };
        mix(mats.h, 1 - thigh, 0, HIP_Y);
        for (const [side, s, w] of [['L', 1, left], ['R', -1, 1 - left]]) {
          mix(mats['t' + side], thigh * (1 - shin) * w, s * LEG_X, hipY);
          mix(mats['s' + side], thigh * shin * w, s * LEG_X, kneeY);
        }
        pos.setXYZ(i, out.x + lag.x * hang, out.y, out.z + lag.z * hang);
      }
      pos.needsUpdate = true; skirt.geometry.computeVertexNormals();
    });

    // shawl: a thick strip over each shoulder, joined behind. [inner edge, outer edge, direction it faces]
    const S = [
      [[0.100, -0.150, 0.172], [0.200, -0.158, 0.140], [0.2, 0, 1]], [[0.092, -0.105, 0.166], [0.200, -0.112, 0.136], [0.2, 0, 1]],
      [[0.088, -0.020, 0.150], [0.200, -0.028, 0.124], [0.2, 0, 1]], [[0.078, 0.150, 0.142], [0.226, 0.118, 0.112], [0.2, 0, 1]],
      [[0.068, 0.290, 0.130], [0.268, 0.196, 0.092], [0.3, 0.2, 1]], [[0.062, 0.385, 0.080], [0.292, 0.218, 0.060], [0.3, 0.8, 0.6]],
      [[0.064, 0.424, -0.010], [0.300, 0.226, -0.008], [0.35, 1, 0]], [[0, 0.412, -0.092], [0.290, 0.216, -0.076], [0.2, 0.8, -0.6]],
      [[0, 0.310, -0.136], [0.262, 0.186, -0.104], [0.1, 0.2, -1]], [[0, 0.130, -0.146], [0.226, 0.110, -0.116], [0.1, 0, -1]],
      [[0, -0.030, -0.156], [0.204, -0.036, -0.128], [0.1, 0, -1]], [[0, -0.140, -0.176], [0.204, -0.146, -0.144], [0.1, 0, -1]],
      [[0, -0.190, -0.180], [0.204, -0.196, -0.148], [0.1, 0, -1]]];
    // keep every shawl point just outside the tunic, belt and upper arms
    const B = [[-0.30, 0.200, 0.150, 0], [-0.10, 0.192, 0.144, 0], [-0.05, 0.190, 0.143, 0], [0.02, 0.190, 0.143, 0], [0.05, 0.186, 0.138, 0.004], [0.20, 0.200, 0.138, 0.002],
      [0.310, 0.202, 0.126, -0.004], [0.358, 0.180, 0.106, -0.010], [0.400, 0.105, 0.086, -0.012], [0.426, 0.080, 0.074, -0.010]];
    const GAP = 0.010;
    const surface = (x, y) => {                          // [front z, back z] of the body there, or null beside or above it
      const k = B.findIndex((b, n) => n < B.length - 1 && y >= b[0] && y < B[n + 1][0]); if (k < 0) return null;
      const t = (y - B[k][0]) / (B[k + 1][0] - B[k][0]), [w, d, z] = [1, 2, 3].map((n) => B[k][n] + (B[k + 1][n] - B[k][n]) * t);
      const over = x - (w - Math.min(w, d) * 0.4);
      return x > w + 0.004 ? null : [z + d - Math.max(0, over), z - d + Math.max(0, over)];
    };
    const outside = (q) => {
      let [x, y, z] = q; const ax = x - 0.192, ay = y - 0.295, az = z + 0.006, l = Math.hypot(ax, ay, az), R0 = 0.126;
      if (l < R0 && y > 0.20) { const k = R0 / l; x = 0.192 + ax * k; y = 0.295 + ay * k; z = -0.006 + az * k; }
      if (Math.abs(z) > 0.045) { const b = surface(x, y); if (b) z = z > 0 ? Math.max(z, b[0] + GAP) : Math.min(z, b[1] - GAP); }
      else for (let n = 0; n < 40; n++) { const b = surface(x, y - GAP); if (!b || z > b[0] || z < b[1]) break; y += 0.003; }
      return [x, y, z];
    };
    const at = (u, v, k) => {                            // u runs along the shawl, v from inner to outer edge
      const n = Math.min(S.length - 2, Math.floor(u)), t = u - n, L = (a, b, w) => a.map((e0, m0) => e0 + (b[m0] - e0) * w);
      const [a, b, c] = [0, 1, 2].map((m0) => L(S[n][m0], S[n + 1][m0], t)), top = Math.max(0, 1 - Math.abs(u - 5.8) / 2.6), base0 = L(a, b, v), q = (base0[1] += Math.sin(Math.PI * v ** 0.8) * 0.045 * top, outside(base0)), l = Math.hypot(...c);
      if (S[n][0][0] === 0 && S[n + 1][0][0] === 0 && v === 0) c[0] = 0;
      return q.map((e0, m0) => e0 + c[m0] / l * k);
    };
    const strip = (u0, u1, rows, s, base, th) => {
      const p = [], C = 4, us = Array.from({ length: rows + 1 }, (_, n) => u0 + (u1 - u0) * n / rows);
      const g = [base, base + th].map((k) => us.map((u) => Array.from({ length: C + 1 }, (_, v) => { const q = at(u, v / C, k); return [q[0] * s, q[1], q[2]]; })));
      const quad = (a, b, c, d) => (s > 0 ? p.push(...a, ...b, ...c, ...a, ...c, ...d) : p.push(...a, ...c, ...b, ...a, ...d, ...c));
      for (let n = 0; n < rows; n++) {
        for (let v = 0; v < C; v++) {
          quad(g[1][n][v], g[1][n][v + 1], g[1][n + 1][v + 1], g[1][n + 1][v]);
          quad(g[0][n][v + 1], g[0][n][v], g[0][n + 1][v], g[0][n + 1][v + 1]);
        }
        quad(g[0][n][0], g[1][n][0], g[1][n + 1][0], g[0][n + 1][0]);
        quad(g[1][n][C], g[0][n][C], g[0][n + 1][C], g[1][n + 1][C]);
      }
      for (let v = 0; v < C; v++) {
        quad(g[0][0][v], g[0][0][v + 1], g[1][0][v + 1], g[1][0][v]);
        quad(g[1][rows][v], g[1][rows][v + 1], g[0][rows][v + 1], g[0][rows][v]);
      }
      return p;
    };
    const soft = [];
    for (const s of [-1, 1]) {
      const n = S.length - 1;
      soft.push(softMesh(strip(0, n, n * 2, s, 0, 0.015), M.shawl, chest));
      soft.push(softMesh(strip(0.4, 0.8, 1, s, 0.0135, 0.0045), M.shawlTrim, chest));          // pale woven stripes
      soft.push(softMesh(strip(n - 0.75, n - 0.35, 1, s, 0.0135, 0.0045), M.shawlTrim, chest));
      for (const [x, y, z] of [[0.186, -0.154, 0.152], [0.190, -0.192, -0.160]]) {   // corner tassels
        const g = loft([[y - 0.062, 0.011, 0.011, z, 0.4, s * x], [y - 0.030, 0.007, 0.007, z, 0.4, s * x], [y + 0.010, 0.008, 0.008, z, 0.4, s * x]]);
        soft.push(softMesh([...g.attributes.position.array], M.robe, chest));
      }
    }
    for (const mesh of soft) mesh.userData.rest = mesh.geometry.attributes.position.array.slice();
    const armMove = {}, SP = new THREE.Vector3(), sm = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
    const armRest = (s) => new THREE.Matrix4().makeRotationZ(s * 0.21).setPosition(s * 0.192, 0.300, -0.006).invert();
    const restInv = { L: armRest(1), R: armRest(-1) };
    cloth.push((lag) => {
      for (const side of ['L', 'R']) { J['shoulder' + side].updateMatrix(); armMove[side] = J['shoulder' + side].matrix.clone().multiply(restInv[side]); }
      for (const mesh of soft) {
        const pos = mesh.geometry.attributes.position, q0 = mesh.userData.rest;
        for (let i = 0; i < pos.count; i++) {
          const y = q0[i * 3 + 1], k = Math.max(0, 0.25 - y) / 0.44;             // free ends move most
          const x = q0[i * 3], z = q0[i * 3 + 2], side = x > 0 ? 'L' : 'R';
          SP.set(x, y, z).applyMatrix4(armMove[side]);                             // the part over the arm goes with the arm
          const w = sm(0.165, 0.235, Math.abs(x)) * sm(0.06, 0.20, y);
          pos.setXYZ(i, x + (SP.x - x) * w + lag.x * k, y + (SP.y - y) * w, z + (SP.z - z) * w + Math.sign(z) * Math.abs(lag.z) * k);
        }
        pos.needsUpdate = true; mesh.geometry.computeVertexNormals();
      }
    });
  }

  /* ---- plant both feet, then work out the leg angles that reach them ---- */
  const v = new THREE.Vector3(), q = new THREE.Quaternion(), qf = new THREE.Quaternion(), e = new THREE.Euler();
  function plantFoot(side, x, y, z, yaw) {
    const leg = J['leg' + side], kn = J['knee' + side], an = J['ankle' + side];
    v.set(x, y, z).sub(hips.position).applyQuaternion(q.copy(hips.quaternion).invert()).sub(leg.position);
    const down = Math.hypot(v.x, v.y), d = Math.min(Math.hypot(down, v.z), THIGH + SHIN - 1e-4);
    const a = Math.acos((THIGH * THIGH + d * d - SHIN * SHIN) / (2 * THIGH * d));
    const k = Math.acos((THIGH * THIGH + SHIN * SHIN - d * d) / (2 * THIGH * SHIN));
    leg.rotation.set(Math.atan2(-v.z, down) - a, 0, Math.atan2(v.x, -v.y));
    kn.rotation.set(Math.PI - k, 0, 0);
    q.copy(hips.quaternion).multiply(leg.quaternion).multiply(kn.quaternion).invert();
    an.quaternion.copy(q).multiply(qf.setFromEuler(e.set(0, yaw, 0)));
  }

  /* ---- idle: depends only on the time given ---- */
  function blinkAt(t) {                                // one blink in each 3.4 s slot
    const slot = Math.floor(t / 3.4), at = slot * 3.4 + 0.6 + hash(slot) * 2.2, x = (t - at) / 0.13;
    return Math.max(0, 1 - Math.abs(x));
  }
  function pose(t) {
    const T = o.tiredness, br = Math.sin(t * 1.55), sway = Math.sin(t * 0.52), slow = Math.sin(t * 0.37 + 1.1);
    hips.position.set(sway * 0.006, HIP_Y - 0.004 + br * 0.0015, -0.004);
    hips.rotation.set(0, 0, sway * 0.006);
    chest.rotation.set(0.085 * T + br * 0.012, slow * 0.015, -sway * 0.010);
    chest.scale.set(1, 1, 1 + br * 0.008);
    neck.rotation.set(0.10 * T - br * 0.008, 0, 0);
    head.rotation.set(-0.075 * T + slow * 0.022, Math.sin(t * 0.43) * 0.055, sway * 0.018 + 0.02 * T);
    for (const [side, s] of [['L', 1], ['R', -1]]) {
      const lag = Math.sin(t * 1.55 - 0.6 - (s > 0 ? 0 : 0.25));
      J['shoulder' + side].position.y = 0.300 - 0.008 * T + br * 0.003;
      J['shoulder' + side].rotation.set(-0.05 * T + lag * 0.010, 0, s * ((robed ? 0.21 : 0.125) + br * 0.006));
      J['elbow' + side].rotation.set((robed ? -0.30 : -0.20) + lag * 0.014, 0, -s * 0.05);
      J['wrist' + side].rotation.set(0.04, 0, -s * 0.03);
      J['fingers' + side].rotation.set(0, 0, -s * 0.30);
      J['index' + side].rotation.set(0, 0, -s * 0.20);
      plantFoot(side, s * FOOT_X, ANKLE_Y, 0, s * 0.16);
    }
    const lidClosed = Math.max(0.30 * T + o.lids, blinkAt(t));
    lids.forEach((l) => { l.scale.y = lidClosed; });
    brows.forEach((b, i) => { b.rotation.z = (i ? -1 : 1) * (0.15 * T + o.browTilt); });
    M.gold.emissiveIntensity = o.batteryGlow * (0.93 + 0.07 * Math.sin(t * 1.9));
    if (glow) glow.material.uniforms.k.value = o.batteryGlow * (0.30 + 0.05 * Math.sin(t * 1.9));
  }
  /* ---- cloth and hair copy the body as it was a moment ago ---- */
  function follow(t) {
    const late = t - 0.35, d = (f) => Math.sin(late * f) - Math.sin(t * f);
    const lag = { x: d(0.52) * 0.012 + Math.sin(t * 0.8) * 0.0025, z: d(1.55) * 0.005 };
    for (const f of cloth) f(lag);
    if (J.hairBack) {
      J.hairBack.rotation.set(d(1.55) * 0.02, 0, d(0.52) * 0.05 + d(0.43) * 0.05);
      for (const side of ['L', 'R']) J['hair' + side].rotation.set(d(0.43) * 0.06, 0, d(0.52) * 0.04);
    }
    if (J.ropeEnds) J.ropeEnds.rotation.set(-0.02 + d(1.55) * 0.02, 0, d(0.52) * 0.12 + Math.sin(t * 0.8 - 0.5) * 0.012);
    for (const side of ['L', 'R']) if (J['sleeve' + side]) J['sleeve' + side].rotation.set(d(1.55) * 0.03, 0, d(0.52) * 0.04);
    if (J.halo) J.halo.material.uniforms.k.value = o.headGlow * (0.95 + 0.05 * Math.sin(t * 0.9));
  }
  const setGlow = (on) => { if (J.halo) J.halo.visible = !!on; };
  const idle = pose;
  const poseAll = (t, act) => { idle(t); if (act) act(); follow(t); };   // act() edits the joints on top of idle
  const talk = (open) => { J.lips.scale.y = 1 + 2.6 * open; J.lips.position.y = -0.010 * open; };   // 0 closed, 1 wide open
  poseAll(0);
  return { root, plantFoot, talk, smile, bars, brows, lids, joints: J, options: o, pose: poseAll, follow, setGlow };
}

/* ---------- hair styles: add a new block here for a new style ------- */
function buildHair(head, style, m, add, joint) {
  const cap = () => {
    add(head, [[0.232, 0.146, 0.139, -0.006, 0.36], [0.300, 0.142, 0.134, -0.010, 0.4], [0.345, 0.108, 0.102, -0.014, 0.45], [0.362, 0.055, 0.052, -0.016, 0.45]], m);
    add(head, [[0.045, 0.092, 0.036, -0.088, 0.4], [0.090, 0.130, 0.058, -0.088, 0.4], [0.160, 0.146, 0.068, -0.082, 0.4], [0.260, 0.146, 0.076, -0.068, 0.4]], m);
    for (const s of [-1, 1])                                            // sideburns
      add(head, [[0.150, 0.007, 0.012, 0.036], [0.185, 0.011, 0.024, 0.030], [0.250, 0.013, 0.050, 0.010]], m, [s * 0.134, 0, 0]);
  };
  // tapered lump: base at the position, tip along +y after rotation
  const tuft = (x, y, z, w, d, len, rot) => add(head, [[-0.025, w * 0.9, d * 0.9], [len * 0.35, w, d], [len, w * 0.42, d * 0.42]], m, [x, y, z], rot);
  if (style !== 'long') cap();
  if (style === 'messy') {
    tuft(-0.092, 0.282, 0.110, 0.038, 0.024, 0.062, [2.95, 0, -0.12]);   // fringe
    tuft(-0.030, 0.290, 0.116, 0.044, 0.027, 0.074, [2.92, 0, 0.30]);
    tuft(0.040, 0.292, 0.115, 0.044, 0.026, 0.068, [2.92, 0, 0.42]);
    tuft(0.098, 0.280, 0.104, 0.032, 0.024, 0.056, [2.95, 0, 0.28]);
    tuft(-0.062, 0.322, 0.030, 0.074, 0.082, 0.056, [0.22, 0, 0.42]);    // top, wide overlapping lumps
    tuft(0.022, 0.334, 0.036, 0.078, 0.080, 0.058, [0.34, 0, -0.16]);
    tuft(0.072, 0.314, -0.020, 0.070, 0.084, 0.056, [0.02, 0, -0.55]);
    tuft(-0.020, 0.326, -0.056, 0.084, 0.070, 0.052, [-0.42, 0, 0.12]);
    tuft(-0.088, 0.110, -0.100, 0.044, 0.030, 0.078, [3.05, 0, 0.06]);   // nape, hanging down
    tuft(-0.028, 0.105, -0.108, 0.044, 0.032, 0.092, [3.05, 0, 0.10]);
    tuft(0.036, 0.105, -0.108, 0.044, 0.032, 0.080, [3.05, 0, -0.06]);
    tuft(0.092, 0.110, -0.100, 0.042, 0.030, 0.090, [3.05, 0, -0.10]);
  } else if (style === 'crop') {
    add(head, [[0.238, 0.112, 0.020, 0.118], [0.300, 0.118, 0.026, 0.112], [0.352, 0.100, 0.050, 0.070]], m);
  } else if (style === 'long') {                                        // centre parting, to the shoulders
    add(head, [[0.262, 0.147, 0.138, -0.008, 0.36], [0.305, 0.143, 0.134, -0.010, 0.4], [0.348, 0.106, 0.100, -0.014, 0.45], [0.364, 0.050, 0.048, -0.016, 0.45]], m);
    add(head, [[0.060, 0.138, 0.062, -0.080, 0.4], [0.160, 0.149, 0.072, -0.078, 0.4], [0.275, 0.147, 0.078, -0.066, 0.4]], m);
    for (const s of [-1, 1]) {
      add(head, [[-0.098, 0.012, 0.012], [-0.045, 0.026, 0.020], [0.024, 0.022, 0.018]], m, [s * 0.046, 0.286, 0.114], [-0.06, 0, s * 0.95]);  // swept from the parting
      add(head, [[-0.135, 0.012, 0.018], [-0.060, 0.020, 0.030], [0.036, 0.018, 0.034]], m, [s * 0.130, 0.240, 0.078], [0.10, 0, s * 0.02]);   // temple
      add(head, [[0.120, 0.012, 0.050, 0.020], [0.200, 0.016, 0.070, 0.022], [0.285, 0.012, 0.085, 0.010]], m, [s * 0.136, 0, 0]);
    }
    const back = joint('hairBack', head, 0, 0.150, -0.070);              // these swing a moment late
    add(back, [[-0.262, 0.085, 0.024, -0.034], [-0.225, 0.128, 0.040, -0.030], [-0.100, 0.150, 0.056, -0.016], [0.030, 0.142, 0.050, 0]], m);
    for (const [i, x] of [-0.088, -0.030, 0.030, 0.088].entries())
      add(back, [[-0.292 + (i % 2) * 0.018, 0.014, 0.014, -0.034], [-0.215, 0.033, 0.034, -0.036], [-0.05, 0.030, 0.030, -0.034]], m, [x, 0, 0]);
    for (const [x, y] of [[-0.084, 0.10], [0, 0.06], [0.084, 0.11]])      // soft waves down the back
      add(back, [[y - 0.250, 0.040, 0.020, -0.062], [y - 0.130, 0.060, 0.036, -0.072], [y, 0.044, 0.024, -0.052], [y + 0.05, 0.026, 0.010, -0.034]], m, [x, 0, 0]);
    for (const [side, s] of [['L', 1], ['R', -1]]) {
      const lock = joint('hair' + side, head, s * 0.142, 0.170, -0.010);
      add(lock, [[-0.245, 0.013, 0.026, 0.020], [-0.205, 0.024, 0.050, 0.010], [-0.080, 0.028, 0.066, 0], [0.060, 0.016, 0.064, 0]], m);
    }
  } else if (style === 'bob') {
    for (const s of [-1, 1])
      add(head, [[0.000, 0.020, 0.062, -0.030], [0.060, 0.027, 0.082, -0.026], [0.270, 0.020, 0.090, -0.012]], m, [s * 0.148, 0, 0]);
    add(head, [[0.000, 0.120, 0.030, -0.104], [0.060, 0.142, 0.044, -0.108], [0.270, 0.130, 0.040, -0.096]], m);
    tuft(-0.050, 0.285, 0.112, 0.074, 0.026, 0.080, [2.95, 0, -0.20]);
    tuft(0.070, 0.285, 0.108, 0.056, 0.024, 0.070, [2.95, 0, 0.45]);
  }
}
