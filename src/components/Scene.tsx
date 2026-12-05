"use client";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { Environment, Lightformer, Sparkles, useGLTF } from "@react-three/drei";
import { Suspense, useEffect, useMemo, useRef } from "react";
import * as THREE from "three";

const FOV = 40, CAM_Z = 7;
const unitsPerPx = (H: number) => (2 * CAM_Z * Math.tan(THREE.MathUtils.degToRad(FOV / 2))) / H;
const v = (pts: number[][]) => pts.map(([x, y]) => new THREE.Vector2(x, y));

/* ---------- shared geometry / textures (created once) ---------- */
const glassProfile = v([[0, 0], [0.6, 0], [0.66, 0.05], [0.66, 1.65], [0.6, 1.72], [0.3, 1.76], [0.22, 1.82], [0.22, 1.95], [0, 1.95]]);
const liquidProfile = v([[0, 0.1], [0.56, 0.1], [0.56, 1.5], [0, 1.5]]);
const capProfile = v([[0.28, 0], [0.34, 0.05], [0.3, 0.12], [0.22, 0.18], [0.3, 0.27], [0.36, 0.38], [0.3, 0.52], [0.18, 0.62], [0.08, 0.7], [0.05, 0.78], [0.08, 0.82], [0.05, 0.88], [0, 0.9]]);
const jarProfile = v([[0, 0], [0.74, 0], [0.78, 0.05], [0.78, 0.95], [0.72, 1], [0, 1]]);
const dishProfile = v([[0, 0], [0.3, 0], [0.55, 0.16], [0.6, 0.2], [0.55, 0.2], [0.3, 0.06], [0, 0.06]]);

function useRibTexture() {
  return useMemo(() => {
    const c = document.createElement("canvas");
    c.width = 512; c.height = 4;
    const g = c.getContext("2d")!;
    for (let x = 0; x < 512; x++) {
      const val = 128 + 127 * Math.sin((x / 512) * Math.PI * 2 * 28);
      g.fillStyle = `rgb(${val},${val},${val})`;
      g.fillRect(x, 0, 1, 4);
    }
    const t = new THREE.CanvasTexture(c);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    return t;
  }, []);
}
function useSmokeTexture() {
  return useMemo(() => {
    const c = document.createElement("canvas");
    c.width = c.height = 128;
    const g = c.getContext("2d")!;
    const grd = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    grd.addColorStop(0, "rgba(255,244,228,.55)");
    grd.addColorStop(0.5, "rgba(255,236,210,.18)");
    grd.addColorStop(1, "rgba(255,236,210,0)");
    g.fillStyle = grd; g.fillRect(0, 0, 128, 128);
    return new THREE.CanvasTexture(c);
  }, []);
}

const Stone = ({ pos, size }: { pos: [number, number, number]; size: [number, number, number] }) => (
  <mesh position={pos}><boxGeometry args={size} /><meshStandardMaterial color="#33423a" roughness={0.97} /></mesh>
);

/* ---------- Scene 1: perfume bottles (real Blender models, see /blender) ---------- */
const BOTTLES = { square: "/models/bottle_square.glb", round: "/models/bottle_round.glb" } as const;
const TREE = "/models/luban_tree.glb";
useGLTF.preload(BOTTLES.square); useGLTF.preload(BOTTLES.round);

