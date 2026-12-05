"""Perfume bottles -> public/models/bottle_square.glb, bottle_round.glb (Z-up in Blender, base at z=0)."""
import math, os, sys
if os.environ.get("PYLIB"):
    sys.path.insert(0, os.environ["PYLIB"])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Matrix
import common as C

GOLD = (0.80, 0.52, 0.17); SILVER = (0.78, 0.80, 0.82)


def mats():
    return dict(
        glass=C.material("Glass", color=(0.92, 1.0, 0.96), rough=0.02, alpha=0.16, ior=1.5, double=True),
        liquid=C.material("Liquid", color=(0.75, 0.30, 0.03), rough=0.08, alpha=0.96),
        liquid2=C.material("Liquid2", color=(0.12, 0.36, 0.08), rough=0.08, alpha=0.96),
        gold=C.material("Gold", color=GOLD, rough=0.2, metal=1.0),
        silver=C.material("Silver", color=SILVER, rough=0.18, metal=1.0),
        enamel=C.material("Enamel", color=(0.008, 0.06, 0.03), rough=0.22, coat=0.8),
        tube=C.material("DipTube", color=(0.9, 1, 0.95), rough=0.1, alpha=0.35),
    )


def emblem(bm, uv, center, radius, mtx):
    """12-petal emblem (matches the site logo) facing +Y in local space."""
    for i in range(12):
        a = math.tau * i / 12
        ico = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        r = Matrix.Rotation(a, 4, "Y")
        for v in ico["verts"]:
            p = Vector((v.co.x * 0.014, v.co.y * 0.004, v.co.z * 0.04)) + Vector((0, 0, radius))
            v.co = mtx @ (Matrix.Translation(center) @ r @ p)
    ico = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.028)
    for v in ico["verts"]:
        v.co = mtx @ (center + Vector((v.co.x, v.co.y * 0.15, v.co.z)))


def square(mt):
    P = [(0,0,0,2),(0.55,0.34,0.0,4),(0.60,0.38,0.02,4.5),(0.62,0.40,0.06,4.5),(0.62,0.40,1.30,4.5),
         (0.60,0.385,1.42,4.2),(0.50,0.33,1.52,3.5),(0.34,0.26,1.60,2.6),(0.22,0.22,1.66,2.1),
         (0.20,0.20,1.80,2),(0.23,0.23,1.83,2),(0.23,0.23,1.88,2),(0.20,0.20,1.89,2),
         (0.15,0.15,1.89,2),(0.15,0.15,1.70,2),(0.18,0.18,1.62,2.2),(0.44,0.28,1.50,3.5),(0.54,0.34,1.40,4.2),
         (0.54,0.34,0.20,4.5),(0.50,0.31,0.16,4.5),(0,0,0.16,2)]
    bm, uv = C.new_bm(); C.revolve(bm, uv, P); C.finish(bm, "Glass", mt["glass"], angle=math.radians(35))
    L = [(0,0,0.21,2),(0.48,0.30,0.21,4.5),(0.525,0.33,0.24,4.5),(0.525,0.33,1.27,4.5),(0.50,0.315,1.30,4.5),(0,0,1.30,2)]
    bm, uv = C.new_bm(); C.revolve(bm, uv, L); C.finish(bm, "Liquid", mt["liquid"], angle=math.radians(35))
    cap = [(0,0,1.86,2),(0.27,0.27,1.86,2),(0.285,0.285,1.88,2),(0.285,0.285,2.44,2),(0.265,0.265,2.5,2),(0,0,2.5,2)]
    bm, uv = C.new_bm(); C.revolve(bm, uv, cap, flute=18, flute_amp=0.03); C.finish(bm, "Cap", mt["gold"], angle=math.radians(40))
    col = [(0,0,1.78,2),(0.26,0.26,1.78,2),(0.26,0.26,1.88,2),(0,0,1.88,2)]
    bm, uv = C.new_bm(); C.revolve(bm, uv, col); C.finish(bm, "Collar", mt["silver"], angle=math.radians(40))
    tb = [(0,0,0.22,2),(0.012,0.012,0.22,2),(0.012,0.012,1.85,2),(0,0,1.85,2)]
    bm, uv = C.new_bm(); C.revolve(bm, uv, tb, seg=12); C.finish(bm, "DipTube", mt["tube"])
    # label plate + emblem on the front (-Y face)
    bm, uv = C.new_bm()
    plate = [(0,0,0.0,2),(0.30,0.012,0.0,5),(0.30,0.012,0.5,5),(0,0,0.5,2)]
    C.revolve(bm, uv, plate, seg=48)
    for v in bm.verts: v.co = Vector((v.co.x, -0.405 + v.co.y * 0.3 - 0.0, 0.5 + v.co.z))
    C.finish(bm, "Label", mt["enamel"], angle=math.radians(40))
    bm, uv = C.new_bm()
    emblem(bm, uv, Vector((0, 0, 0)), 0.085, Matrix.Identity(4))
    for v in bm.verts: v.co = Vector((v.co.x, -0.418 - abs(v.co.y) * 0, 0.75 + v.co.z))
    C.finish(bm, "Emblem", mt["gold"], angle=math.radians(40))


