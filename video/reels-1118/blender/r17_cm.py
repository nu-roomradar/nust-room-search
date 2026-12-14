"""リール22「アプリの CM 2」（2026-12-14 運営「2作り始めていいよ」）の 3D。24コマ/秒・372コマ（0〜371）。
  <blendervenv>/bin/python blender/r17_cm.py -- preview 1.4,4.0,5.6,8.0,11.0,12.4,14.6     # 絵コンテ
  <blendervenv>/bin/python blender/r17_cm.py -- render [はじめ おわり]                      # 本番 → frames17/
リール21（明るい台・人形あり）と別の見え方：暗い紺のスタジオ、つやのある床、人は出さない。カットで切り替える。
  A 0〜66 立体ロゴ → B 67〜150 スマホがこちらを向く（アプリの実画面）→ C 151〜236 画面に寄って空き教室の札
  → D 237〜312 3台ならぶ（教室の一覧・1週間・検索）→ E 313〜371 ロゴとスマホ → しめの札（r17.html）。
スマホは形だけ（実在の会社の印なし）。画面は全部アプリの実画面（make_logo_assets.py）。"""
import bpy, math, os, sys, json
from mathutils import Euler, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.environ.get("R17_OUT") or os.path.join(HERE, "..", "frames17"); FPS = 24; F1 = 371
chibi_lib.QUALITY.update(pct=int(os.environ.get("R17_PCT", "100")), samples=int(os.environ.get("R17_SMP", "40")), world="#0a1226", world_strength=0.5, exposure=0.0)
sc, M = init(FPS); R = math.radians
floor_m = mat("floor17", srgb("#0b1428"), rough=0.14, coat=0.9); wall_m = mat("wall17", srgb("#0d1830"), rough=0.6)
ti = mat("ti", srgb("#9a9ba0"), rough=0.3, metal=1.0); glass = mat("glass", srgb("#040506"), rough=0.06, coat=0.8)
box("floor", (80, 30, 0.1), (6, 2, -0.05), floor_m); box("back", (80, 0.1, 12), (6, 7.0, 5.9), wall_m)
def area(loc, rot, size, size_y, energy, color=(1, 0.97, 0.93), glossy=False):
    bpy.ops.object.light_add(type="AREA", location=loc, rotation=rot); L = bpy.context.object
    L.data.shape = "RECTANGLE"; L.data.size = size; L.data.size_y = size_y; L.data.energy = energy; L.data.color = color; L.visible_glossy = glossy
area((6, -3.0, 5.0), (R(38), 0, 0), 26, 3.0, 2300)                                          # 上の手前から（物の色を出す）
area((6, 4.2, 3.4), (R(-70), 0, 0), 26, 1.2, 900, (0.45, 0.65, 1.0))                        # うしろから青いふち光
def glow(x, col, e):                                                                       # うしろの壁の青い光のにじみ（場面ごと）
    bpy.ops.object.light_add(type="POINT", location=(x, 5.6, 1.6)); L = bpy.context.object; L.data.energy = e; L.data.color = col; L.data.shadow_soft_size = 1.2; L.visible_glossy = False
def strip(z, w, e, y=-3.2):
    m = bpy.data.materials.new("strip"); m.use_nodes = True; nt_ = m.node_tree; nt_.nodes.clear()
    em_ = nt_.nodes.new("ShaderNodeEmission"); em_.inputs["Strength"].default_value = e; o_ = nt_.nodes.new("ShaderNodeOutputMaterial"); nt_.links.new(em_.outputs[0], o_.inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(6, y, z), rotation=(R(90), 0, 0)); P = bpy.context.object; P.scale = (40, w, 1); P.data.materials.append(m)
    P.visible_camera = False; P.visible_diffuse = False; P.visible_transmission = False; P.visible_shadow = False
strip(2.05, 0.22, 5); strip(0.55, 0.10, 3.5); strip(3.2, 0.5, 2.5)

def curve_mesh(name, polys, extrude=0.0, bevel=0.0, res=4, parent=None):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"; cu.extrude = extrude; cu.bevel_depth = bevel; cu.bevel_resolution = res
    for poly in polys:
        sp = cu.splines.new("POLY"); sp.points.add(len(poly) - 1); sp.use_cyclic_u = True
        for pt, (x, y) in zip(sp.points, poly): pt.co = (x, y, 0, 1)
    o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o); bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.convert(target="MESH"); o = bpy.context.object
    try: bpy.ops.object.shade_auto_smooth(angle=R(40))
    except Exception: bpy.ops.object.shade_smooth()
    if parent: o.parent = parent
    return o