/** Tune the exported PBR materials for the realtime canvas (cheap glass: blended shell, no transmission pass). */
function useTuned(url: string, liquid?: string) {
  const { scene } = useGLTF(url);
  return useMemo(() => {
    const root = scene.clone(true);
    root.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      const mat = (m.material as THREE.MeshStandardMaterial).clone();
      m.material = mat;
      if (mat.name === "Glass") {
        Object.assign(mat, { transparent: true, depthWrite: false, opacity: 0.22, envMapIntensity: 1.6 });
        m.renderOrder = 3;
      } else if (mat.name.startsWith("Liquid")) {
        mat.transparent = false; mat.opacity = 1;
        if (liquid) mat.color.set(liquid);
        mat.emissive = mat.color.clone().multiplyScalar(0.6); mat.emissiveIntensity = 0.8;
        m.renderOrder = 1;
      } else if (mat.metalness > 0.5) {
        mat.envMapIntensity = 1.9;
      } else if (mat.name === "DipTube") {
        m.renderOrder = 2;
      }
    });
    return root;
  }, [scene, liquid]);
}
function Bottle({ kind = "square", liquid, position = [0, 0, 0], scale = 1, rot = 0 }: { kind?: keyof typeof BOTTLES; liquid?: string; position?: [number, number, number]; scale?: number; rot?: number }) {
  const model = useTuned(BOTTLES[kind], liquid);
  return (
    <group position={position} scale={scale} rotation={[0, rot, 0]}>
      <group position={[0, -1.4, 0]} scale={1.15}><primitive object={model} /></group>
    </group>
  );
}
function LubanTree() {
  const tree = useTuned(TREE);
  // Blender model: ~3.4 x 3.8 (w x d), y from -0.36 to 3.66 -> centre it on the stage origin.
  return <group position={[-0.2, -1.65, 0]}><primitive object={tree} /></group>;
}
function Pair() {
  return (
    <group position={[-0.62, 0.45, 0]}>
      <Stone pos={[0, -1.675, 0]} size={[1.7, 0.55, 1.5]} />
      <Suspense fallback={null}><Bottle kind="square" /></Suspense>
      <Stone pos={[1.5, -2.1, -0.9]} size={[1.2, 0.5, 1.1]} />
      <Suspense fallback={null}><Bottle kind="round" position={[1.5, -0.9, -0.9]} scale={0.7} rot={-0.45} /></Suspense>
    </group>
  );
}

/* ---------- Scene 2: bukhoor jar, frankincense and rising smoke ---------- */
function Smoke() {
  const tex = useSmokeTexture();
  const group = useRef<THREE.Group>(null!);
  const N = 12;
  useFrame(({ clock }) => {
    const t = clock.elapsedTime;
    group.current.children.forEach((s, i) => {
      const life = ((t * 0.1 + i / N) % 1);
      const sway = Math.sin(t * 0.7 + i * 1.7) * (0.12 + life * 0.35);
      s.position.set(sway, life * 3.0, Math.cos(t * 0.5 + i) * 0.1);
      s.scale.setScalar(0.35 + life * 1.5);
      (s as THREE.Sprite).material.opacity = Math.sin(life * Math.PI) * 0.55;
    });
  });
  return (
    <group ref={group} position={[0.95, -0.8, 0.1]}>
      {Array.from({ length: N }).map((_, i) => (
        <sprite key={i}><spriteMaterial map={tex} transparent depthWrite={false} opacity={0} /></sprite>
      ))}
    </group>
  );
}
function Bukhoor() {
  const chunks = useMemo(() => [[-0.3, 0.1, 0.5], [0.2, 0.05, 0.62], [-0.05, 0.06, 0.75], [0.35, 0.04, 0.45]] as const, []);
  return (
    <group position={[0, 0, 0]}>
      <Stone pos={[0, -1.35, 0]} size={[3.4, 0.5, 1.8]} />
      {/* jar */}
      <group position={[-0.8, -1.1, -0.1]}>
        <mesh><latheGeometry args={[jarProfile, 40]} /><meshStandardMaterial color="#2a1c14" roughness={0.3} metalness={0.2} envMapIntensity={1.2} /></mesh>
        <mesh position={[0, 1.15, 0]}><cylinderGeometry args={[0.8, 0.8, 0.32, 40]} /><meshStandardMaterial color="#c9a27a" metalness={1} roughness={0.22} envMapIntensity={1.8} /></mesh>
        <mesh position={[0, 1.33, 0]}><cylinderGeometry args={[0.5, 0.8, 0.06, 40]} /><meshStandardMaterial color="#d8b98d" metalness={1} roughness={0.25} /></mesh>
        <mesh position={[0, 0.5, 0.79]} rotation={[Math.PI / 2, 0, 0]}><torusGeometry args={[0.2, 0.02, 8, 32]} /><meshStandardMaterial color="#c9a27a" metalness={1} roughness={0.3} /></mesh>
      </group>
      {/* gold dish with coal and frankincense */}
      <group position={[0.95, -1.1, 0.1]}>
        <mesh><latheGeometry args={[dishProfile, 32]} /><meshStandardMaterial color="#c9a27a" metalness={1} roughness={0.25} side={THREE.DoubleSide} envMapIntensity={1.6} /></mesh>
        <mesh position={[0, 0.14, 0]}><sphereGeometry args={[0.2, 16, 12]} /><meshStandardMaterial color="#3a0f06" emissive="#ff5a1f" emissiveIntensity={1.6} roughness={0.8} /></mesh>
        <pointLight position={[0, 0.5, 0.2]} intensity={3} distance={3} color="#ff8a3d" />
      </group>
      {chunks.map(([x, y, z], i) => (
        <mesh key={i} position={[x + 0.4, -1.08 + y, z - 0.2]} rotation={[i, i * 2, 0]} scale={0.1 + (i % 2) * 0.04}>
          <dodecahedronGeometry args={[1, 0]} /><meshStandardMaterial color="#efe2c4" roughness={0.6} />
        </mesh>
      ))}
      <Smoke />
    </group>
  );
}

