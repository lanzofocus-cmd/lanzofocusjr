/* Chrome music visualizer: deterministic WebGL2 renderer.
 * Engine.create(canvas, config, analysis, {base, scale}) -> { render(frameIndex) }
 * Every frame is a pure function of (frame index, analysis), so frames can be rendered
 * in any order or in parallel chunks, and live preview matches the final export.
 */
(function () {
'use strict';

const NC = 48;          // ring control points on the half circle (top -> bottom, mirrored)
const RING_TEX = 512;   // angular samples uploaded to the GPU

// ---------- small math helpers ----------
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const easeOutCubic = x => 1 - Math.pow(1 - clamp(x), 3);
const easeOutBack = x => { x = clamp(x); const c1 = 1.5, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
const easeInOut = x => { x = clamp(x); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

// ---------- GLSL ----------
const VS = `#version 300 es
in vec2 aPos; out vec2 vUv;
void main(){ vUv = aPos*0.5+0.5; gl_Position = vec4(aPos,0.,1.); }`;

const NOISE = `
float hash12(vec2 p){ vec3 p3=fract(vec3(p.xyx)*.1031); p3+=dot(p3,p3.yzx+33.33); return fract((p3.x+p3.y)*p3.z); }
float vnoise(vec2 p){ vec2 i=floor(p), f=fract(p); vec2 u=f*f*(3.-2.*f);
  return mix(mix(hash12(i),hash12(i+vec2(1,0)),u.x), mix(hash12(i+vec2(0,1)),hash12(i+vec2(1,1)),u.x),u.y); }
float fbm(vec2 p){ float s=0., a=.5; mat2 m=mat2(1.6,1.2,-1.2,1.6); for(int i=0;i<5;i++){ s+=a*vnoise(p); p=m*p; a*=.5;} return s; }
`;


const BH = `
// Gargantua-style black hole around the emblem. p in emblem radii (shadow radius = 1), y up.
// part 0: far disk + lensed arc + photon ring; part 1: near disk (crosses in front of the shadow)
vec3 blackHole(vec2 p, float t, float bass, vec3 acc, float part){
  float tl = -0.12; vec2 q = mat2(cos(tl),-sin(tl),sin(tl),cos(tl))*p;
  float r = length(q);
  float inc = 0.11;
  vec2 dk = vec2(q.x, q.y/inc); float rd = length(dk);
  float om = 0.9*pow(max(rd,1.2), -1.5);
  float a = atan(dk.y, dk.x) - t*om*2.2;
  float n = fbm(vec2(rd*6.0, 0.0) + vec2(cos(a), sin(a))*1.4) ;
  float n2 = fbm(vec2(rd*17.0, 3.0) + vec2(cos(a), sin(a))*2.6);
  float streak = 0.35 + 0.9*n*n + 0.5*n2;
  float temp = clamp(pow(1.55/max(rd,1.0), 1.7), 0., 1.6);
  vec3 hot = mix(acc*vec3(1.0,0.82,0.6), vec3(1.0,0.96,0.9), clamp(temp*0.75,0.,1.));
  float dop = 1.0 + 0.6*(-dk.x/max(rd,1e-3));
  hot *= mix(vec3(1.05,0.62,0.32), vec3(0.92,0.97,1.08), clamp(dop*0.5+0.1,0.,1.));
  float band = smoothstep(1.2,1.5,rd)*(1.-smoothstep(3.5,8.0,rd));
  float lum = band*temp*streak*dop*(1.5+1.0*bass);
  vec3 col = vec3(0.);
  if(part > 0.5){
    if(q.y < 0.0) col += hot*lum;
    return col;
  }
  if(q.y >= 0.0 && r > 1.0) col += hot*lum*0.85;
  // lensed image of the far disk wrapped around the shadow (tall on top, thin below)
  float phi = atan(q.y, q.x);
  float up = q.y/max(r,1e-3);
  float hgt = mix(0.18, 1.0, smoothstep(-0.6, 0.9, up));
  float x = (r-1.04)/hgt;
  float arc = smoothstep(0.0,0.05,x)*(1.-smoothstep(0.45,1.0,x))*(0.55+0.45*exp(-x*2.0))*step(1.0,r);
  float la = phi - t*0.55;
  float ln = fbm(vec2((r-1.0)*7.0, 7.0) + vec2(cos(la), sin(la))*1.6);
  float ldop = 1.0 + 0.45*(-q.x/max(r,1e-3));
  col += hot*arc*(0.45+0.9*ln*ln)*ldop*(1.0+0.6*bass)*1.6;
  // razor-thin photon ring + faint second ring
  col += vec3(1.0,0.97,0.92)*(exp(-pow((r-1.015)/0.008,2.))*0.9 + exp(-pow((r-1.05)/0.004,2.))*0.3);
  return col;
}`;

const FS_BG = `#version 300 es
precision highp float;
in vec2 vUv; out vec4 o;
uniform vec2 uRes, uCenter; uniform float uR, uT, uBass, uKick, uSlow, uEnd; uniform vec3 uAccent;
uniform float uTun, uArc, uArcSeed, uBH, uBHRad, uJet; uniform vec2 uBHC; uniform vec3 uPl;
${NOISE}
${BH}
void main(){
  vec2 px = vUv*uRes; vec2 p = (px-uCenter)/uR; float r = length(p);
  vec3 col = vec3(0.010,0.011,0.014);
  // starfield, gravitationally lensed by the background black hole (Einstein ring, stretched stars)
  {
    float sc0 = uRes.y/1920.;
    vec2 d = px-uBHC; float rr = max(length(d),1.0); float RE = uBHRad*1.75*step(0.001,uBH);
    vec2 src = uBHC + d*(1.0 - RE*RE/(rr*rr));
    float mag = 1.0 + 0.8*RE*RE/(rr*rr+RE*RE*0.15);
    for(int l=0;l<2;l++){
      float cs = (l==0 ? 30. : 95.)*sc0;
      vec2 cell = floor(src/cs); float h = hash12(cell+float(l)*31.);
      if(h > (l==0 ? 0.80 : 0.86)){
        vec2 sp2 = (cell + 0.2 + 0.6*vec2(hash12(cell+7.), hash12(cell+13.)))*cs;
        float dd = length(src-sp2)/sc0;
        float sz = l==0 ? 1.1 : 1.8;
        float tw = 0.6+0.4*sin(uT*(1.5+3.*hash12(cell+3.))+h*40.);
        float b = pow(hash12(cell+5.),2.5)*(l==0 ? 0.55 : 1.1)*tw;
        vec3 sc = mix(vec3(0.75,0.85,1.0), vec3(1.0,0.85,0.6), hash12(cell+9.));
        col += sc*b*exp(-dd*dd/(sz*sz))*mag*(0.75+0.5*uBass);
      }
    }
  }
  // chrome tunnel: rounded squares flying out from the emblem, pushed by the bass
  {
    float ang = uT*0.07; mat2 rm = mat2(cos(ang),-sin(ang),sin(ang),cos(ang));
    vec2 q = rm*p; vec2 aq = abs(q);
    float d = pow(pow(aq.x,4.)+pow(aq.y,4.), 0.25);
    for(int i=0;i<7;i++){
      float ph = fract(float(i)/7. + uTun);
      float rk = 1.05*exp(ph*2.6);
      float wd = 0.012*rk + 0.004;
      float g = exp(-pow((d-rk)/wd,2.)) + 0.25*exp(-pow((d-rk)/(wd*6.),2.));
      float a = smoothstep(0.0,0.15,ph)*(1.-smoothstep(0.7,1.0,ph));
      vec3 tc = (i%2==0) ? uAccent : vec3(0.85,0.9,1.0);
      col += tc*g*a*(0.035+0.12*uBass+0.12*uKick)*(1.-uEnd*0.7)*smoothstep(1.0,1.2,r);
    }
  }
  // black hole (back half + lensed arc + photon ring); the front of the disk is drawn in the final pass
  // lightning arcs off the ring on hard kicks
  if(uArc > 0.01){
    for(int i=0;i<4;i++){
      float fi = float(i);
      float th0 = hash12(vec2(uArcSeed, fi))*6.2832;
      float th = atan(p.y,p.x);
      float dth = mod(th - th0 + 3.14159, 6.28318) - 3.14159;
      float len = 1.2 + 0.9*hash12(vec2(uArcSeed, fi+9.));
      float jag = (fbm(vec2(r*4.0, uArcSeed*7.+fi*3.))-0.5)*0.55 + (vnoise(vec2(r*18., uArcSeed+fi))-0.5)*0.12;
      float dd = abs(dth - jag/max(r,0.6))*r*uR;
      float on = smoothstep(1.0,1.08,r)*(1.-smoothstep(len-0.3,len,r));
      float core = exp(-dd*dd/9.)*on, glow = exp(-dd*dd/400.)*on;
      col += mix(vec3(0.9,0.95,1.0), uAccent, 0.35)*(core*1.4 + glow*0.25)*uArc;
    }
  }
  col += vec3(0.85,0.9,1.0)*exp(-r*r*0.22)*(0.02+0.04*uBass);
  // drifting smoke
  vec2 q = px/uRes.y*2.4;
  vec2 w = vec2(fbm(q+vec2(0.,uT*0.05)), fbm(q+vec2(5.2,1.3)-uT*0.04));
  float s = fbm(q*1.2 + w*1.8 + vec2(uT*0.025,-uT*0.06));
  s = smoothstep(0.38,0.95,s);
  col += vec3(0.78,0.82,0.88)*s*s*(0.03+0.05*uSlow);
  // light rays from behind the emblem
  vec2 dir = p/max(r,1e-3);
  float n = fbm(dir*2.6 + vec2(uT*0.10,-uT*0.06));
  float n2 = vnoise(dir*8.0 + vec2(uT*0.25, uT*0.11));
  float rays = pow(clamp(n*1.3,0.,1.),4.0)*0.9 + pow(n2,7.0)*0.6;
  float fall = smoothstep(0.9,1.3,r)*exp(-(r-1.)*0.5);
  col += mix(vec3(0.95,0.97,1.0), uAccent, 0.6)*rays*fall*(0.02+0.13*uBass+0.14*uKick)*(1.-uEnd*0.6);
  // vertical dust haze
  col += vec3(0.6,0.65,0.7)*0.012*vnoise(vec2(px.x*0.004, px.y*0.0015 - uT*0.05));
  float sc = uRes.y/1920.;
  // volumetric stage beams sweeping from the top (middle one gold)
  for(int i=0;i<3;i++){
    float fi = float(i);
    vec2 org = vec2(uRes.x*(0.12+0.38*fi), uRes.y*1.06);
    float ang = 4.712389 + sin(uT*(0.21+0.06*fi)+fi*2.1)*0.45;
    vec2 bd = vec2(cos(ang), sin(ang));
    vec2 d = px-org; float along = dot(d,bd); float perp = abs(dot(d, vec2(-bd.y,bd.x)));
    float width = 25.*sc + along*0.15;
    float beam = exp(-perp*perp/(width*width))*smoothstep(0.,300.*sc,along)*exp(-along/(uRes.y*0.85));
    float dust = 0.55+0.7*fbm(px*0.004/sc + vec2(uT*0.05+fi, -uT*0.12));
    vec3 bc = i==1 ? uAccent : vec3(0.85,0.9,1.0);
    col += bc*beam*dust*(0.02+0.06*uSlow+0.06*uKick)*(1.-uEnd*0.5);
  }
  // out-of-focus hexagonal bokeh drifting up, gold and silver
  for(int i=0;i<22;i++){
    float fi = float(i);
    float hx = hash12(vec2(fi,1.3)), hy = hash12(vec2(fi,7.1)), hs = hash12(vec2(fi,3.3));
    vec2 bp = vec2(hx*uRes.x + sin(uT*0.2+fi)*30.*sc, mod(hy*uRes.y*1.2 + uT*(10.+24.*hs)*sc, uRes.y*1.2) - uRes.y*0.1);
    float rad = (16.+52.*hs)*sc;
    vec2 aq = abs((px-bp)/rad);
    float hexd = max(aq.x*0.866+aq.y*0.5, aq.y);
    float bk = smoothstep(1.0,0.86,hexd);
    float rimb = smoothstep(0.72,0.96,hexd)*bk;
    float tw = 0.45+0.55*sin(uT*(0.5+hash12(vec2(fi,9.)))+fi*3.);
    vec3 bc = hash12(vec2(fi,5.5)) < 0.5 ? uAccent : vec3(0.85,0.9,1.0);
    col += bc*(bk*0.3+rimb*0.5)*(0.03+0.05*uBass)*tw*(1.0-0.5*hs);
  }
  // ringed planet (lit by the black hole's disk)
  if(uPl.z > 0.5){
    vec2 d = (px - uPl.xy)/uPl.z; float rr = dot(d,d);
    float rt = 0.38; vec2 rq = mat2(cos(rt),-sin(rt),sin(rt),cos(rt))*d;
    float e = length(vec2(rq.x, rq.y/0.26));
    float ringT = smoothstep(1.35,1.42,e)*(1.-smoothstep(2.25,2.35,e))*(0.55+0.3*sin(e*46.)+0.15*sin(e*113.))*(1.-0.85*smoothstep(1.86,1.9,e)*(1.-smoothstep(1.94,1.98,e)));
    vec2 Ld = normalize(uBHC - uPl.xy);
    float ringLit = 0.35 + 0.65*clamp(0.5+0.5*dot(normalize(d+1e-4), Ld),0.,1.);
    vec3 ringC = vec3(0.86,0.78,0.64)*ringT*ringLit*0.55;
    if(rq.y > 0.0 && rr > 1.0) col = col*(1.-ringT*0.5) + ringC;   // far side of the rings
    if(rr < 1.0){
      vec3 n = vec3(d, sqrt(1.-rr)); vec3 L3 = normalize(vec3(Ld, 0.45));
      float dif = max(dot(n, L3), 0.);
      float bandT = 0.7 + 0.3*sin(rq.y*16. + fbm(rq*vec2(2.,9.)+uT*0.02)*3.);
      vec3 pc = mix(vec3(0.55,0.43,0.30), vec3(0.98,0.9,0.76), bandT);
      float rim = pow(1.-n.z, 3.)*0.6;
      vec3 planet = pc*(dif*1.05 + 0.03) + uAccent*rim*dif*0.6;
      // ring shadow band across the planet
      planet *= 1.0 - 0.45*smoothstep(0.04,0.0,abs(rq.y+0.08))*step(abs(rq.x),1.);
      float edge = smoothstep(1.0,0.97,sqrt(rr));
      col = mix(col, planet, edge);
    }
    if(rq.y <= 0.0) col = col*(1.-ringT*0.5) + ringC;                // near side, in front
    col += uAccent*0.05*exp(-pow((sqrt(rr)-1.0)/0.08,2.));            // thin atmosphere halo
  }
  // background black hole (off-centre, behind everything): own shadow, far disk, lensed arc, near disk, jets
  if(uBH > 0.001){
    vec2 bq = (px-uBHC)/uBHRad;
    float br = length(bq);
    col *= mix(1.0, smoothstep(0.97,1.03,br), uBH);
    col += blackHole(bq, uT, uBass, uAccent, 0.0)*uBH;
    float tl = -0.12; vec2 jq = mat2(cos(tl),-sin(tl),sin(tl),cos(tl))*bq;
    float ay = abs(jq.y);
    float jw = 0.05 + 0.07*ay;
    float jn = 0.6 + 0.6*fbm(vec2(jq.x*6., ay*2.5 - uT*3.0));
    float jet = exp(-pow(jq.x/jw,2.))*smoothstep(1.0,1.6,ay)*exp(-(ay-1.0)*0.35)*jn;
    col += mix(vec3(0.8,0.88,1.0), uAccent, 0.3)*jet*uJet*uBH*0.6;
    col += blackHole(bq, uT, uBass, uAccent, 1.0)*uBH;
  }
  o = vec4(col,1.);
}`;

const FS_COPY = `#version 300 es
precision highp float; in vec2 vUv; out vec4 o; uniform sampler2D uTex;
void main(){ o = texture(uTex, vUv); }`;

const FS_EMBLEM = `#version 300 es
precision highp float;
in vec2 vUv; out vec4 o;
uniform vec2 uRes, uCenter; uniform float uR, uGain, uT, uLight, uSweep, uFill, uLogoScale, uLogoMix, uBezel, uRot, uBars; uniform vec3 uAccent;
uniform sampler2D uBands;
uniform sampler2D uRing, uLogo, uLogo2;
float ringD(float th){ return texture(uRing, vec2(th/6.2831853+0.5, 0.5)).r*uGain; }
vec3 chromeLogo(sampler2D tex, vec2 luv){
  float a = texture(tex, luv).a;
  vec2 ts = 1.0/vec2(textureSize(tex,0));
  float o2 = 5.0, lod = 2.6;
  float hx = textureLod(tex, luv+vec2(ts.x*o2,0.),lod).a - textureLod(tex, luv-vec2(ts.x*o2,0.),lod).a;
  float hy = textureLod(tex, luv-vec2(0.,ts.y*o2),lod).a - textureLod(tex, luv+vec2(0.,ts.y*o2),lod).a;
  vec3 n = normalize(vec3(-hx*2.4, -hy*2.4, 1.0));
  vec3 rf = reflect(vec3(0.,0.,-1.), n);
  float env = 0.05 + 0.45*pow(smoothstep(-0.2,1.0, rf.y),2.) + 0.6*pow(max(0.,-rf.x),3.);
  vec3 L = normalize(vec3(cos(uT*0.6)*0.8, 0.55+0.3*sin(uT*0.45), 0.9));
  float spec = pow(max(dot(reflect(-L,n), vec3(0,0,1)),0.), 40.)*1.6;
  float band = exp(-pow(dot(luv-0.5, vec2(0.7071,-0.7071))*2.2 - uSweep, 2.)*20.);
  float inner = textureLod(tex, luv, 3.0).a;
  float edge = clamp(a - inner, 0., 1.);
  float bevel = clamp(length(vec2(hx,hy))*3.0,0.,1.);
  float lum = a*(0.035 + uLight*(env*0.55 + spec + bevel*0.5)) + edge*(0.10+uLight*0.9);
  vec3 silver = vec3(lum)*mix(vec3(0.70,0.74,0.80), vec3(1.0), clamp(lum*0.8,0.,1.));
  return silver + uAccent*band*1.6*a*a;  // gold shine sweep
}
void main(){
  vec2 px = vUv*uRes; vec2 p = (px-uCenter)/uR; float r = length(p);
  float th = atan(p.x, p.y);
  float aa = 1.2/uR;
  float d = ringD(th);
  float e = 0.006;
  float dd = (ringD(th+e)-ringD(th-e))/(2.*e);
  float strokes = 0., strokesG = 0., glow = 0.;
  for(int k=0;k<3;k++){
    float g = k==0 ? 1.0 : (k==1 ? 0.80 : 0.60);
    float wd = k==0 ? 3.4 : (k==1 ? 2.3 : 1.6);
    float Rk = 1.0 + d*g;
    float slope = dd*g/max(r,0.3);
    float dist = abs(r-Rk)/sqrt(1.+slope*slope)*uR;
    float w = wd*(1.0+0.5*min(d*2.,1.0));
    float sk = smoothstep(w+1.0, w-0.6, dist);
    if(k==0) strokes += sk; else strokesG += sk*0.8;
    glow += exp(-dist/(5.+9.*d))*(k==0?0.16:0.05);
  }
  float R0 = 1.+d;
  float inBand = step(1.,r)*smoothstep(R0+aa, R0-aa, r);
  float bandG = inBand*(0.03 + 0.30*pow(clamp((r-1.)/max(d,1e-3),0.,1.),2.))*uFill;
  float sh = 0.70 + 0.30*cos(th*2.0 - 0.9 + uT*0.35);
  vec3 metal = mix(vec3(0.55,0.58,0.63), vec3(1.0), sh);
  vec3 gold = uAccent*(0.75+0.35*sh);
  vec3 col = metal*strokes*1.05 + gold*(strokesG*1.1 + bandG*1.2) + mix(vec3(0.86,0.9,1.0), uAccent, 0.35)*glow*(0.35+0.5*uLight);
  // black disc with the chrome logo
  float disc = smoothstep(1.0+aa, 1.0-aa, r);
  vec3 inside = vec3(0.004,0.005,0.007) + vec3(0.05,0.055,0.06)*pow(r,6.)*(0.4+uLight);
  vec2 luv = p/uLogoScale*0.5+0.5; luv.y = 1.-luv.y;
  if(r < 1.0 && all(greaterThan(luv,vec2(0.))) && all(lessThan(luv,vec2(1.)))){
    vec3 l1 = chromeLogo(uLogo, luv);
    vec3 l2 = uLogoMix > 0.001 ? chromeLogo(uLogo2, luv) : vec3(0.);
    inside += mix(l1, l2, uLogoMix);
  }
  float px1 = 1.0/uR;
  // glass sheen across the disc + thin gold inner rim
  inside += vec3(0.9,0.93,1.0)*0.045*exp(-pow(dot(p, vec2(0.7071,0.7071))-0.42, 2.)*16.)*smoothstep(1.0,0.55,r);
  inside += uAccent*smoothstep(1.6*px1, 0., abs(r-0.93))*(0.25+0.45*uLight);
  float rim = smoothstep(2.0,0.,abs(r-1.)*uR);
  col = mix(col, inside, disc) + metal*rim*(0.35+0.5*uLight);
  // HUD bezel: rotating tick ring, gold major marks, dashed gold arcs, orbiting dots
  if(uBezel > 0.001 && r > 1.3 && r < 1.9){
    float ang = th/6.2831853 + 0.5;
    float tickR = 1.56;
    float ticks = step(fract(ang*120. + uRot*2.), 0.16)*smoothstep(tickR-0.055-px1, tickR-0.055+px1, r)*smoothstep(tickR+px1, tickR-px1, r);
    float major = step(fract((ang + uRot*0.0167)*12.), 0.014)*smoothstep(tickR-0.11-px1, tickR-0.11+px1, r)*smoothstep(tickR+0.03+px1, tickR+0.03-px1, r);
    float ring1 = smoothstep(1.5*px1, 0., abs(r-1.64));
    float arcA = fract(ang - uRot*0.12);
    float arcs = step(0.03, fract(arcA*3.))*step(fract(arcA*3.), 0.58)*smoothstep(2.6*px1, 0.5*px1, abs(r-1.76));
    float dots = 0.;
    for(int i=0;i<3;i++){ float da = uRot*0.9 + float(i)*2.0944; dots += smoothstep(6.*px1, 2.*px1, length(p - vec2(sin(da), cos(da))*1.76)); }
    col += (metal*(ticks*0.45 + ring1*0.3) + uAccent*(major*1.0 + arcs*0.5 + dots*1.3))*uBezel;
  }
  if(uBars > 0.001){
    // gold comets orbiting on the thin bezel ring, tails behind them
    for(int i=0;i<2;i++){
      float head = uRot*0.55 + float(i)*3.14159;
      float dth = mod(head - th + 25.1327, 6.2832);
      float tail = exp(-dth*1.8)*step(dth, 3.5);
      float onRing = smoothstep(5.*px1, 0., abs(r-1.64));
      vec2 hp = vec2(sin(head), cos(head))*1.64;
      col += uAccent*onRing*tail*1.4*uBars + vec3(1.0,0.95,0.85)*smoothstep(9.*px1, 2.*px1, length(p-hp))*1.5*uBars;
    }
    // radial spectrum bars (mirrored, bass at the top)
    if(r > 1.84 && r < 2.35){
      float ang = th/6.2831853 + 0.5;
      float nb = 96.;
      float fx = fract(ang*nb);
      float m = abs(floor(ang*nb)/nb*2.-1.);
      float v = texture(uBands, vec2(mix(0.02, 0.85, 1.0-m), 0.5)).r;
      float len = 0.03 + 0.42*v;
      float inBar = smoothstep(0.2,0.3,fx)*smoothstep(0.8,0.7,fx)*smoothstep(1.86-px1,1.86+px1,r)*smoothstep(1.86+len+px1,1.86+len-px1,r);
      col += mix(metal, uAccent*1.1, smoothstep(1.9,2.2,r))*inBar*0.6*uBars;
    }
  }
  o = vec4(col, disc);
}`;

const VS_PART = `#version 300 es
in vec2 aC; in vec2 aP0; in vec2 aP1; in vec2 aWA;
uniform vec2 uRes;
out vec2 vL; out float vLen; out float vA; out float vW;
void main(){
  vec2 d = aP1-aP0; float len = length(d);
  vec2 dir = len>1e-3 ? d/len : vec2(1.,0.); vec2 nrm = vec2(-dir.y,dir.x);
  float hw = aWA.x+1.5;
  vec2 pos = mix(aP0,aP1, aC.x*0.5+0.5) + dir*aC.x*hw + nrm*aC.y*hw;
  vL = vec2((aC.x*0.5+0.5)*len + aC.x*hw, aC.y*hw); vLen = len; vA = aWA.y; vW = aWA.x;
  gl_Position = vec4(pos/uRes*2.-1., 0., 1.);
}`;
const FS_PART = `#version 300 es
precision highp float;
in vec2 vL; in float vLen; in float vA; in float vW; out vec4 o; uniform vec3 uAccent;
void main(){
  float warm = step(5.0, vA); float A = vA - warm*10.0;
  float dx = max(max(-vL.x, vL.x-vLen), 0.);
  float dist = length(vec2(dx, vL.y));
  float a = smoothstep(vW+1.0, max(vW*0.25-0.5,0.), dist);
  a *= mix(0.35, 1.0, clamp(vL.x/max(vLen,1e-3),0.,1.));
  a *= A * min(1.0, 2.0/max(vW,1.0));
  o = vec4(mix(vec3(1.0), uAccent*1.15, warm)*a, 0.);
}`;

const FS_TEXT = `#version 300 es
precision highp float;
in vec2 vUv; out vec4 o; uniform sampler2D uTex; uniform vec2 uVel; uniform float uTrail;
void main(){
  vec4 c = texture(uTex, vUv);
  vec4 g = vec4(0.);
  for(int k=1;k<=3;k++){ g += texture(uTex, vUv - uVel*float(k))*(uTrail/float(k)); }
  o = c + g*(1.-c.a);
}`;

const FS_PREFILTER = `#version 300 es
precision highp float; in vec2 vUv; out vec4 o; uniform sampler2D uTex; uniform vec2 uTexel;
void main(){
  vec3 c = vec3(0.);
  c += texture(uTex, vUv+uTexel*vec2(-1,-1)).rgb; c += texture(uTex, vUv+uTexel*vec2(1,-1)).rgb;
  c += texture(uTex, vUv+uTexel*vec2(-1,1)).rgb;  c += texture(uTex, vUv+uTexel*vec2(1,1)).rgb;
  c *= 0.25;
  float l = max(c.r,max(c.g,c.b));
  float k = smoothstep(0.55, 1.25, l);
  o = vec4(c*k, 1.);
}`;
const FS_DOWN = `#version 300 es
precision highp float; in vec2 vUv; out vec4 o; uniform sampler2D uTex; uniform vec2 uTexel;
void main(){
  vec3 s = texture(uTex, vUv).rgb*4.;
  s += texture(uTex, vUv+uTexel*vec2(-1,-1)).rgb; s += texture(uTex, vUv+uTexel*vec2(1,-1)).rgb;
  s += texture(uTex, vUv+uTexel*vec2(-1,1)).rgb;  s += texture(uTex, vUv+uTexel*vec2(1,1)).rgb;
  o = vec4(s/8., 1.);
}`;
const FS_UP = `#version 300 es
precision highp float; in vec2 vUv; out vec4 o; uniform sampler2D uTex; uniform vec2 uTexel; uniform float uW;
void main(){
  vec3 s = vec3(0.);
  s += texture(uTex, vUv+uTexel*vec2(-2,0)).rgb; s += texture(uTex, vUv+uTexel*vec2(2,0)).rgb;
  s += texture(uTex, vUv+uTexel*vec2(0,-2)).rgb; s += texture(uTex, vUv+uTexel*vec2(0,2)).rgb;
  s += texture(uTex, vUv+uTexel*vec2(-1,-1)).rgb*2.; s += texture(uTex, vUv+uTexel*vec2(1,-1)).rgb*2.;
  s += texture(uTex, vUv+uTexel*vec2(-1,1)).rgb*2.;  s += texture(uTex, vUv+uTexel*vec2(1,1)).rgb*2.;
  o = vec4(s/12.*uW, 1.);
}`;

const FS_FINAL = `#version 300 es
precision highp float;
in vec2 vUv; out vec4 o;
uniform sampler2D uScene, uBloom;
uniform vec2 uRes, uPivot;
uniform vec4 uCam, uCamPrev;
uniform float uT, uFrame, uFlash, uFade, uKick, uBloomAmt, uZoomBlur, uGlitch, uFlareAmt, uLeak;
uniform sampler2D uFlare; uniform vec4 uWave[3];
uniform vec3 uTint, uAccent;
uniform float uBHF, uBHR, uBHBass;
uniform vec4 uBlob[6]; uniform vec4 uBlob2[6];
${NOISE}
${BH}
vec2 camMap(vec2 uv, vec4 cam){
  vec2 p = (uv-uPivot)*uRes;
  float c = cos(cam.y), s = sin(cam.y);
  p = mat2(c,-s,s,c)*p / cam.x;
  p += cam.zw*uRes.y;
  return p/uRes + uPivot;
}
float blob(vec2 px, vec4 b, vec4 b2){
  if(b2.x <= 0.0) return 0.;
  vec2 q = px-b.xy; float c = cos(b.w), s = sin(b.w);
  q = mat2(c,-s,s,c)*q / b.z; q.x *= b2.z;
  float l = length(q); if(l > 1.7) return 0.;
  float n = vnoise(q*1.6 + b2.y*13.)*0.6 + vnoise(q*3.1 + b2.y*7.)*0.25;
  float d = l + n - 0.45;
  return (smoothstep(0.95,0.55,d)*0.75 + smoothstep(1.2,0.1,d)*0.25)*b2.x;
}
void main(){
  vec2 uv = vUv;
  // glitch: horizontal slice offsets for a few frames on drops
  if(uGlitch > 0.02){
    float sl = floor(uv.y*36.0);
    if(hash12(vec2(sl, floor(uFrame*0.5))) > 0.7) uv.x += (hash12(vec2(sl, uFrame+3.))-0.5)*0.09*uGlitch;
  }
  // shockwave rings: refract the image outward from the emblem
  vec2 pp = (uv-uPivot)*uRes; float pd = length(pp); vec2 pdir = pp/max(pd,1.);
  float waveGlow = 0.;
  for(int i=0;i<3;i++){
    vec4 w = uWave[i]; if(w.y <= 0.0) continue;
    float dl = pd - w.x; float g = exp(-dl*dl/(w.z*w.z));
    uv -= pdir*g*(dl/w.z)*w.y*22.0/uRes;
    waveGlow += g*w.y;
  }
  vec2 c = uv-0.5;
  float ca = 0.0016 + 0.004*uKick + 0.012*uGlitch;
  vec3 col = vec3(0.);
  const int N = 7;
  for(int i=0;i<N;i++){
    float f = float(i)/float(N-1);
    vec2 u0 = camMap(uv, uCam), u1 = camMap(uv, uCamPrev);
    vec2 su = mix(u0, u1, f*0.85);
    su = uPivot + (su-uPivot)*(1.0 - uZoomBlur*f);
    vec2 off = c*ca;
    col.r += texture(uScene, su+off).r;
    col.g += texture(uScene, su).g;
    col.b += texture(uScene, su-off).b;
  }
  col /= float(N);
  vec2 bu = camMap(uv, uCam);
  col += texture(uBloom, bu).rgb*uBloomAmt;
  if(uBHF > 0.001){
    vec2 bp = (bu-uPivot)*uRes/uBHR;
    vec3 fd = blackHole(bp, uT, uBHBass, uAccent, 1.0)*uBHF;
    col = col*(1.0 - clamp(dot(fd,vec3(0.33))*0.5,0.,0.5)) + fd*1.6;
  }
  // anamorphic flare: horizontal smear of the bloom + thin streak through the emblem
  vec3 fl = vec3(0.);
  for(int i=-24;i<=24;i++){ float fi = float(i); fl += texture(uFlare, bu + vec2(fi*0.011, 0.)).rgb*exp(-abs(fi)*0.09); }
  vec3 flareCol = mix(vec3(1.0), uAccent, 0.7);
  col += max(fl*0.05 - 0.02, 0.)*flareCol*uFlareAmt;
  float streak = exp(-pow((bu.y-uPivot.y)*uRes.y/2.5, 2.))*exp(-abs(bu.x-uPivot.x)*2.2);
  float halo = exp(-pow((bu.y-uPivot.y)*uRes.y/18., 2.))*exp(-abs(bu.x-uPivot.x)*3.5);
  col += flareCol*(streak*0.9 + halo*0.25)*uFlareAmt;
  col += uAccent*waveGlow*0.10;
  // gold light leak top-right, cool leak bottom-left
  col += uAccent*0.03*uLeak*smoothstep(0.75, 0.0, length((vUv-vec2(1.05,1.0))*vec2(1.0,0.6)));
  col += vec3(0.7,0.8,1.0)*0.018*uLeak*smoothstep(0.7, 0.0, length((vUv-vec2(-0.05,0.0))*vec2(1.0,0.6)));
  // foreground out-of-focus blobs (screen blend)
  vec2 px = uv*uRes; float bl = 0.;
  for(int i=0;i<6;i++) bl += blob(px, uBlob[i], uBlob2[i]);
  col = 1.0 - (1.0-col)*(1.0 - clamp(bl,0.,1.)*vec3(0.82,0.85,0.9));
  // grade: soft filmic shoulder, crushed blacks, silver tint
  col = col*(1.0+col*0.15)/(1.0+col*0.9);
  col = max(col-0.012, 0.)*1.1;
  float lum = dot(col, vec3(0.299,0.587,0.114));
  col = mix(vec3(lum), col, 0.9)*uTint;
  col += uFlash*0.30*mix(vec3(1.0), uAccent, 0.45)*(1.0 - smoothstep(0.0,0.9,length(c*vec2(1.,1.7))));
  float vig = smoothstep(1.05, 0.25, length(c*vec2(1.15,0.95)));
  col *= mix(0.35, 1.0, vig);
  float gr = hash12(px + fract(uFrame*0.6180339)*917.) - 0.5;
  col += gr*0.022;
  col *= uFade;
  col += (hash12(px*1.7+uFrame) - 0.5)/255.;
  o = vec4(clamp(col,0.,1.), 1.);
}`;

// ---------- GL plumbing ----------
function compile(gl, vs, fs) {
  const p = gl.createProgram();
  for (const [type, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
    const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) + '\n' + src.split('\n').map((l, i) => (i + 1) + ': ' + l).join('\n'));
    gl.attachShader(p, s);
  }
  gl.bindAttribLocation(p, 0, 'aPos');
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  const u = {}; const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < n; i++) { const info = gl.getActiveUniform(p, i); const name = info.name.replace(/\[0\]$/, ''); u[name] = gl.getUniformLocation(p, info.name); }
  return { p, u };
}

function makeTarget(gl, w, h, fmt) {
  const tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texImage2D(gl.TEXTURE_2D, 0, fmt.internal, w, h, 0, gl.RGBA, fmt.type, null);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
  return { tex, fb, w, h };
}

function loadImage(src) {
  return new Promise((res, rej) => { const im = new Image(); im.onload = () => res(im); im.onerror = rej; im.src = src; });
}

// Placeholder emblem: original hexagon monogram, drawn white on transparent.
function placeholderLogo(text, variant) {
  const c = document.createElement('canvas'); c.width = c.height = 1024;
  const x = c.getContext('2d'); x.fillStyle = x.strokeStyle = '#fff';
  x.lineJoin = 'miter'; x.textAlign = 'center'; x.textBaseline = 'middle';
  const hex = (r) => { x.beginPath(); for (let i = 0; i < 6; i++) { const a = Math.PI / 6 + i * Math.PI / 3; x.lineTo(512 + r * Math.cos(a), 512 + r * Math.sin(a)); } x.closePath(); };
  const words = text.trim().split(/\s+/);
  const fitFont = (str, weight, size, maxW) => { x.font = `${weight} ${size}px Orbitron`; const w = x.measureText(str).width; if (w > maxW) { size *= maxW / w; x.font = `${weight} ${size}px Orbitron`; } return size; };
  if (variant === 0) {
    // monogram: initials of each word (one word -> first letter) inside a double hexagon
    const mono = words.length > 1 ? words.map(w => w[0]).join('').slice(0, 3) : words[0][0];
    x.lineWidth = 46; hex(430); x.stroke();
    x.lineWidth = 12; hex(352); x.stroke();
    fitFont(mono, 900, mono.length === 1 ? 420 : 330, 470);
    x.fillText(mono, 512, 525);
    x.fillRect(330, 735, 364, 16);
  } else {
    // wordmark for the timed logo swap
    const size = fitFont(words[0], 900, 250, 820);
    x.fillText(words[0], 512, words[1] ? 420 : 470);
    x.fillRect(250, words[1] ? 520 : 470 + size * 0.55, 524, 14);
    if (words[1]) { fitFont(words.slice(1).join(' ').split('').join(' '), 700, 132, 820); x.fillText(words.slice(1).join(' ').split('').join(' '), 512, 640); }
  }
  return c;
}

// ---------- typography (Canvas2D, uploaded as a texture) ----------
function spacedWidth(ctx, text, spacing) {
  let w = 0; for (const ch of text) w += ctx.measureText(ch).width + spacing; return w - spacing;
}
function goldGradient(ctx, y, size) {
  const g = ctx.createLinearGradient(0, y - size * 0.85, 0, y + size * 0.1);
  g.addColorStop(0, '#fff4d8'); g.addColorStop(0.42, '#e9c47c'); g.addColorStop(0.5, '#7b5a22');
  g.addColorStop(0.6, '#f7dda2'); g.addColorStop(1, '#b98a3e');
  return g;
}
function chromeGradient(ctx, y, size) {
  const g = ctx.createLinearGradient(0, y - size * 0.85, 0, y + size * 0.1);
  g.addColorStop(0, '#ffffff'); g.addColorStop(0.42, '#d5dae1'); g.addColorStop(0.5, '#757b85');
  g.addColorStop(0.6, '#eef1f5'); g.addColorStop(1, '#9aa1ab');
  return g;
}
// shrink size + spacing together until the spaced text fits maxW
function fitSpaced(ctx, text, weight, family, size, spacing, maxW) {
  ctx.font = `${weight} ${size}px ${family}`;
  const w = spacedWidth(ctx, text, spacing);
  const k = w > maxW ? maxW / w : 1;
  return { font: `${weight} ${size * k}px ${family}`, size: size * k, spacing: spacing * k };
}
// draws spaced text centred on cx; perChar(i) -> {a, dy} for staggered reveals
function drawSpaced(ctx, text, cx, y, font, size, spacing, fill, perChar, slashZero) {
  ctx.font = font; ctx.textBaseline = 'alphabetic';
  const w = spacedWidth(ctx, text, spacing); let x = cx - w / 2; let i = 0;
  for (const ch of text) {
    const cw = ctx.measureText(ch).width;
    const pc = perChar ? perChar(i) : { a: 1, dy: 0 };
    if (pc.a > 0.001) {
      ctx.globalAlpha = pc.a; ctx.fillStyle = fill;
      ctx.fillText(ch, x, y + pc.dy);
      if (slashZero && ch === '0') {
        ctx.save(); ctx.strokeStyle = fill; ctx.lineWidth = size * 0.075; ctx.lineCap = 'butt';
        ctx.beginPath(); ctx.moveTo(x + cw * 0.28, y + pc.dy - size * 0.12); ctx.lineTo(x + cw * 0.72, y + pc.dy - size * 0.6); ctx.stroke(); ctx.restore();
      }
    }
    x += cw + spacing; i++;
  }
  ctx.globalAlpha = 1;
}

// ---------- engine ----------
async function create(canvas, cfg, an, opts = {}) {
  const scale = opts.scale || 1;
  const W = Math.round(cfg.width * scale), H = Math.round(cfg.height * scale);
  canvas.width = W; canvas.height = H;
  const S = W / 1080;  // layout is authored at 1080x1920
  const gl = canvas.getContext('webgl2', { preserveDrawingBuffer: true, antialias: false, premultipliedAlpha: false, alpha: false });
  if (!gl) throw new Error('WebGL2 not available');
  let fmt = { internal: gl.RGBA8, type: gl.UNSIGNED_BYTE };
  if (gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float')) fmt = { internal: gl.RGBA16F, type: gl.HALF_FLOAT };

  await Promise.all(['500 10px Orbitron', '700 10px Orbitron', '900 10px Orbitron', '500 10px Rajdhani', '600 10px Rajdhani'].map(f => document.fonts.load(f)));

  const fps = an.fps, frames = an.frames;
  // accent colour (gold by default); "accent": null in config = pure silver
  const hasAccent = cfg.accent !== null;
  const accent = hasAccent ? (cfg.accent || [1.0, 0.74, 0.34]) : [0.9, 0.92, 0.95];
  const A = (key, f) => an[key][clamp(f, 0, frames - 1)];
  const dur = cfg.duration, endStart = cfg.loop ? dur + 99 : dur - (cfg.endCard || 3.5);
  // loop mode: no end card; the last second rewinds into the opening state so the replay feels seamless
  const outro = t => cfg.loop ? 1 - smooth(dur - 1.2, dur - 0.1, t) : 1;

  // ---- programs & geometry ----
  const P = {
    bg: compile(gl, VS, FS_BG), copy: compile(gl, VS, FS_COPY), emblem: compile(gl, VS, FS_EMBLEM),
    text: compile(gl, VS, FS_TEXT), pre: compile(gl, VS, FS_PREFILTER), down: compile(gl, VS, FS_DOWN),
    up: compile(gl, VS, FS_UP), fin: compile(gl, VS, FS_FINAL), part: compile(gl, VS_PART, FS_PART),
  };
  const quad = gl.createVertexArray(); gl.bindVertexArray(quad);
  const qb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, qb);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);

  // particles: instanced capsules
  const MAXP = 1400;
  const pdata = new Float32Array(MAXP * 6);
  const pvao = gl.createVertexArray(); gl.bindVertexArray(pvao);
  const cb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, cb);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const locC = gl.getAttribLocation(P.part.p, 'aC'); gl.enableVertexAttribArray(locC); gl.vertexAttribPointer(locC, 2, gl.FLOAT, false, 0, 0);
  const ib = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, ib); gl.bufferData(gl.ARRAY_BUFFER, pdata.byteLength, gl.DYNAMIC_DRAW);
  for (const [name, off, n] of [['aP0', 0, 2], ['aP1', 2, 2], ['aWA', 4, 2]]) {
    const l = gl.getAttribLocation(P.part.p, name); gl.enableVertexAttribArray(l);
    gl.vertexAttribPointer(l, n, gl.FLOAT, false, 24, off * 4); gl.vertexAttribDivisor(l, 1);
  }
  gl.bindVertexArray(null);

  // ---- targets ----
  const scene = makeTarget(gl, W, H, fmt);
  const bgT = makeTarget(gl, W >> 1, H >> 1, fmt);
  const mips = []; { let w = W >> 1, h = H >> 1; for (let i = 0; i < 6; i++) { mips.push(makeTarget(gl, Math.max(1, w), Math.max(1, h), fmt)); w >>= 1; h >>= 1; } }

  // ---- textures ----
  const texFrom = (src, mip) => {
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
    if (mip) gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return t;
  };
  const logoSrc = async (path, variant) => {
    if (!path || path === 'auto') return placeholderLogo(cfg.brand || 'LF SOUND', variant);
    const im = await loadImage((opts.base || '') + path);
    const c = document.createElement('canvas'); c.width = c.height = 1024; const x = c.getContext('2d');
    const k = Math.min(1024 / im.width, 1024 / im.height) * 0.92;
    x.drawImage(im, 512 - im.width * k / 2, 512 - im.height * k / 2, im.width * k, im.height * k);
    return c;
  };
  const logoTex = texFrom(await logoSrc(cfg.logo, 0), true);
  // optional second emblem for the timed swap: explicit logo2, or the placeholder wordmark
  const hasLogo2 = cfg.logo2 !== false && (!!cfg.logo2 || !cfg.logo || cfg.logo === 'auto');
  const logo2Tex = hasLogo2 ? texFrom(await logoSrc(cfg.logo2 || 'auto', 1), true) : logoTex;

  const ringTex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, ringTex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.R16F, RING_TEX, 1, 0, gl.RED, gl.FLOAT, null);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);

  const bandsTex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, bandsTex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.R16F, 64, 1, 0, gl.RED, gl.FLOAT, null);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  const bandsBuf = new Float32Array(64);
  const textCanvas = document.createElement('canvas'); textCanvas.width = W; textCanvas.height = H;
  const tctx = textCanvas.getContext('2d');
  const textTex = texFrom(textCanvas, false);
  const hudCanvas = document.createElement('canvas'); hudCanvas.width = W; hudCanvas.height = H;
  const hctx = hudCanvas.getContext('2d'); const hudTex = texFrom(hudCanvas, false);

  // ---- precomputed timelines (deterministic) ----
  // impacts: kicks where the energy jumps up (drops, re-drops) -> flash + camera punch
  const slowAvg = (a, b) => { let s = 0, n = 0; for (let f = Math.max(0, a); f < Math.min(frames, b); f++) { s += an.slow[f]; n++; } return n ? s / n : 0; };
  const impacts = [];
  for (const k of an.kicks) {
    const f = Math.round(k * fps);
    const jump = slowAvg(f, f + fps * 0.6) - slowAvg(f - fps * 1.6, f - fps * 0.3);
    if (jump > 0.25) impacts.push({ t: k, w: clamp(jump * 1.6, 0.4, 1) });
  }
  if (!impacts.some(i => Math.abs(i.t - an.drop) < 0.4)) impacts.push({ t: an.drop, w: 1 });
  // intro zoom-out lands exactly on a kick (with a hit), so the hook snaps to the beat
  let introD = cfg.intro ?? 1.5;
  if (introD && cfg.intro == null) { const ks = an.kicks.filter(k => k >= 1.1 && k <= 2.0); if (ks.length) introD = ks.reduce((a, b) => Math.abs(b - 1.5) < Math.abs(a - 1.5) ? b : a); }
  if (introD && !impacts.some(i => Math.abs(i.t - introD) < 0.3)) impacts.push({ t: introD, w: 0.8 });
  impacts.sort((a, b) => a.t - b.t);
  // "WAIT FOR 0:XX": the hardest-hitting moment after 5 s (drop, else biggest energy jump)
  let waitT = cfg.waitFor;
  if (waitT == null) {
    if (an.drop >= 5 && an.drop < dur - 4) waitT = an.drop;
    else { let best = -1; waitT = Math.min(8, dur * 0.4); for (let f = Math.round(5 * fps); f < an.frames - 4 * fps; f++) { const j = A('slow', f + fps) - A('slow', Math.max(0, f - fps)); if (j > best) { best = j; waitT = f / fps; } } }
  }
  { const near = an.kicks.filter(k => Math.abs(k - waitT) < 0.5); if (near.length) waitT = near.reduce((a, b) => Math.abs(b - waitT) < Math.abs(a - waitT) ? b : a); }
  if (!impacts.some(i => Math.abs(i.t - waitT) < 0.3)) { impacts.push({ t: waitT, w: 1 }); impacts.sort((a, b) => a.t - b.t); }
  const impactAt = (t, tau) => { let v = 0; for (const i of impacts) if (t >= i.t) v = Math.max(v, i.w * Math.exp(-(t - i.t) / tau)); return v; };

  // shine sweeps across the logo: periodic + on every impact
  const sweeps = []; for (let s = 1.4; s < dur; s += 3.6) sweeps.push(s);
  for (const i of impacts) sweeps.push(i.t);
  sweeps.push(endStart + 0.5); sweeps.sort((a, b) => a - b);
  const sweepAt = t => { let s = -99; for (const x of sweeps) if (x <= t) s = x; return -1.8 + (t - s) * 3.2; };

  // cumulative particle travel (speed rises with energy, so dots become warp streaks on the drop)
  const cumW = new Float32Array(frames), cumD = new Float32Array(frames);
  for (let f = 1; f < frames; f++) {
    const e = an.energy[f], k = an.kick[f], b = an.bass[f];
    cumW[f] = cumW[f - 1] + (0.05 + 0.75 * e * e + 1.1 * k + 0.25 * b) / fps;
    cumD[f] = cumD[f - 1] + (0.35 + 0.9 * e * e + 0.6 * k) / fps;
  }

  // ring contour: map spectrum to half circle, spring physics for the liquid overshoot
  const bandAt = (bands, x) => { x = clamp(x, 0, bands.length - 1.001); const i = Math.floor(x), f = x - i; return bands[i] * (1 - f) + bands[i + 1] * f; };
  const ring = new Float32Array(frames * NC);
  {
    const x = new Float32Array(NC), v = new Float32Array(NC), tgt = new Float32Array(NC), tmp = new Float32Array(NC);
    const omega = 2 * Math.PI * 3.4, zeta = 0.36, dt = 1 / fps, sq = cfg.squareness || 0;
    for (let f = 0; f < frames; f++) {
      const bands = an.bands[f], bass = an.bass[f], kick = an.kick[f], t = f / fps;
      for (let i = 0; i < NC; i++) {
        const u = i / (NC - 1);
        let b, w;
        if (u < 0.17) { b = 9 * (1 - u / 0.17); w = 0.45 + 0.55 * smooth(0, 1, u / 0.17); }
        else { const s = (u - 0.17) / 0.83; b = Math.pow(s, 1.2) * 54; w = 1.0 - 0.62 * smooth(0, 1, s); }
        tgt[i] = Math.pow(bandAt(bands, b), 1.25) * w;
      }
      // contrast: subtract the average so only real peaks push out (sharp spikes, not a bloated ring)
      let mean = 0; for (let i = 0; i < NC; i++) mean += tgt[i]; mean /= NC;
      for (let i = 0; i < NC; i++) {
        const u = i / (NC - 1);
        let val = Math.max(0, tgt[i] - 0.55 * mean) * 1.35;
        const ear = Math.exp(-Math.pow((u - 0.2) / 0.07, 2));
        val += ear * (0.45 * Math.pow(bass, 3) + 0.75 * kick);
        val += 0.012 + 0.012 * Math.sin(u * 11 + t * 1.7) + 0.008 * Math.sin(u * 23 - t * 2.3);
        val += sq * 0.12 * (Math.cos(4 * u * Math.PI) + 1) / 2;
        tgt[i] = val;
      }
      const SUB = 4, h = dt / SUB;  // substeps keep the spring identical at any fps
      for (let st = 0; st < SUB; st++) for (let i = 0; i < NC; i++) {
        const a = omega * omega * (tgt[i] - x[i]) - 2 * zeta * omega * v[i];
        v[i] += a * h; x[i] += v[i] * h; if (x[i] < -0.01) { x[i] = -0.01; v[i] = 0; }
      }
      // two passes of spatial smoothing (mirrored at the ends) for a liquid contour
      tmp.set(x);
      for (let pass = 0; pass < 1; pass++) {
        for (let i = 0; i < NC; i++) {
          const l = tmp[Math.abs(i - 1)], r = tmp[i + 1 < NC ? i + 1 : 2 * NC - 3 - i];
          ring[f * NC + i] = 0.25 * l + 0.5 * tmp[i] + 0.25 * r;
        }
        tmp.set(ring.subarray(f * NC, f * NC + NC));
      }
    }
  }
  const ringBuf = new Float32Array(RING_TEX);
  const catmull = (p0, p1, p2, p3, t) => 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t);
  function uploadRing(f) {
    const o = clamp(f, 0, frames - 1) * NC;
    const cp = i => ring[o + (i < 0 ? -i : (i >= NC ? 2 * NC - 2 - i : i))];
    for (let j = 0; j < RING_TEX; j++) {
      const th = (j + 0.5) / RING_TEX * 2 * Math.PI - Math.PI;
      const u = Math.abs(th) / Math.PI * (NC - 1);
      const i = Math.floor(u), t = u - i;
      ringBuf[j] = catmull(cp(i - 1), cp(i), cp(i + 1), cp(i + 2), t);
    }
    gl.bindTexture(gl.TEXTURE_2D, ringTex);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, RING_TEX, 1, gl.RED, gl.FLOAT, ringBuf);
  }

  // particle seeds
  const R = rng(1234);
  const warp = Array.from({ length: 520 }, () => ({ phi: R() * Math.PI * 2, z0: R(), s: 0.6 + R() * 0.9, b: 0.4 + R() * 0.6, j: 0.85 + R() * 0.3, gold: R() < 0.33 }));
  const dust = Array.from({ length: 300 }, (_, i) => ({ x: R() * 1180 - 50, y: R() * 2020 - 50, fall: 0.5 + R() * 1.2, sway: 10 + R() * 40, ph: R() * 6.28, w: i < 24 ? 4 + R() * 5 : 0.8 + R() * 1.6, a: i < 24 ? 0.05 + R() * 0.07 : 0.15 + R() * 0.45, tw: 0.5 + R() * 2.5 }));
  const embers = impacts.map(i => ({ t: i.t, n: 90, w: 1.2 }));
  for (const k of an.kicks) { const kv = A('kick', Math.round(k * fps) + 1); if (kv > 0.5 && !impacts.some(i => Math.abs(i.t - k) < 0.1)) embers.push({ t: k, n: 14, w: 0.7 }); }
  // foreground blobs: each crosses the frame on its own cycle
  const blobs = Array.from({ length: 6 }, (_, i) => ({ period: 4.5 + R() * 5, ph: R(), side: R() < 0.5 ? -1 : 1, y0: R(), y1: R(), size: 160 + R() * 330, rot: R() * 6.28, spin: (R() - 0.5) * 1.6, aspect: 1.2 + R() * 1.4, seed: R() * 10, amp: 0.18 + R() * 0.25 }));

  // ---- camera ----
  const noise1 = (t, s) => Math.sin(t * 1.31 + s) * 0.5 + Math.sin(t * 2.71 + s * 2.1) * 0.3 + Math.sin(t * 5.13 + s * 3.7) * 0.2;
  function bhPos(t) { const bp = cfg.bhPos || [215, 505]; return [bp[0] + noise1(t * 0.05, 3) * 25, bp[1] + noise1(t * 0.05, 8) * 18]; }
  // hook: open zoomed into the black hole, then pull back fast to the full layout
  function introCam(c, t, center) {
    if (!introD || t >= introD) return c;
    // geometric zoom + the black hole travels on one straight diagonal line from screen centre to its spot
    const k = easeInOut(clamp(t / introD));
    const z0 = 3.4, z1 = c[0], zoom = Math.exp(Math.log(z0) * (1 - k) + Math.log(z1) * k);
    const bp = bhPos(t), B = [bp[0] * S, (1920 - bp[1]) * S];
    const end = [center[0] + (B[0] - center[0]) * z1, center[1] + (B[1] - center[1]) * z1];
    const Sb = [W / 2 * (1 - k) + end[0] * k, H / 2 * (1 - k) + end[1] * k];
    const ox = ((B[0] - center[0]) - (Sb[0] - center[0]) / zoom) / H, oy = ((B[1] - center[1]) - (Sb[1] - center[1]) / zoom) / H;
    return [zoom, c[1] * k, c[2] * k + ox, c[3] * k + oy];
  }
  function camera(t) {
    const f = Math.round(t * fps);
    const bass = A('bass', f), kick = A('kick', f), imp = impactAt(t, 0.35);
    const amp = 0.0025 + 0.006 * bass + 0.012 * kick + 0.02 * imp;
    const zoom = 1.035 + 0.045 * kick + 0.08 * imp + 0.012 * A('slow', f) + t * 0.0012;
    let roll = 0; impacts.forEach((im, i) => { const a = t - im.t; if (a >= 0 && a < 2) roll += (i % 2 ? 1 : -1) * im.w * 0.045 * Math.exp(-a / 0.35) * Math.cos(a * 7); });
    return [zoom, (noise1(t * 1.7, 9) * 0.006 + noise1(t * 6, 2) * 0.004 * (kick + imp) + roll) * (cfg.shake ?? 1),
      noise1(t * 2.3, 1) * amp * (cfg.shake ?? 1), noise1(t * 2.1, 5) * amp * (cfg.shake ?? 1)];
  }

  // ---- layout (authored at 1080x1920, y down) ----
  const L = { cx: 540, cy: 860, R: 215, titleY: 352, artistY: 412, timerY: 1430,
    brandY: 1250, handleY: 1322, followY: 1420 };

  // "RATE THIS BEAT 1-10" comment prompt: a meter that fills 1..10 and lands on 10 right before the drop
  const pr = Object.assign({ text: 'RATE THIS BEAT', sub: 'COMMENT 1-10', dur: 5.2, y: 1200 }, cfg.prompt || {});
  if (pr.at == null) pr.at = an.drop ? Math.max(4, an.drop - 6.2) : endStart * 0.45;
  function roundRect(ctx, x, y, w, h, r) {
    ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
  }
  function drawPrompt(ctx, t) {
    const e = t - pr.at; if (e < 0 || e > pr.dur) return;
    const inP = easeOutCubic(e / 0.45), outP = 1 - smooth(pr.dur - 0.5, pr.dur, e);
    const a = inP * outP; if (a < 0.002) return;
    const gold = hasAccent ? '#e9c47c' : '#dfe3e9', goldDim = hasAccent ? 'rgba(201,162,90,' : 'rgba(170,176,186,';
    const y0 = pr.y - 26 * (1 - outP);
    ctx.save();
    // panel
    const pw = 860, ph = 210, px = L.cx - pw / 2 * (0.6 + 0.4 * inP), pwi = pw * (0.6 + 0.4 * inP);
    ctx.globalAlpha = a * 0.9; ctx.fillStyle = 'rgba(5,6,8,0.92)'; roundRect(ctx, px, y0 - 66, pwi, ph - 8, 26); ctx.fill();
    ctx.globalAlpha = a; ctx.lineWidth = 2;
    const bg = ctx.createLinearGradient(px, 0, px + pwi, 0);
    const sh = (e * 0.45) % 1.4 - 0.2;
    bg.addColorStop(0, goldDim + '0.25)'); bg.addColorStop(clamp(sh), goldDim + '1)'); bg.addColorStop(1, goldDim + '0.25)');
    ctx.strokeStyle = bg; roundRect(ctx, px, y0 - 66, pwi, ph - 8, 26); ctx.stroke();
    // sub label with speech bubble
    const sp = easeOutCubic((e - 0.2) / 0.5);
    ctx.font = '600 26px Rajdhani'; const sw = spacedWidth(ctx, pr.sub, 9);
    const bx = L.cx - sw / 2 - 30, by = y0 - 38;
    ctx.globalAlpha = a * sp; ctx.strokeStyle = gold; ctx.lineWidth = 2.5;
    roundRect(ctx, bx - 16, by - 12, 30, 22, 6); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(bx - 8, by + 10); ctx.lineTo(bx - 12, by + 18); ctx.lineTo(bx - 1, by + 10); ctx.stroke();
    drawSpaced(ctx, pr.sub, L.cx + 14, y0 - 29, '600 26px Rajdhani', 26, 9, gold, () => ({ a: a * sp, dy: 0 }));
    // main headline, letters slam in
    const ft = fitSpaced(ctx, pr.text, 900, 'Orbitron', 52, 12, 760);
    ctx.shadowColor = 'rgba(255,255,255,0.35)'; ctx.shadowBlur = 18;
    drawSpaced(ctx, pr.text, L.cx, y0 + 30, ft.font, ft.size, ft.spacing, chromeGradient(ctx, y0 + 30, ft.size),
      i => { const p = easeOutCubic((e - 0.1 - i * 0.03) / 0.3); return { a: a * p, dy: (1 - p) * -22 }; });
    ctx.shadowBlur = 0;
    // 1..10 meter: cells light up one by one, 10 lands with a gold pop
    const fillT = 1.1, fillD = 2.6, n = Math.min(10, Math.floor(clamp((e - fillT) / fillD) * 10 + (e >= fillT ? 1 : 0)));
    const cw = 64, gap = 10, cx0 = L.cx - (10 * cw + 9 * gap) / 2, cy = y0 + 62;
    for (let i = 0; i < 10; i++) {
      const ci = easeOutCubic((e - 0.35 - i * 0.04) / 0.35); if (ci <= 0) continue;
      const lit = i < n, litT = fillT + (i / 10) * fillD, pop = lit ? Math.exp(-Math.max(0, e - litT) / 0.18) : 0;
      const ten = i === 9 && lit, s = 1 + 0.22 * pop + (ten ? 0.08 * (0.5 + 0.5 * Math.sin(e * 12)) : 0);
      const x = cx0 + i * (cw + gap) + cw / 2, h = 58;
      ctx.save(); ctx.translate(x, cy + h / 2); ctx.scale(s, s); ctx.globalAlpha = a * ci;
      if (lit) {
        ctx.shadowColor = ten ? (hasAccent ? 'rgba(255,190,90,0.95)' : 'rgba(255,255,255,0.9)') : goldDim + '0.6)';
        ctx.shadowBlur = ten ? 34 : 14;
        const g = ctx.createLinearGradient(0, -h / 2, 0, h / 2);
        if (ten || i >= 7) { g.addColorStop(0, '#fff4d8'); g.addColorStop(0.5, hasAccent ? '#d9a752' : '#c9ced6'); g.addColorStop(1, hasAccent ? '#8a6428' : '#7d838c'); }
        else { g.addColorStop(0, '#f3f5f8'); g.addColorStop(0.5, '#a9afb8'); g.addColorStop(1, '#5d636c'); }
        ctx.fillStyle = g; roundRect(ctx, -cw / 2, -h / 2, cw, h, 12); ctx.fill(); ctx.shadowBlur = 0;
        ctx.fillStyle = '#0a0b0d';
      } else {
        ctx.strokeStyle = 'rgba(200,205,212,0.45)'; ctx.lineWidth = 2; roundRect(ctx, -cw / 2, -h / 2, cw, h, 12); ctx.stroke();
        ctx.fillStyle = 'rgba(210,214,220,0.6)';
      }
      ctx.font = '800 26px Orbitron'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText(String(i + 1), 0, 2); ctx.restore();
    }
    // "10/10" flash when the meter is full
    if (n >= 10) {
      const fe = e - (fillT + fillD);
      const fp = easeOutCubic(fe / 0.25), ring = clamp(fe / 0.6);
      ctx.globalAlpha = a * (1 - ring) * 0.9; ctx.strokeStyle = gold; ctx.lineWidth = 3;
      const x10 = cx0 + 9 * (cw + gap) + cw / 2; ctx.beginPath(); ctx.arc(x10, cy + 29, 30 + 70 * ring, 0, Math.PI * 2); ctx.stroke();
      ctx.globalAlpha = a * fp; ctx.shadowColor = hasAccent ? 'rgba(255,190,90,0.8)' : 'rgba(255,255,255,0.7)'; ctx.shadowBlur = 20;
    }
    ctx.restore(); ctx.globalAlpha = 1; ctx.textAlign = 'start'; ctx.textBaseline = 'alphabetic';
  }

  // hook (0-2.6 s): boxed "USE HEADPHONES" slam with a drawn headphone icon
  const hk = Object.assign({ text: 'USE HEADPHONES', sub: 'WAIT FOR THE DROP', from: 0.15, to: 2.7, y: 1225 }, cfg.hook || {});
  function drawHook(ctx, t) {
    const e = t - hk.from, D = hk.to - hk.from; if (e < 0 || e > D) return;
    const slam = easeOutBack(e / 0.28), outP = 1 - smooth(D - 0.35, D, e), a = clamp(e / 0.08) * outP;
    const gold = hasAccent ? '#e9c47c' : '#dfe3e9';
    ctx.save(); ctx.translate(L.cx, hk.y); const sc = 1.6 - 0.6 * slam; ctx.scale(sc, sc);
    const ft = fitSpaced(ctx, hk.text, 900, 'Orbitron', 50, 10, 640);
    ctx.font = ft.font; const tw = spacedWidth(ctx, hk.text, ft.spacing);
    const bw = tw + 160, bh = 96;
    ctx.globalAlpha = a * 0.9; ctx.fillStyle = 'rgba(5,6,8,0.92)'; roundRect(ctx, -bw / 2, -bh / 2 - 8, bw, bh, 18); ctx.fill();
    ctx.globalAlpha = a; ctx.lineWidth = 3; ctx.strokeStyle = gold; ctx.shadowColor = hasAccent ? 'rgba(255,190,90,0.8)' : 'rgba(255,255,255,0.7)'; ctx.shadowBlur = 22 + 20 * Math.exp(-e / 0.2);
    roundRect(ctx, -bw / 2, -bh / 2 - 8, bw, bh, 18); ctx.stroke(); ctx.shadowBlur = 0;
    // headphones icon
    const ix = -bw / 2 + 52, iy = -6; ctx.strokeStyle = gold; ctx.lineWidth = 4.5; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.arc(ix, iy + 4, 20, Math.PI * 1.05, Math.PI * 1.95); ctx.stroke();
    ctx.fillStyle = gold; roundRect(ctx, ix - 24, iy + 2, 10, 20, 4); ctx.fill(); roundRect(ctx, ix + 14, iy + 2, 10, 20, 4); ctx.fill();
    ctx.shadowColor = 'rgba(255,255,255,0.4)'; ctx.shadowBlur = 14;
    drawSpaced(ctx, hk.text, 40, 12, ft.font, ft.size, ft.spacing, chromeGradient(ctx, 12, ft.size),
      i => { const p = easeOutCubic((e - 0.05 - i * 0.025) / 0.22); return { a: a * p, dy: (1 - p) * -16 }; });
    ctx.shadowBlur = 0;
    const sp = easeOutCubic((e - 0.5) / 0.4);
    drawSpaced(ctx, hk.sub, 0, 78, '600 28px Rajdhani', 28, 10, gold, () => ({ a: a * sp * (0.75 + 0.25 * Math.sin(e * 14)), dy: 0 }));
    ctx.restore(); ctx.globalAlpha = 1;
  }

  // screen-locked hook (not moved by the intro camera): readable from frame 0, so it doubles as the thumbnail
  const hookEnd = (cfg.hook && cfg.hook.to) || 3.4;
  function drawHud(t, f) {
    const ctx = hctx; ctx.setTransform(S, 0, 0, S, 0, 0); ctx.clearRect(0, 0, 1080, 1920);
    if (!(cfg.hook && cfg.hook.wait) || t > hookEnd) return false;
    const kick = A('kick', f), out = smooth(hookEnd - 0.45, hookEnd, t), a = 1 - out;
    const gold = hasAccent ? '#e9c47c' : '#dfe3e9';
    const y = (cfg.hook.y || 1240) - 60 * easeInOut(out);
    const wt = Math.floor(waitT), big = cfg.hook.big || ((cfg.hook.text || 'WAIT FOR') + ' ' + Math.floor(wt / 60) + ':' + String(wt % 60).padStart(2, '0'));
    ctx.save(); ctx.translate(L.cx, y); const sc = 1 + 0.07 * kick + 0.12 * impactAt(t, 0.12); ctx.scale(sc, sc);
    const ft = fitSpaced(ctx, big, 900, 'Orbitron', 88, 8, 900);
    ctx.font = ft.font; const tw = spacedWidth(ctx, big, ft.spacing);
    const bw = tw + 90, bh = 138;
    ctx.globalAlpha = a * 0.92; ctx.fillStyle = 'rgba(4,5,7,0.9)'; roundRect(ctx, -bw / 2, -bh / 2 - 22, bw, bh, 20); ctx.fill();
    ctx.globalAlpha = a; ctx.lineWidth = 4; ctx.strokeStyle = gold;
    ctx.shadowColor = hasAccent ? 'rgba(255,185,80,0.95)' : 'rgba(255,255,255,0.8)'; ctx.shadowBlur = 26 + 30 * kick;
    roundRect(ctx, -bw / 2, -bh / 2 - 22, bw, bh, 20); ctx.stroke(); ctx.shadowBlur = 0;
    // RGB split ghosts on kicks
    const g = 5 + 16 * kick;
    if (kick > 0.05) {
      ctx.globalCompositeOperation = 'lighter';
      drawSpaced(ctx, big, -g, 4, ft.font, ft.size, ft.spacing, 'rgba(255,60,60,0.35)', () => ({ a: a * kick, dy: 0 }), true);
      drawSpaced(ctx, big, g, 4, ft.font, ft.size, ft.spacing, 'rgba(60,200,255,0.35)', () => ({ a: a * kick, dy: 0 }), true);
      ctx.globalCompositeOperation = 'source-over';
    }
    ctx.shadowColor = 'rgba(255,255,255,0.45)'; ctx.shadowBlur = 16;
    const tf = t > 0.05 ? chromeGradient(ctx, 4, ft.size) : chromeGradient(ctx, 4, ft.size);
    drawSpaced(ctx, big, 0, 4, ft.font, ft.size, ft.spacing, tf, () => ({ a, dy: 0 }), true);
    ctx.shadowBlur = 0;
    // sub line: headphones icon + text
    const sub = cfg.hook.sub || 'USE HEADPHONES';
    ctx.font = '700 34px Rajdhani'; const sw = spacedWidth(ctx, sub, 10);
    const ix = -sw / 2 - 34, iy = 96;
    ctx.globalAlpha = a * 0.85; ctx.fillStyle = 'rgba(4,5,7,0.9)'; roundRect(ctx, ix - 34, iy - 34, sw + 96, 52, 26); ctx.fill(); ctx.globalAlpha = a;
    ctx.strokeStyle = gold; ctx.fillStyle = gold; ctx.lineWidth = 4; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.arc(ix, iy - 8, 15, Math.PI * 1.05, Math.PI * 1.95); ctx.stroke();
    roundRect(ctx, ix - 18, iy - 10, 8, 15, 3); ctx.fill(); roundRect(ctx, ix + 10, iy - 10, 8, 15, 3); ctx.fill();
    drawSpaced(ctx, sub, 20, iy + 4, '700 34px Rajdhani', 34, 10, gold, () => ({ a: a * (0.8 + 0.2 * Math.sin(t * 12)), dy: 0 }));
    ctx.restore(); ctx.globalAlpha = 1;
    return true;
  }

  function drawText(t, f, camVel) {
    const ctx = tctx; ctx.setTransform(S, 0, 0, S, 0, 0); ctx.clearRect(0, 0, 1080, 1920);
    const intro = t - 1.1;
    const endP = clamp((t - endStart) / 0.8);
    const titleA = (1 - endP) * outro(t);
    // title + artist: staggered reveal, wide tracking
    if (titleA > 0.001 && intro > 0) {
      const tl = (cfg.title || '').toUpperCase();
      const ft = fitSpaced(ctx, tl, 900, 'Orbitron', 54, 17, 900);
      drawSpaced(ctx, tl, L.cx, L.titleY, ft.font, ft.size, ft.spacing, chromeGradient(ctx, L.titleY, ft.size),
        i => { const p = easeOutCubic((intro - i * 0.045) / 0.5); return { a: p * titleA, dy: (1 - p) * 18 }; });
      const ar = (cfg.artist || '').toUpperCase();
      const ap = easeOutCubic((intro - 0.45) / 0.7) * titleA;
      const fa = fitSpaced(ctx, ar, 600, 'Rajdhani', 30, 10, 780);
      ctx.font = fa.font;
      const aw = spacedWidth(ctx, ar, fa.spacing);
      drawSpaced(ctx, ar, L.cx, L.artistY, fa.font, fa.size, fa.spacing, '#a7adb6', () => ({ a: ap, dy: 0 }));
      ctx.globalAlpha = ap * 0.8; ctx.fillStyle = hasAccent ? '#c9a25a' : '#8d939c';
      const lw = 70 * ap;
      ctx.fillRect(L.cx - aw / 2 - 26 - lw, L.artistY - 11, lw, 2);
      ctx.fillRect(L.cx + aw / 2 + 26, L.artistY - 11, lw, 2);
      ctx.globalAlpha = 1;
    }
    // countdown timer (or elapsed)
    const timerA = smooth(1.3, 2.0, t) * (1 - endP) * outro(t);
    if (timerA > 0.001) {
      const remain = cfg.timer !== 'down' ? Math.floor(t) : Math.max(0, Math.ceil(endStart - t));
      const tick = cfg.timer !== 'down' ? t - Math.floor(t) : (Math.ceil(endStart - t) - (endStart - t));
      const pop = 1 - (cfg.timer !== 'down' ? tick : 1 - tick);
      const flick = 0.82 + 0.18 * Math.exp(-(cfg.timer !== 'down' ? tick : 1 - tick) / 0.12);
      const txt = Math.floor(remain / 60) + ':' + String(remain % 60).padStart(2, '0');
      const sz = 96 * (1 + 0.05 * Math.exp(-(1 - pop) / 0.1));
      ctx.save();
      ctx.translate(L.cx, L.timerY); ctx.scale(sz / 96, sz / 96); ctx.translate(-L.cx, -L.timerY);
      const hotT = t - waitT, hot = hotT >= 0 && hotT < 2.2 && hasAccent;
      if (hot) { ctx.shadowColor = 'rgba(255,190,90,0.9)'; ctx.shadowBlur = 30 * Math.exp(-hotT / 0.6) + 8; }
      drawSpaced(ctx, txt, L.cx, L.timerY, '700 96px Orbitron', 96, 6, (hot ? goldGradient : chromeGradient)(ctx, L.timerY, 96), () => ({ a: timerA * flick, dy: 0 }), true);
      ctx.shadowBlur = 0;
      ctx.restore();
    }
    // small handle watermark under the countdown
    if (cfg.handle && timerA > 0.001) drawSpaced(ctx, cfg.handle, L.cx, L.timerY + 72, '600 24px Rajdhani', 24, 7, hasAccent ? '#c9a25a' : '#9aa0a8', () => ({ a: 0.55 * timerA, dy: 0 }));
    if (cfg.prompt !== false) drawPrompt(ctx, t);
    if (cfg.hook !== false && !(cfg.hook && cfg.hook.wait)) drawHook(ctx, t);
    // end card
    if (endP > 0) {
      const e = t - endStart;
      const p1 = easeOutCubic((e - 0.15) / 0.9);
      const brand = (cfg.brand || '').toUpperCase();
      const fb = fitSpaced(ctx, brand, 900, 'Orbitron', 84, 18, 900);
      const sp = fb.spacing + 42 * (1 - p1) * fb.size / 84;
      drawSpaced(ctx, brand, L.cx, L.brandY, fb.font, fb.size, sp, (hasAccent ? goldGradient : chromeGradient)(ctx, L.brandY, fb.size), () => ({ a: p1, dy: 0 }));
      const p2 = easeOutCubic((e - 0.55) / 0.7);
      drawSpaced(ctx, cfg.handle || '', L.cx, L.handleY, '600 40px Rajdhani', 40, 9, '#c3c8d0', () => ({ a: p2, dy: (1 - p2) * 14 }));
      const p3 = easeOutCubic((e - 0.95) / 0.7);
      const fl = 'FOLLOW FOR MORE';
      ctx.font = '500 24px Orbitron'; const fw = spacedWidth(ctx, fl, 14);
      drawSpaced(ctx, fl, L.cx, L.followY, '500 24px Orbitron', 24, 14, '#e6e9ee', () => ({ a: p3, dy: 0 }));
      ctx.globalAlpha = p3 * 0.85; ctx.fillStyle = hasAccent ? '#c9a25a' : '#9aa0a8';
      ctx.fillRect(L.cx - fw / 2 - 30 - 80 * p3, L.followY - 9, 80 * p3, 2);
      ctx.fillRect(L.cx + fw / 2 + 30, L.followY - 9, 80 * p3, 2);
      ctx.globalAlpha = 1;
    }
    gl.bindTexture(gl.TEXTURE_2D, textTex);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, textCanvas);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
  }

  const draw = () => gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  const bindTex = (unit, tex) => { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, tex); };
  const target = t => { gl.bindFramebuffer(gl.FRAMEBUFFER, t ? t.fb : null); gl.viewport(0, 0, t ? t.w : W, t ? t.h : H); };

  function render(f) {
    f = clamp(f, 0, frames - 1);
    const t = f / fps;
    const bass = A('bass', f), kick = A('kick', f), slow = A('slow', f), energy = A('energy', f);
    const imp = impactAt(t, 0.18);
    const endP = easeInOut((t - endStart) / 1.0);
    const reveal = Math.min(easeOutBack((t - 0.25 - (introD || 0) * 0.45) / 1.1), cfg.loop ? easeInOut((dur - 0.05 - t) / 1.1) : 9);
    // emblem placement (GL coords: y up)
    const ecy = L.cy - 70 * endP;
    const eR = L.R * (0.35 + 0.65 * reveal) * (1 + 0.035 * kick + 0.015 * bass + 0.06 * imp) * (1 + 0.12 * endP);
    const center = [L.cx * S, (1920 - ecy) * S];
    const light = clamp(0.12 + 1.05 * bass + 0.35 * kick + 0.5 * imp, 0, 1.6) * (1 - 0.4 * endP) + 0.35 * endP;

    // 1) background (half res) -> scene
    target(bgT); gl.useProgram(P.bg.p); gl.bindVertexArray(quad); gl.disable(gl.BLEND);
    let u = P.bg.u;
    gl.uniform2f(u.uRes, W, H); gl.uniform2f(u.uCenter, center[0], center[1]); gl.uniform1f(u.uR, eR * S);
    gl.uniform1f(u.uT, t); gl.uniform1f(u.uBass, bass); gl.uniform1f(u.uKick, Math.max(kick, imp)); gl.uniform1f(u.uSlow, slow); gl.uniform1f(u.uEnd, endP); gl.uniform3f(u.uAccent, ...accent);
    gl.uniform1f(u.uTun, cumW[f] * 0.09 * (cfg.tunnel ?? 1)); gl.uniform1f(u.uBH, (cfg.blackhole ?? 1) * 0.9 * (1 - 0.4 * endP) * (introD && t < introD ? 1 + 0.9 * (1 - easeInOut(t / introD)) : 1)); { const bp = bhPos(t); gl.uniform2f(u.uBHC, bp[0] * S, (1920 - bp[1]) * S); gl.uniform1f(u.uBHRad, (cfg.bhR || 105) * S * (1 + 0.02 * bass)); }
    gl.uniform1f(u.uJet, 0.2 + 0.9 * kick + 1.3 * imp);
    { const pp = cfg.planetPos || [880, 600]; const on = cfg.planet ?? 1; gl.uniform3f(u.uPl, (pp[0] + noise1(t * 0.04, 11) * 12) * S, (1920 - pp[1] - noise1(t * 0.04, 4) * 8) * S, on ? (cfg.planetR || 66) * S : 0); }
    { let ar = 0, seed = 0; for (const k of an.kicks) { const a = t - k; if (a < 0) break; if (a < 0.22) { const kv = A('kick', Math.round(k * fps) + 1); const isI = impacts.some(m => Math.abs(m.t - k) < 0.1); const w = isI ? 1.3 : (kv > 0.4 ? 0.5 + kv : 0); if (w > 0) { const v = w * Math.exp(-a / 0.08) * (0.65 + 0.35 * Math.cos(a * 90)); if (v > ar) { ar = v; seed = k * 13.37 % 97; } } } }
      for (const im of impacts) { const a = t - im.t; if (a >= 0 && a < 0.4) { const v = 1.4 * im.w * Math.exp(-a / 0.12); if (v > ar) { ar = v; seed = im.t * 3.1 % 97; } } }
      gl.uniform1f(u.uArc, ar * (cfg.arcs ?? 1) * (1 - endP)); gl.uniform1f(u.uArcSeed, seed); }
    draw();
    target(scene); gl.useProgram(P.copy.p); bindTex(0, bgT.tex); gl.uniform1i(P.copy.u.uTex, 0); draw();

    // 2) dust (behind emblem) + 4) warp streaks (in front)
    const camNow = introCam(camera(t), t, center), camPrev = introCam(camera(t - 1 / fps), t - 1 / fps, center);
    const fillParticles = (front) => {
      let n = 0;
      const put = (x0, y0, x1, y1, w, a) => { if (a < 0.004 || n >= MAXP) return; const o = n * 6; pdata[o] = x0 * S; pdata[o + 1] = (1920 - y0) * S; pdata[o + 2] = x1 * S; pdata[o + 3] = (1920 - y1) * S; pdata[o + 4] = w * S; pdata[o + 5] = a; n++; };
      if (!front) {
        const cd = cumD[f], cdp = cumD[Math.max(0, f - Math.round(fps * 0.05))];
        for (const d of dust) {
          const y = ((d.y + cd * d.fall * 140) % 2020 + 2020) % 2020 - 50;
          const yp = ((d.y + cdp * d.fall * 140) % 2020 + 2020) % 2020 - 50;
          const x = d.x + Math.sin(t * 0.4 * d.tw + d.ph) * d.sway;
          const tw = 0.6 + 0.4 * Math.sin(t * d.tw + d.ph);
          put(x, Math.abs(y - yp) > 200 ? y : yp, x, y, d.w, d.a * tw * (0.6 + 0.6 * energy));
        }
      } else {
        const cw = cumW[f], cwp = cumW[Math.max(0, f - Math.round(fps * 0.067))];
        const ecx = L.cx;
        for (const p of warp) {
          const z = 1 - ((p.z0 + cw * p.s * 0.32) % 1);
          let zp = z + (cw - cwp) * p.s * 0.32 * 1.6; if (zp > 1) zp = 1;
          const proj = zz => 52 / (zz + 0.045);
          const r1 = proj(z) * p.j, r0 = proj(zp) * p.j;
          const cx = Math.cos(p.phi), cy = Math.sin(p.phi) * 1.15;
          const dist = r1;
          const a = smooth(0, 0.3, 1 - z) * smooth(L.R * 1.05, L.R * 1.7, dist) * p.b * (0.25 + 0.75 * energy) * (1 - 0.5 * endP);
          if (a > 0.004) put(ecx + cx * r0, ecy + cy * r0, ecx + cx * r1, ecy + cy * r1, 0.7 + 2.4 * Math.pow(1 - z, 2), p.gold && hasAccent ? a + 10 : a);
        }
        // ember bursts from the ring on drops and kicks
        for (const ev of embers) {
          const age = t - ev.t; if (age < 0 || age > 1.6) continue;
          const er = rng(Math.floor(ev.t * 1000) + 7);
          for (let i = 0; i < ev.n; i++) {
            const phi = er() * Math.PI * 2, v0 = (450 + er() * 1300) * ev.w, life = 0.7 + er() * 0.9, k = 2.4, g = 520;
            const w = 1.0 + er() * 2.0, gold = er() < 0.7 && hasAccent, br = 0.5 + er() * 0.5;
            if (age > life) continue;
            const pos = a => { const m = (1 - Math.exp(-k * a)) / k; return [ecx + Math.cos(phi) * (L.R * 1.05 + v0 * m), ecy + Math.sin(phi) * (L.R * 1.05 + v0 * m) + 0.5 * g * a * a]; };
            const p1 = pos(age), p0 = pos(Math.max(0, age - 0.045));
            const a = Math.pow(1 - age / life, 1.5) * br;
            put(p0[0], p0[1], p1[0], p1[1], w, gold ? a + 10 : a);
          }
        }
      }
      return n;
    };
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
    const drawParticles = (front) => {
      const n = fillParticles(front); if (!n) return;
      gl.useProgram(P.part.p); gl.uniform2f(P.part.u.uRes, W, H); gl.uniform3f(P.part.u.uAccent, ...accent);
      gl.bindVertexArray(pvao); gl.bindBuffer(gl.ARRAY_BUFFER, ib); gl.bufferSubData(gl.ARRAY_BUFFER, 0, pdata, 0, n * 6);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n);
      gl.bindVertexArray(quad);
    };
    drawParticles(false);

    // 3) emblem: ring + disc + chrome logo
    uploadRing(f);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.useProgram(P.emblem.p); gl.bindVertexArray(quad); u = P.emblem.u;
    gl.uniform2f(u.uRes, W, H); gl.uniform2f(u.uCenter, center[0], center[1]); gl.uniform1f(u.uR, eR * S);
    gl.uniform1f(u.uGain, reveal * (1 - 0.65 * endP) * (cfg.ringGain || 1));
    gl.uniform1f(u.uT, t); gl.uniform1f(u.uLight, light); gl.uniform1f(u.uSweep, sweepAt(t));
    gl.uniform1f(u.uFill, cfg.fill ?? 0.3); gl.uniform1f(u.uLogoScale, cfg.logoScale || 0.74);
    const swapP = hasLogo2 ? (cfg.logoSwap ?? 5.0) : 0;
    let mix = 0; if (swapP > 0) { const ph = (t / swapP) % 2; mix = smooth(0.9, 1.0, ph) * (1 - smooth(1.9, 2.0, ph)); if (endP > 0) mix *= 1 - endP; }
    gl.uniform1f(u.uLogoMix, mix); gl.uniform3f(u.uAccent, ...accent);
    gl.uniform1f(u.uBezel, reveal * (0.5 + 0.4 * Math.min(light, 1)) * (1 - 0.3 * endP) * (cfg.bezel ?? 1)); gl.uniform1f(u.uRot, t * 0.6 + cumW[f] * 1.5);
    gl.uniform1f(u.uBars, reveal * (1 - endP) * (cfg.bars ?? 1));
    bandsBuf.set(an.bands[f]); bindTex(3, bandsTex); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 64, 1, gl.RED, gl.FLOAT, bandsBuf); gl.uniform1i(u.uBands, 3);
    bindTex(0, ringTex); gl.uniform1i(u.uRing, 0); bindTex(1, logoTex); gl.uniform1i(u.uLogo, 1); bindTex(2, logo2Tex); gl.uniform1i(u.uLogo2, 2);
    draw();

    gl.blendFunc(gl.ONE, gl.ONE);
    drawParticles(true);

    // 5) typography (moves with the camera because it lives in the scene)
    drawText(t, f);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.useProgram(P.text.p); u = P.text.u; bindTex(0, textTex); gl.uniform1i(u.uTex, 0);
    const vel = [(camNow[2] - camPrev[2]) * 4 * H / W, (camNow[3] - camPrev[3]) * 4 + 0.0012 * (kick + imp)];
    const vl = Math.hypot(vel[0], vel[1]), vmax = 0.0035; if (vl > vmax) { vel[0] *= vmax / vl; vel[1] *= vmax / vl; }
    gl.uniform2f(u.uVel, vel[0], vel[1]); gl.uniform1f(u.uTrail, 0.16 + 0.22 * kick);
    draw();
    gl.disable(gl.BLEND);

    // 6) bloom
    gl.useProgram(P.pre.p); target(mips[0]); bindTex(0, scene.tex); gl.uniform1i(P.pre.u.uTex, 0); gl.uniform2f(P.pre.u.uTexel, 0.5 / W, 0.5 / H); draw();
    gl.useProgram(P.down.p);
    for (let i = 1; i < mips.length; i++) { target(mips[i]); bindTex(0, mips[i - 1].tex); gl.uniform1i(P.down.u.uTex, 0); gl.uniform2f(P.down.u.uTexel, 1 / mips[i - 1].w, 1 / mips[i - 1].h); draw(); }
    gl.useProgram(P.up.p); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
    for (let i = mips.length - 2; i >= 0; i--) { target(mips[i]); bindTex(0, mips[i + 1].tex); gl.uniform1i(P.up.u.uTex, 0); gl.uniform2f(P.up.u.uTexel, 0.5 / mips[i + 1].w, 0.5 / mips[i + 1].h); gl.uniform1f(P.up.u.uW, 1.0); draw(); }
    gl.disable(gl.BLEND);

    // 7) final: camera, motion blur, chromatic aberration, blobs, grade
    target(null); gl.useProgram(P.fin.p); u = P.fin.u;
    bindTex(0, scene.tex); gl.uniform1i(u.uScene, 0); bindTex(1, mips[0].tex); gl.uniform1i(u.uBloom, 1);
    gl.uniform2f(u.uRes, W, H); gl.uniform2f(u.uPivot, center[0] / W, center[1] / H);
    gl.uniform4f(u.uCam, ...camNow); gl.uniform4f(u.uCamPrev, ...camPrev);
    gl.uniform1f(u.uT, t); gl.uniform1f(u.uFrame, f); gl.uniform1f(u.uFlash, imp * 0.9);
    const fade = (introD ? 1 : smooth(0.0, 0.5, t)) * (1 - smooth(dur - 0.6, dur - 0.05, t));
    gl.uniform1f(u.uFade, fade); gl.uniform1f(u.uKick, Math.max(kick, imp));
    gl.uniform1f(u.uBloomAmt, 0.32 + 0.18 * bass + 0.35 * imp); gl.uniform1f(u.uZoomBlur, 0.006 * kick + 0.03 * imp + (introD && t < introD ? 0.06 * Math.sin(Math.PI * clamp(t / introD)) : 0));
    const tint = cfg.tint || [0.92, 0.93, 0.95]; gl.uniform3f(u.uAccent, ...accent); gl.uniform3f(u.uTint, tint[0], tint[1], tint[2]);
    const b1 = new Float32Array(24), b2 = new Float32Array(24);
    blobs.forEach((b, i) => {
      const ph = ((t / b.period + b.ph) % 1);
      const visible = ph < 0.45; const p = ph / 0.45;
      const x = b.side < 0 ? -350 + p * 1780 : 1430 - p * 1780;
      const y = 200 + (b.y0 * (1 - p) + b.y1 * p) * 1520;
      b1.set([x * S, (1920 - y) * S, b.size * S * (1 + 0.15 * energy), b.rot + t * b.spin], i * 4);
      const amp = visible ? b.amp * Math.sin(Math.PI * p) * (0.35 + 0.65 * Math.max(energy, slow)) * (1 - 0.6 * endP) * smooth(0.8, 2.5, t) : 0;
      b2.set([amp, b.seed, b.aspect, 0], i * 4);
    });
    gl.uniform4fv(u.uBlob, b1); gl.uniform4fv(u.uBlob2, b2);
    // shockwaves from the latest kicks / impacts
    const wv = new Float32Array(12); let wi = 0;
    for (let i = an.kicks.length - 1; i >= 0 && wi < 3; i--) {
      const age = t - an.kicks[i]; if (age < 0) continue; if (age > 0.75) break;
      const isImp = impacts.some(m => Math.abs(m.t - an.kicks[i]) < 0.1);
      const str = (isImp ? 1.0 : 0.45 * A('kick', Math.round(an.kicks[i] * fps) + 1)) * Math.pow(1 - age / 0.75, 2);
      wv.set([(eR + age * 1500) * S, str, (40 + age * 70) * S, 0], wi * 4); wi++;
    }
    gl.uniform4fv(u.uWave, wv);
    gl.uniform1f(u.uGlitch, impactAt(t, 0.09) * (cfg.glitch ?? 1));
    gl.uniform1f(u.uFlareAmt, (0.12 * bass + 0.55 * kick + 1.1 * imp) * (1 - 0.5 * endP) * (cfg.flare ?? 1));
    gl.uniform1f(u.uLeak, 0.4 + 0.6 * slow);
    gl.uniform1f(u.uBHF, 0.0); gl.uniform1f(u.uBHR, eR * S); gl.uniform1f(u.uBHBass, bass);
    bindTex(2, mips[3].tex); gl.uniform1i(u.uFlare, 2);
    draw();
    // 8) screen-locked hook overlay
    if (drawHud(t, f)) {
      gl.bindTexture(gl.TEXTURE_2D, hudTex);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, hudCanvas);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.useProgram(P.copy.p); bindTex(0, hudTex); gl.uniform1i(P.copy.u.uTex, 0); draw();
      gl.disable(gl.BLEND);
    }
  }

  return { render, frames, fps, W, H };
}

window.Engine = { create };
})();