def rrect(w, h, r, n=14):
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        pts += [(cx + r * math.cos(R(a0 + 90 * k / n)), cy + r * math.sin(R(a0 + 90 * k / n))) for k in range(n + 1)]
    return [pts]
def tex_mat(name, path, w, h, strength=1.0):
    im = bpy.data.images.load(os.path.join(HERE, "..", "assets", path)); m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = (0.5, 0.5, 0); mp.inputs["Scale"].default_value = (1 / w, 1 / h, 1)
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = im; tx.extension = "EXTEND"; e = nt.nodes.new("ShaderNodeEmission"); e.inputs[1].default_value = strength; o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"]); nt.links.new(tx.outputs["Color"], e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0]); return m
IP = json.load(open(os.path.join(HERE, "ip_shape.json")))
def phone(name, PW, loc, rx, rz, screen):
    """iPhone 風のスマホ。物の座標は x＝横、y＝縦、z＝画面の向き。戻り値 (親, 画面の高さ)"""
    PH = PW * IP["size"][1] / IP["size"][0]; b = 0.022 * PW; e = 0.038 * PW; bv = 0.014 * PW; zf = e + bv
    ph = empty(loc); ph.rotation_euler = (R(rx), 0, R(rz))
    curve_mesh(name + "body", rrect(PW + 2 * b - 2 * bv, PH + 2 * b - 2 * bv, 0.165 * PW), e, bv, 5, ph).data.materials.append(ti)
    g = curve_mesh(name + "glass", rrect(PW + 2 * b - 0.006 * PW, PH + 2 * b - 0.006 * PW, 0.17 * PW), 0, 0, 0, ph); g.data.materials.append(glass); g.location = (0, 0, zf + 0.0002)
    s = curve_mesh(name + "scr", rrect(PW, PH, 0.135 * PW), 0, 0, 0, ph); s.data.materials.append(tex_mat(name + "scr", screen, PW, PH)); s.location = (0, 0, zf + 0.0006)
    isl = curve_mesh(name + "isl", rrect(0.27 * PW, 0.082 * PW, 0.0409 * PW), 0, 0, 0, ph); isl.data.materials.append(glass); isl.location = (0, PH / 2 - 62 / 1560 * PH, zf + 0.0008)
    for sx, y, hh in ((1, 0.14, 0.2), (-1, 0.26, 0.11), (-1, 0.12, 0.11)): box(name + "btn", (0.012 * PW, hh * PW, 0.03 * PW), (sx * (PW / 2 + b + 0.002 * PW), y * PH, 0), ti, bevel=0.002 * PW, parent=ph)
    return ph, PH

# ── 立体のロゴ（リール21 と同じ形・色・つや） ──
SH = json.load(open(os.path.join(HERE, "logo_shape2.json"))); E = 0.055; BV = 0.011
img = bpy.data.images.load(os.path.join(HERE, "..", "assets", "logo_tex.png")); x0, y0, bw, bh = SH["bbox"]; IW, IH = SH["size"]
lm = bpy.data.materials.new("logo"); lm.use_nodes = True; nt = lm.node_tree; pb = nt.nodes["Principled BSDF"]
tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img; tex.extension = "EXTEND"; tex.interpolation = "Cubic"
mp.inputs["Location"].default_value = ((x0 + bw / 2) / IW, 1 - (y0 + bh / 2) / IH, 0); mp.inputs["Scale"].default_value = (bw / IW, bw / IH, 1)
gm = nt.nodes.new("ShaderNodeGamma"); gm.inputs["Gamma"].default_value = float(os.environ.get("R17_G", "1.85")); hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = float(os.environ.get("R17_S", "1.08"))
sx_ = nt.nodes.new("ShaderNodeSeparateXYZ"); ab = nt.nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; mr = nt.nodes.new("ShaderNodeMapRange"); vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "SCALE"
mr.inputs["From Min"].default_value = 0.35; mr.inputs["From Max"].default_value = 0.9; mr.inputs["To Min"].default_value = 0.42; mr.inputs["To Max"].default_value = 1.0
L_ = nt.links.new
L_(tc.outputs["Object"], mp.inputs["Vector"]); L_(mp.outputs["Vector"], tex.inputs["Vector"]); L_(tex.outputs["Color"], gm.inputs["Color"]); L_(gm.outputs["Color"], hs.inputs["Color"])
L_(tc.outputs["Normal"], sx_.inputs[0]); L_(sx_.outputs["Z"], ab.inputs[0]); L_(ab.outputs[0], mr.inputs["Value"]); L_(hs.outputs["Color"], vm.inputs[0]); L_(mr.outputs["Result"], vm.inputs["Scale"])
L_(vm.outputs["Vector"], pb.inputs["Base Color"])
pb.inputs["Roughness"].default_value = 0.1; pb.inputs["Coat Weight"].default_value = 1.0; pb.inputs["Coat Roughness"].default_value = 0.02
def make_logo(name):
    o = curve_mesh(name, SH["polys"], E, BV, 6); o.data.materials.append(lm); return o
