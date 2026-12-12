"use client";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { deviceClass } from "@/lib/utilities/device";

/** Phones open on the compact Monitor; tablets and desktops on the full dashboard. */
export default function Home() {
  const router = useRouter();
  useEffect(() => {
    router.replace(deviceClass() === "phone" ? "/monitor" : "/dashboard");
  }, [router]);
  return <div className="grid min-h-[50vh] place-items-center text-xs uppercase tracking-[0.3em] text-cyan-200/60">Opening headquarters…</div>;
}
