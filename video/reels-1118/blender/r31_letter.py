"""ノートの手紙を、窓ぎわで撮った写真のように描く（2026年のふりかえりの表紙。2026-12-31 運営「こうゆうのがいい」）。
  <blendervenv>/bin/python blender/r31_letter.py <紙の絵 letter.png> <出力.png> [倍率%] [サンプル数]
紙はゆるくたわんだ板。左上のやわらかい窓の光と、右下の暗がり。紙の外は写さない。"""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chibi_lib import *
from mathutils import noise as mn, Vector
SRC, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); PCT = int(sys.argv[3]) if len(sys.argv) > 3 else 100; SMP = int(sys.argv[4]) if len(sys.argv) > 4 else 64
sc, M = init(24); Rd = math.radians; W, H = 4.0, 5.0; nx, ny = 160, 200; V, F, UV = [], [], []
for j in range(ny + 1):
    for i in range(nx + 1):
        u, v = i / nx, j / ny; x, y = (u - .5) * W, (v - .5) * H
        z = .10 * math.sin(u * 2.4 + .4) + .05 * math.cos(v * 3.0 + .5) + .035 * mn.noise(Vector((x * .55, y * .42, 1.3))) + .010 * mn.noise(Vector((x * 1.7, y * 1.5, 4))) + .10 * max(0, u - .82) ** 1.5; V.append((x, y, z)); UV.append((u, v))
for j in range(ny):
    for i in range(nx): a = j * (nx + 1) + i; F.append((a, a + 1, a + nx + 2, a + nx + 1))
me = bpy.data.meshes.new("pp"); me.from_pydata(V, [], F); me.polygons.foreach_set("use_smooth", [True] * len(F)); ul = me.uv_layers.new(name="uv")
for lp in me.loops: ul.data[lp.index].uv = UV[lp.vertex_index]
o = bpy.data.objects.new("pp", me); bpy.context.collection.objects.link(o); m = mat("paper", (1, 1, 1), rough=.92); me.materials.append(m); nt = m.node_tree; P = nt.nodes["Principled BSDF"]; t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(SRC); t.interpolation = "Cubic"; nt.links.new(t.outputs[0], P.inputs["Base Color"])
n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 260; n.inputs["Detail"].default_value = 6; b = nt.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = .10; b.inputs["Distance"].default_value = .004; nt.links.new(n.outputs[0], b.inputs["Height"]); nt.links.new(b.outputs[0], P.inputs["Normal"])
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (*srgb("#d8d0c8"), 1); bg.inputs[1].default_value = .55
def area(loc, size, e, col):
    bpy.ops.object.light_add(type="AREA", location=loc); L = bpy.context.object; L.data.size = size; L.data.energy = e; L.data.color = srgb(col); L.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return L
area((-4.6, 3.6, 2.9), 2.4, 430, "#ffeeda"); area((3.5, -2.5, 5), 4, 130, "#ffece0")
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 58; cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 30; cam.location = (.0, -.42, 8.95); cam.rotation_euler = (Rd(2.7), 0, Rd(-1.0))
cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 8.9; cam.data.dof.aperture_fstop = 5.6
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SMP; sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"; sc.view_settings.view_transform = "Khronos PBR Neutral"; sc.view_settings.exposure = float(os.environ.get("R31_EXP", "0"))
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1350, PCT; sc.render.image_settings.file_format = "PNG"; sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print("描いた", flush=True); os._exit(0)
