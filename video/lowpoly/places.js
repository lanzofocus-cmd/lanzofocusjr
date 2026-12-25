// Places. Each returns { group, update(seconds) } and sets the scene's lights, sky and fog.
import * as THREE from 'three';
import { loft, hash } from './characters.js';
const flat = (c, x = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: 1, flatShading: true, ...x });
const sm = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };

export function hillside(scene) {
  const g = new THREE.Group(); scene.add(g);
  scene.fog = new THREE.Fog('#e79a72', 16, 95);
  const sky = new THREE.Mesh(new THREE.SphereGeometry(140, 32, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false,
    vertexShader: 'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `varying vec3 p;void main(){float h=p.y;vec3 a=vec3(1.,.60,.30),b=vec3(.86,.36,.33),c=vec3(.30,.20,.42),d=vec3(.10,.11,.29);
      vec3 k=mix(a,b,smoothstep(.0,.13,h));k=mix(k,c,smoothstep(.10,.32,h));k=mix(k,d,smoothstep(.30,.75,h));
      float s=distance(p,normalize(vec3(-.10,.075,-1.)));k+=vec3(1.,.62,.28)*exp(-s*7.)*.55;k=mix(k,vec3(1.,.93,.70),smoothstep(.047,.043,s));
      gl_FragColor=vec4(pow(k,vec3(2.2)),1.);\n#include <colorspace_fragment>\n}` }));
  g.add(sky);

  const height = (x, z) => { const far = sm(3, 14, Math.hypot(x, z)); return far * (Math.sin(x * .31 + 1) * .35 + Math.sin(z * .27 + x * .13) * .4) - sm(8, 34, -z) * 4.2 + sm(4, 14, Math.abs(x)) * .9 * sm(16, 0, -z); };
  const ground = new THREE.PlaneGeometry(90, 70, 110, 86); ground.rotateX(-Math.PI / 2); ground.translate(0, 0, -22);
  let gp = ground.attributes.position;
  for (let i = 0; i < gp.count; i++) { const x = gp.getX(i) + (hash(i) - .5) * .45, z = gp.getZ(i) + (hash(i + 9e4) - .5) * .45; gp.setXYZ(i, x, height(x, z) + (hash(i + 5e4) - .5) * .05 * sm(1, 3, Math.hypot(x, z)), z); }
  const gg = ground.toNonIndexed(), col = []; gp = gg.attributes.position;
  const A = new THREE.Color('#8c8a45'), B = new THREE.Color('#a8934f'), P = new THREE.Color('#c39a68');
  for (let i = 0; i < gp.count; i += 3) {
    const x = gp.getX(i), z = gp.getZ(i), c = A.clone().lerp(B, hash(i));
    c.lerp(P, (1 - sm(.5, 1.0, Math.abs(x - .25 - Math.sin(z * .35) * 1.1))) * sm(.3, -1.2, z) * .85);      // footpath
    for (let k = 0; k < 3; k++) col.push(c.r, c.g, c.b);
  }
  gg.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); gg.computeVertexNormals();
  const gm = new THREE.Mesh(gg, flat('#ffffff', { vertexColors: true })); gm.receiveShadow = true; g.add(gm);

  // far hills, each layer paler
  [['#7d5560', -44, 5.6, 3], ['#a4646a', -62, 9.5, 8], ['#c97f70', -84, 14, 15]].forEach(([c, z, h, seed]) => {
    const p = [], n = 34, y = (i) => -7 + h * (.55 + .45 * Math.sin(i * .55 + seed) * Math.cos(i * .21 + seed)) + hash(i + seed * 99) * 1.1;
    for (let i = 0; i < n; i++) { const a = -70 + i * 140 / n, b = a + 140 / n; p.push(a, -14, z, b, -14, z, b, y(i + 1), z - 5, a, -14, z, b, y(i + 1), z - 5, a, y(i), z - 5); }
    const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); q.computeVertexNormals();
    g.add(new THREE.Mesh(q, new THREE.MeshBasicMaterial({ color: c, fog: false, side: THREE.DoubleSide })));
  });

  // olive trees
  const bark = flat('#6d5443'), leaves = ['#73804f', '#5f6f47', '#87905a'].map((c) => flat(c, { emissive: '#2a2c1c' })), crowns = [];
  const tree = (x, z, s, seed) => {
    const t = new THREE.Group(); t.position.set(x, height(x, z) - .05, z); t.scale.setScalar(s); t.rotation.y = hash(seed) * 6; g.add(t);
    const put = (geo, m, parent) => { const o = new THREE.Mesh(geo, m); o.castShadow = o.receiveShadow = true; parent.add(o); return o; };
    put(loft([[0, .30, .26], [.25, .19, .17, .03], [.7, .15, .14, -.05, .4, .06], [1.15, .16, .13, .02, .4, -.04], [1.4, .12, .10, 0, .4, -.02]]), bark, t);
    for (const k of [-1, 1]) { const b = put(loft([[0, .09, .08], [.8, .045, .045]]), bark, t); b.position.set(k * .05, 1.2, 0); b.rotation.set(.25 * k, 0, -k * .75); }
    const cr = new THREE.Group(); cr.position.y = 1.2; t.add(cr); crowns.push([cr, seed]);
    for (let i = 0; i < 11; i++) {
      const a = i * 2.4, r = .25 + .75 * hash(seed + i), geo = new THREE.IcosahedronGeometry(.42 + .24 * hash(seed + i * 3), 1) , q = geo.attributes.position;
      for (let v = 0; v < q.count; v++) { const n = 1 + (hash(Math.round(q.getX(v) * 90) * 7 + Math.round(q.getY(v) * 90) * 131 + Math.round(q.getZ(v) * 90) * 17 + i) - .5) * .34; q.setXYZ(v, q.getX(v) * n, q.getY(v) * n * .74, q.getZ(v) * n); }
      geo.computeVertexNormals(); put(geo, leaves[i % 3], cr).position.set(Math.cos(a) * r, .62 + hash(seed + i * 7) * .75, Math.sin(a) * r);
    }
  };
  [[-2.5, -3.4, 1.15, 14], [3.0, -5.2, 1.25, 23], [-5.4, -8.5, 1.3, 37], [5.8, -10.5, 1.3, 41], [-1.6, -15, 1.2, 53], [2.6, -18, 1.3, 61], [-8, -17, 1.4, 71], [4.4, 3.5, 1.2, 83], [-9.5, -4, 1.3, 97]].forEach((a) => tree(...a));

  // rocks (the first is the seat) and grass
  const stone = ['#a28d80', '#8d7a74'].map((c) => flat(c));
  const rock = (x, z, w, h, d, i, ry = 0) => { const o = new THREE.Mesh(loft([[-.05, w, d, 0, .6], [h * .35, w * 1.04, d * 1.02, .01, .5], [h * .86, w * .93, d * .90, 0, .6], [h, w * .78, d * .74, 0, .6]]), stone[i % 2]); o.position.set(x, height(x, z), z); o.rotation.y = ry; o.castShadow = o.receiveShadow = true; g.add(o); };
  rock(-.40, -.10, .36, .385, .25, 0, .25);
  [[-1.02, -.35, .20, .19, .17], [1.35, -1.1, .32, .30, .24], [-1.7, 1.0, .16, .13, .14], [1.5, 1.3, .2, .15, .17], [2.1, -2.6, .5, .5, .4]].forEach((a, i) => rock(...a, i + 1, hash(i) * 3));
  const blade = new THREE.ConeGeometry(.018, .20, 3); blade.translate(0, .09, 0);
  const G = 2600, grass = new THREE.InstancedMesh(blade, flat('#ffffff'), G), m4 = new THREE.Matrix4(), qu = new THREE.Quaternion(), eu = new THREE.Euler(), c = new THREE.Color();
  for (let i = 0; i < G; i++) {
    const tuft = i / 5 | 0, r = 1.0 + hash(tuft * 13) * 10, a = hash(tuft * 29) * 6.283, x = Math.cos(a) * r + (hash(i * 3) - .5) * .12, z = Math.sin(a) * r - 2 + (hash(i * 5) - .5) * .12;
    const near = Math.hypot(x, z) < .85 || (Math.abs(x - .25 - Math.sin(z * .35) * 1.1) < .7 && z < 0), s = near ? 0 : .6 + hash(i * 7) * .9;
    m4.compose(new THREE.Vector3(x, height(x, z), z), qu.setFromEuler(eu.set((hash(i * 11) - .5) * .8, hash(i) * 6, (hash(i * 17) - .5) * .8)), new THREE.Vector3(s, s, s));
    grass.setMatrixAt(i, m4); grass.setColorAt(i, c.set('#7f8440').lerp(new THREE.Color('#c0a558'), hash(i * 19)));
  }
  g.add(grass);

  // drifting specks of light
  const MO = 46, mg = new THREE.BufferGeometry(); mg.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(MO * 3), 3));
  const motes = new THREE.Points(mg, new THREE.PointsMaterial({ color: '#ffd58a', size: .022, transparent: true, opacity: .8, depthWrite: false })); motes.frustumCulled = false; g.add(motes);

  scene.add(new THREE.HemisphereLight('#c9b4dc', '#8a6048', 1.55));
  const dir = (c0, k, x, y, z) => { const l = new THREE.DirectionalLight(c0, k); l.position.set(x, y, z); l.target.position.set(0, .8, 0); scene.add(l, l.target); return l; };
  const key = dir('#ffcf9c', 2.5, -2.6, 3.2, 4.2); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 3; key.shadow.bias = -.0004; key.shadow.normalBias = .022;
  Object.assign(key.shadow.camera, { left: -4, right: 4, top: 4, bottom: -3, near: .5, far: 16 });
  dir('#ff9d55', 3.0, -1.6, 2.0, -5);           // the setting sun, as a rim
  dir('#d8c4ff', 1.0, 3, 1.6, 4);           // fill, keeps faces readable

  return { group: g, height, update(t) {
    crowns.forEach(([cr, s]) => cr.rotation.set(Math.sin(t * .9 + s) * .012, 0, Math.sin(t * .7 + s) * .018));
    const p = mg.attributes.position;
    for (let i = 0; i < MO; i++) p.setXYZ(i, (hash(i) - .5) * 5 + Math.sin(t * .4 + i) * .15, .2 + ((hash(i * 7) * 2.4 + t * .05) % 2.4), -2.5 + hash(i * 3) * 4 + Math.cos(t * .3 + i) * .15);
    p.needsUpdate = true;
  } };
}

