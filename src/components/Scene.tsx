"use client";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { ContactShadows, Environment, RoundedBox, Sparkles, useGLTF } from "@react-three/drei";
import { Suspense, useEffect, useMemo, useRef } from "react";
import * as THREE from "three";

const FOV = 40, CAM_Z = 7;
const unitsPerPx = (H: number) => (2 * CAM_Z * Math.tan(THREE.MathUtils.degToRad(FOV / 2))) / H;
const v = (pts: number[][]) => pts.map(([x, y]) => new THREE.Vector2(x, y));

/* ---------- shared geometry / textures (created once) ---------- */
const jarProfile = v([[0, 0], [0.74, 0], [0.78, 0.05], [0.78, 0.95], [0.72, 1], [0, 1]]);
const dishProfile = v([[0, 0], [0.3, 0], [0.55, 0.16], [0.6, 0.2], [0.55, 0.2], [0.3, 0.06], [0, 0.06]]);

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

/* ---------- shared animation clock (wind etc.) ---------- */
const wind = { uTime: { value: 0 } };
const DRACO = "/draco/";
const MODELS = { arch: "/models/bottle_arch.glb", fluted: "/models/bottle_fluted.glb", tree: "/models/luban_tree.glb" } as const;
Object.values(MODELS).forEach((u) => useGLTF.preload(u, DRACO));

/** Vertex wind: slow trunk/limb sway with gusts + fast leaf flutter, all driven by one uniform. */
function addWind(mat: THREE.Material, kind: "tree" | "leaf" | "grass") {
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = wind.uTime;
    sh.vertexShader = sh.vertexShader
      .replace("#include <common>", "#include <common>\nuniform float uTime;")
      .replace("#include <begin_vertex>", `#include <begin_vertex>
        float hh = smoothstep(0.8, 3.6, position.y);
        float ph = position.x * 1.7 + position.z * 1.3;
        float g = 0.6 + 0.4 * sin(uTime * 0.4) + 0.55 * pow(max(0.0, sin(uTime * 0.23 + 1.0)), 3.0);
        vec2 sw = vec2(sin(uTime * 1.15 + ph), cos(uTime * 0.93 + ph * 1.2)) * 0.05 * g * hh;
        sw += vec2(sin(uTime * 2.3 + ph * 2.1), cos(uTime * 2.0 + ph * 1.7)) * 0.013 * g * hh;
        ${kind === "grass" ? "float gh = clamp((position.y - 0.08) / 0.25, 0.0, 1.0); transformed.x += sin(uTime * 1.9 + position.x * 9.0) * 0.022 * g * gh; transformed.z += cos(uTime * 1.6 + position.z * 9.0) * 0.016 * g * gh;" : `transformed.x += sw.x; transformed.z += sw.y; transformed.y -= (abs(sw.x) + abs(sw.y)) * 0.25;`}
        ${kind === "leaf" ? "float fl = smoothstep(0.5, 2.0, position.y); transformed += vec3(sin(uTime * 6.0 + position.x * 40.0 + position.z * 31.0), sin(uTime * 5.3 + position.y * 37.0), cos(uTime * 6.7 + position.z * 43.0)) * 0.0065 * g * fl;" : ""}
      `);
  };
  mat.customProgramCacheKey = () => "wind-" + kind;
}

/** Load a Blender GLB and tune the exported PBR materials for the realtime canvas. */
function useModel(url: string, liquid?: string) {
  const { scene } = useGLTF(url, DRACO);
  const env = useThree((s) => s.scene.environment);   // envMapIntensity only works when envMap is set on the material itself
  return useMemo(() => {
    const root = scene.clone(true);
    root.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      const mat = (m.material as THREE.MeshPhysicalMaterial).clone();
      m.material = mat;
      const n = mat.name;
      if (env) mat.envMap = env;
      if (n.startsWith("Glass")) {
        Object.assign(mat, { transmission: 1, thickness: 1.1, ior: 1.52, roughness: 0.02, metalness: 0, envMapIntensity: 1.5, dispersion: 0.25, attenuationColor: new THREE.Color("#dff3e6"), attenuationDistance: 3 });
        mat.transparent = false;
      } else if (n.startsWith("Liquid")) {
        if (liquid) mat.color.set(liquid);
        mat.emissive = mat.color.clone().multiplyScalar(0.28); mat.emissiveIntensity = 1;
        mat.envMapIntensity = 1.1;
      } else if (mat.metalness > 0.5) {
        mat.envMapIntensity = 1.35;
      } else if (n === "Leaf") {
        mat.side = THREE.DoubleSide;
        mat.emissive = new THREE.Color("#143d1a"); mat.emissiveIntensity = 0.35; mat.envMapIntensity = 0.7;
        addWind(mat, "leaf");
      } else if (n === "Bark" || n === "Peel" || n === "ResinTears") {
        mat.envMapIntensity = n === "ResinTears" ? 1.6 : 0.35;
        if (n !== "ResinTears") mat.color.setScalar(0.5);
        addWind(mat, "tree");
      } else if (n === "Grass") {
        mat.side = THREE.DoubleSide; addWind(mat, "grass");
      } else if (n === "Rock") {
        mat.envMapIntensity = 0.45; mat.color.setScalar(0.75);
      } else if (n === "Soil") {
        // ground fades to nothing at its rim (vertex alpha) so the tree sits in the dark scene, not on a floating disc
        mat.envMapIntensity = 0.4; mat.color.setScalar(0.8);
        mat.transparent = true; mat.depthWrite = false; m.renderOrder = -1;
      }
    });
    return root;
  }, [scene, liquid, env]);
}

