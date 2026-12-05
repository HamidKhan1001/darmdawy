"""Boswellia sacra (luban / frankincense) tree -> public/models/luban_tree.glb"""
import math
import os
import random
import sys

# Blender's bundled numpy needs a newer macOS Accelerate; use an OpenBLAS wheel if PYLIB is set.
if os.environ.get("PYLIB"):
    sys.path.insert(0, os.environ["PYLIB"])

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, noise

import common as C

C.reset()
rnd = random.Random(21)
S = 1024

# ------------------------------------------------------------------ textures
def bark_textures():
    h, w = S, S
    big = C.fbm(h, w, 1, 0.85, ax=4.0)                       # horizontal paper-like strata
    mid = C.fbm(h, w, 2, 0.95, ax=2.0)
    fine = C.fbm(h, w, 3, 0.9)
    flake = C.sstep(0.46, 0.60, big * 0.75 + mid * 0.25)    # peeling sheets
    edge = np.abs(flake - C.sstep(0.46, 0.60, np.roll(big, 6, 0) * 0.75 + mid * 0.25))
    crack = C.sstep(0.62, 0.78, 1 - mid) * (1 - flake * 0.6)
    lichen = C.sstep(0.55, 0.75, C.fbm(h, w, 4, 1.6))
    col = C.mix((0.40, 0.31, 0.22), (0.68, 0.55, 0.38), flake)           # umber -> tan paper
    col = C.mix(col, (0.80, 0.68, 0.48), edge * 1.6 * flake)             # pale curled edges
    col = C.mix(col, (0.13, 0.095, 0.07), crack * 0.45)                  # dark fissures
    col = C.mix(col, (0.40, 0.44, 0.31), lichen * 0.35)                  # faint grey-green lichen
    col = col * (0.82 + 0.3 * fine[..., None])
    hgt = flake * 0.55 + big * 0.25 + fine * 0.12 - crack * 0.35 + edge * 0.5
    return C.save_image("bark_albedo", col), C.save_image("bark_normal", C.normal_from_height(hgt, 6.0), data=True)


def leaf_texture():
    h, w = 512, 256
    v, u = np.mgrid[0:h, 0:w]
    u = u / (w - 1)
    v = v / (h - 1)
    n = C.fbm(h, w, 7, 1.0)
    col = C.mix((0.025, 0.14, 0.055), (0.08, 0.30, 0.11), n)
    rib = np.exp(-((u - 0.5) / 0.018) ** 2)
    side = np.abs(np.sin((v * 9 + np.abs(u - 0.5) * 7) * math.pi))
    veins = C.sstep(0.82, 1.0, side) * (np.abs(u - 0.5) < 0.48)
    col = C.mix(col, (0.32, 0.46, 0.20), np.clip(rib * 0.9 + veins * 0.22, 0, 1))
    col = C.mix(col, (0.18, 0.27, 0.09), C.sstep(0.82, 1, np.abs(u - 0.5) * 2) * 0.6)   # paler margin
    return C.save_image("leaf_albedo", col * 1.0)


def ground_textures():
    h, w = S, S
    a = C.fbm(h, w, 11, 1.0)
    b = C.fbm(h, w, 12, 1.5)
    grit = C.fbm(h, w, 13, 0.6)
    moss = C.sstep(0.45, 0.65, C.fbm(h, w, 14, 1.8))
    col = C.mix((0.10, 0.085, 0.07), (0.22, 0.19, 0.15), a)              # dark soil / gravel
    col = C.mix(col, (0.30, 0.28, 0.24), C.sstep(0.7, 0.85, b) * 0.7)     # pale pebbles
    col = C.mix(col, (0.045, 0.16, 0.06), moss * 0.85)                    # deep green moss
    col = col * (0.8 + 0.4 * grit[..., None])
    hgt = a * 0.4 + b * 0.35 + grit * 0.4
    return C.save_image("ground_albedo", col), C.save_image("ground_normal", C.normal_from_height(hgt, 5.0), data=True)


bark_a, bark_n = bark_textures()
leaf_a = leaf_texture()
gnd_a, gnd_n = ground_textures()

M_BARK = C.material("Bark", tex=bark_a, nrm=bark_n, nrm_strength=1.3, rough=0.88)
M_LEAF = C.material("Leaf", tex=leaf_a, rough=0.55, double=True)
M_GND = C.material("Ground", tex=gnd_a, nrm=gnd_n, nrm_strength=1.2, rough=0.95)
M_RESIN = C.material("Resin", color=(0.78, 0.55, 0.16), rough=0.14, coat=0.7, ior=1.54)
M_RESIN_P = C.material("ResinPale", color=(0.80, 0.68, 0.34), rough=0.3, coat=0.4)

