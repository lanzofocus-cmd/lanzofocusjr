/**
 * Generates the LANZO AI HQ app icons and iOS splash screens from the SVG designs below.
 * Run: node scripts/pwa-assets.mjs   (uses Playwright's Chromium; output in public/icons, public/splash)
 * Also writes lib/pwa/splash.json, which app/layout.tsx uses for the apple-touch-startup-image tags.
 */
import { createRequire } from "node:module";
import { writeFileSync, mkdirSync } from "node:fs";
const { chromium } = createRequire(import.meta.url)("playwright");

/** The mark: a glowing hexagonal core with an "L" monogram and orbit ring. `pad` shrinks it into the maskable safe zone. */
const mark = (size, { pad = 0, bg = true, radius = 0 } = {}) => {
  const s = 512;
  const k = 1 - pad;
  return `
<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 ${s} ${s}">
  <defs>
    <radialGradient id="bg" cx="50%" cy="38%" r="75%">
      <stop offset="0" stop-color="#0c2a4a"/><stop offset="0.55" stop-color="#071226"/><stop offset="1" stop-color="#03060d"/>
    </radialGradient>
    <linearGradient id="core" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#67e8f9"/><stop offset="0.5" stop-color="#22d3ee"/><stop offset="1" stop-color="#2563eb"/>
    </linearGradient>
    <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="10" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M32 0H0V32" fill="none" stroke="#22d3ee" stroke-opacity="0.07" stroke-width="1"/>
    </pattern>
  </defs>
  ${bg ? `<rect width="${s}" height="${s}" rx="${radius}" fill="url(#bg)"/><rect width="${s}" height="${s}" rx="${radius}" fill="url(#grid)"/>` : ""}
  <g transform="translate(256 256) scale(${k}) translate(-256 -256)">
    <ellipse cx="256" cy="262" rx="196" ry="70" fill="none" stroke="#38bdf8" stroke-opacity="0.45" stroke-width="5" transform="rotate(-18 256 262)"/>
    <polygon points="256,72 415,164 415,348 256,440 97,348 97,164" fill="#061224" stroke="url(#core)" stroke-width="14" filter="url(#glow)"/>
    <polygon points="256,112 380,184 380,328 256,400 132,328 132,184" fill="none" stroke="#22d3ee" stroke-opacity="0.25" stroke-width="3"/>
    <path d="M206 168 V328 H318" fill="none" stroke="url(#core)" stroke-width="40" stroke-linecap="round" stroke-linejoin="round" filter="url(#glow)"/>
    <circle cx="352" cy="190" r="13" fill="#a5f3fc" filter="url(#glow)"/>
  </g>
</svg>`;
};

const splash = (w, h) => {
  const m = Math.round(Math.min(w, h) * 0.26);
  return `<!doctype html><html><body style="margin:0;width:${w}px;height:${h}px;background:radial-gradient(ellipse at 50% 42%, #0b2340 0%, #050b18 45%, #03060d 80%);display:flex;flex-direction:column;align-items:center;justify-content:center;font-family:Inter,'Segoe UI',system-ui,sans-serif;overflow:hidden">
  <div style="width:${m}px;height:${m}px">${mark(m, { bg: false })}</div>
  <div style="margin-top:${Math.round(m * 0.16)}px;color:#ecfeff;font-weight:800;letter-spacing:${Math.round(m * 0.06)}px;font-size:${Math.round(m * 0.17)}px;text-shadow:0 0 ${Math.round(m * 0.08)}px #22d3ee">LANZO</div>
  <div style="margin-top:${Math.round(m * 0.03)}px;color:#67e8f9;opacity:.75;font-weight:600;letter-spacing:${Math.round(m * 0.045)}px;font-size:${Math.round(m * 0.065)}px">AI HEADQUARTERS</div>
</body></html>`;
};

// CSS width x height, device pixel ratio. Portrait for iPhones; both orientations for iPads.
const IPHONES = [[375, 667, 2], [414, 736, 3], [375, 812, 3], [414, 896, 2], [414, 896, 3], [390, 844, 3], [428, 926, 3], [393, 852, 3], [430, 932, 3], [402, 874, 3], [440, 956, 3], [360, 780, 3]];
const IPADS = [[744, 1133, 2], [768, 1024, 2], [810, 1080, 2], [820, 1180, 2], [834, 1112, 2], [834, 1194, 2], [834, 1210, 2], [1024, 1366, 2], [1032, 1376, 2]];

const browser = await chromium.launch();
const page = await browser.newPage();
const shot = async (html, w, h, path, type = "png") => {
  const svg = html.trimStart().startsWith("<svg");
  await page.setViewportSize({ width: w, height: h });
  await page.setContent(svg ? `<html><body style="margin:0;background:transparent;line-height:0">${html.trim()}</body></html>` : html);
  await page.screenshot({ path, type, omitBackground: svg, ...(type === "jpeg" ? { quality: 88 } : {}) });
};

mkdirSync("public/icons", { recursive: true });
mkdirSync("public/splash", { recursive: true });
writeFileSync("public/icons/icon.svg", mark(512, { radius: 112 }));
for (const [name, size, opts] of [
  ["icon-192.png", 192, { radius: 0 }],
  ["icon-512.png", 512, { radius: 0 }],
  ["icon-maskable-512.png", 512, { pad: 0.22 }],
  ["icon-maskable-192.png", 192, { pad: 0.22 }],
  ["apple-touch-icon.png", 180, {}],
  ["favicon-32.png", 32, { radius: 96 }],
  ["badge-96.png", 96, { bg: false }],
]) await shot(mark(size, opts), size, size, `public/icons/${name}`);

const entries = [];
const add = async (w, h, dpr, orientation) => {
  const [pw, ph] = [w * dpr, h * dpr];
  const file = `/splash/launch-${pw}x${ph}.jpg`;
  await shot(splash(pw, ph), pw, ph, `public${file}`, "jpeg");
  const dw = orientation === "portrait" ? w : h;
  const dh = orientation === "portrait" ? h : w;
  entries.push({ url: file, media: `(device-width: ${Math.min(dw, dh)}px) and (device-height: ${Math.max(dw, dh)}px) and (-webkit-device-pixel-ratio: ${dpr}) and (orientation: ${orientation})` });
};
for (const [w, h, d] of IPHONES) await add(w, h, d, "portrait");
for (const [w, h, d] of IPADS) {
  await add(w, h, d, "portrait");
  await add(h, w, d, "landscape");
}
mkdirSync("lib/pwa", { recursive: true });
writeFileSync("lib/pwa/splash.json", JSON.stringify(entries, null, 1));
await browser.close();
console.log(`icons + ${entries.length} splash screens written`);
