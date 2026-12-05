"""Bukhoor set: lacquer jar with gold lid + footed gold incense burner with glowing coal and frankincense
-> public/models/bukhoor.glb      blender -b -P blender/make_bukhoor.py
Layout (Blender, Z-up): jar at x=-0.85, burner at x=+0.95 (y=-0.1). Base at z=0."""
import math, os, sys, random
if os.environ.get("PYLIB"):
    sys.path.insert(0, os.environ["PYLIB"])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Matrix, noise
import common as C

C.reset()
rnd = random.Random(8)
GOLD = (0.83, 0.50, 0.14)
M = dict(
    lacquer=C.material("Lacquer", color=(0.035, 0.014, 0.007), rough=0.1, coat=1.0),
    gold=C.material("Gold", color=GOLD, rough=0.16, metal=1.0),
    gold_lat=C.material("GoldLattice", color=GOLD, rough=0.2, metal=1.0, vcol=True),
    coal=C.material("Coal", color=(0.05, 0.015, 0.008), rough=0.9, emit=((1.0, 0.2, 0.03), 2.2)),
    resin=C.material("ResinPale", color=(0.85, 0.74, 0.42), rough=0.3, coat=0.5),
)


def shift(bm, dx, dy):
    for v in bm.verts:
        v.co.x += dx; v.co.y += dy


# ---------------------------------------------------------------- jar
JX = -0.85
P = [(0, 0, 0, 2), (0.72, 0.72, 0, 2), (0.76, 0.76, 0.04, 2), (0.76, 0.76, 0.9, 2), (0.72, 0.72, 0.96, 2), (0, 0, 0.96, 2)]
bm, uv = C.new_bm(); C.revolve(bm, uv, C.resample(P, 0.03), seg=128); shift(bm, JX, 0)
C.finish(bm, "Jar", M["lacquer"], angle=math.radians(40))
lid = [(0, 0, 0.94, 2), (0.80, 0.80, 0.94, 2), (0.82, 0.82, 0.97, 2), (0.82, 0.82, 1.2, 2), (0.79, 0.79, 1.23, 2), (0.6, 0.6, 1.25, 2),
       (0.5, 0.5, 1.23, 2), (0.5, 0.5, 1.26, 2), (0, 0, 1.26, 2)]
bm, uv = C.new_bm(); C.revolve(bm, uv, C.resample(lid, 0.02), seg=160, flute=48, flute_amp=0.012); shift(bm, JX, 0)
C.finish(bm, "JarLid", M["gold"], angle=math.radians(40))
band = [(0.755, 0.755, 0.2, 2), (0.775, 0.775, 0.21, 2), (0.775, 0.775, 0.25, 2), (0.755, 0.755, 0.26, 2), (0.755, 0.755, 0.2, 2)]
bm, uv = C.new_bm(); C.revolve(bm, uv, band, seg=128); shift(bm, JX, 0)
C.finish(bm, "JarBandLow", M["gold"], angle=math.radians(40))
band2 = [(0.755, 0.755, 0.72, 2), (0.775, 0.775, 0.73, 2), (0.775, 0.775, 0.77, 2), (0.755, 0.755, 0.78, 2), (0.755, 0.755, 0.72, 2)]
bm, uv = C.new_bm(); C.revolve(bm, uv, band2, seg=128); shift(bm, JX, 0)
C.finish(bm, "JarBandHigh", M["gold"], angle=math.radians(40))
bm, uv = C.new_bm()          # rosette medallion on the front (-Y)
for i in range(18):
    a = math.tau * i / 18
    ico = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    R = Matrix.Rotation(a, 3, "Y")
    for v in ico["verts"]:
        v.co = Vector((JX, -0.78, 0.49)) + R @ Vector((v.co.x * 0.02, v.co.y * 0.006, v.co.z * 0.075 + 0.17))
ico = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
for v in ico["verts"]:
    v.co = Vector((JX, -0.78, 0.49)) + Vector((v.co.x * 0.05, v.co.y * 0.012, v.co.z * 0.05))
