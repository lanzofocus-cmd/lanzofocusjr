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
  const bark = flat('#6d5443'), leaves = ['#73804f', '#5f6f47', '#87905a'].map((c) => flat(c)), crowns = [];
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
