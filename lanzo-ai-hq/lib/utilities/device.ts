"use client";
/** Device capability detection for the 3D office (desktop stays the full-featured experience). */
import type { CompanySettings } from "@/lib/database/schema";

export type DeviceClass = "phone" | "tablet" | "desktop";
export type Quality = CompanySettings["graphics_quality"];
export type GraphicsChoice = "auto" | Quality;

const GRAPHICS_KEY = "hq.graphics"; // per-device override; the company-wide setting stays the default

export function deviceClass(): DeviceClass {
  if (typeof window === "undefined") return "desktop";
  const ua = navigator.userAgent;
  const coarse = window.matchMedia("(pointer: coarse)").matches;
  const short = Math.min(window.screen.width, window.screen.height);
  if (/iPhone|iPod/.test(ua) || (/Android/.test(ua) && /Mobile/.test(ua))) return "phone";
  if (/iPad/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1) || /Android/.test(ua)) return "tablet";
  if (coarse && short < 600) return "phone";
  if (coarse && short < 1100) return "tablet";
  return "desktop";
}

export function hasWebGL(): boolean {
  try {
    const c = document.createElement("canvas");
    return !!(c.getContext("webgl2") || c.getContext("webgl"));
  } catch {
    return false;
  }
}

/**
 * Few cores, little memory or the data-saver preference. Desktops are judged on memory and data
 * saver only: Safari under-reports CPU cores, which wrongly capped Macs to medium quality.
 */
export function lowPower(): boolean {
  const nav = navigator as Navigator & { deviceMemory?: number; connection?: { saveData?: boolean } };
  const desktop = deviceClass() === "desktop";
  return (
    (!desktop && (nav.hardwareConcurrency ?? 8) <= 4) ||
    (nav.deviceMemory ?? 8) <= 3 ||
    nav.connection?.saveData === true ||
    (!desktop && window.matchMedia("(prefers-reduced-motion: reduce)").matches)
  );
}

export function graphicsChoice(): GraphicsChoice {
  const v = typeof localStorage !== "undefined" ? localStorage.getItem(GRAPHICS_KEY) : null;
  return v === "high" || v === "medium" || v === "low" ? v : "auto";
}

export function setGraphicsChoice(v: GraphicsChoice) {
  if (v === "auto") localStorage.removeItem(GRAPHICS_KEY);
  else localStorage.setItem(GRAPHICS_KEY, v);
}

const RANK: Record<Quality, number> = { low: 0, medium: 1, high: 2 };
const BY_RANK: Quality[] = ["low", "medium", "high"];

/** Effective quality: a per-device choice wins; otherwise the company setting, capped by what the device can handle. */
export function effectiveQuality(company: Quality, choice: GraphicsChoice = graphicsChoice(), cls: DeviceClass = deviceClass(), weak = lowPower()): Quality {
  if (choice !== "auto") return choice;
  let cap = cls === "phone" ? 0 : cls === "tablet" ? 1 : 2;
  if (weak) cap = Math.max(0, cap - 1);
  return BY_RANK[Math.min(RANK[company], cap)];
}