/* ---------- shared pieces ---------- */
const mesh = (g, geo, m, pos = [0, 0, 0], rot = [0, 0, 0]) => { const o = new THREE.Mesh(geo, m); o.position.set(...pos); o.rotation.set(...rot); o.castShadow = o.receiveShadow = true; g.add(o); return o; };
const box = (g, w, h, d, m, pos, rot) => mesh(g, loft([[-h / 2, w / 2, d / 2, 0, .12], [h / 2, w / 2, d / 2, 0, .12]]), m, pos, rot);
const sun = (scene, c, k, p, shadow) => {
  const l = new THREE.DirectionalLight(c, k); l.position.set(...p); l.target.position.set(0, .6, 0); scene.add(l, l.target);
  if (shadow) { l.castShadow = true; l.shadow.mapSize.set(2048, 2048); l.shadow.radius = 3; l.shadow.bias = -.0004; l.shadow.normalBias = .022; Object.assign(l.shadow.camera, { left: -4, right: 4, top: 4, bottom: -3, near: .5, far: 18 }); }
  return l;
};
const GLSL = (c) => { const k = new THREE.Color(c).convertLinearToSRGB(); return `vec3(${k.r.toFixed(3)},${k.g.toFixed(3)},${k.b.toFixed(3)})`; };
function skyDome(g, [a, b, c], disc, stars) {          // horizon, middle, top
  g.add(new THREE.Mesh(new THREE.SphereGeometry(140, 32, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false,
    vertexShader: 'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `varying vec3 p;void main(){float h=p.y;vec3 k=mix(${GLSL(a)},${GLSL(b)},smoothstep(-.02,.20,h));k=mix(k,${GLSL(c)},smoothstep(.16,.55,h));
      float s=distance(p,normalize(vec3(${disc.dir})));k+=${GLSL(disc.color)}*exp(-s*${disc.halo})*.5;k=mix(k,${GLSL(disc.color)},smoothstep(${disc.r},${disc.r}-.003,s));
      gl_FragColor=vec4(pow(k,vec3(2.2)),1.);\n#include <colorspace_fragment>\n}` })));
  if (!stars) return;
  const p = []; for (let i = 0; i < 420; i++) { const a0 = hash(i) * 6.283, y = .10 + hash(i + 999) * .85, r = Math.sqrt(1 - y * y); p.push(Math.cos(a0) * r * 130, y * 130, Math.sin(a0) * r * 130); }
  const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  g.add(new THREE.Points(q, new THREE.PointsMaterial({ color: '#fff3d6', size: 2.6, sizeAttenuation: false, fog: false })));
}

/* ---------- desert with a broom tree. mode: 'dusk' | 'night' | 'dawn' ---------- */
export function desert(scene, mode) {
  const g = new THREE.Group(); scene.add(g);
  const M = { dusk: { sky: ['#f0a060', '#b45a5e', '#3d2c5c'], disc: { dir: '.45,.06,-1.', color: '#ffe2a0', r: '.055', halo: '6.' }, fog: '#c98468', hemi: ['#cfa8b8', '#8a5a42', 1.45], key: ['#ffc890', 2.4], rim: ['#ff9a5a', 2.6] },
    night: { sky: ['#4a5590', '#27305f', '#10153a'], disc: { dir: '-.22,.40,-1.', color: '#fff4d8', r: '.05', halo: '7.' }, fog: '#38427a', hemi: ['#8fa0e0', '#4a4468', 1.7], key: ['#aebcff', 1.7], rim: ['#9fb4ff', 1.9] },
    dawn: { sky: ['#ffd79a', '#f2a98c', '#7fa6cf'], disc: { dir: '.12,.10,-1.', color: '#fff6d0', r: '.06', halo: '4.' }, fog: '#f0c098', hemi: ['#ffe3cc', '#b98a5e', 1.9], key: ['#ffe2b4', 2.5], rim: ['#ffc070', 3.0] } }[mode];
  scene.fog = new THREE.Fog(M.fog, 14, 90); skyDome(g, M.sky, M.disc, mode === 'night');
  const height = (x, z) => sm(3, 15, Math.hypot(x * .8, z)) * (Math.sin(x * .22 + z * .10 + 2) * .9 + Math.sin(z * .23 - x * .05) * .7 + .3) * sm(9, -3, z);
  const geo = new THREE.PlaneGeometry(110, 80, 120, 90); geo.rotateX(-Math.PI / 2); geo.translate(0, 0, -26); const p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i) + (hash(i) - .5) * .5, z = p.getZ(i) + (hash(i + 9e4) - .5) * .5; p.setXYZ(i, x, height(x, z) + (hash(i + 4e4) - .5) * .05 * sm(1, 3, Math.hypot(x, z)), z); }
  const gg = geo.toNonIndexed(), col = [], A = new THREE.Color('#d3a067'), B = new THREE.Color('#c08a58');
  for (let i = 0; i < gg.attributes.position.count; i += 3) { const c = A.clone().lerp(B, hash(i)); for (let k = 0; k < 3; k++) col.push(c.r, c.g, c.b); }
  gg.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); gg.computeVertexNormals(); mesh(g, gg, flat('#ffffff', { vertexColors: true })).castShadow = false;
  // flat-topped rocks far away
  const mesa = flat('#a8694f'); [[-9, -52, 4, 5.2], [10, -60, 5, 6.2], [22, -46, 5, 5], [-22, -62, 8, 6.5]].forEach(([x, z, w, h]) => mesh(g, loft([[-3, w * 1.3, w, 0, .6], [h * .5, w, w * .8, 0, .6], [h, w * .82, w * .6, 0, .6]]), mesa, [x, 0, z]));
  const stone = flat('#9a7a68'); [[1.9, -.9, .30, .24], [-2.2, .5, .2, .15], [1.5, 1.2, .14, .1], [-1.9, -2.6, .5, .5], [3.4, -3.6, .7, .7]].forEach(([x, z, w, h], i) => mesh(g, loft([[-.05, w, w * .8, 0, .6], [h * .6, w, w * .75, 0, .6], [h, w * .7, w * .5, 0, .6]]), stone, [x, height(x, z), z], [0, i, 0]));
  // the broom tree
  const T = new THREE.Group(); T.position.set(-.95, 0, -1.05); g.add(T); const bark = flat('#6b4d3c'), leaf = ['#7f8a55', '#6c7a4b'].map((c) => flat(c));
  mesh(T, loft([[-.05, .17, .15], [.3, .11, .10, .02], [.9, .09, .085, -.04, .4, .05], [1.5, .075, .07, .02, .4, .10], [2.0, .05, .05, .03, .4, .06]]), bark);
  const crown = new THREE.Group(); crown.position.y = 1.5; T.add(crown);
  for (let i = 0; i < 6; i++) { const a = i * 1.05 + .3, b = mesh(crown, loft([[0, .04, .04], [1.0, .018, .018]]), bark, [.06, .05 + i * .05, .02]); b.rotation.set(Math.sin(a) * .95, 0, -Math.cos(a) * .95); }
  for (let i = 0; i < 17; i++) {
    const a = i * 2.4, r = .25 + .85 * hash(i + 5), q = new THREE.IcosahedronGeometry(.27 + .16 * hash(i * 3), 1), v = q.attributes.position;
    for (let n = 0; n < v.count; n++) { const f = 1 + (hash(Math.round(v.getX(n) * 90) * 7 + Math.round(v.getY(n) * 90) * 131 + Math.round(v.getZ(n) * 90) * 17 + i) - .5) * .45; v.setXYZ(n, v.getX(n) * f, v.getY(n) * f * .62, v.getZ(n) * f); }
    q.computeVertexNormals(); mesh(crown, q, leaf[i % 2], [Math.cos(a) * r, .55 + hash(i * 7) * .55 - r * .22, Math.sin(a) * r * .8]);
  }
  // hot coals with bread, and a jar of water
  const meal = new THREE.Group(); meal.position.set(-.50, 0, .50); g.add(meal);
  const ember = new THREE.MeshStandardMaterial({ color: '#2a1410', emissive: '#ff6a20', emissiveIntensity: 1, roughness: 1, flatShading: true });
  for (let i = 0; i < 15; i++) { const a = i * 2.4, r = .025 + .012 * i; mesh(meal, new THREE.IcosahedronGeometry(.035 + .02 * hash(i), 0), i % 3 ? ember : stone, [Math.cos(a) * r, .02, Math.sin(a) * r]); }
  for (let i = 0; i < 9; i++) { const a = i / 9 * 6.283; mesh(meal, new THREE.IcosahedronGeometry(.058, 0), stone, [Math.cos(a) * .25, .025, Math.sin(a) * .25], [i, i, 0]); }
  mesh(meal, loft([[0, .15, .13, 0, .6], [.02, .155, .135, 0, .6]]), flat('#5d5150'), [0, .065, 0]);
  const loaf = loft([[0, .105, .095, 0, .6], [.03, .125, .11, 0, .6], [.062, .10, .088, 0, .6], [.078, .05, .045, 0, .6]]), crust = flat('#d99a4e');
  const bread = mesh(meal, loaf, crust, [0, .085, 0], [0, .4, 0]);
  for (const x of [-.04, .01, .06]) mesh(bread, loft([[0, .006, .05], [.008, .004, .045]]), flat('#f3cf8f'), [x, .068, 0], [0, .5, 0]);
  const clay = flat('#b5653f'); const jar = mesh(meal, loft([[0, .055, .055, 0, .6], [.07, .10, .10, 0, .6], [.15, .105, .105, 0, .6], [.215, .055, .055, 0, .6], [.25, .048, .048, 0, .6], [.27, .062, .062, 0, .6], [.28, .060, .060, 0, .6]]), clay, [.30, 0, .20]);
  mesh(jar, loft([[.272, .046, .046, 0, .6], [.2815, .046, .046, 0, .6]]), flat('#5f8fb0'));
  for (const s of [-1, 1]) { mesh(jar, loft([[0, .010, .014], [.075, .010, .014]]), clay, [s * .088, .17, 0], [0, 0, s * .1]); mesh(jar, loft([[0, .009, .013], [.055, .009, .013]]), clay, [s * .086, .243, 0], [0, 0, s * 1.25]); }
  const steam = [0, 1, 2, 3, 4].map((i) => { const m = new THREE.Mesh(new THREE.IcosahedronGeometry(.022, 1), new THREE.MeshBasicMaterial({ color: '#fff1dc', transparent: true, opacity: 0, depthWrite: false })); meal.add(m); return m; });
  const glow = new THREE.PointLight('#ff8a3c', 0, 5, 1.6); glow.position.set(-.50, .30, .62); scene.add(glow);
  meal.visible = false;
  const holy = new THREE.PointLight('#ffe6b0', 0, 7, 1.3); scene.add(holy);

  scene.add(new THREE.HemisphereLight(...M.hemi)); sun(scene, ...M.key, [-2.4, 3.4, 4.4], true); sun(scene, ...M.rim, [2, 2.4, -5]); sun(scene, '#cfc4ff', .6, [3, 1.6, 4]);
  return { height, holy, meal, bread, loaf, crust, setMeal: (k) => { meal.visible = k > 0; }, update(t) {
    crown.rotation.set(Math.sin(t * .9) * .015, 0, Math.sin(t * .7) * .02);
    const f = .85 + .1 * Math.sin(t * 9) + .08 * Math.sin(t * 14.3 + 1); ember.emissiveIntensity = f * 1.3; glow.intensity = meal.visible ? f * .95 : 0;
    steam.forEach((m, i) => { const q = (t * .35 + i / 5) % 1; m.position.set(Math.sin(t + i * 2) * .03 + (i - 2) * .02, .18 + q * .35, 0); m.scale.setScalar(.5 + q * 1.4); m.material.opacity = Math.sin(q * Math.PI) * .09; });
  } };
}