for i in range(40):
    a = math.tau * i / 40
    ico = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.01)
    for v in ico["verts"]:
        v.co += Vector((JX + 0.3 * math.cos(a), -0.78, 0.49 + 0.3 * math.sin(a)))
C.finish(bm, "JarEmblem", M["gold"], angle=math.radians(40))

# ---------------------------------------------------------------- burner
BX, BY = 0.95, -0.1


def lat(t, z, m=16, c=18.0):
    return (0.5 + 0.5 * math.cos(m * t + c * z)) * (0.5 + 0.5 * math.cos(m * t - c * z))


prof = [(0.0, 0.0, 0.0, 2), (0.34, 0.34, 0.0, 2), (0.36, 0.36, 0.03, 2), (0.33, 0.33, 0.08, 2), (0.2, 0.2, 0.11, 2), (0.09, 0.09, 0.16, 2),
        (0.07, 0.07, 0.3, 2), (0.14, 0.14, 0.34, 2), (0.09, 0.09, 0.38, 2), (0.3, 0.3, 0.42, 2), (0.5, 0.5, 0.5, 2), (0.6, 0.6, 0.62, 2),
        (0.63, 0.63, 0.72, 2), (0.66, 0.66, 0.75, 2), (0.66, 0.66, 0.78, 2), (0.6, 0.6, 0.78, 2), (0.56, 0.56, 0.72, 2),
        (0.5, 0.5, 0.62, 2), (0.36, 0.36, 0.52, 2), (0.0, 0.0, 0.46, 2)]
def relief(t, z):
    return 1 + (0.06 * lat(t, z, 20, 26.0) ** 0.8 if 0.44 < z < 0.72 else 0)
bm, uv = C.new_bm(); C.revolve(bm, uv, C.resample(prof, 0.012), seg=200, fn=relief); shift(bm, BX, BY)
ob = C.finish(bm, "Burner", M["gold_lat"], angle=math.radians(50))
def col(c):
    z = c.z; t = math.atan2(c.y - BY, c.x - BX)
    if 0.44 < z < 0.72:
        g = 0.12 + 0.88 * min(1, lat(t, z, 20, 26.0) * 2.2); return (g, g, g)
    return (1, 1, 1)
C.set_vcol(ob, col)
# glowing coal: lumpy dome in the bowl
bm, uv = C.new_bm()
ico = bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
for v in ico["verts"]:
    p = v.co.copy()
    p *= 1 + 0.25 * noise.noise(p * 3 + Vector((1, 2, 3))) + 0.08 * noise.noise(p * 9)
    v.co = Vector((p.x * 0.4 + BX, p.y * 0.4 + BY, max(p.z, -0.1) * 0.2 + 0.7))
C.finish(bm, "Coal", M["coal"])
# frankincense tears on and around the coal
bm, uv = C.new_bm()
for k in range(9):
    a = rnd.random() * math.tau; r = rnd.uniform(0.0, 0.3)
    s = rnd.uniform(0.045, 0.085)
    c0 = Vector((BX + r * math.cos(a), BY + r * math.sin(a), 0.78 + rnd.uniform(0, 0.05)))
    ico = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in ico["verts"]:
        q = v.co.copy(); q *= 1 + 0.3 * noise.noise(q * 2.2 + Vector((k, 0, 0)))
        v.co = Vector((q.x * 1.2, q.y * 0.95, q.z * 0.8)) * s + c0
for k in range(5):   # loose pieces on the display block beside the burner
    c0 = Vector((rnd.uniform(0.0, 0.35), rnd.uniform(-0.9, -0.55), 0.04))
    ico = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    s = rnd.uniform(0.045, 0.08)
    for v in ico["verts"]:
        q = v.co.copy(); q *= 1 + 0.3 * noise.noise(q * 2.2 + Vector((k, 5, 0)))
        v.co = Vector((q.x * 1.2, q.y * 0.95, q.z * 0.8)) * s + c0
C.finish(bm, "Frankincense", M["resin"])
C.export("bukhoor", draco=True)
