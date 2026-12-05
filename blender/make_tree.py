"""Boswellia sacra (luban / frankincense) tree on a rocky Dhofar-style ground -> public/models/luban_tree.glb
  blender -b -P blender/make_tree.py       (set PYLIB if Blender's bundled numpy can't load)
"""
import math, os, random, sys

if os.environ.get("PYLIB"):
    sys.path.insert(0, os.environ["PYLIB"])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, noise
import common as C

C.reset()
rnd = random.Random(33)
S = 1024


# ================================================================== textures
def voronoi(nx, ny, seed, warp=None, jit=0.95):
    """Tileable Voronoi: returns F1, F2-F1 (edge distance) and a random id per cell."""
    rng = np.random.default_rng(seed)
    pts = rng.random((ny, nx, 2)) * jit + (1 - jit) / 2
    rid = rng.random((ny, nx))
    yy, xx = np.mgrid[0:S, 0:S] / S
    X, Y = xx * nx, yy * ny
    if warp is not None:
        X = X + warp[0] * nx * 0.05
        Y = Y + warp[1] * ny * 0.05
    cx, cy = np.floor(X).astype(int), np.floor(Y).astype(int)
    f1 = np.full(X.shape, 9.0); f2 = f1.copy(); cid = np.zeros(X.shape)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ix, iy = (cx + dx) % nx, (cy + dy) % ny
            d = np.sqrt((X - (cx + dx + pts[iy, ix, 0])) ** 2 + (Y - (cy + dy + pts[iy, ix, 1])) ** 2)
            m = d < f1
            f2 = np.where(m, f1, np.minimum(f2, d))
            cid = np.where(m, rid[iy, ix], cid)
            f1 = np.where(m, d, f1)
    return f1, f2 - f1, cid


def bark_tex():
    w = (C.fbm(S, S, 41, 1.5, ax=3.0) - 0.5, C.fbm(S, S, 42, 1.5) - 0.5)
    f1, d, cid = voronoi(3, 17, 5, warp=w)                  # wide horizontal papery shingles
    fib = C.fbm(S, S, 43, 0.8, ax=0.2, ay=3.5)              # vertical fibres
    grain = C.fbm(S, S, 44, 0.7)
    band = C.fbm(S, S, 46, 1.0, ax=6.0)                     # soft horizontal strata
    crack = 1 - C.sstep(0.01, 0.05, d)
    lip = C.sstep(0.04, 0.09, d) * (1 - C.sstep(0.09, 0.26, d))
    col = C.mix((0.55, 0.40, 0.25), (0.80, 0.66, 0.44), np.clip(0.25 + cid * 0.35 + band * 0.4, 0, 1))
    col = C.mix(col, (0.92, 0.82, 0.6), lip * 0.5)
    col = C.mix(col, (0.5, 0.48, 0.4), C.sstep(0.6, 0.8, C.fbm(S, S, 45, 1.7)) * 0.4)
    col = C.mix(col, (0.16, 0.11, 0.07), crack * 0.55)
    col = col * (0.82 + 0.3 * grain[..., None] + 0.12 * (fib[..., None] - 0.5))
    h = C.sstep(0.0, 0.26, d) * (0.5 + 0.5 * cid) + 0.25 * fib + 0.1 * grain + 0.2 * band - crack * 0.4
    return C.save_image("bark_albedo", col), C.save_image("bark_normal", C.normal_from_height(h, 7.0), data=True)