# --------------------------------------------------------------------- wood
wood, wuv = C.new_bm()
resin, ruv = C.new_bm()
leaves, luv = C.new_bm()
frames_for_resin = []
leaf_tips = []


def make_path(start, d, length, n, wob, up, seed):
    pts = [start.copy()]
    p = start.copy()
    d = d.normalized()
    step = length / n
    for _ in range(n):
        o = Vector((noise.noise(p * 1.6 + Vector((seed, 0, 0))),
                    noise.noise(p * 1.6 + Vector((0, seed, 0))),
                    noise.noise(p * 1.6 + Vector((0, 0, seed)))))
        d = (d + o * wob + Vector((0, 0, up))).normalized()
        p = p + d * step
        pts.append(p.copy())
    return pts


def child_dir(d, ang, az):
    d = d.normalized()
    perp = d.cross(Vector((0, 0, 1)))
    if perp.length < 1e-3:
        perp = Vector((1, 0, 0))
    perp.normalize()
    perp2 = d.cross(perp)
    nd = d * math.cos(ang) + (perp * math.cos(az) + perp2 * math.sin(az)) * math.sin(ang)
    nd.z += 0.10
    return nd.normalized()


SIDES = {0: 28, 1: 16, 2: 10, 3: 7}
CHILD_AT = {0: [0.84, 0.90, 0.96, 1.0], 1: [0.38, 0.62, 0.86], 2: [0.5, 0.78, 1.0]}
LEAF_LEN = 0.30


def grow(start, d, length, r0, r1, depth, seed):
    n = max(7, int(length / 0.075))
    wob = (0.13, 0.20, 0.26, 0.28)[depth]
    up = (0.0, 0.035, 0.03, 0.02)[depth]
    pts = make_path(start, d, length, n, wob, up, seed)
    radii = []
    for i in range(n + 1):
        t = i / n
        r = r0 + (r1 - r0) * t ** 0.85
        if depth == 0:
            r *= 1 + 1.05 * math.exp(-t * 11)               # root flare
            r *= 1 + 0.10 * math.sin(t * 9 + 1)             # knobbly swelling
        radii.append(r)
    fr = C.tube(wood, wuv, pts, radii, SIDES[depth],
                amp=(0.12, 0.10, 0.07, 0.05)[depth], freq=2.4, ridge=(0.07, 0.05, 0.03, 0.0)[depth],
                nridge=int(5 + 3 * rnd.random()), seed=seed, tile=0.6)
    if depth <= 1:
        frames_for_resin.append((pts, fr, depth))
    if depth < 3:
        az0 = rnd.random() * math.tau
        k = len(CHILD_AT[depth])
        for ci, frac in enumerate(CHILD_AT[depth]):
            idx = min(n, int(round(frac * n)))
            if depth == 0:
                az = az0 + ci * math.tau / k + rnd.uniform(-0.35, 0.35)
                dd = (pts[idx] - pts[max(0, idx - 1)]).normalized()
                ang = math.radians(rnd.uniform(38, 62))
                ln = rnd.uniform(1.05, 1.4)
            else:
                az = az0 + ci * 2.4 + rnd.uniform(-0.5, 0.5)
                dd = (pts[min(idx + 1, n)] - pts[max(0, idx - 1)]).normalized()
                ang = math.radians(rnd.uniform(32, 56))
                ln = (0.8, 0.52)[depth - 1] * rnd.uniform(0.85, 1.15)
            nd = child_dir(dd, ang, az)
            rl = radii[idx]
            grow(pts[idx] - dd * rl * 0.4, nd, ln, rl * 0.74, (0.028, 0.010)[depth - 1] if depth < 2 else 0.006,
                 depth + 1, seed + 3.7 * (ci + 1))
        # branch tips of limbs / subs also carry a few leaves
        leaf_tips.append((pts[-1], (pts[-1] - pts[-3]).normalized(), 1.0))
    else:
        d_end = (pts[-1] - pts[-3]).normalized()
        leaf_tips.append((pts[-1], d_end, 1.25))
        for t in (0.8,):
            i = int(t * n)
            leaf_tips.append((pts[i], (pts[min(i + 2, n)] - pts[i]).normalized(), 0.7))


