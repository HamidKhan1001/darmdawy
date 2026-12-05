"""Render a quick turntable-style preview of a GLB:  blender -b -P preview.py -- model.glb out.png [azimuth] [elev] [dist] [target_z]"""
import math
import os
import sys

if os.environ.get("PYLIB"):
    sys.path.insert(0, os.environ["PYLIB"])

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
glb, out = argv[0], argv[1]
az = float(argv[2]) if len(argv) > 2 else 25
el = float(argv[3]) if len(argv) > 3 else 12
dist = float(argv[4]) if len(argv) > 4 else 9
tz = float(argv[5]) if len(argv) > 5 else 1.4
hdr = argv[6] if len(argv) > 6 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = int(os.environ.get("SAMPLES", 48))
sc.cycles.sample_clamp_indirect = 8
sc.cycles.sample_clamp_direct = 20
sc.cycles.use_denoising = True
sc.render.resolution_x = sc.render.resolution_y = 800
sc.render.film_transparent = False

w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.015, 0.045, 0.03, 1)
bg.inputs["Strength"].default_value = 1.0


if hdr:
    n = w.node_tree.nodes
    env = n.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(hdr)
    w.node_tree.links.new(env.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0


def light(kind, loc, energy, color, size=3):
    d = bpy.data.lights.new("l", kind)
    d.energy = energy
    d.color = color
    if kind == "AREA":
        d.size = size
    ob = bpy.data.objects.new("l", d)
    ob.location = loc
    sc.collection.objects.link(ob)
    ob.rotation_euler = (Vector((0, 0, tz)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


if not hdr:
    light("AREA", (4, -5, 6), 900, (1, 0.88, 0.7), 4)
    light("AREA", (-6, -2, 3), 350, (0.75, 0.9, 1), 5)
    light("AREA", (0, 5, 5), 500, (0.8, 1, 0.85), 5)

cam = bpy.data.cameras.new("c")
cam.lens = 70
co = bpy.data.objects.new("c", cam)
sc.collection.objects.link(co)
sc.camera = co
a, e = math.radians(az), math.radians(el)
co.location = (dist * math.sin(a) * math.cos(e), -dist * math.cos(a) * math.cos(e), tz + dist * math.sin(e))
co.rotation_euler = (Vector((0, 0, tz)) - co.location).to_track_quat("-Z", "Y").to_euler()

sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("RENDERED", out)
