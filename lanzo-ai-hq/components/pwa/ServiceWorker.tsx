"use client";
import { useEffect } from "react";
import { useHQ } from "@/lib/database/client";

/** Registers /sw.js in production (or in dev with NEXT_PUBLIC_ENABLE_SW_IN_DEV=1) and refreshes data when a push arrives. */
export function ServiceWorker() {
  useEffect(() => {
    if (!("serviceWorker" in navigator)) return;
    const enabled = process.env.NODE_ENV === "production" || process.env.NEXT_PUBLIC_ENABLE_SW_IN_DEV === "1";
    if (enabled) navigator.serviceWorker.register("/sw.js", { scope: "/", updateViaCache: "none" }).catch((e) => console.warn("[sw] registration failed", e));
    const onMsg = (e: MessageEvent) => {
      if (e.data?.type === "hq-push") useHQ.getState().refresh();
    };
    navigator.serviceWorker.addEventListener("message", onMsg);
    return () => navigator.serviceWorker.removeEventListener("message", onMsg);
  }, []);
  return null;
}