grow(Vector((0, 0, -0.2)), Vector((0.10, 0.04, 1.0)), 1.75, 0.30, 0.20, 0, 4.0)

# -------------------------------------------------------------------- leaves
def leaflet(L, W, droop):
    """8-quad curved leaflet, long axis +Y, width X, fold along midrib."""
    verts, uvs, faces = [], [], []
    rows = 4
    for i in range(rows):
        s = i / (rows - 1)
        w = W * math.sin(math.pi * (0.06 + 0.94 * s) ** 0.8) * (1 - 0.25 * s)
        y = L * s
        z = -droop * s * s * L
        for k, (x, fold) in enumerate(((-w, 0.28), (0, 0.0), (w, 0.28))):
            verts.append((x, y, z + fold * w))
            uvs.append((0.5 + (x / W) * 0.5 if W else 0.5, s))
    for i in range(rows - 1):
        for k in range(2):
            a = i * 3 + k
            faces.append((a, a + 1, a + 4, a + 3))
    return verts, faces, uvs


def compound_leaf():
    verts, faces, uvs = [], [], []

    def add(v, f, u, m):
        base = len(verts)
        verts.extend([tuple(m @ Vector(p)) for p in v])
        uvs.extend(u)
        faces.extend([tuple(i + base for i in q) for q in f])

    # rachis (thin strip sampling the mid-rib colour)
    rl = 0.30
    add([(-0.004, 0, 0), (0.004, 0, 0), (0.004, rl, -0.02), (-0.004, rl, -0.02)], [(0, 1, 2, 3)],
        [(0.49, 0), (0.51, 0), (0.51, 1), (0.49, 1)], Matrix.Identity(4))
    for i, s in enumerate((0.22, 0.44, 0.66)):
        for side in (-1, 1):
            ang = side * math.radians(62 - 8 * i)
            m = Matrix.Translation((0, rl * s, -0.02 * s)) @ Matrix.Rotation(-ang, 4, "Z") @ Matrix.Rotation(side * 0.35, 4, "Y")
            v, f, u = leaflet(0.105 + 0.02 * i, 0.034, 0.5)
            add(v, f, u, m)
    m = Matrix.Translation((0, rl, -0.02))
    v, f, u = leaflet(0.13, 0.04, 0.4)
    add(v, f, u, m)
    return verts, faces, uvs


LEAF = compound_leaf()
up = Vector((0, 0, 1))
for pos, d, k in leaf_tips:
    count = int(rnd.randint(3, 5) * k) + 1
    for q in range(count):
        az = rnd.random() * math.tau
        spread = math.radians(rnd.uniform(15, 72))
        y = child_dir(d, spread, az)
        y.z -= 0.28 + rnd.random() * 0.2
        y.normalize()
        x = y.cross(up)
        if x.length < 1e-3:
            x = Vector((1, 0, 0))
        x.normalize()
        z = x.cross(y)
        roll = Matrix.Rotation(rnd.uniform(-0.5, 0.5), 3, y)
        R = (roll @ Matrix((x, y, z)).transposed())
        sc = LEAF_LEN / 0.30 * rnd.uniform(0.8, 1.15)
        m = Matrix.Translation(pos) @ R.to_4x4() @ Matrix.Scale(sc, 4)
        C.add_geo(leaves, luv, *LEAF[:1], LEAF[1], LEAF[2], m)

# --------------------------------------------------------------- resin tears
def tear(bm, uv, p, n, r, pale=False):
    down = Vector((0, 0, -1))
    e1 = (down - n * down.dot(n))
    if e1.length < 1e-3:
        e1 = Vector((1, 0, 0))
    e1.normalize()
    e2 = n.cross(e1)
    mtx = Matrix(((e2.x, e1.x, n.x), (e2.y, e1.y, n.y), (e2.z, e1.z, n.z))).to_4x4()
    mtx = Matrix.Translation(p + n * r * 0.12) @ mtx @ Matrix.Diagonal((r, r * rnd.uniform(1.3, 2.2), r * 0.62, 1))
    ico = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in ico["verts"]:
        v.co = mtx @ v.co


