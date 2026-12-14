"""リール22 の作り直し「レーダーのループ」（2026-12-14 運営「まえのものと内容が被ってる気がするから、他の内容考えてループで」）の 3D。
24コマ/秒・192コマ（0〜191）で1周。192コマ目が0コマ目と同じになるように、動きは全部 8秒の周期にしてある（2回つなげて16秒）。
  <blendervenv>/bin/python blender/r18_loop.py -- preview 0.5,2.5,4.5,6.5     # 絵コンテ
  <blendervenv>/bin/python blender/r18_loop.py -- render [はじめ おわり]       # 本番 → frames18/
中身：まん中に立体ロゴ、まわりに教室に見立てた小さな箱が輪になって並ぶ。光の線がレーダーのように1周し、
通った所の箱のいくつかが緑に灯って、ゆっくり消える。スマホもアプリの画面も出さない（リール21・前の案と重ならないように）。
運営「人は出てくる方がいい」で、輪のあいだに顔のない こけし形の子を6人立たせた（線が通ると はねて、灯った箱のほうを見る）。
箱は見立てで、実際の教室の並びや空きを表すものではない。"""
import bpy, math, os, sys, json
from mathutils import Euler, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.environ.get("R18_OUT") or os.path.join(HERE, "..", "frames18"); FPS = 24; F1 = 191
chibi_lib.QUALITY.update(pct=int(os.environ.get("R18_PCT", "100")), samples=int(os.environ.get("R18_SMP", "40")), world="#0a1226", world_strength=0.5, exposure=0.0)
sc, M = init(FPS); R = math.radians
floor_m = mat("floor17", srgb("#0b1428"), rough=0.14, coat=0.9); wall_m = mat("wall17", srgb("#0d1830"), rough=0.6)
ti = mat("ti", srgb("#9a9ba0"), rough=0.3, metal=1.0); glass = mat("glass", srgb("#040506"), rough=0.06, coat=0.8)
box("floor", (80, 30, 0.1), (0, 2, -0.05), floor_m); box("back", (80, 0.1, 12), (0, 9.0, 5.9), wall_m)
def area(loc, rot, size, size_y, energy, color=(1, 0.97, 0.93), glossy=False):
    bpy.ops.object.light_add(type="AREA", location=loc, rotation=rot); L = bpy.context.object
    L.data.shape = "RECTANGLE"; L.data.size = size; L.data.size_y = size_y; L.data.energy = energy; L.data.color = color; L.visible_glossy = glossy
area((0, -3.0, 5.0), (R(38), 0, 0), 26, 3.0, 2300)                                          # 上の手前から（物の色を出す）
area((0, 4.2, 3.4), (R(-70), 0, 0), 26, 1.2, 900, (0.45, 0.65, 1.0))                        # うしろから青いふち光
def glow(x, col, e):                                                                       # うしろの壁の青い光のにじみ（場面ごと）
    bpy.ops.object.light_add(type="POINT", location=(x, 5.6, 1.6)); L = bpy.context.object; L.data.energy = e; L.data.color = col; L.data.shadow_soft_size = 1.2; L.visible_glossy = False
def strip(z, w, e, y=-3.2):
    m = bpy.data.materials.new("strip"); m.use_nodes = True; nt_ = m.node_tree; nt_.nodes.clear()
    em_ = nt_.nodes.new("ShaderNodeEmission"); em_.inputs["Strength"].default_value = e; o_ = nt_.nodes.new("ShaderNodeOutputMaterial"); nt_.links.new(em_.outputs[0], o_.inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, y, z), rotation=(R(90), 0, 0)); P = bpy.context.object; P.scale = (40, w, 1); P.data.materials.append(m)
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
gm = nt.nodes.new("ShaderNodeGamma"); gm.inputs["Gamma"].default_value = float(os.environ.get("R18_G", "1.85")); hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = float(os.environ.get("R18_S", "1.08"))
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