def round_(mt):
    FL = dict(flute=24, flute_amp=0.03)
    P = [(0,0,0,2),(0.46,0.46,0.0,2),(0.5,0.5,0.04,2),(0.5,0.5,1.45,2),(0.46,0.46,1.55,2),(0.3,0.3,1.64,2),
         (0.2,0.2,1.70,2),(0.2,0.2,1.78,2),(0.15,0.15,1.78,2),(0.15,0.15,1.64,2),(0.28,0.28,1.54,2),
         (0.44,0.44,1.46,2),(0.44,0.44,0.16,2),(0,0,0.16,2)]
    bm, uv = C.new_bm(); C.revolve(bm, uv, P, **FL); C.finish(bm, "Glass", mt["glass"], angle=math.radians(35))
    L = [(0,0,0.17,2),(0.43,0.43,0.17,2),(0.43,0.43,1.2,2),(0,0,1.2,2)]
    bm, uv = C.new_bm(); C.revolve(bm, uv, L); C.finish(bm, "Liquid", mt["liquid2"], angle=math.radians(35))
    col = [(0,0,1.76,2),(0.27,0.27,1.76,2),(0.27,0.27,1.96,2),(0.2,0.2,1.98,2),(0,0,1.98,2)]
    bm, uv = C.new_bm(); C.revolve(bm, uv, col, flute=36, flute_amp=0.02); C.finish(bm, "Collar", mt["silver"], angle=math.radians(40))
    pump = [(0,0,1.98,2),(0.13,0.13,1.98,2),(0.13,0.13,2.26,2),(0.17,0.17,2.28,2),(0.17,0.17,2.38,2),(0,0,2.38,2)]
    bm, uv = C.new_bm(); C.revolve(bm, uv, pump); C.finish(bm, "Pump", mt["silver"], angle=math.radians(40))
    noz = [(0,0,0,2),(0.03,0.03,0,2),(0.03,0.03,0.12,2),(0,0,0.12,2)]
    bm, uv = C.new_bm(); C.revolve(bm, uv, noz, seg=16)
    for v in bm.verts: v.co = Vector((v.co.z + 0.15, v.co.y, 2.32 + v.co.x))
    C.finish(bm, "Nozzle", mt["enamel"])
    tb = [(0,0,0.19,2),(0.012,0.012,0.19,2),(0.012,0.012,1.98,2),(0,0,1.98,2)]
    bm, uv = C.new_bm(); C.revolve(bm, uv, tb, seg=12); C.finish(bm, "DipTube", mt["tube"])
    bm, uv = C.new_bm(); C.revolve(bm, uv, [(0,0,0,2),(0.17,0.17,0,2),(0.17,0.17,0.012,2),(0,0,0.012,2)], seg=48)
    for v in bm.verts: v.co = Vector((v.co.x, -0.50 - v.co.z, 0.72 + v.co.y))
    C.finish(bm, "Label", mt["enamel"], angle=math.radians(40))
    bm, uv = C.new_bm()
    emblem(bm, uv, Vector((0, 0, 0)), 0.1, Matrix.Identity(4))
    for v in bm.verts: v.co = Vector((v.co.x, -0.505, 0.72 + v.co.z))
    C.finish(bm, "Emblem", mt["gold"], angle=math.radians(40))


for name, fn in (("bottle_square", square), ("bottle_round", round_)):
    C.reset(); fn(mats()); C.export(name)
