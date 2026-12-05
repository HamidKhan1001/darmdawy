"""Shared helpers for the Dar Madawi Blender asset scripts.

Run via:  blender -b -P blender/make_tree.py   (see blender/README.md)
Only uses bpy + numpy (both ship with Blender).
"""
import math
import os

import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, noise

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "public", "models")
TEX = os.environ.get("TEX_DIR", "/private/tmp/claude-501/s/984940210813/scratchpad/tex")
os.makedirs(OUT, exist_ok=True)
os.makedirs(TEX, exist_ok=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ----------------------------------------------------------------- textures
def fbm(h, w, seed, p=1.2, ax=1.0, ay=1.0):
    """Tileable 1/f noise in 0..1 (FFT based). ax/ay >1 suppress detail along that axis."""
    rng = np.random.default_rng(seed)
    F = np.fft.fft2(rng.standard_normal((h, w)))
    fy = np.fft.fftfreq(h)[:, None] * h * ay
    fx = np.fft.fftfreq(w)[None, :] * w * ax
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1.0
    a = np.real(np.fft.ifft2(F * f ** (-p)))
    lo, hi = np.percentile(a, 1), np.percentile(a, 99)
    return np.clip((a - lo) / (hi - lo), 0, 1)


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(c0, c1, t):
    c0 = np.asarray(c0, dtype=np.float32)
    c1 = np.asarray(c1, dtype=np.float32)
    return c0 + (c1 - c0) * t[..., None]


def normal_from_height(hgt, strength=3.0):
    dx = np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)
    dy = np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)
    n = np.dstack([-dx * strength, -dy * strength, np.ones_like(hgt)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def srgb(c):
    """Hex-ish sRGB triple (0..1) -> kept as-is; textures are authored directly in sRGB."""
    return c


def save_image(name, rgb, data=False):
    h, w, _ = rgb.shape
    rgba = np.dstack([np.clip(rgb, 0, 1), np.ones((h, w))]).astype(np.float32)
    img = bpy.data.images.new(name, w, h, alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = os.path.join(TEX, name + ".png")
    img.file_format = "PNG"
    img.save()
    img.colorspace_settings.name = "Non-Color" if data else "sRGB"
    return img


# ---------------------------------------------------------------- materials
def material(name, color=(1, 1, 1), tex=None, nrm=None, nrm_strength=1.0, rough=0.5, metal=0.0,
             alpha=1.0, double=False, coat=0.0, emit=None, ior=None, trans=0.0, vcol=False, sheen=0.0, vcol_alpha=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Alpha"].default_value = alpha
    if coat:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.05
    if ior:
        bsdf.inputs["IOR"].default_value = ior
    if emit:
        bsdf.inputs["Emission Color"].default_value = (*emit[0], 1)
        bsdf.inputs["Emission Strength"].default_value = emit[1]
    if trans:
        bsdf.inputs["Transmission Weight"].default_value = trans
    if sheen:
        bsdf.inputs["Sheen Weight"].default_value = sheen
    src = None
    if tex is not None:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = tex
        src = t.outputs["Color"]
    if vcol:
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "Col"
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        if src is None:
            mx.inputs["A"].default_value = (*color, 1)
        else:
            nt.links.new(src, mx.inputs["A"])
        nt.links.new(vc.outputs["Color"], mx.inputs["B"])
        src = mx.outputs["Result"]
        if vcol_alpha:
            nt.links.new(vc.outputs["Alpha"], bsdf.inputs["Alpha"])
            alpha = 0.99
    if src is not None:
        nt.links.new(src, bsdf.inputs["Base Color"])
    if nrm is not None:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = nrm
        n = nt.nodes.new("ShaderNodeNormalMap")
        n.inputs["Strength"].default_value = nrm_strength
        nt.links.new(t.outputs["Color"], n.inputs["Color"])
        nt.links.new(n.outputs["Normal"], bsdf.inputs["Normal"])
    if alpha < 1.0 or vcol_alpha:
        try:
            m.blend_method = "BLEND"
        except Exception:
            pass
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    m.use_backface_culling = not double
    return m


# ----------------------------------------------------------------- geometry
def new_bm():
    bm = bmesh.new()
    return bm, bm.loops.layers.uv.new("UVMap")


def finish(bm, name, mat, smooth=True, angle=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if mat:
        me.materials.append(mat)
    if angle is not None:
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=angle)
        ob.select_set(False)
    return ob


def tube(bm, uv, pts, radii, sides=12, amp=0.0, freq=2.0, ridge=0.0, nridge=7, seed=0.0,
         tile=0.55, cap=True):
    """Swept tube along polyline `pts` with per-point radius. Returns ring frames."""
    n = len(pts)
    t = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
    nn = t[0].cross(Vector((0, 0, 1)))
    if nn.length < 1e-3:
        nn = Vector((1, 0, 0))
    nn.normalize()
    frames = []
    for i in range(n):
        nn = (nn - t[i] * nn.dot(t[i])).normalized()
        frames.append((nn.copy(), t[i].cross(nn)))
    rmax = max(radii)
    umax = max(1, round(2 * math.pi * rmax / tile))
    rings, vs, acc = [], [], 0.0
    avg_r = sum(radii) / n
    for i in range(n):
        if i:
            acc += (pts[i] - pts[i - 1]).length
        nv, bv = frames[i]
        ring = []
        for j in range(sides):
            a = 2 * math.pi * j / sides
            d = nv * math.cos(a) + bv * math.sin(a)
            r = radii[i]
            if amp or ridge:
                g = noise.noise(pts[i] * freq + d * 0.4 + Vector((seed, seed * 0.5, 0)))
                r *= 1 + amp * g + ridge * math.cos(nridge * a + 3 * noise.noise(pts[i] * 1.3 + Vector((seed, 0, 1))))
            ring.append(bm.verts.new(pts[i] + d * r))
        rings.append(ring)
        vs.append(acc / (2 * math.pi * avg_r / umax))
        frames[i] = (nv, bv, radii[i])
    for i in range(n - 1):
        for j in range(sides):
            j1 = (j + 1) % sides
            f = bm.faces.new((rings[i][j], rings[i][j1], rings[i + 1][j1], rings[i + 1][j]))
            u0, u1 = umax * j / sides, umax * (j + 1) / sides
            for lp, (u, v) in zip(f.loops, [(u0, vs[i]), (u1, vs[i]), (u1, vs[i + 1]), (u0, vs[i + 1])]):
                lp[uv].uv = (u, v)
    if cap:
        f = bm.faces.new(rings[-1][::-1])
        for lp in f.loops:
            lp[uv].uv = (0.5, 0.5)
    return frames


def revolve(bm, uv, prof, seg=96, flute=0, flute_amp=0.0, y0=0.0, fn=None):
    """Lathe a super-ellipse cross-section. prof = [(a, b, y, n)]; keep order
    outside-bottom -> up -> rim -> down inside so normals face outward."""
    rings = []
    for (a, b, y, e) in prof:
        ring = []
        for j in range(seg):
            t = 2 * math.pi * j / seg
            c, s = math.cos(t), math.sin(t)
            k = 1 + (flute_amp * math.cos(flute * t) if flute and a > 0.05 else 0)
            if fn is not None and a > 0.02:
                k *= fn(t, y)
            x = a * k * math.copysign(abs(c) ** (2 / e), c)
            z = b * k * math.copysign(abs(s) ** (2 / e), s)
            ring.append(bm.verts.new((x, z, y + y0)))
        rings.append(ring)
    # Blender is Z-up: verts were built as (x, depth, height) so +Z is the bottle's up axis.
    for i in range(len(prof) - 1):
        for j in range(seg):
            j1 = (j + 1) % seg
            try:
                f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j1], rings[i][j1]))
            except ValueError:
                continue
            for lp, (u, v) in zip(f.loops, [(j / seg, i), (j / seg, i + 1), ((j + 1) / seg, i + 1), ((j + 1) / seg, i)]):
                lp[uv].uv = (u, v * 0.1)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return rings


def add_geo(bm, uv, verts, faces, uvs, mtx):
    vv = [bm.verts.new(mtx @ Vector(p)) for p in verts]
    for fi in faces:
        try:
            f = bm.faces.new([vv[i] for i in fi])
        except ValueError:
            continue
        for lp, i in zip(f.loops, fi):
            lp[uv].uv = uvs[i]


def export(name, ob_names=None, draco=False):
    path = os.path.join(OUT, name + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", export_image_format="JPEG", export_jpeg_quality=90,
        export_apply=True, export_yup=True, export_cameras=False, export_lights=False,
        export_draco_mesh_compression_enable=draco, export_draco_mesh_compression_level=6,
        export_draco_position_quantization=14, export_draco_normal_quantization=10, export_draco_texcoord_quantization=12,
    )
    print("EXPORTED", path, os.path.getsize(path) // 1024, "KB")
    return path


def resample(prof, step):
    """Linear-resample a (a,b,y,n) profile so lathe relief has enough rings."""
    out = [prof[0]]
    for p, q in zip(prof, prof[1:]):
        d = max(abs(q[2] - p[2]), abs(q[0] - p[0]), abs(q[1] - p[1]))
        k = max(1, int(d / step))
        for i in range(1, k + 1):
            t = i / k
            out.append(tuple(p[j] + (q[j] - p[j]) * t for j in range(4)))
    return out


def arch_outline(w, zb, zs, zt, rc=0.08, nc=6, na=36):
    """CCW outline in (x, z): flat bottom with rounded corners, straight sides, elliptical arch top."""
    pts = []
    for i in range(nc + 1):
        a = -math.pi / 2 + (math.pi / 2) * i / nc
        pts.append((w - rc + rc * math.cos(a), zb + rc + rc * math.sin(a)))
    for i in range(1, na):
        a = math.pi * i / na
        pts.append((w * math.cos(a), zs + (zt - zs) * math.sin(a)))
    for i in range(nc + 1):
        a = math.pi + (math.pi / 2) * i / nc
        pts.append((-w + rc + rc * math.cos(a), zb + rc + rc * math.sin(a)))
    return pts


def prism(bm, pts, y0, y1, bevel=0.0, seg=3):
    """Extrude an (x,z) outline between y0..y1 (closed, optional bevel on the two caps)."""
    f = [bm.verts.new((x, y0, z)) for x, z in pts]
    b = [bm.verts.new((x, y1, z)) for x, z in pts]
    n = len(pts)
    ff = bm.faces.new(f)
    fb = bm.faces.new(b[::-1])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((f[i], f[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel:
        edges = [e for e in bm.edges if (all(v.co.y == y0 for v in e.verts) or all(v.co.y == y1 for v in e.verts))]
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=seg, profile=0.6, affect="EDGES")
    return ff, fb


def set_vcol(ob, fn):
    """Attach a vertex colour layer 'Col' from fn(co)->(r,g,b)."""
    me = ob.data
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for i, v in enumerate(me.vertices):
        r, g, b = fn(v.co)
        ca.data[i].color = (r, g, b, 1.0)
