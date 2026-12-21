"""リール29「まちがい探し」（2026-12-21 運営「営業してる感なしの面白いリール」）の絵。動かない絵を2枚描き、上下に並べるのは HTML（r26.html）。
  <blendervenv>/bin/python blender/r26_diff.py -- A 出力.png [大きさ%]     # もとの絵
  <blendervenv>/bin/python blender/r26_diff.py -- B 出力.png [大きさ%]     # ちがいが3つある絵（出力.json に、ちがいの場所＝画面の中の割合 x,y を書く）
ちがいは5つ（2026-12-21 運営「難しいのも入れて」）：① 手前の消しゴムの色（ピンク→水色） ② 並木の1本が、だいだい色 ③ タワー・スコラの屋上の小さな子がいない
④ チョークの色の順（黄とピンクが入れかわる。むずかしい） ⑤ 広場の多面体が、四角い箱に（むずかしい）
昼の場面。窓のあかりは出さない。"""
import bpy, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chibi_lib import *
from story_lib import *
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
args = sys.argv[sys.argv.index("--") + 1:]; V = args[0]; PATH = args[1]; PCT = int(args[2]) if len(args) > 2 else 100; PH = (int(args[3]) if len(args) > 3 else 0) / 24 * 2 * math.pi      # 4つ目：1秒でひとまわりする動きの何コマ目か（0〜23。v2「動きちょっとあっても」）
Rd = math.radians
sc, M = init(24)
box("ground", (14, 9, 0.2), (0, -1.5, -0.1), mat("gwood", srgb("#c9a878"), rough=0.35, coat=0.3))
box("back", (40, 0.1, 9), (0, -4.5, 3.4), mat("backw", srgb("#e6dccb"), rough=0.9))
C0 = empty((0, 0, 0)); G = mini_campus(C0); Z0 = G["Z0"]; TT = G["tt"]; IT = G["it"]
bpy.ops.object.light_add(type="SUN", location=(0, 3, 4), rotation=(Rd(48), 0, Rd(-28))); SL = bpy.context.object; SL.data.energy = 3.2; SL.data.angle = Rd(8); SL.data.color = (1.0, 0.95, 0.88)
# 手前の小物：消しゴム・チョーク・ビー玉
EP = (0.52, 0.5, 0.03); box("eraser", (0.15, 0.075, 0.03), (EP[0], EP[1], 0.015), mat("er", srgb("#ffb3a7" if V == "A" else "#a9d4ff"), rough=0.75), bevel=0.006, rot=(0, 0, Rd(18)))
box("eraserb", (0.05, 0.077, 0.032), (EP[0] + 0.04, EP[1] + 0.013, 0.016), mat("erb", srgb("#f4f1ea"), rough=0.8), bevel=0.004, rot=(0, 0, Rd(18)))
for n, c in enumerate(("#e9efe6", "#ffe08a", "#ffc9de") if V == "A" else ("#e9efe6", "#ffc9de", "#ffe08a")): box("chalk", (0.11, 0.022, 0.022), (-0.42 + n * 0.012, 0.46 + n * 0.04, 0.011), mat(f"chk{n}", srgb(c), rough=0.9), bevel=0.006, rot=(0, 0, Rd(-12 + n * 9)))
ball("marble", (0.026, 0.026, 0.026), (0.1 + 0.012 * math.sin(PH), 0.52, 0.026), mat("marb", srgb("#4f8fe0"), rough=0.08, coat=1.0))
# 小さな子：1号館の屋上・広場・タワーの屋上（B では、タワーの屋上の子がいない）
k1 = tiny(1, 42, M, C0, (IX - 0.05, 0.05, IT + 0.003)); k2 = tiny(2, 43, M, C0, (PLX + 0.04, 0.14, Z0 + 0.002)); KP = (TX + 0.05, 0.06, TT + 0.004)
if V == "A":
    k3 = tiny(3, 41, M, C0, KP); k3["arms"][0].rotation_euler = (0, Rd(150 + 18 * math.sin(PH)), 0)
k1["arms"][0].rotation_euler = (0, Rd(150 + 18 * math.sin(PH)), 0); k2["arms"][1].rotation_euler = (0, Rd(-150 - 18 * math.sin(PH + 1.5)), 0)
k2["holder"].location.z += 0.006 * abs(math.sin(PH / 2))
# 並木の1本を、だいだい色に（左から3本目あたり）
TP = (IX + 1 * K, 0.185, Z0 + 0.03)
if V == "B": ball("otree", (0.0165, 0.0165, 0.0205), TP, mat("orange", srgb("#f08a3c"), rough=0.9))
SP = (PLX, 1 * K, Z0 + 3.16 * K)
if V == "B":
    for o in [o for o in bpy.data.objects if o.name.startswith("Icosphere")]: o.hide_render = True
    box("cube", (4.2 * K, 4.2 * K, 4.2 * K), SP, bpy.data.materials["m_steel"], rot=(0.35, 0.1, 0.5), parent=C0)
cam, focus = camera(sc, fstop=16.0); cam.location = (0.07, 1.75, 0.5); focus.location = (0.07, 0, 0.27); cam.data.lens = 46
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (*srgb("#cfd8e6"), 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.7
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(os.environ.get("R26_SMP", "48")); sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"; sc.cycles.seed = 3
sc.cycles.max_bounces = 5; sc.cycles.transmission_bounces = 0
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = 0.7
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 960, PCT
sc.render.image_settings.file_format = "PNG"; sc.render.filepath = PATH; bpy.ops.render.render(write_still=True)
if V == "B" and len(args) <= 3:
    bpy.context.view_layer.update(); pts = []
    for p in (EP, TP, (KP[0], KP[1], KP[2] + 0.025), (-0.41, 0.5, 0.02), SP):
        c = world_to_camera_view(sc, cam, Vector(p)); pts.append([round(c.x, 4), round(1 - c.y, 4)])
    json.dump(pts, open(os.path.splitext(PATH)[0] + ".json", "w"))