N = 192; TAU = 2 * math.pi
glow(0, (0.25, 0.5, 1.0), 300)
for o_ in [o for o in bpy.data.objects if o.type == "MESH" and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith("strip")]: bpy.data.objects.remove(o_)   # 床に映る光の帯は、上から見るこの絵では線になって見えるので外す
def em_mat(name, color, strength, alpha=1.0):
    """光る面。alpha が1より小さいと、その分だけ下が透ける（尾が床を黒くぬりつぶさないように）"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt_ = m.node_tree; nt_.nodes.clear()
    e_ = nt_.nodes.new("ShaderNodeEmission"); e_.inputs[0].default_value = (*color, 1); e_.inputs[1].default_value = strength
    t_ = nt_.nodes.new("ShaderNodeBsdfTransparent"); x_ = nt_.nodes.new("ShaderNodeMixShader"); x_.inputs[0].default_value = alpha
    o_ = nt_.nodes.new("ShaderNodeOutputMaterial"); nt_.links.new(t_.outputs[0], x_.inputs[1]); nt_.links.new(e_.outputs[0], x_.inputs[2]); nt_.links.new(x_.outputs[0], o_.inputs[0]); return m, e_
# まん中のロゴ（左右にゆっくり首をふる。1周で元に戻る）
lg = make_logo("lg")
for f in range(0, N): put(lg, f, (0, -0.15, 0.95 + 0.02 * math.sin(TAU * f / N)), 14 * math.sin(TAU * f / N), 1.5, 52)
# レーダーの線：床すれすれの光る線と、うしろに引く尾。反時計回りに1周
piv = empty((0, 0, 0.012))
def fan(a0, a1, r0, r1, m):
    me = bpy.data.meshes.new("fan"); me.from_pydata([(r0 * math.cos(a0), r0 * math.sin(a0), 0), (r1 * math.cos(a0), r1 * math.sin(a0), 0), (r1 * math.cos(a1), r1 * math.sin(a1), 0), (r0 * math.cos(a1), r0 * math.sin(a1), 0)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new("fan", me); bpy.context.collection.objects.link(o); o.data.materials.append(m); o.parent = piv; return o
RIN, ROUT = 0.5, 3.0
fan(R(-0.7), R(0.7), RIN, ROUT, em_mat("beam", (0.55, 1.0, 0.8), 5)[0])
for k in range(48): fan(R(-0.7 - 1.0 * (k + 1)), R(-0.7 - 1.0 * k), RIN, ROUT, em_mat(f"tail{k}", (0.1, 0.85, 0.55), 1.2, 0.5 * (1 - k / 48) ** 2.0)[0])
for f in range(0, N + 1):
    piv.rotation_euler = (0, 0, R(100) + TAU * f / N); piv.keyframe_insert("rotation_euler", frame=f)
for fc in piv.animation_data.action.fcurves:
    for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
# 教室に見立てた箱：3つの輪に 8＋14＋23＝45こ。線が通ったとき、決めておいた箱だけ緑に灯る
import random; rnd = random.Random(7); k = 0
for ring, (rad, cnt) in enumerate(((0.95, 8), (1.65, 14), (2.4, 23))):
    for i in range(cnt):
        a = TAU * (i + 0.5 * ring) / cnt; on = rnd.random() < 0.55; k += 1
        bpy.ops.mesh.primitive_cube_add(size=1, location=(rad * math.cos(a), rad * math.sin(a), 0.075)); b = bpy.context.object
        b.scale = (0.34, 0.24, 0.15); b.rotation_euler = (0, 0, a + R(90)); bv_ = b.modifiers.new("bv", "BEVEL"); bv_.width = 0.03; bv_.segments = 4; bpy.ops.object.shade_smooth()
        m = bpy.data.materials.new(f"room{k}"); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value = (*srgb("#16233f")[:3], 1); p.inputs["Roughness"].default_value = 0.28; p.inputs["Coat Weight"].default_value = 0.6
        p.inputs["Emission Color"].default_value = (0.12, 1.0, 0.5, 1) if on else (0.35, 0.5, 0.9, 1); b.data.materials.append(m)
        f_hit = ((a - R(100)) % TAU) / TAU * N
        for f in range(0, N + 1):
            dt = ((f - f_hit) % N) / FPS; s = (2.4 * math.exp(-dt / 1.0) + 0.02) if on else (0.25 * math.exp(-dt / 0.3) + 0.0)
            p.inputs["Emission Strength"].default_value = s; p.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
# 人（顔のない こけし形の子）：輪のあいだに立って、こちらを向いている。線が通ると ぴょんと はねて、近くの灯った箱のほうを見る
PS = 0.62
for i, (rad, deg) in enumerate(((1.3, 222), (1.3, 318), (2.03, 188), (2.03, 352), (2.03, 252), (2.03, 290))):
    a = R(deg); q = person(i, rad * math.cos(a), rad * math.sin(a), 0.70 * PS, rnd, M, standing=True); rt = q["root"]; rt.scale = (PS, PS, PS)
    f_hit = ((a - R(100)) % TAU) / TAU * N; side = 1 if i % 2 else -1
    for f in range(0, N + 1):
        dt = ((f - f_hit) % N) / FPS
        hop = 0.16 * abs(math.sin(dt * 9.0)) * math.exp(-dt * 3.2) if dt < 1.2 else 0.0
        look = side * 38 * math.exp(-((dt - 1.3) / 1.1) ** 2) if dt < 6 else 0.0
        rt.location = (rad * math.cos(a), rad * math.sin(a), 0.70 * PS + hop); rt.rotation_euler = (0, 0, R(180 + look + 5 * math.sin(TAU * f / N + i)))
        rt.keyframe_insert("location", frame=f); rt.keyframe_insert("rotation_euler", frame=f)
# カメラ：ななめ上から。少しだけ左右にゆれて、1周で元に戻る
cam, focus = camera(sc, fstop=9.0)
for f in range(0, N + 1):
    u = TAU * f / N; key_cam(cam, focus, f, (0.25 * math.sin(u), -5.3, 3.5 + 0.06 * math.cos(u)), (0, -0.78, 0.35), 36)
render(sc, args[0], OUT, F1, args)