/** Slow turntable + gentle float, so the glass and metal catch moving light. */
function Spin({ speed = 0.28, bob = 0.04, phase = 0, children }: { speed?: number; bob?: number; phase?: number; children: React.ReactNode }) {
  const g = useRef<THREE.Group>(null!);
  useFrame(({ clock }, dt) => {
    const t = clock.elapsedTime + phase;
    g.current.rotation.y += dt * speed;
    g.current.position.y = Math.sin(t * 0.9) * bob;
    g.current.rotation.z = Math.sin(t * 0.6) * 0.012;
  });
  return <group ref={g}>{children}</group>;
}

function Bottle({ kind, liquid, x = 0, base = -1.4, scale = 1, speed, phase }: { kind: "arch" | "fluted"; liquid?: string; x?: number; base?: number; scale?: number; speed?: number; phase?: number }) {
  const model = useModel(MODELS[kind], liquid);
  return (
    <group position={[x, base, 0]} scale={scale}>
      <Spin speed={speed} phase={phase}><primitive object={model} /></Spin>
    </group>
  );
}

/** Polished dark-green stone display block. */
function Plinth({ pos, size }: { pos: [number, number, number]; size: [number, number, number] }) {
  return (
    <RoundedBox args={size} radius={0.05} smoothness={4} position={pos}>
      <meshPhysicalMaterial color="#0d2a1b" roughness={0.22} metalness={0.15} clearcoat={1} clearcoatRoughness={0.1} envMapIntensity={1.2} />
    </RoundedBox>
  );
}

function Pair() {
  return (
    <group position={[-0.45, 0.45, 0]}>
      <Plinth pos={[0, -1.675, 0]} size={[2.0, 0.55, 1.6]} />
      <Suspense fallback={null}><Bottle kind="arch" speed={0.3} /></Suspense>
      <Plinth pos={[1.65, -2.1, -0.9]} size={[1.4, 0.5, 1.2]} />
      <Suspense fallback={null}><Bottle kind="fluted" x={1.65} base={-1.85} scale={0.8} speed={-0.35} phase={2} /></Suspense>
      <ContactShadows position={[0, -1.395, 0]} opacity={0.55} scale={5} blur={2.2} far={1.6} resolution={256} />
    </group>
  );
}

/* ---------- Scene 2: the frankincense tree ---------- */
const LEAF_N = 22;
function FallingLeaves() {
  const mesh = useRef<THREE.InstancedMesh>(null!);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  const seeds = useMemo(() => Array.from({ length: LEAF_N }, (_, i) => ({ x: (Math.sin(i * 12.9) * 1.3), z: Math.cos(i * 7.7) * 1.1, ph: i * 1.37, sp: 0.07 + (i % 5) * 0.018, off: i / LEAF_N })), []);
  useFrame(({ clock }) => {
    const t = clock.elapsedTime;
    seeds.forEach((s, i) => {
      const life = (t * s.sp + s.off) % 1;
      const y = 3.2 - life * 3.1;
      dummy.position.set(s.x + Math.sin(t * 0.8 + s.ph) * 0.5 + life * 0.6, y, s.z + Math.cos(t * 0.6 + s.ph) * 0.4);
      dummy.rotation.set(t * 1.3 + s.ph, t * 0.9 + s.ph * 2, Math.sin(t * 2 + s.ph) * 1.2);
      dummy.scale.setScalar(Math.min(1, life * 8) * Math.min(1, (1 - life) * 8));
      dummy.updateMatrix();
      mesh.current.setMatrixAt(i, dummy.matrix);
    });
    mesh.current.instanceMatrix.needsUpdate = true;
  });
  return (
    <instancedMesh ref={mesh} args={[undefined, undefined, LEAF_N]} frustumCulled={false}>
      <planeGeometry args={[0.1, 0.045]} />
      <meshStandardMaterial color="#4f8a35" roughness={0.6} side={THREE.DoubleSide} emissive="#123512" emissiveIntensity={0.4} />
    </instancedMesh>
  );
}