def lerp(a, b, u): return a + (b - a) * u
def put(o, f, loc, rz, w, rx=90):
    o.location = loc; o.rotation_euler = (R(rx), 0, R(rz)); o.scale = (w, w, w)
    for d in ("location", "rotation_euler", "scale"): o.keyframe_insert(d, frame=f)

AX, BX, DX, EX = 0.0, 4.0, 8.0, 12.0
for x in (AX, BX, DX, EX): glow(x, (0.25, 0.5, 1.0), 260)
# A：ロゴ（床の少し上に浮く。ゆっくりこちらを向く）
lgA = make_logo("lgA")
for f in range(0, 67): put(lgA, f, (AX, 0, 1.30 + 0.012 * math.sin(f * 0.12)), -38 + 44 * ez(f / 60.0), 1.05)
# B・C：スマホ（検索の画面）。横向きからこちらへ回る
phB, BPH = phone("b", 0.40, (BX, 0, 1.30), 88, 0, "ip_app.png")
for f in range(60, 240):
    phB.rotation_euler = (R(88), 0, R(-62 * (1 - ez((f - 67) / 54.0)))); phB.location = (BX, 0, 1.30 + 0.008 * math.sin(f * 0.1))
    phB.keyframe_insert("rotation_euler", frame=f); phB.keyframe_insert("location", frame=f)
# D：3台（左＝教室の一覧、まん中＝1週間、右＝検索）
for k, (dx, dy, rz, scr, pw) in enumerate(((-0.52, 0.22, 22, "ip_rooms.png", 0.34), (0, 0, 0, "ip_week.png", 0.40), (0.52, 0.22, -22, "ip_app.png", 0.34))):
    ph, _ = phone(f"d{k}", pw, (DX + dx, dy, 1.30), 88, rz, scr)
    for f in range(230, 316):
        up = ez((f - 237 - k * 4) / 14.0); ph.location = (DX + dx, dy, 1.30 - 0.5 * (1 - up) + 0.006 * math.sin(f * 0.1 + k)); ph.keyframe_insert("location", frame=f)
# E：ロゴ（上）とスマホ（下）
lgE = make_logo("lgE"); phE, _ = phone("e", 0.36, (EX, 0, 0.92), 88, 0, "ip_app.png")
for f in range(306, F1 + 1): put(lgE, f, (EX, -0.05, 1.80 + 0.012 * math.sin(f * 0.12)), 12 * math.sin((f - 313) * 0.07), 0.86 * (1 + 0.08 * math.exp(-(max(f, 313) - 313) / 4.0) * math.cos((f - 313) * 0.8)))

# ── カメラ：場面ごとに (はじめのコマ, おわりのコマ, 位置0, 位置1, 見る所0, 見る所1, レンズ) ──
K = [(0,   66,  (AX - 0.12, -3.3, 1.24), (AX + 0.06, -2.75, 1.28), (AX, 0, 1.30), (AX, 0, 1.30), 50),
     (67,  150, (BX + 0.5, -2.6, 1.42), (BX, -2.25, 1.32), (BX, 0, 1.30), (BX, 0, 1.30), 50),
     (151, 236, (BX, -1.05, 1.52), (BX, -1.0, 1.16), (BX, 0, 1.52), (BX, 0, 1.14), 50),
     (237, 312, (DX - 0.28, -2.35, 1.34), (DX + 0.2, -2.2, 1.34), (DX, 0.1, 1.30), (DX, 0.1, 1.30), 50),
     (313, 371, (EX, -3.0, 1.36), (EX, -2.8, 1.38), (EX, 0, 1.36), (EX, 0, 1.37), 50)]
cam, focus = camera(sc, fstop=2.8)
for a, b, c0, c1, f0, f1_, lens in K:
    for f in range(a, b + 1):
        u = (f - a) / (b - a); e = u * 0.55 + ez(u) * 0.45
        key_cam(cam, focus, f, tuple(lerp(x, y, e) for x, y in zip(c0, c1)), tuple(lerp(x, y, e) for x, y in zip(f0, f1_)), lens)
render(sc, args[0], OUT, F1, args)
