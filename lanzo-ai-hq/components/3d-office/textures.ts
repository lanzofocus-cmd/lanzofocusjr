"use client";
/**
 * Text and glow textures drawn on a 2D canvas at runtime. This avoids loading font files
 * from a CDN (troika/drei <Text> does), so the office works offline and loads fast.
 */
import * as THREE from "three";
import { useEffect, useMemo } from "react";

export type TextLine = { text: string; size: number; color: string; weight?: number; letterSpacing?: number; glow?: string };

export function drawText(canvas: HTMLCanvasElement, lines: TextLine[], opts: { bg?: string; border?: string; align?: CanvasTextAlign; pad?: number } = {}) {
  const ctx = canvas.getContext("2d")!;
  const { width: w, height: h } = canvas;
  ctx.clearRect(0, 0, w, h);
  if (opts.bg) {
    const g = ctx.createLinearGradient(0, 0, 0, h);
    g.addColorStop(0, opts.bg);
    g.addColorStop(1, "rgba(2,6,23,0.55)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);
  }
  if (opts.border) {
    ctx.strokeStyle = opts.border;
    ctx.lineWidth = 4;
    ctx.strokeRect(2, 2, w - 4, h - 4);
  }
  const pad = opts.pad ?? 24;
  const align = opts.align ?? "left";
  ctx.textAlign = align;
  ctx.textBaseline = "top";
  let y = pad;
  for (const l of lines) {
    ctx.font = `${l.weight ?? 600} ${l.size}px Inter, "Segoe UI", system-ui, sans-serif`;
    // letterSpacing is supported in modern browsers' canvas
    (ctx as unknown as { letterSpacing: string }).letterSpacing = `${l.letterSpacing ?? 0}px`;
    ctx.fillStyle = l.color;
    ctx.shadowColor = l.glow ?? "transparent";
    ctx.shadowBlur = l.glow ? 18 : 0;
    const x = align === "center" ? w / 2 : align === "right" ? w - pad : pad;
    const text = fit(ctx, l.text, w - pad * 2);
    ctx.fillText(text, x, y);
    y += l.size * 1.28;
  }
  ctx.shadowBlur = 0;
}

function fit(ctx: CanvasRenderingContext2D, text: string, max: number) {
  if (ctx.measureText(text).width <= max) return text;
  let t = text;
  while (t.length > 1 && ctx.measureText(t + "…").width > max) t = t.slice(0, -1);
  return t + "…";
}

/** A CanvasTexture that redraws whenever `key` changes. */
export function useTextTexture(w: number, h: number, key: string, draw: (c: HTMLCanvasElement) => void) {
  const { canvas, tex } = useMemo(() => {
    const canvas = typeof document !== "undefined" ? document.createElement("canvas") : (null as unknown as HTMLCanvasElement);
    if (canvas) {
      canvas.width = w;
      canvas.height = h;
    }
    const tex = new THREE.CanvasTexture(canvas);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = 4;
    return { canvas, tex };
  }, [w, h]);
  useEffect(() => {
    if (!canvas) return;
    draw(canvas);
    tex.needsUpdate = true;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, canvas, tex]);
  useEffect(() => () => tex.dispose(), [tex]);
  return tex;
}

let blob: THREE.Texture | null = null;
/** Soft radial gradient used as a cheap fake shadow / glow decal. */
export function blobTexture(): THREE.Texture {
  if (blob) return blob;
  const c = document.createElement("canvas");
  c.width = c.height = 128;
  const ctx = c.getContext("2d")!;
  const g = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
  g.addColorStop(0, "rgba(255,255,255,1)");
  g.addColorStop(0.5, "rgba(255,255,255,0.35)");
  g.addColorStop(1, "rgba(255,255,255,0)");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 128, 128);
  blob = new THREE.CanvasTexture(c);
  return blob;
}
