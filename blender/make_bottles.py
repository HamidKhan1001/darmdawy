"""Perfume bottles modelled after the shop's real products.
  bottle_arch.glb   : arched brick-cut crystal flacon, chrome crown cap, black label
  bottle_fluted.glb : fluted cylinder, gold lattice dome cap, bronze medallion
Z-up in Blender (exporter converts to Y-up), base at z=0.   blender -b -P blender/make_bottles.py
"""
import math, os, sys, random
if os.environ.get("PYLIB"):
    sys.path.insert(0, os.environ["PYLIB"])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
import common as C

GOLD = (0.83, 0.50, 0.14)
CHROME = (0.86, 0.87, 0.9)
rnd = random.Random(5)


# ------------------------------------------------------------ textures
def brick_normal():
    """Cut-glass brick relief (8 x 12 bricks per tile, offset rows, per-brick facet tilt)."""
    S, cols, rows = 1024, 8, 12
    v, u = np.mgrid[0:S, 0:S] / S
    row = np.floor(v * rows).astype(int)
    uu = u * cols + 0.5 * (row % 2)
    col = np.floor(uu).astype(int)
    fu, fv = uu - col, v * rows - row
    edge = np.minimum(np.minimum(fu, 1 - fu), np.minimum(fv, 1 - fv))
    h = C.sstep(0.0, 0.2, edge)
    rng = np.random.default_rng(3)
    tilt = rng.uniform(-0.12, 0.12, (rows, cols * 2 + 2, 2))
    ti = tilt[row, col % (cols * 2)]
    h = h + ti[..., 0] * (fu - 0.5) + ti[..., 1] * (fv - 0.5)
    return C.save_image("brick_normal", C.normal_from_height(h, 16.0), data=True)


def mats():
    bn = brick_normal()
    return dict(
        glass=C.material("Glass", color=(0.97, 1.0, 0.98), rough=0.02, ior=1.52, trans=1.0),
        glass_cut=C.material("GlassCut", color=(0.97, 1.0, 0.98), rough=0.02, ior=1.52, trans=1.0, nrm=bn, nrm_strength=1.0),
        liquid=C.material("Liquid", color=(0.80, 0.60, 0.10), rough=0.12, coat=0.6, vcol=True),
        liquid2=C.material("Liquid2", color=(0.62, 0.62, 0.10), rough=0.12, coat=0.6, vcol=True),
        gold=C.material("Gold", color=GOLD, rough=0.16, metal=1.0),
        gold_lat=C.material("GoldLattice", color=GOLD, rough=0.2, metal=1.0, vcol=True),
        bronze=C.material("Bronze", color=(0.62, 0.36, 0.22), rough=0.3, metal=1.0),
        chrome=C.material("Chrome", color=CHROME, rough=0.05, metal=1.0),
        silver=C.material("Silver", color=(0.8, 0.82, 0.85), rough=0.22, metal=1.0),
        black=C.material("BlackLacquer", color=(0.006, 0.006, 0.007), rough=0.1, coat=1.0),
        ink=C.material("Ink", color=(0.012, 0.012, 0.014), rough=0.35),
    )


# ------------------------------------------------------------ helpers
def outline_s(pts):
    cum = [0.0]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        cum.append(cum[-1] + math.dist(a, b))
    return cum


def nearest_s(pts, cum, x, z):
    best, bs = 1e9, 0.0
    n = len(pts)
    for i in range(n):
        ax, az = pts[i]
        bx, bz = pts[(i + 1) % n]
        dx, dz = bx - ax, bz - az
        L2 = dx * dx + dz * dz
        t = max(0, min(1, ((x - ax) * dx + (z - az) * dz) / L2)) if L2 else 0
        d = (x - ax - dx * t) ** 2 + (z - az - dz * t) ** 2
        if d < best:
            best, bs = d, cum[i] + math.sqrt(L2) * t
    return bs