for pts, fr, depth in frames_for_resin:
    count = 26 if depth == 0 else 5
    for _ in range(count):
        i = rnd.randint(2, len(pts) - 3) if depth else rnd.randint(3, int(len(pts) * 0.95))
        nv, bv, r = fr[i]
        a = rnd.random() * math.tau
        nrm = (nv * math.cos(a) + bv * math.sin(a)).normalized()
        if nrm.z > 0.45:
            continue
        tear(resin, ruv, pts[i] + nrm * r * 0.98, nrm, rnd.uniform(0.016, 0.04) * (1.2 if depth == 0 else 0.7))

# ------------------------------------------------------------------- ground
ground, guv = C.new_bm()
R_G, RINGS, SEG = 1.3, 30, 80


def mound_z(x, y, t):
    z = 0.12 * (1 - t ** 2) + 0.05 * noise.noise(Vector((x * 1.6, y * 1.6, 3))) * (1 - t)
    return z - 0.34 * max(0.0, (t - 0.86) / 0.14) ** 1.6 - 0.02          # soft earthen rim


centre = ground.verts.new((0, 0, mound_z(0, 0, 0)))
rings = []
for i in range(1, RINGS + 1):
    r, t = R_G * i / RINGS, i / RINGS
    rings.append([ground.verts.new((r * math.cos(math.tau * j / SEG), r * math.sin(math.tau * j / SEG),
                                    mound_z(r * math.cos(math.tau * j / SEG), r * math.sin(math.tau * j / SEG), t)))
                  for j in range(SEG)])
for j in range(SEG):
    ground.faces.new((centre, rings[0][(j + 1) % SEG], rings[0][j]))
for i in range(RINGS - 1):
    for j in range(SEG):
        j1 = (j + 1) % SEG
        ground.faces.new((rings[i][j], rings[i][j1], rings[i + 1][j1], rings[i + 1][j]))
for f in ground.faces:
    for lp in f.loops:
        lp[guv].uv = (lp.vert.co.x / 2.2, lp.vert.co.y / 2.2)

rocks, kuv = C.new_bm()
for k in range(11):
    a = rnd.random() * math.tau
    r = rnd.uniform(0.5, 1.1)
    s = rnd.uniform(0.07, 0.2)
    pos = Vector((r * math.cos(a), r * math.sin(a), 0.1 * (1 - (r / R_G) ** 2) + s * 0.1))
    ico = bmesh.ops.create_icosphere(rocks, subdivisions=3, radius=1.0)
    sx, sy, sz = rnd.uniform(0.8, 1.3), rnd.uniform(0.8, 1.3), rnd.uniform(0.5, 0.8)
    for v in ico["verts"]:
        p = v.co.copy()
        p *= 1 + noise.noise(p * 1.8 + Vector((k * 3.1, 0, 0))) * 0.35 + noise.noise(p * 5 + Vector((0, k, 0))) * 0.08
        v.co = Vector((p.x * sx, p.y * sy, p.z * sz)) * s + pos
bmesh.ops.recalc_face_normals(rocks, faces=rocks.faces)
for f in rocks.faces:                       # triplanar-pick UVs by dominant normal axis
    ax = max(range(3), key=lambda i: abs(f.normal[i]))
    for lp in f.loops:
        co = lp.vert.co
        u, v = ((co.y, co.z), (co.x, co.z), (co.x, co.y))[ax]
        lp[kuv].uv = (u / 0.7, v / 0.7)

# pale resin chunks resting at the foot of the tree
chunks, cuv = C.new_bm()
for k in range(9):
    a = rnd.random() * math.tau
    r = rnd.uniform(0.3, 0.8)
    p = Vector((r * math.cos(a), r * math.sin(a), 0.1 * (1 - (r / R_G) ** 2) + 0.015))
    ico = bmesh.ops.create_icosphere(chunks, subdivisions=2, radius=1.0)
    s = rnd.uniform(0.018, 0.04)
    for v in ico["verts"]:
        q = v.co.copy()
        q *= 1 + 0.25 * noise.noise(q * 2.5 + Vector((k, 0, 0)))
        v.co = Vector((q.x * 1.15, q.y * 0.9, q.z * 0.75)) * s + p

# ------------------------------------------------------------------ finalize
C.finish(wood, "Bark", M_BARK)
bmesh.ops.remove_doubles(leaves, verts=leaves.verts, dist=1e-5)
C.finish(leaves, "Leaves", M_LEAF)
C.finish(resin, "ResinTears", M_RESIN)
C.finish(ground, "Ground", M_GND)
C.finish(rocks, "Rocks", M_GND, angle=math.radians(50))
C.finish(chunks, "ResinChunks", M_RESIN_P)
C.export("luban_tree")
