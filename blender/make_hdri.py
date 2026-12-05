"""Procedural studio HDRI (softboxes, warm shelf LED strips, green rim) -> public/hdri/studio.hdr
Run: blender -b -P blender/make_hdri.py
"""
import math, os
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "public", "hdri", "studio.hdr")
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 24
sc.cycles.use_denoising = False
sc.render.resolution_x, sc.render.resolution_y = 2048, 1024

w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.05, 0.058, 0.05, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0


def panel(name, loc, size, color, power, look_at=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    sx, sy = size[0] / 2, size[1] / 2
    me.from_pydata([(-sx, -sy, 0), (sx, -sy, 0), (sx, sy, 0), (-sx, sy, 0)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(look_at) - Vector(loc)).to_track_quat("Z", "Y").to_euler()
    m = bpy.data.materials.new(name); m.use_nodes = True
    n = m.node_tree.nodes; n.remove(n["Principled BSDF"])
    e = n.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*color, 1); e.inputs["Strength"].default_value = power
    m.node_tree.links.new(e.outputs[0], n["Material Output"].inputs["Surface"])
    me.materials.append(m)


D = 10
# big overhead softbox (warm key)
panel("top", (0, 0, 9), (9, 9), (1.0, 0.86, 0.66), 14)
# tall front-left strip (neutral white) - gives the long vertical glass highlight
panel("fl", (-6, -7, 2.5), (2.2, 9), (1.0, 0.98, 0.95), 26)
# front-right strip (warm gold)
panel("fr", (7, -6, 2.0), (1.6, 8), (1.0, 0.78, 0.45), 18)
# back rim strips (cool green) for edge light
panel("rl", (-8, 6, 2.5), (1.4, 8), (0.55, 1.0, 0.7), 22)
panel("rr", (8, 5, 2.5), (1.4, 8), (0.7, 1.0, 0.8), 16)
# warm shelf LED strips behind (like the product photos)
for i, z in enumerate((0.2, 2.0, 4.2)):
    panel(f"led{i}", (0, 11, z), (22, 0.28), (1.0, 0.8, 0.5), 38)
# floor bounce
panel("floor", (0, 0, -3), (16, 16), (0.55, 0.45, 0.3), 1.4, look_at=(0, 0, 0))
# small hot kicker to give sparkling facets
panel("kick", (3, -9, 6), (0.8, 0.8), (1, 1, 1), 120)

cam = bpy.data.cameras.new("c"); cam.type = "PANO"
try:
    cam.panorama_type = "EQUIRECTANGULAR"
except Exception:
    cam.cycles.panorama_type = "EQUIRECTANGULAR"
co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
co.rotation_euler = (math.pi / 2, 0, 0)
sc.render.image_settings.file_format = "HDR"
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("HDRI", OUT, os.path.getsize(OUT) // 1024, "KB")