def glass_uv(bm, uv, pts, tile=0.5):
    cum = outline_s(pts)
    total = cum[-1]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        front = abs(f.normal.y) > 0.7
        vals = []
        for lp in f.loops:
            co = lp.vert.co
            if front:
                vals.append([co.x / tile, co.z / tile])
            else:
                vals.append([nearest_s(pts, cum, co.x, co.z) / tile, co.y / tile])
        if not front:
            us = [v[0] for v in vals]
            if max(us) - min(us) > total / tile / 2:
                for v in vals:
                    if v[0] < total / tile / 2:
                        v[0] += total / tile
        for lp, v in zip(f.loops, vals):
            lp[uv].uv = v


def to_obj(bm, name, mat, angle=35, flip=False):
    if flip:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
        me.materials.append(mat)
        for p in me.polygons: p.use_smooth = True
        return ob
    return C.finish(bm, name, mat, angle=math.radians(angle))


def emblem(bm, center, r, sy=-1, petals=16, w=0.016, l=0.05, thick=0.006, ring=True):
    """Flat 16-petal rosette in the XZ plane at y = center.y; the logo of the shop."""
    for i in range(petals):
        a = math.tau * i / petals
        ico = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        R = Matrix.Rotation(a, 3, "Y")
        for v in ico["verts"]:
            p = Vector((v.co.x * w, v.co.y * thick, v.co.z * l + r))
            v.co = center + R @ p
    ico = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in ico["verts"]:
        v.co = center + Vector((v.co.x * r * 0.22, v.co.y * thick, v.co.z * r * 0.22))