/* ---------- open Bible on a wooden table. verse = [[word, time]] ---------- */
export function bible(scene, words, ref, version) {
  const g = new THREE.Group(); scene.add(g); scene.background = new THREE.Color('#1a0f12'); scene.fog = new THREE.Fog('#1a0f12', 4, 9);
  for (let i = 0; i < 9; i++) box(g, .42, .08, 5, flat(['#7a4e33', '#6d452d', '#83563a'][i % 3]), [(i - 4) * .43, -.09, 0]);
  const cover = flat('#5a2027'), paper = flat('#efe0ba'); box(g, 1.62, .03, 1.12, cover, [0, -.02, 0]);
  const pageGeo = (s) => { const n = 10, P = [], U = [], w = .76, d = 1.04, y = (u) => .035 + .055 * Math.sin(Math.min(1, u * 1.5) * Math.PI * .62) * (1 - u * .45);
    for (let i = 0; i < n; i++) { const a = i / n, b = (i + 1) / n, v = (u, k) => { P.push(s * u * w, y(u), (k - .5) * d); U.push(s > 0 ? u : 1 - u, 1 - k); }; const q = [[a, 0], [a, 1], [b, 1], [a, 0], [b, 1], [b, 0]]; (s > 0 ? q : q.reverse()).forEach((e) => v(...e)); }
    const o = new THREE.BufferGeometry(); o.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); o.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); o.computeVertexNormals(); return o; };
  const page = (s) => { const c = Object.assign(document.createElement('canvas'), { width: 1140, height: 1560 }), tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 8;
    const m = new THREE.Mesh(pageGeo(s), new THREE.MeshStandardMaterial({ map: tx, roughness: 1, side: THREE.DoubleSide })); m.receiveShadow = m.castShadow = true; g.add(m); return [c.getContext('2d'), tx, m]; };
  box(g, 1.54, .04, 1.05, paper, [0, .012, 0]);
  const [L, Lt] = page(-1), [R, Rt] = page(1), turn = page(1);
  const base = (x) => { x.fillStyle = '#f3e6c4'; x.fillRect(0, 0, 1140, 1560); x.strokeStyle = '#a8814e'; x.lineWidth = 5; x.strokeRect(60, 60, 1020, 1440); };
  const lines = (x, seed) => { base(x); x.fillStyle = 'rgba(74,48,36,.42)'; for (let i = 0; i < 23; i++) x.fillRect(130, 170 + i * 56, 860 * (i % 6 === 5 ? .45 + .3 * hash(i + seed) : .94 + .06 * hash(i + seed)), 13); };
  lines(L, 3); lines(turn[0], 9); Lt.needsUpdate = turn[1].needsUpdate = true; turn[2].material.map = turn[1];
  const wax = flat('#f2e3bd'), flame = new THREE.Mesh(loft([[0, .012, .012], [.025, .022, .022], [.09, .003, .003]]), new THREE.MeshBasicMaterial({ color: '#ffd473' }));
  mesh(g, loft([[-.05, .075, .075, 0, .6], [.30, .07, .07, 0, .6]]), wax, [-.62, 0, -.86]); flame.position.set(-.62, .32, -.86); g.add(flame);
  mesh(g, loft([[-.05, .15, .15, 0, .6], [-.02, .16, .16, 0, .6]]), flat('#a9783f'), [-.62, .0, -.86]);
  const lamp = new THREE.PointLight('#ffc27a', 5, 8, 1.3); lamp.position.set(-.62, .75, -.7); scene.add(lamp);
  scene.add(new THREE.HemisphereLight('#ffe0c0', '#553028', 1.5)); sun(scene, '#ffe2bc', 1.5, [-1.6, 4, 1.8], true);
  let shown = -1;
  const draw = (n) => { base(R); R.textAlign = 'center'; R.fillStyle = '#8c2a22'; R.font = 'bold 74px "Liberation Serif"'; R.fillText(ref, 570, 200); R.fillStyle = '#7c6242'; R.font = 'italic 40px "Liberation Serif"'; R.fillText(version, 570, 262); R.fillRect(420, 306, 300, 4);
    R.font = 'bold 122px "Liberation Serif"'; R.textAlign = 'left'; let x = 130, y = 460; const sp = 32;
    words.forEach(([w], i) => { const q = R.measureText(w).width; if (x + q > 1030) { x = 130; y += 150; } if (i < n) { R.fillStyle = i === n - 1 ? '#a12d22' : '#33201a'; R.fillText(w, x, y); } x += q + sp; }); Rt.needsUpdate = true; };
  return { update(t) {
    const n = words.filter((w) => t >= w[1] - .03).length, done = t > words.at(-1)[1] + .7 ? n + 1 : n; if (done !== shown) { draw(done); shown = done; }
    const k = sm(words[0][1] - .95, words[0][1] - .20, t); turn[2].rotation.z = k * Math.PI * .985; turn[2].position.y = .004 + Math.sin(k * Math.PI) * .02; turn[2].visible = k < .999;
    const f = 1 + .05 * Math.sin(t * 8) + .04 * Math.sin(t * 13); lamp.intensity = 5 * f; flame.scale.set(1, f, 1); flame.rotation.z = Math.sin(t * 3) * .06;
  } };
}