/* ---------- Pin a 3D object to a DOM element so it scrolls exactly with the page ---------- */
function Anchored({ name, base, size, children }: { name: string; base: number; size: [number, number]; children: React.ReactNode }) {
  const g = useRef<THREE.Group>(null!);
  useFrame((state, dt) => {
    const el = document.querySelector(`[data-stage="${name}"]`);
    const grp = g.current;
    if (!el) { grp.visible = false; return; }
    const r = el.getBoundingClientRect();
    const { width: W, height: H } = state.size;
    if (r.bottom < -150 || r.top > H + 150) { grp.visible = false; return; }
    grp.visible = true;
    const u = unitsPerPx(H);
    const off = r.top + r.height / 2 - H / 2;
    grp.position.set((r.left + r.width / 2 - W / 2) * u, -off * u, 0);
    grp.scale.setScalar(Math.min((r.height * u) / size[1], (r.width * u) / size[0]) * 0.95);
    const k = 1 - Math.exp(-dt * 4);
    grp.rotation.y += (base - (off / H) * 0.6 + state.pointer.x * 0.12 - grp.rotation.y) * k;
    grp.rotation.x += (-state.pointer.y * 0.05 - grp.rotation.x) * k;
  });
  return <group ref={g}>{children}</group>;
}

/* Render only while a 3D stage is on screen: no GPU work the rest of the time. */
function PauseOffscreen() {
  const setFrameloop = useThree((s) => s.setFrameloop);
  useEffect(() => {
    let last = "";
    const check = () => {
      const on = [...document.querySelectorAll("[data-stage]")].some((el) => {
        const r = el.getBoundingClientRect();
        return r.bottom > -150 && r.top < innerHeight + 150;
      });
      const mode = on ? "always" : "never";
      if (mode !== last) { last = mode; setFrameloop(mode); }
    };
    check();
    addEventListener("scroll", check, { passive: true });
    addEventListener("resize", check);
    const id = setInterval(check, 500);
    return () => { removeEventListener("scroll", check); removeEventListener("resize", check); clearInterval(id); };
  }, [setFrameloop]);
  return null;
}

export default function Scene() {
  return (
    <Canvas camera={{ position: [0, 0, CAM_Z], fov: FOV }} dpr={[1, 1.5]} gl={{ antialias: true, alpha: true, powerPreference: "high-performance" }}>
      <PauseOffscreen />
      <ambientLight intensity={0.3} />
      <directionalLight position={[4, 6, 4]} intensity={2.4} color="#ffe2b8" />
      <pointLight position={[-5, -1, 3]} intensity={30} color="#c9a27a" />
      <pointLight position={[4, -3, -2]} intensity={18} color="#9fd8b4" />
      <Anchored name="hero" base={0.4} size={[3.1, 3.9]}><Pair /></Anchored>
      <Anchored name="story" base={0.3} size={[3.8, 4.1]}><Suspense fallback={null}><LubanTree /></Suspense></Anchored>
      <Anchored name="contact" base={-0.15} size={[3.5, 3.6]}><Bukhoor /></Anchored>
      <Sparkles count={30} scale={[14, 10, 6]} size={1.6} speed={0.12} color="#ecd2a8" opacity={0.3} noise={0.4} />
      {/* reflections are rendered once (frames=1) and never again */}
      <Environment resolution={128} frames={1}>
        <Lightformer form="rect" intensity={4} color="#ffe2b8" position={[0, 5, -6]} scale={[14, 4, 1]} />
        <Lightformer form="rect" intensity={3} color="#ffffff" position={[-6, 1, 2]} rotation-y={Math.PI / 2} scale={[8, 6, 1]} />
        <Lightformer form="rect" intensity={2.5} color="#c9a27a" position={[6, 0, 3]} rotation-y={-Math.PI / 2} scale={[8, 6, 1]} />
        <Lightformer form="ring" intensity={3} color="#9fd8b4" position={[0, -4, 4]} scale={6} />
      </Environment>
    </Canvas>
  );
}
