"use client";
import { Suspense, useEffect } from "react";
import { useSearchParams } from "next/navigation";

function Watch({ name, onValue }: { name: string; onValue: (v: string) => void }) {
  const v = useSearchParams().get(name);
  useEffect(() => {
    if (v) onValue(v);
  }, [v, onValue]);
  return null;
}

/** Calls onValue whenever ?name=… appears or changes, including client-side navigations to the same page. */
export function QueryParam(props: { name: string; onValue: (v: string) => void }) {
  return (
    <Suspense fallback={null}>
      <Watch {...props} />
    </Suspense>
  );
}