/* ---------- bedroom at night: bed along x (pillow at -x), window behind, nightstand on the left ---------- */
export function bedroom(scene) {
  const g = new THREE.Group(); scene.add(g); scene.background = new THREE.Color('#141a38');
  const wall = flat('#5b6494'), wood = flat('#8a5f43'), dark = flat('#6b4732');
  const back = -1.75, bx = (w, h, d, m, p, r) => box(g, w, h, d, m, p, r);
  bx(9, .1, 7, flat('#75503b'), [0, -.05, 1]); for (let i = 0; i < 16; i++) bx(.012, .006, 7, dark, [-3.6 + i * .48, .002, 1]).castShadow = false;
  // back wall with a window hole x -.15...1.05, y 1.15..2.35
  const [x0, x1, y0, y1] = [-.05, 1.15, 1.18, 2.45];
  bx(4 + x0, 5, .12, wall, [(x0 - 4) / 2, 2.5, back]); bx(4 - x1, 5, .12, wall, [(x1 + 4) / 2, 2.5, back]); bx(x1 - x0, y0, .12, wall, [(x0 + x1) / 2, y0 / 2, back]); bx(x1 - x0, 5 - y1, .12, wall, [(x0 + x1) / 2, (5 + y1) / 2, back]);
  const fr = flat('#d9cdb8'); for (const y of [y0, y1]) bx(x1 - x0 + .14, .07, .18, fr, [(x0 + x1) / 2, y, back]); for (const x of [x0, x1]) bx(.07, y1 - y0, .18, fr, [x, (y0 + y1) / 2, back]);
  bx(.035, y1 - y0, .06, fr, [(x0 + x1) / 2, (y0 + y1) / 2, back]); bx(x1 - x0, .035, .06, fr, [(x0 + x1) / 2, (y0 + y1) / 2, back]);
  const cur = flat('#7d86b8'); for (const s of [-1, 1]) for (let i = 0; i < 4; i++) bx(.09, 1.55, .07 + (i % 2) * .03, cur, [(s < 0 ? x0 - .08 : x1 + .08) + s * i * .08, 1.78, back + .13]);
  bx(8, .14, .05, fr, [0, .07, back + .08]).castShadow = false;
  const out = new THREE.Group(); g.add(out); skyDome(out, ['#46548f', '#27325f', '#141b42'], { dir: '.19,.27,-1.', color: '#fff4d8', r: '.030', halo: '9.' }, true);
  // bed
  bx(2.25, .24, 1.12, wood, [0, .20, -.42]); for (const x of [-1.0, 1.0]) for (const z of [-.85, .02]) bx(.09, .12, .09, dark, [x, .06, z]);
  bx(.10, .95, 1.16, wood, [-1.14, .50, -.42]); mesh(g, loft([[0, 1.06, .53, 0, .12], [.13, 1.07, .54, 0, .12], [.17, 1.02, .50, 0, .2]]), flat('#d8d3e2'), [0, .31, -.42]);
  mesh(g, loft([[0, .20, .34, 0, .5], [.06, .235, .38, 0, .5], [.12, .17, .30, 0, .5]]), flat('#f1ece6'), [-.80, .465, -.42]);
  const blanket = new THREE.Group(); g.add(blanket); const wool = flat('#3f6f8f');
  // nightstand, lamp, rug, picture, plant
  bx(.52, .50, .46, wood, [-1.55, .28, .02]); bx(.56, .045, .50, dark, [-1.55, .545, .02]); bx(.42, .16, .02, dark, [-1.55, .36, .255]); bx(.05, .03, .03, flat('#d2b26a'), [-1.55, .36, .275]);
  mesh(g, loft([[0, .085, .085, 0, .6], [.02, .085, .085, 0, .6], [.04, .02, .02], [.24, .02, .02]]), flat('#d2b26a'), [-1.66, .567, -.06]);
  const shadeM = new THREE.MeshStandardMaterial({ color: '#f5d9a0', emissive: '#ffb95e', emissiveIntensity: 1, roughness: 1, flatShading: true }); mesh(g, loft([[0, .16, .16, 0, .6], [.20, .10, .10, 0, .6]]), shadeM, [-1.66, .79, -.06]).castShadow = false;
  const lamp = new THREE.PointLight('#ffb566', 4, 7, 1.4); lamp.position.set(-1.50, 1.12, .28); lamp.castShadow = false; scene.add(lamp);
  mesh(g, loft([[0, 1.25, .62, 0, .6], [.015, 1.22, .60, 0, .6]]), flat('#8c4a4f'), [.1, .003, .95]).castShadow = false;
  bx(.50, .62, .04, wood, [-1.0, 1.85, back + .09]); bx(.42, .54, .045, flat('#d9b98a'), [-1.0, 1.85, back + .092]); mesh(g, loft([[-.14, .13, .01], [.02, .01, .01]]), flat('#7c8f62'), [-1.0, 1.83, back + .12]);
  mesh(g, loft([[0, .10, .10, 0, .6], [.22, .14, .14, 0, .6]]), flat('#b5653f'), [1.72, 0, -1.25]); for (let i = 0; i < 9; i++) { const a = i * 2.4; mesh(g, loft([[0, .02, .008], [.25, .05, .008], [.55, .004, .004]]), flat(i % 2 ? '#5f7f52' : '#728f5c'), [1.72, .2, -1.25], [Math.sin(a) * .5, a, Math.cos(a) * .5]); }
  const hemi = new THREE.HemisphereLight('#a9b6f2', '#5a4654', 1.25); scene.add(hemi);
  sun(scene, '#ffd6a8', .9, [-3, 3.4, 5], true); const moon = sun(scene, '#a8bcff', 1.4, [1.6, 3.2, -4]), fill = sun(scene, '#b9c4ff', .55, [3, 2, 4]);
  return { blanket, wool, top: .48, makeBlanket() {          // over somebody lying down, feet at +x
    mesh(blanket, loft([[0, .62, .57, 0, .2], [.10, .62, .575, 0, .2], [.23, .60, .36, 0, .5], [.325, .57, .24, 0, .6]]), wool, [.42, .40, -.42]); },
    update(t, on = 1) { const f = .15 + .85 * on; lamp.intensity = 4 * on; shadeM.emissiveIntensity = .06 + .94 * on; hemi.intensity = .95 + .30 * f; moon.intensity = 1.9 - .5 * on; fill.intensity = .75 - .2 * on; } };
}