def peel_tex():
    fib = C.fbm(S // 2, S // 2, 51, 0.8, ax=0.2, ay=3.0)
    base = C.fbm(S // 2, S // 2, 52, 1.2)
    col = C.mix((0.45, 0.33, 0.2), (0.78, 0.66, 0.46), np.clip(fib * 0.7 + base * 0.4, 0, 1))
    x = np.linspace(0, 1, S // 2)[None, :] * np.ones((S // 2, 1))
    col = C.mix(col, (0.32, 0.22, 0.14), (C.sstep(0.85, 1.0, np.abs(x - 0.5) * 2)) * 0.5)
    return C.save_image("peel_albedo", col)


def leaf_tex():
    h, w = 512, 256
    v, u = np.mgrid[0:h, 0:w]; u = u / (w - 1); v = v / (h - 1)
    n = C.fbm(h, w, 7, 1.0); n2 = C.fbm(h, w, 8, 0.7)
    col = C.mix((0.02, 0.12, 0.05), (0.09, 0.30, 0.10), n)
    rib = np.exp(-((u - 0.5) / 0.016) ** 2)
    side = np.abs(np.sin((v * 8 + np.abs(u - 0.5) * 6.5) * math.pi))
    veins = C.sstep(0.85, 1.0, side) * (np.abs(u - 0.5) < 0.47)
    col = C.mix(col, (0.34, 0.5, 0.2), np.clip(rib * 0.95 + veins * 0.25, 0, 1))
    col = C.mix(col, (0.2, 0.3, 0.09), C.sstep(0.8, 1, np.abs(u - 0.5) * 2) * 0.55)
    return C.save_image("leaf_albedo", col * (0.85 + 0.3 * n2[..., None]))


def soil_tex():
    f1, d, cid = voronoi(34, 34, 61)
    big = C.fbm(S, S, 62, 1.3)
    dome = 1 - C.sstep(0.0, 0.62, f1)
    peb = C.mix((0.26, 0.22, 0.18), (0.62, 0.56, 0.46), cid)
    col = C.mix((0.07, 0.055, 0.04), peb, C.sstep(0.0, 0.14, d) * (0.4 + 0.6 * dome))
    col = C.mix(col, (0.05, 0.17, 0.06), C.sstep(0.58, 0.8, C.fbm(S, S, 63, 1.8)) * 0.8 * (1 - dome * 0.5))   # moss in the gaps
    col = col * (0.7 + 0.5 * big[..., None])
    h = dome * 0.8 + big * 0.2 + C.fbm(S, S, 64, 0.5) * 0.1
    return C.save_image("soil_albedo", col), C.save_image("soil_normal", C.normal_from_height(h, 7.0), data=True)


def rock_tex():
    f1, d, cid = voronoi(6, 6, 71, warp=(C.fbm(S, S, 72, 1.5) - 0.5, C.fbm(S, S, 73, 1.5) - 0.5))
    strata = C.fbm(S, S, 74, 0.95, ax=6.0)
    grit = C.fbm(S, S, 75, 0.55)
    crack = 1 - C.sstep(0.0, 0.06, d)
    col = C.mix((0.30, 0.26, 0.21), (0.66, 0.60, 0.50), strata * 0.8 + cid * 0.2)
    col = C.mix(col, (0.62, 0.34, 0.14), C.sstep(0.7, 0.86, C.fbm(S, S, 76, 1.8)) * 0.18)       # iron staining
    col = C.mix(col, (0.12, 0.22, 0.09), C.sstep(0.74, 0.9, C.fbm(S, S, 77, 1.6)) * 0.55)       # moss/lichen
    col = C.mix(col, (0.06, 0.05, 0.04), crack * 0.8)
    col = col * (0.75 + 0.45 * grit[..., None])
    h = strata * 0.45 + grit * 0.3 - crack * 0.6
    return C.save_image("rock_albedo", col), C.save_image("rock_normal", C.normal_from_height(h, 8.0), data=True)


bark_a, bark_n = bark_tex()
peel_a = peel_tex()
leaf_a = leaf_tex()
soil_a, soil_n = soil_tex()
rock_a, rock_n = rock_tex()

M_BARK = C.material("Bark", tex=bark_a, nrm=bark_n, nrm_strength=1.5, rough=0.9)
M_PEEL = C.material("Peel", tex=peel_a, rough=0.65, double=True)
M_LEAF = C.material("Leaf", tex=leaf_a, rough=0.5, double=True, vcol=True)
M_SOIL = C.material("Soil", tex=soil_a, nrm=soil_n, nrm_strength=1.3, rough=0.97, vcol=True, vcol_alpha=True)
M_ROCK = C.material("Rock", tex=rock_a, nrm=rock_n, nrm_strength=1.4, rough=0.92)
M_RESIN = C.material("Resin", color=(0.5, 0.26, 0.04), rough=0.08, coat=1.0, ior=1.54)
M_RESIN_P = C.material("ResinPale", color=(0.82, 0.70, 0.36), rough=0.28, coat=0.4)
M_GRASS = C.material("Grass", color=(1, 1, 1), rough=0.8, double=True, vcol=True)

# ================================================================== helpers
wood, wuv = C.new_bm()
resin, ruv = C.new_bm()
leaves, luv = C.new_bm()
leaf_col = leaves.loops.layers.color.new("Col")
peel, puv = C.new_bm()
stem_frames = []
leaf_tips = []
up = Vector((0, 0, 1))


def make_path(start, d, length, n, wob, upb, seed):
    pts = [start.copy()]
    p = start.copy(); d = d.normalized(); step = length / n
    for _ in range(n):
        o = Vector((noise.noise(p * 1.4 + Vector((seed, 0, 0))), noise.noise(p * 1.4 + Vector((0, seed, 0))),
                    noise.noise(p * 1.4 + Vector((0, 0, seed)))))
        d = (d + o * wob + Vector((0, 0, upb))).normalized()
        p = p + d * step
        pts.append(p.copy())
    return pts


def child_dir(d, ang, az, lift=0.10):
    d = d.normalized()
    perp = d.cross(up)
    if perp.length < 1e-3:
        perp = Vector((1, 0, 0))
    perp.normalize()
    perp2 = d.cross(perp)
    nd = d * math.cos(ang) + (perp * math.cos(az) + perp2 * math.sin(az)) * math.sin(ang)
    nd.z += lift
    return nd.normalized()


SIDES = {0: 36, 1: 18, 2: 10, 3: 7}
CHILD_AT = {0: [0.82, 0.9, 0.96, 1.0, 1.0], 1: [0.34, 0.58, 0.8, 0.96], 2: [0.45, 0.72, 0.95]}


def grow(start, d, length, r0, r1, depth, seed, kids=None, flare=True):
    n = max(8, int(length / 0.06))
    wob = (0.16, 0.22, 0.28, 0.3)[depth]
    upb = (0.0, 0.03, 0.03, 0.02)[depth]
    pts = make_path(start, d, length, n, wob, upb, seed)
    radii = []
    for i in range(n + 1):
        t = i / n
        r = r0 + (r1 - r0) * t ** 0.85
        if depth == 0 and flare:
            r *= 1 + 1.15 * math.exp(-t * 9)
            r *= 1 + 0.11 * math.sin(t * 8 + seed)
        radii.append(r)
    fr = C.tube(wood, wuv, pts, radii, SIDES[depth], amp=(0.13, 0.10, 0.07, 0.05)[depth], freq=2.2,
                ridge=(0.12, 0.07, 0.03, 0.0)[depth], nridge=rnd.choice((5, 6, 7)), seed=seed, tile=(1.5, 1.0, 0.7, 0.5)[depth])
    if depth <= 1:
        stem_frames.append((pts, fr, depth))
    if depth < 3:
        az0 = rnd.random() * math.tau
        fracs = kids if kids is not None else CHILD_AT[depth]
        k = len(fracs)
        for ci, frac in enumerate(fracs):
            idx = min(n, int(round(frac * n)))
            dd = (pts[min(idx + 1, n)] - pts[max(0, idx - 1)]).normalized()
            if depth == 0:
                az = az0 + ci * math.tau / k + rnd.uniform(-0.4, 0.4)
                ang = math.radians(rnd.uniform(44, 76)); ln = rnd.uniform(0.95, 1.55); lift = 0.04
            else:
                az = az0 + ci * 2.4 + rnd.uniform(-0.5, 0.5)
                ang = math.radians(rnd.uniform(30, 58)); ln = (0.85, 0.55)[depth - 1] * rnd.uniform(0.8, 1.2); lift = 0.12
            nd = child_dir(dd, ang, az, lift)
            rl = radii[idx]
            grow(pts[idx] - dd * rl * 0.4, nd, ln, rl * 0.72, (0.026, 0.009)[depth - 1] if depth < 2 else 0.006,
                 depth + 1, seed + 3.7 * (ci + 1))
        leaf_tips.append((pts[-1], (pts[-1] - pts[-3]).normalized(), 1.0))
    else:
        leaf_tips.append((pts[-1], (pts[-1] - pts[-3]).normalized(), 1.3))
        for t in (0.62, 0.82):
            i = int(t * n)
            leaf_tips.append((pts[i], (pts[min(i + 2, n)] - pts[i]).normalized(), 0.55))


# main stem + a leaning secondary stem, both twisted and fluted
grow(Vector((0, 0, -0.2)), Vector((0.12, 0.04, 1.0)), 1.55, 0.30, 0.19, 0, 4.0)
grow(Vector((-0.12, 0.05, -0.1)), Vector((-0.55, 0.2, 1.0)), 1.15, 0.20, 0.13, 0, 9.0, kids=[0.8, 0.92, 1.0])
# buttress roots creeping across the ground
for i in range(7):
    a = math.tau * i / 7 + rnd.uniform(-0.2, 0.2)
    st = Vector((0.10 * math.cos(a), 0.10 * math.sin(a), 0.5))
    d = Vector((math.cos(a), math.sin(a), -1.5))
    pts = make_path(st, d, 0.58, 10, 0.2, 0.0, 20 + i)
    C.tube(wood, wuv, pts, [0.16 * (1 - j / 10) ** 0.6 + 0.03 for j in range(11)], 12, amp=0.12, freq=2.5, ridge=0.05, nridge=3, seed=i, tile=1.0, cap=False)

# ================================================================== bark peel curls
def peel_flake(P, T, N, length, width, phimax, lift):
    T = (Matrix.Rotation(rnd.uniform(-1.2, 1.2), 3, N) @ T).normalized()
    B = N.cross(T).normalized()
    nS, nW = 6, 8
    Rc = width / phimax
    vs = []
    base = len(peel.verts)
    for i in range(nS + 1):
        s = i / nS
        for j in range(nW + 1):
            w = j / nW
            ph = w * phimax
            wav = 0.012 * math.sin(s * 9 + w * 5 + length * 40) * w
            pos = P + T * (s * length) + B * (Rc * math.sin(ph) + wav) + N * (Rc * (1 - math.cos(ph)) + 0.004 + lift * math.sin(math.pi * s) * w)
            vs.append(peel.verts.new(pos))
    for i in range(nS):
        for j in range(nW):
            a, b = vs[i * (nW + 1) + j], vs[i * (nW + 1) + j + 1]
            c, d = vs[(i + 1) * (nW + 1) + j + 1], vs[(i + 1) * (nW + 1) + j]
            try:
                f = peel.faces.new((a, b, c, d))
            except ValueError:
                continue
            for lp, (u, v) in zip(f.loops, [(j / nW, i / nS), ((j + 1) / nW, i / nS), ((j + 1) / nW, (i + 1) / nS), (j / nW, (i + 1) / nS)]):
                lp[puv].uv = (u, v)


for pts, fr, depth in stem_frames:
    cnt = 26 if depth == 0 else 4
    for _ in range(cnt):
        i = rnd.randint(2, len(pts) - 4) if depth else rnd.randint(2, int(len(pts) * 0.9))
        nv, bv, r = fr[i]
        a = rnd.random() * math.tau
        N = (nv * math.cos(a) + bv * math.sin(a)).normalized()
        T = (pts[min(i + 1, len(pts) - 1)] - pts[i - 1]).normalized()
        sc = 1.0 if depth == 0 else 0.45
        peel_flake(pts[i] + N * r * 0.97, T, N, rnd.uniform(0.1, 0.3) * sc, rnd.uniform(0.05, 0.13) * sc,
                   rnd.uniform(0.45, 1.1) * math.pi, rnd.uniform(0.008, 0.03) * sc)

# ================================================================== leaves
def leaflet(L, W, droop, rows=5):
    verts, uvs, faces = [], [], []
    for i in range(rows):
        s = i / (rows - 1)
        w = W * math.sin(math.pi * (0.05 + 0.95 * s) ** 0.8) * (1 - 0.22 * s)
        z = -droop * s * s * L
        for x, fold in ((-w, 0.3), (0, 0.0), (w, 0.3)):
            verts.append((x, L * s, z + fold * w))
            uvs.append((0.5 + (x / W) * 0.5, s))
    for i in range(rows - 1):
        for k in range(2):
            a = i * 3 + k
            faces.append((a, a + 1, a + 4, a + 3))
    return verts, faces, uvs


def compound_leaf():
    verts, faces, uvs = [], [], []

    def add(v, f, u, m):
        base = len(verts)
        verts.extend([tuple(m @ Vector(p)) for p in v]); uvs.extend(u)
        faces.extend([tuple(i + base for i in q) for q in f])

    rl = 0.30
    add([(-0.003, 0, 0), (0.003, 0, 0), (0.003, rl, -0.025), (-0.003, rl, -0.025)], [(0, 1, 2, 3)],
        [(0.49, 0), (0.51, 0), (0.51, 1), (0.49, 1)], Matrix.Identity(4))
    for i, s in enumerate((0.16, 0.33, 0.5, 0.67)):
        for side in (-1, 1):
            ang = side * math.radians(64 - 7 * i + rnd.uniform(-5, 5))
            m = Matrix.Translation((0, rl * s, -0.025 * s)) @ Matrix.Rotation(-ang, 4, "Z") @ Matrix.Rotation(side * 0.4, 4, "Y")
            v, f, u = leaflet(0.095 + 0.012 * i, 0.03, 0.55)
            add(v, f, u, m)
    v, f, u = leaflet(0.115, 0.034, 0.45)
    add(v, f, u, Matrix.Translation((0, rl, -0.025)))
    return verts, faces, uvs


LEAF = compound_leaf()
for pos, d, k in leaf_tips:
    for q in range(int(rnd.randint(2, 4) * k) + 1):
        az = rnd.random() * math.tau
        y = child_dir(d, math.radians(rnd.uniform(12, 75)), az)
        y.z -= 0.26 + rnd.random() * 0.22
        y.normalize()
        x = y.cross(up)
        if x.length < 1e-3:
            x = Vector((1, 0, 0))
        x.normalize()
        z = x.cross(y)
        R = Matrix.Rotation(rnd.uniform(-0.6, 0.6), 3, y) @ Matrix((x, y, z)).transposed()
        sc = rnd.uniform(0.8, 1.2)
        m = Matrix.Translation(pos) @ R.to_4x4() @ Matrix.Scale(sc, 4)
        tint = rnd.random()
        if tint < 0.1:
            col = (1.7, 1.45, 0.45)      # a few sun-yellowed leaves
        elif tint < 0.2:
            col = (0.55, 0.7, 0.55)      # shaded, deeper green
        else:
            v_ = rnd.uniform(0.75, 1.15); col = (v_ * rnd.uniform(0.9, 1.15), v_, v_ * rnd.uniform(0.8, 1.0))
        verts, faces, uvs = LEAF
        vv = [leaves.verts.new(m @ Vector(p)) for p in verts]
        for fi in faces:
            try:
                f = leaves.faces.new([vv[i] for i in fi])
            except ValueError:
                continue
            for lp, i in zip(f.loops, fi):
                lp[luv].uv = uvs[i]
                lp[leaf_col] = (*col, 1.0)

# ================================================================== resin
def tear(bm, p, n, r, stretch):
    down = Vector((0, 0, -1))
    e1 = down - n * down.dot(n)
    if e1.length < 1e-3:
        e1 = Vector((1, 0, 0))
    e1.normalize(); e2 = n.cross(e1)
    mtx = Matrix(((e2.x, e1.x, n.x), (e2.y, e1.y, n.y), (e2.z, e1.z, n.z))).to_4x4()
    mtx = Matrix.Translation(p + n * r * 0.1) @ mtx @ Matrix.Diagonal((r * 0.8, r * stretch, r * 0.42, 1))
    ico = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    for v in ico["verts"]:
        v.co = mtx @ v.co
        v.co.y += 0  # noqa


for pts, fr, depth in stem_frames:
    count = 22 if depth == 0 else 4
    for _ in range(count):
        i = rnd.randint(3, len(pts) - 3) if depth else rnd.randint(3, int(len(pts) * 0.95))
        nv, bv, r = fr[i]
        a = rnd.random() * math.tau
        nrm = (nv * math.cos(a) + bv * math.sin(a)).normalized()
        if nrm.z > 0.5:
            continue
        big = rnd.random() < 0.2
        tear(resin, pts[i] + nrm * r * 0.98, nrm, (0.03 if big else rnd.uniform(0.01, 0.022)) * (1.1 if depth == 0 else 0.6),
             rnd.uniform(2.2, 3.6) if big else rnd.uniform(1.3, 2.2))

# ================================================================== ground
R_G = 1.6


def terrain(x, y):
    t = min(1.0, math.hypot(x, y) / R_G)
    z = 0.1 * (1 - t ** 2) + 0.05 * noise.noise(Vector((x * 2.0, y * 2.0, 3))) + 0.02 * noise.noise(Vector((x * 7, y * 7, 1)))
    return z - 0.45 * max(0.0, (t - 0.84) / 0.16) ** 1.7 - 0.02


ground, guv = C.new_bm()
gcol = ground.loops.layers.color.new("Col")
RINGS, SEG = 44, 120
centre = ground.verts.new((0, 0, terrain(0, 0)))
rings = []
for i in range(1, RINGS + 1):
    r = R_G * i / RINGS
    rings.append([ground.verts.new((r * math.cos(math.tau * j / SEG), r * math.sin(math.tau * j / SEG),
                                    terrain(r * math.cos(math.tau * j / SEG), r * math.sin(math.tau * j / SEG)))) for j in range(SEG)])
for j in range(SEG):
    ground.faces.new((centre, rings[0][(j + 1) % SEG], rings[0][j]))
for i in range(RINGS - 1):
    for j in range(SEG):
        j1 = (j + 1) % SEG
        ground.faces.new((rings[i][j], rings[i][j1], rings[i + 1][j1], rings[i + 1][j]))
for f in ground.faces:
    for lp in f.loops:
        co = lp.vert.co
        lp[guv].uv = (co.x / 1.1, co.y / 1.1)
        t = min(1.0, math.hypot(co.x, co.y) / R_G)
        fade = 1 - float(C.sstep(0.55, 0.98, np.array(t)))
        lp[gcol] = (1.0, 1.0, 1.0, fade)

rocks, kuv = C.new_bm()


def rock(pos, size, seed, sub=3, flat=0.6):
    ico = bmesh.ops.create_icosphere(rocks, subdivisions=sub, radius=1.0)
    sx, sy, sz = rnd.uniform(0.8, 1.35), rnd.uniform(0.8, 1.35), rnd.uniform(0.45, 0.8) * flat / 0.6
    for v in ico["verts"]:
        p = v.co.copy()
        g = noise.noise(p * 1.7 + Vector((seed, 0, 0))) * 0.34 + noise.noise(p * 4.5 + Vector((0, seed, 0))) * 0.1
        rid = abs(noise.noise(p * 2.6 + Vector((0, 0, seed))))
        p *= 1 + g - 0.12 * rid
        v.co = Vector((p.x * sx, p.y * sy, p.z * sz)) * size + pos


for k in range(34):
    a = rnd.random() * math.tau
    r = rnd.uniform(0.45, 1.25) ** 1.0
    s = rnd.choice((rnd.uniform(0.05, 0.12), rnd.uniform(0.1, 0.26)))
    x, y = r * math.cos(a), r * math.sin(a)
    rock(Vector((x, y, terrain(x, y) + s * 0.12)), s, k * 3.1, 3 if s > 0.1 else 2)
for k in range(300):                       # pebbles
    a = rnd.random() * math.tau
    r = math.sqrt(rnd.random()) * 1.35
    x, y = r * math.cos(a), r * math.sin(a)
    s = rnd.uniform(0.012, 0.034)
    rock(Vector((x, y, terrain(x, y) + s * 0.1)), s, k * 1.7, 1, 0.55)
bmesh.ops.recalc_face_normals(rocks, faces=rocks.faces)
for f in rocks.faces:
    ax = max(range(3), key=lambda i: abs(f.normal[i]))
    for lp in f.loops:
        co = lp.vert.co
        u, v = ((co.y, co.z), (co.x, co.z), (co.x, co.y))[ax]
        lp[kuv].uv = (u / 0.6, v / 0.6)

# dry grass tufts
grass, gruv = C.new_bm()
grcol = grass.loops.layers.color.new("Col")
for t in range(32):
    a = rnd.random() * math.tau
    r = rnd.uniform(0.4, 1.3)
    x0, y0 = r * math.cos(a), r * math.sin(a)
    z0 = terrain(x0, y0) - 0.01
    for b in range(rnd.randint(9, 16)):
        ba = rnd.random() * math.tau
        h = rnd.uniform(0.1, 0.27)
        lean = rnd.uniform(0.15, 0.7)
        dx, dy = math.cos(ba), math.sin(ba)
        px, py = x0 + rnd.uniform(-0.025, 0.025), y0 + rnd.uniform(-0.025, 0.025)
        wd = rnd.uniform(0.006, 0.011)
        prev = None
        for sgm in range(5):
            s = sgm / 4
            cx = px + dx * lean * h * s * s
            cy = py + dy * lean * h * s * s
            cz = z0 + h * s * (1 - 0.25 * s)
            ww = wd * (1 - s * 0.92)
            nx_, ny_ = -dy, dx
            pair = (grass.verts.new((cx - nx_ * ww, cy - ny_ * ww, cz)), grass.verts.new((cx + nx_ * ww, cy + ny_ * ww, cz)))
            if prev:
                f = grass.faces.new((prev[0], prev[1], pair[1], pair[0]))
                for lp, sv in zip(f.loops, ((sgm - 1) / 4, (sgm - 1) / 4, s, s)):
                    lp[gruv].uv = (0.5, sv)
                    g_ = sv
                    lp[grcol] = (0.2 + 0.5 * g_, 0.17 + 0.42 * g_, 0.07 + 0.16 * g_, 1.0)
            prev = pair

chunks, cuv = C.new_bm()
for k in range(12):
    a = rnd.random() * math.tau
    r = rnd.uniform(0.25, 0.85)
    x, y = r * math.cos(a), r * math.sin(a)
    ico = bmesh.ops.create_icosphere(chunks, subdivisions=2, radius=1.0)
    s = rnd.uniform(0.016, 0.042)
    p0 = Vector((x, y, terrain(x, y) + s * 0.4))
    for v in ico["verts"]:
        q = v.co.copy()
        q *= 1 + 0.28 * noise.noise(q * 2.5 + Vector((k, 0, 0)))
        v.co = Vector((q.x * 1.15, q.y * 0.9, q.z * 0.8)) * s + p0

# remove every bark face that lies underground (root tips / stem bases) so nothing shows through the fading soil
dead = [f for f in wood.faces if all(v.co.z < terrain(v.co.x, v.co.y) + 0.005 for v in f.verts)]
bmesh.ops.delete(wood, geom=dead, context="FACES")
dead = [f for f in peel.faces if all(v.co.z < terrain(v.co.x, v.co.y) + 0.01 for v in f.verts)]
bmesh.ops.delete(peel, geom=dead, context="FACES")

# ================================================================== finish & export
bmesh.ops.remove_doubles(leaves, verts=leaves.verts, dist=1e-5)
C.finish(wood, "Bark", M_BARK, angle=math.radians(60))
C.finish(peel, "Peel", M_PEEL)
C.finish(leaves, "Leaves", M_LEAF)
C.finish(resin, "ResinTears", M_RESIN)
C.finish(ground, "Ground", M_SOIL)
C.finish(rocks, "Rocks", M_ROCK, angle=math.radians(55))
C.finish(grass, "Grass", M_GRASS, smooth=False)
C.finish(chunks, "ResinChunks", M_RESIN_P)
C.export("luban_tree", draco=os.environ.get("NODRACO") is None)
