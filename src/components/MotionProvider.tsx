"use client";
import { LazyMotion } from "framer-motion";
import type { ReactNode } from "react";
// Animation features are fetched as a separate async chunk, off the critical path.
const features = () => import("framer-motion").then((m) => m.domMax);
export default function MotionProvider({ children }: { children: ReactNode }) {
  return <LazyMotion features={features} strict>{children}</LazyMotion>;
}