def bar(bm, cx, cy, cz, w, h, t):
    f = [bm.verts.new((cx + sx * w / 2, cy + sy * t / 2, cz + sz * h / 2)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([f[i] for i in q])


# ------------------------------------------------------------ bottle A
def arch_bottle(mt):
    W, D = 0.65, 0.33
    out = C.arch_outline(W, 0.0, 1.38, 2.0, rc=0.09)
    bm, uv = C.new_bm(); C.prism(bm, out, -D, D, bevel=0.05); glass_uv(bm, uv, out)
    C.finish(bm, "GlassOuter", mt["glass_cut"], angle=math.radians(32))
    cav = C.arch_outline(W - 0.09, 0.22, 1.38, 1.9, rc=0.06)
    bm, uv = C.new_bm(); C.prism(bm, cav, -(D - 0.085), D - 0.085, bevel=0.03); to_obj(bm, "GlassInner", mt["glass"], flip=True)
    # neck stub
    bm, uv = C.new_bm()
    C.revolve(bm, uv, [(0, 0, 1.92, 2), (0.19, 0.19, 1.92, 2), (0.19, 0.19, 2.14, 2), (0, 0, 2.14, 2)], seg=48)
    C.finish(bm, "Neck", mt["glass"], angle=math.radians(40))
    # liquid
    liq = C.arch_outline(0.5, 0.235, 1.58, 1.58, rc=0.05, na=2)
    bm, uv = C.new_bm(); C.prism(bm, liq, -(D - 0.11), D - 0.11, bevel=0.012, seg=2)
    ob = to_obj(bm, "Liquid", mt["liquid"])
    C.set_vcol(ob, lambda c: (lambda t: (0.55 + 0.45 * t, 0.62 + 0.38 * t, 0.7 + 0.3 * t))(min(1, max(0, (c.z - 0.2) / 1.4))))
    # silver collar
    P = [(0, 0, 2.0, 2), (0.28, 0.28, 2.0, 2), (0.295, 0.295, 2.02, 2), (0.295, 0.295, 2.04, 2), (0.27, 0.27, 2.05, 2),
         (0.295, 0.295, 2.07, 2), (0.295, 0.295, 2.12, 2), (0.27, 0.27, 2.14, 2), (0, 0, 2.14, 2)]
    bm, uv = C.new_bm(); C.revolve(bm, uv, C.resample(P, 0.01), seg=96, flute=56, flute_amp=0.012); C.finish(bm, "Collar", mt["chrome"], angle=math.radians(40))
    # crown cap
    prof = [(0, 0, 2.14, 2), (0.24, 0.24, 2.14, 2), (0.26, 0.26, 2.17, 2), (0.24, 0.24, 2.2, 2), (0.21, 0.21, 2.24, 2),
            (0.2, 0.2, 2.3, 2), (0.27, 0.27, 2.32, 2), (0.25, 0.25, 2.37, 2), (0.31, 0.31, 2.44, 2), (0.37, 0.37, 2.53, 2),
            (0.40, 0.40, 2.62, 2), (0.385, 0.385, 2.70, 2), (0.33, 0.33, 2.77, 2), (0.24, 0.24, 2.83, 2), (0.13, 0.13, 2.86, 2),
            (0.12, 0.12, 2.89, 2), (0.10, 0.10, 2.9, 2), (0.07, 0.07, 2.92, 2), (0.09, 0.09, 2.95, 2), (0.10, 0.10, 2.99, 2),
            (0.07, 0.07, 3.03, 2), (0.045, 0.045, 3.06, 2), (0.06, 0.06, 3.09, 2), (0.03, 0.03, 3.12, 2), (0, 0, 3.13, 2)]
    bm, uv = C.new_bm()
    def lobes(t, z):
        return 1 + (0.13 * (0.5 + 0.5 * math.cos(8 * t)) ** 2.2 if 2.4 < z < 2.86 else 0)
    C.revolve(bm, uv, C.resample(prof, 0.012), seg=160, fn=lobes)
    C.finish(bm, "Crown", mt["chrome"], angle=math.radians(45))
    # raised crown ribs (8 meridians) + pearl band
    bm, uv = C.new_bm()
    zs = [2.46 + i * 0.04 for i in range(10)]
    def rad(z):
        for (a, _, y0, _), (b, _, y1, _) in zip(prof, prof[1:]):
            if y0 <= z <= y1 and y1 > y0:
                return a + (b - a) * (z - y0) / (y1 - y0)
        return 0.1
    for k in range(8):
        th = math.tau * k / 8
        pts = [Vector((((rad(z)) * 1.13 + 0.012) * math.cos(th), ((rad(z)) * 1.13 + 0.012) * math.sin(th), z)) for z in zs]
        C.tube(bm, uv, pts, [0.016] * len(pts), 8, cap=True)
    for i in range(48):
        a = math.tau * i / 48
        ico = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.017)
        for v in ico["verts"]:
            v.co += Vector((0.275 * math.cos(a), 0.275 * math.sin(a), 2.335))
    C.finish(bm, "CrownRibs", mt["chrome"], angle=math.radians(45))
    # labels front & back
    for side, name in ((-1, "Front"), (1, "Back")):
        y = side * (D + 0.003)
        panel = C.arch_outline(0.50, 0.30, 1.22, 1.72, rc=0.04)
        frame = C.arch_outline(0.515, 0.285, 1.22, 1.74, rc=0.05)
        bm, uv = C.new_bm(); C.prism(bm, frame, y, y + side * 0.006); C.finish(bm, "Frame" + name, mt["silver"], angle=math.radians(40))
        bm, uv = C.new_bm(); C.prism(bm, panel, y + side * 0.004, y + side * 0.016, bevel=0.003, seg=2); C.finish(bm, "Panel" + name, mt["black"], angle=math.radians(40))
        bm, uv = C.new_bm()
        cy = y + side * 0.017
        emblem(bm, Vector((0, cy, 1.36)), 0.115, petals=18, w=0.017, l=0.052)
        # ring of dots around the rosette
        for i in range(36):
            a = math.tau * i / 36
            ico = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0065)
            for v in ico["verts"]:
                v.co += Vector((0.2 * math.cos(a), cy, 1.36 + 0.2 * math.sin(a)))
        # 'name' block letters + spec lines as thin silver bars
        for i, (w_, off) in enumerate(((0.06, -0.19), (0.04, -0.11), (0.07, -0.02), (0.05, 0.08), (0.06, 0.17))):
            bar(bm, off, cy, 0.86, w_, 0.09, 0.006)
        bar(bm, -0.1, cy, 0.58, 0.2, 0.016, 0.005); bar(bm, 0.14, cy, 0.58, 0.12, 0.016, 0.005)
        bar(bm, -0.13, cy, 0.5, 0.14, 0.016, 0.005); bar(bm, 0.12, cy, 0.5, 0.18, 0.016, 0.005)
        bar(bm, 0.0, cy, 0.4, 0.34, 0.012, 0.005)
        for v in bm.verts:
            if side > 0:
                v.co.x = -v.co.x
        C.finish(bm, "Emboss" + name, mt["silver"], angle=math.radians(40))


