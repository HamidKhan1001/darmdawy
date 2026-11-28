"use client";
import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
// three.js (~heavy) loads only after the page text is painted and the browser is idle.
const Scene = dynamic(() => import("./Scene"), { ssr: false });

export default function SceneLoader() {
  const [on, setOn] = useState(false);
  useEffect(() => {
    if (matchMedia("(prefers-reduced-data: reduce)").matches) return;
    const w = window as Window & { requestIdleCallback?: (cb: () => void, o?: { timeout: number }) => number; cancelIdleCallback?: (id: number) => void };
    if (w.requestIdleCallback) {
      const id = w.requestIdleCallback(() => setOn(true), { timeout: 1500 });
      return () => w.cancelIdleCallback?.(id);
    }
    const id = setTimeout(() => setOn(true), 400);
    return () => clearTimeout(id);
  }, []);
  return <div className="canvas-wrap">{on && <Scene />}</div>;
}