function LubanTree() {
  const tree = useModel(MODELS.tree);
  const fit = useMemo(() => {
    const box = new THREE.Box3().setFromObject(tree);
    const size = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3());
    const k = Math.min(3.7 / Math.max(size.x, size.z), 4.0 / size.y);
    return { k, off: new THREE.Vector3(-c.x * k, -c.y * k, -c.z * k), box, size };
  }, [tree]);
  return (
    <group position={fit.off} scale={fit.k}>
      <primitive object={tree} />
      <FallingLeaves />
      <Sparkles count={36} scale={[3.2, 3.6, 3.2]} position={[0, 1.9, 0]} size={2.4} speed={0.25} color="#f3d79a" opacity={0.55} noise={0.6} />
      <ContactShadows position={[0, fit.box.min.y + 0.12, 0]} opacity={0.65} scale={5} blur={2.6} far={2.4} resolution={256} />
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
      <Plinth pos={[0, -1.35, 0]} size={[3.4, 0.5, 1.8]} />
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
  const born = useRef<number | null>(null);
  useFrame((state, dt) => {
    const el = document.querySelector(`[data-stage="${name}"]`);
    const grp = g.current;
    if (!el) { grp.visible = false; return; }
    const r = el.getBoundingClientRect();
    const { width: W, height: H } = state.size;
    if (r.bottom < -150 || r.top > H + 150) { grp.visible = false; return; }
    grp.visible = true;
    if (born.current === null) born.current = state.clock.elapsedTime;
    const a = Math.min(1, (state.clock.elapsedTime - born.current) / 1.8);
    const ease = 1 - Math.pow(1 - a, 4);                         // easeOutQuart intro
    const u = unitsPerPx(H);
    const off = r.top + r.height / 2 - H / 2;
    grp.position.set((r.left + r.width / 2 - W / 2) * u, -off * u - (1 - ease) * 0.9, 0);
    grp.scale.setScalar(Math.min((r.height * u) / size[1], (r.width * u) / size[0]) * 0.95 * (0.82 + 0.18 * ease));
    const k = 1 - Math.exp(-dt * 4);
    grp.rotation.y += (base - (off / H) * 0.6 + state.pointer.x * 0.12 + (1 - ease) * 0.9 - grp.rotation.y) * k;
    grp.rotation.x += (-state.pointer.y * 0.05 - grp.rotation.x) * k;
  });
  return <group ref={g}>{children}</group>;
}

/* Render only while a 3D stage is on screen: no GPU work the rest of the time. */
function PauseOffscreen() {
  const setFrameloop = useThree((s) => s.setFrameloop);
  const gl = useThree((s) => s.gl);
  useEffect(() => {
    let last = "";
    const check = () => {
      const on = [...document.querySelectorAll("[data-stage]")].some((el) => {
        const r = el.getBoundingClientRect();
        return r.bottom > -150 && r.top < innerHeight + 150;
      });
      const mode = on ? "always" : "never";
      if (mode !== last) { last = mode; if (mode === "never") gl.clear(); setFrameloop(mode); }   // clear so no stale frame ghosts over the page
    };
    check();
    addEventListener("scroll", check, { passive: true });
    addEventListener("resize", check);
    const id = setInterval(check, 500);
    return () => { removeEventListener("scroll", check); removeEventListener("resize", check); clearInterval(id); };
  }, [setFrameloop, gl]);
  return null;
}

/** A warm light that sweeps across the glass and metal so highlights travel like a real studio pass. */
function GlintLight() {
  const l = useRef<THREE.PointLight>(null!);
  useFrame(({ clock }) => {
    const t = clock.elapsedTime;
    l.current.position.set(Math.sin(t * 0.55) * 6, 1.5 + Math.sin(t * 0.37) * 2.2, 3.2);
    l.current.intensity = 22 + Math.sin(t * 1.1) * 8;
  });
  return <pointLight ref={l} color="#ffe6bf" distance={14} decay={1.6} />;
}
function Clock() {
  useFrame(({ clock }) => { wind.uTime.value = clock.elapsedTime; });
  return null;
}

export default function Scene() {
  return (
    <Canvas camera={{ position: [0, 0, CAM_Z], fov: FOV }} dpr={[1, 1.75]} gl={{ antialias: true, alpha: true, powerPreference: "high-performance" }}
      onCreated={({ gl }) => { gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = 1.05; }}>
      <PauseOffscreen />
      <Clock />
      <ambientLight intensity={0.12} />
      <directionalLight position={[4, 6, 5]} intensity={1.5} color="#ffe2b8" />
      <directionalLight position={[-5, 2, -3]} intensity={0.9} color="#9fd8b4" />
      <GlintLight />
      <Anchored name="hero" base={0.4} size={[3.6, 4.9]}><Pair /></Anchored>
      <Anchored name="story" base={0.3} size={[3.3, 3.7]}><Suspense fallback={null}><LubanTree /></Suspense></Anchored>
      <Anchored name="contact" base={-0.15} size={[3.5, 3.6]}><Bukhoor /></Anchored>
      <Sparkles count={30} scale={[14, 10, 6]} size={1.6} speed={0.12} color="#ecd2a8" opacity={0.3} noise={0.4} />
      {/* generated studio HDRI (blender/make_hdri.py): softboxes + warm shelf LEDs for real reflections */}
      <Environment files="/hdri/studio.hdr" environmentIntensity={1.0} environmentRotation={[0, 0.5, 0]} />
    </Canvas>
  );
}