# ------------------------------------------------------------ bottle B
def lat(t, z, m=16, c=17.0):
    return (0.5 + 0.5 * math.cos(m * t + c * z)) * (0.5 + 0.5 * math.cos(m * t - c * z))


def fluted_bottle(mt):
    R = 0.62
    P = [(0, 0, 0, 2), (0.5, 0.5, 0.0, 2), (0.58, 0.58, 0.03, 2), (R, R, 0.08, 2), (R, R, 1.6, 2), (0.6, 0.6, 1.64, 2), (0.5, 0.5, 1.68, 2),
         (0.32, 0.32, 1.72, 2), (0, 0, 1.72, 2)]
    bm, uv = C.new_bm(); C.revolve(bm, uv, C.resample(P, 0.04), seg=224, flute=56, flute_amp=0.016)
    C.finish(bm, "GlassOuter", mt["glass"], angle=math.radians(40))
    Pi = [(0, 0, 0.2, 2), (0.5, 0.5, 0.2, 2), (0.53, 0.53, 0.24, 2), (0.53, 0.53, 1.5, 2), (0.47, 0.47, 1.58, 2), (0.28, 0.28, 1.66, 2), (0, 0, 1.66, 2)]
    bm, uv = C.new_bm(); C.revolve(bm, uv, C.resample(Pi, 0.05), seg=96); to_obj(bm, "GlassInner", mt["glass"], flip=True)
    Pl = [(0, 0, 0.23, 2), (0.5, 0.5, 0.23, 2), (0.515, 0.515, 0.27, 2), (0.515, 0.515, 1.32, 2), (0, 0, 1.32, 2)]
    bm, uv = C.new_bm(); C.revolve(bm, uv, C.resample(Pl, 0.05), seg=96)
    ob = to_obj(bm, "Liquid", mt["liquid2"])
    C.set_vcol(ob, lambda c: (lambda t: (0.5 + 0.5 * t, 0.6 + 0.4 * t, 0.7 + 0.3 * t))(min(1, max(0, (c.z - 0.2) / 1.2))))
    # gold base ring (closed torus-like profile)
    Pb = [(0.52, 0.52, 0.0, 2), (0.66, 0.66, 0.0, 2), (0.675, 0.675, 0.03, 2), (0.675, 0.675, 0.15, 2), (0.66, 0.66, 0.18, 2), (0.52, 0.52, 0.18, 2), (0.52, 0.52, 0.0, 2)]
    bm, uv = C.new_bm()
    C.revolve(bm, uv, C.resample(Pb, 0.012), seg=160, fn=lambda t, z: 1 + 0.018 * abs(math.sin(24 * t)) * (1 if 0.04 < z < 0.14 else 0))
    C.finish(bm, "BaseRing", mt["gold"], angle=math.radians(45))
    # gold dome cap with diamond lattice (grooves darkened via vertex colour)
    pts = [(0.60, 0.60, 1.62, 2), (0.675, 0.675, 1.62, 2), (0.69, 0.69, 1.65, 2), (0.69, 0.69, 1.78, 2), (0.675, 0.675, 1.8, 2)]
    for i in range(1, 41):
        t = i / 40
        z = 1.8 + 0.34 * t
        r = 0.27 + (0.675 - 0.27) * math.sqrt(max(0.0, 1 - t * t))
        pts.append((r, r, z, 2))
    pts += [(0.25, 0.25, 2.16, 2), (0.25, 0.25, 2.2, 2), (0.31, 0.31, 2.22, 2), (0.31, 0.31, 2.26, 2)]
    for i in range(1, 25):
        t = i / 24
        r = 0.31 + 0.1 * math.sin(math.pi * t ** 0.85) - 0.07 * t ** 2.4
        pts.append((r, r, 2.26 + 0.38 * t, 2))
    pts += [(0.26, 0.26, 2.66, 2), (0.34, 0.34, 2.68, 2), (0.35, 0.35, 2.73, 2), (0.14, 0.14, 2.75, 2), (0.14, 0.14, 2.78, 2)]
    for i in range(1, 17):
        a = math.pi * i / 16
        r = 0.1 * math.sin(a) + 1e-4
        pts.append((r, r, 2.78 + 0.1 * (1 - math.cos(a)) * 0.5 + 0.05 * (1 - math.cos(a)), 2))
    pts.append((0, 0, 2.99, 2))
    def lattice(t, z):
        if 1.82 < z < 2.15:
            return 1 + 0.09 * lat(t, z, 18, 20.0) ** 0.8
        if 2.3 < z < 2.6:
            return 1 + 0.08 * lat(t, z, 14, 22.0) ** 0.8
        return 1
    bm, uv = C.new_bm(); C.revolve(bm, uv, C.resample(pts, 0.012), seg=180, fn=lattice)
    ob = C.finish(bm, "Dome", mt["gold_lat"], angle=math.radians(50))
    def lat_col(c):
        z = c.z; t = math.atan2(c.y, c.x)
        if 1.82 < z < 2.15: l = lat(t, z, 18, 20.0)
        elif 2.3 < z < 2.6: l = lat(t, z, 14, 22.0)
        else: return (1, 1, 1)
        g = 0.06 + 0.94 * min(1, l * 2.2)
        return (g, g, g)
    C.set_vcol(ob, lat_col)
    # medallion (front & back)
    for side, name in ((-1, "Front"), (1, "Back")):
        yv = side * (R + 0.012)
        bm, uv = C.new_bm()
        C.revolve(bm, uv, [(0, 0, 0, 2), (0.24, 0.24, 0, 2), (0.245, 0.245, 0.012, 2), (0.225, 0.225, 0.02, 2), (0.0, 0.0, 0.02, 2)], seg=96)
        for v in bm.verts:
            v.co = Matrix.Rotation(math.pi / 2 * (-side), 3, "X") @ v.co + Vector((0, yv, 0.98))
        C.finish(bm, "Medal" + name, mt["bronze"], angle=math.radians(40))
        bm, uv = C.new_bm()
        cy = yv + side * 0.022
        for i in range(16):  # dark petal cut-outs
            a = math.tau * i / 16
            ico = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
            Rm = Matrix.Rotation(a, 3, "Y")
            for v in ico["verts"]:
                v.co = Vector((0, cy, 0.98)) + Rm @ Vector((v.co.x * 0.015, v.co.y * 0.004, v.co.z * 0.048 + 0.12))
        ico = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in ico["verts"]:
            v.co = Vector((0, cy, 0.98)) + Vector((v.co.x * 0.04, v.co.y * 0.004, v.co.z * 0.04))
        bar(bm, 0, cy, 0.82, 0.16, 0.022, 0.004)
        for v in bm.verts:
            if side > 0:
                v.co.x = -v.co.x
        C.finish(bm, "MedalInk" + name, mt["ink"], angle=math.radians(40))


for name, fn in (("bottle_arch", arch_bottle), ("bottle_fluted", fluted_bottle)):
    C.reset(); fn(mats()); C.export(name, draco=True)
