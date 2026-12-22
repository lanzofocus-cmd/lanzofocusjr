"use client";
/**
 * Realistic surfaces for the office, generated on a canvas at runtime (no image downloads):
 * an oak plank floor, a woven carpet and the shared furniture materials. Everything is cached,
 * so every desk and chair shares the same GPU material.
 */
import * as THREE from "three";

function rng(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const cache = new Map<string, THREE.Texture>();
function canvasTexture(key: string, size: number, draw: (ctx: CanvasRenderingContext2D, s: number) => void, color = true) {
  const hit = cache.get(key);
  if (hit) return hit;
  const c = document.createElement("canvas");
  c.width = c.height = size;
  draw(c.getContext("2d")!, size);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 8;
  if (color) t.colorSpace = THREE.SRGBColorSpace;
  cache.set(key, t);
  return t;
}

/** Oak planks: 8 rows of staggered boards per tile, with grain and slight tone variation. */
export function woodFloorTexture() {
  return canvasTexture("wood", 1024, (ctx, s) => {
    const r = rng(7);
    const rows = 8, h = s / rows;
    for (let y = 0; y < rows; y++) {
      let x = -r() * s * 0.5;
      while (x < s) {
        const len = s * (0.35 + r() * 0.4);
        const tone = 0.82 + r() * 0.28;
        const base = [170 * tone, 136 * tone, 102 * tone];
        ctx.fillStyle = `rgb(${base[0]},${base[1]},${base[2]})`;
        ctx.fillRect(x, y * h, len, h);
        // grain
        for (let g = 0; g < 26; g++) {
          const gy = y * h + r() * h;
          ctx.strokeStyle = `rgba(${70 + r() * 40},${42 + r() * 20},${20},${0.06 + r() * 0.12})`;
          ctx.lineWidth = 0.6 + r() * 1.6;
          ctx.beginPath();
          ctx.moveTo(x, gy);
          ctx.bezierCurveTo(x + len * 0.3, gy + (r() - 0.5) * 6, x + len * 0.7, gy + (r() - 0.5) * 6, x + len, gy + (r() - 0.5) * 4);
          ctx.stroke();
        }
        // knots, rarely
        if (r() < 0.25) {
          const kx = x + r() * len, ky = y * h + h * (0.3 + r() * 0.4);
          const k = ctx.createRadialGradient(kx, ky, 0, kx, ky, 7);
          k.addColorStop(0, "rgba(70,40,20,0.55)");
          k.addColorStop(1, "rgba(70,40,20,0)");
          ctx.fillStyle = k;
          ctx.fillRect(kx - 8, ky - 8, 16, 16);
        }
        // board seams
        ctx.fillStyle = "rgba(40,24,12,0.55)";
        ctx.fillRect(x, y * h, 2, h);
        x += len;
      }
      ctx.fillStyle = "rgba(40,24,12,0.6)";
      ctx.fillRect(0, y * h, s, 2);
    }
  });
}

/** Low-pile carpet: fine noise, used tinted by each department's colour. */
export function carpetTexture() {
  return canvasTexture("carpet", 256, (ctx, s) => {
    const r = rng(11);
    ctx.fillStyle = "#bdbdbd";
    ctx.fillRect(0, 0, s, s);
    const img = ctx.getImageData(0, 0, s, s);
    for (let i = 0; i < img.data.length; i += 4) {
      const v = 175 + (r() - 0.5) * 70;
      img.data[i] = img.data[i + 1] = img.data[i + 2] = v;
    }
    ctx.putImageData(img, 0, 0);
  });
}

/** Light brushed concrete for columns and the building core. */
export function plasterTexture() {
  return canvasTexture("plaster", 256, (ctx, s) => {
    const r = rng(3);
    ctx.fillStyle = "#e9e5de";
    ctx.fillRect(0, 0, s, s);
    for (let i = 0; i < 1800; i++) {
      ctx.fillStyle = `rgba(${r() < 0.5 ? "0,0,0" : "255,255,255"},${r() * 0.05})`;
      const w = 1 + r() * 6;
      ctx.fillRect(r() * s, r() * s, w, w);
    }
  });
}

let mats: ReturnType<typeof makeMats> | null = null;
function makeMats() {
  const oak = woodFloorTexture().clone();
  oak.needsUpdate = true;
  oak.repeat.set(0.5, 0.5);
  return {
    deskTop: new THREE.MeshStandardMaterial({ map: oak, color: "#e9d3b6", roughness: 0.55 }),
    frameWhite: new THREE.MeshStandardMaterial({ color: "#e8e8e6", roughness: 0.4, metalness: 0.5 }),
    blackPlastic: new THREE.MeshStandardMaterial({ color: "#1d1f23", roughness: 0.45, metalness: 0.2 }),
    greyPlastic: new THREE.MeshStandardMaterial({ color: "#b9bcc2", roughness: 0.5 }),
    chairFabric: new THREE.MeshStandardMaterial({ color: "#2b2f36", roughness: 0.9 }),
    chrome: new THREE.MeshStandardMaterial({ color: "#c9ccd1", roughness: 0.2, metalness: 1 }),
    ceramic: new THREE.MeshStandardMaterial({ color: "#f2efe9", roughness: 0.3 }),
    leaf: new THREE.MeshStandardMaterial({ color: "#3f7a3a", roughness: 0.75 }),
    leafDark: new THREE.MeshStandardMaterial({ color: "#2e5e2c", roughness: 0.8 }),
    soil: new THREE.MeshStandardMaterial({ color: "#3b2a1e", roughness: 1 }),
    walnut: new THREE.MeshStandardMaterial({ map: oak, color: "#8a5f40", roughness: 0.5 }),
    leather: new THREE.MeshStandardMaterial({ color: "#6b4a35", roughness: 0.6 }),
    sofa: new THREE.MeshStandardMaterial({ color: "#5d6b78", roughness: 0.95 }),
    plaster: new THREE.MeshStandardMaterial({ map: plasterTexture(), roughness: 0.85 }),
    steel: new THREE.MeshStandardMaterial({ color: "#9aa0a6", roughness: 0.3, metalness: 0.9 }),
    mullion: new THREE.MeshStandardMaterial({ color: "#2a2d31", roughness: 0.5, metalness: 0.6 }),
  };
}
/** Shared furniture materials (created once in the browser). */
export function furniture() {
  return (mats ??= makeMats());
}
