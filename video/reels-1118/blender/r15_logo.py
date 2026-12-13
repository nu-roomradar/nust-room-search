"""リール20「ロゴ、いろんな所へ」（2026-12-13 運営「Apple くらいの高品質な1と2両方」の案2）の 3D。24コマ/秒・15.5秒＝372コマ（v2：場面を増やし、ロゴを立体にした）。
  <blendervenv>/bin/python blender/r15_logo.py -- preview 0.8,3.1,4.8,5.6,7.7,9.6,11.6,14.0,15.3     # 下書き
  <blendervenv>/bin/python blender/r15_logo.py -- render [はじめ おわり]                  # 本番 → frames15/（0〜371コマ）
明るいスタジオに物を並べ、ロゴが1回の流れで移っていく（カットなし）：
  立体のロゴだけの出だし → ポスター → スマホのホーム画面のアイコン（押すとアプリが開く）→ ノートの表紙 → ノートパソコンのふた → 胸のバッジ
  → 机を囲む子たちの上に大きく浮かぶ → 手前へ来て、しめの札へ。ロゴは絵の輪かくをなぞって厚みを付けた立体（logo_shape.json）。飛ぶあいだに1回まわる。
ロゴは自分たちのもの（assets/logo.png）だけ。大学のロゴ・実在の会社のロゴは置かない。人はデフォルメ。文字は HTML（r15.html）で重ねる。"""
import bpy, math, os, random, sys, json
from mathutils import Euler, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.environ.get("R15_OUT") or os.path.join(HERE, "..", "frames15"); FPS = 24; F1 = 371
chibi_lib.QUALITY.update(pct=100, samples=16, world="#f2ede4", world_strength=0.22, exposure=-0.22)
sc, M = init(FPS); rnd = random.Random(7); R = math.radians
st = mat("studio", srgb("#e9e2d5"), rough=0.32, coat=0.35); navy = mat("navy", srgb("#0b1730"), rough=0.55)
white = mat("white", srgb("#f7f5f0"), rough=0.5); cream = mat("cream", srgb("#f3e2ae"), rough=0.7); alu = mat("alu", srgb("#c3c9d2"), rough=0.3, metal=0.9)
wood = mat("wood", srgb("#e2cba6"), rough=0.35, coat=0.3); line = mat("line", srgb("#7f93bd"), rough=0.6); scr = mat("scr", srgb("#0b1730"), rough=0.2, emit=srgb("#0e2250"), strength=0.6)
box("floor", (80, 24, 0.1), (4.2, 2, -0.05), st); box("back", (80, 0.1, 9), (4.2, 5.5, 4.4), st)
def area(loc, rot, size, size_y, energy, color=(1, 0.97, 0.93)):
    bpy.ops.object.light_add(type="AREA", location=loc, rotation=rot); L = bpy.context.object
    L.data.shape = "RECTANGLE"; L.data.size = size; L.data.size_y = size_y; L.data.energy = energy; L.data.color = color
area((4.2, -3.0, 5.0), (R(38), 0, 0), 20, 3.5, 1650)                              # 大きくやわらかい主の光（手前の上から）
area((4.2, 3.6, 4.2), (R(-60), 0, 0), 20, 1.6, 520, (1.0, 0.93, 0.84))           # 後ろからのふちの光
area((-3.5, -1.5, 2.2), (0, R(-75), 0), 3, 3, 90, (0.88, 0.93, 1.0))             # 左からのうすい青

# ── 0. 出だし：台の上に、立体のロゴだけ（x=-2.3） ──
HX = -2.3
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.8, depth=0.07, location=(HX, 0.1, 0.035)); ped = bpy.context.object; ped.data.materials.append(white); bpy.ops.object.shade_smooth()
# ── 1. ポスター（x=0）と見上げる子 ──
box("pframe", (0.80, 0.03, 1.12), (0, 0.33, 1.72), white, bevel=0.006); box("poster", (0.72, 0.03, 1.04), (0, 0.31, 1.72), navy)
box("pole", (0.05, 0.05, 1.2), (0, 0.36, 0.6), alu); box("pfoot", (0.5, 0.36, 0.03), (0, 0.36, 0.015), alu, bevel=0.01)
for k, w in enumerate((0.46, 0.38, 0.42)): box(f"pl{k}", (w, 0.004, 0.022), (0, 0.292, 1.46 - k * 0.07), line)
p0 = person(0, -0.50, -0.2, 0.70, rnd, M, standing=True)
# ── 2. スマホを持つ子（x=2.3。こっち向き）。ホーム画面にアプリのアイコン → 押すとアプリが開く ──
p1 = person(1, 2.12, 0.15, 0.70, rnd, M, standing=True); p1["root"].rotation_euler = (0, 0, R(180 - 14))
PH_LOC, PH_ROT = (2.58, -0.26, 1.13), (R(-6), 0, R(-8)); PW, PHH = 0.25, 0.25 * 1500 / 720
ph = empty(PH_LOC); ph.rotation_euler = PH_ROT
box("phone", (PW + 0.022, 0.022, PHH + 0.022), (0, 0, 0), navy, bevel=0.016, parent=ph)
def screen(name, path, y):
    im = bpy.data.images.load(os.path.join(HERE, "..", "assets", path)); m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = im; e = nt.nodes.new("ShaderNodeEmission"); e.inputs[1].default_value = 1.0; o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tx.outputs["Color"], e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=1); pl = bpy.context.object; pl.name = name; pl.data.materials.append(m); pl.parent = ph
    pl.location = (0, y, 0); pl.rotation_euler = (R(90), 0, 0); pl.scale = (PW, PHH, 1); return pl
screen("home", "phone_home.png", -0.0115); app = screen("app", "phone_app.png", -0.0122)
IC = ((445.2 / 720 - 0.5) * PW, (0.5 - 681 / 1500) * PHH)                              # ホーム画面の RoomRadar のアイコン（スマホの中の位置）
def ph_world(x, z, y=-0.0125): return tuple(Vector(PH_LOC) + Euler(PH_ROT).to_matrix() @ Vector((x, y, z)))
OPEN = 124                                                                             # アプリが開きはじめるコマ（アイコンの所から広がる）
for f in range(F1 + 1):
    u = ez((f - OPEN) / 9); k = 0.0005 + (1 - 0.0005) * u
    app.location = (IC[0] * (1 - u), -0.0122, IC[1] * (1 - u)); app.scale = (PW * k, PHH * k, 1)
    app.keyframe_insert("location", frame=f); app.keyframe_insert("scale", frame=f)
ball("hand", (0.055, 0.05, 0.055), (2.47, -0.17, 0.87), mat("hs", srgb("#ffe1c8"), rough=0.7))
# ── 3・4. 机、ノート（x=4.5）、ノートパソコンと子（x=6.05） ──
box("dtop", (2.9, 0.86, 0.045), (5.25, 0.05, 0.75), wood, bevel=0.008)
for sx in (-1.3, 1.3): box("dleg", (0.05, 0.7, 0.73), (5.25 + sx, 0.05, 0.365), alu)
nb = empty((4.5, -0.08, 0.7725)); nb.rotation_euler = (0, 0, R(9))
box("note", (0.46, 0.6, 0.028), (0, 0, 0.014), cream, bevel=0.006, parent=nb); box("nband", (0.05, 0.6, 0.03), (-0.17, 0, 0.014), mat("nbd", srgb("#d98a5b"), rough=0.7), parent=nb)
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.15, depth=0.004, location=(0.03, 0.02, 0.031)); stk = bpy.context.object; stk.data.materials.append(navy); stk.parent = nb
box("pen", (0.012, 0.2, 0.012), (4.9, -0.2, 0.781), mat("pen", srgb("#3f6fd8"), rough=0.3), bevel=0.004, rot=(0, 0, R(-28)))
LX = 6.05
box("lbase", (0.56, 0.38, 0.02), (LX, 0.12, 0.7825), alu, bevel=0.006)
lid = empty((LX, -0.07, 0.7925)); lid.rotation_euler = (R(14), 0, 0)
box("lid", (0.56, 0.018, 0.37), (0, 0, 0.185), alu, bevel=0.006, parent=lid)
p2 = person(2, LX, 0.72, 0.74, rnd, M); p2["root"].rotation_euler = (0, 0, R(180))
# ── 5. 胸のバッジ（x=8.0） ──
BX = 8.0
p3 = person(6, BX, 0.1, 0.70, rnd, M, standing=True); p3["root"].rotation_euler = (0, 0, R(180))
bdg = empty((BX, 0.1 - 0.170, 1.03), p3["root"]); bdg.parent = None
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.112, depth=0.012, location=(BX, -0.070, 1.03), rotation=(R(90), 0, 0)); b1 = bpy.context.object; b1.data.materials.append(white); bpy.ops.object.shade_smooth()
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.098, depth=0.014, location=(BX, -0.071, 1.03), rotation=(R(90), 0, 0)); b2 = bpy.context.object; b2.data.materials.append(navy); bpy.ops.object.shade_smooth()
# ── 6. 机を囲む3人（x=10.6）。上にロゴが大きく浮かぶ ──
TX = 10.6
box("ttop", (2.3, 0.7, 0.045), (TX, 0.25, 0.75), wood, bevel=0.008)
for sx in (-1.0, 1.0): box("tleg", (0.05, 0.56, 0.73), (TX + sx, 0.25, 0.365), alu)
team = []
for k, dx in enumerate((-0.68, 0, 0.68)):
    q = person(3 + k, TX + dx, 0.82, 0.74, rnd, M); q["root"].rotation_euler = (0, 0, R(180 + (-8, 0, 8)[k])); team.append(q)
box("cup", (0.07, 0.07, 0.09), (TX - 0.45, 0.1, 0.82), white, bevel=0.02); box("tnote", (0.3, 0.22, 0.012), (TX + 0.35, 0.12, 0.779), cream, bevel=0.003, rot=(0, 0, R(-12)))

# ── 立体のロゴ：絵の輪かく（logo_shape.json。幅を1にそろえてある）に厚みを付ける。色は絵をそのまま正面から貼る ──
SH = json.load(open(os.path.join(HERE, "logo_shape.json"))); E = 0.05
cu = bpy.data.curves.new("logo", "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"; cu.extrude = E; cu.bevel_depth = 0.006; cu.bevel_resolution = 3
for poly in SH["polys"]:
    sp = cu.splines.new("POLY"); sp.points.add(len(poly) - 1); sp.use_cyclic_u = True
    for pt, (x, y) in zip(sp.points, poly): pt.co = (x, y, 0, 1)
logo = bpy.data.objects.new("logo", cu); bpy.context.collection.objects.link(logo)
bpy.context.view_layer.objects.active = logo; logo.select_set(True); bpy.ops.object.convert(target="MESH")
try: bpy.ops.object.shade_auto_smooth(angle=R(40))
except Exception: bpy.ops.object.shade_smooth()
img = bpy.data.images.load(os.path.join(HERE, "..", "assets", "logo.png")); x0, y0, bw, bh = SH["bbox"]; IW, IH = SH["size"]
lm = bpy.data.materials.new("logo"); lm.use_nodes = True; nt = lm.node_tree; pb = nt.nodes["Principled BSDF"]
tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img; tex.extension = "EXTEND"
mp.inputs["Location"].default_value = ((x0 + bw / 2) / IW, 1 - (y0 + bh / 2) / IH, 0); mp.inputs["Scale"].default_value = (bw / IW, bw / IH, 1)
nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
gm = nt.nodes.new("ShaderNodeGamma"); gm.inputs["Gamma"].default_value = float(os.environ.get("R15_G", "1.75")); hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = float(os.environ.get("R15_S", "1.12"))   # 明るいスタジオで白く飛ぶので、濃くしておく
nt.links.new(tex.outputs["Color"], gm.inputs["Color"]); nt.links.new(gm.outputs["Color"], hs.inputs["Color"])
nt.links.new(hs.outputs["Color"], pb.inputs["Base Color"]); nt.links.new(hs.outputs["Color"], pb.inputs["Emission Color"])
pb.inputs["Emission Strength"].default_value = float(os.environ.get("R15_EM", "0.0")); pb.inputs["Roughness"].default_value = 0.3; pb.inputs["Coat Weight"].default_value = float(os.environ.get("R15_C", "0.12")); pb.inputs["Coat Roughness"].default_value = 0.08
logo.data.materials.append(lm)
def lerp(a, b, u): return a + (b - a) * u
def nrm(rx, rz): return (math.sin(R(rx)) * math.sin(R(rz)), -math.sin(R(rx)) * math.cos(R(rz)), math.cos(R(rx)))
# 止まる所：(着くコマ, 離れるコマ, 面の位置, 傾き x 度, 回り z 度, 幅, 厚みの割合)。面に付いている間はうすく、飛んでいる間は厚い
S = [(0, 40, (HX, 0.1, 1.42), 90, 0, 1.05, 1.0),
     (62, 86, (0, 0.295, 1.90), 90, 0, 0.50, 0.2),
     (110, 150, ph_world(IC[0], IC[1]), 84, -8, 0.040, 0.25),
     (174, 196, (4.531, -0.057, 0.8035), 0, 9, 0.22, 0.2),
     (218, 242, (LX, -0.1271, 0.9844), 104, 0, 0.24, 0.2),
     (266, 290, (BX, -0.078, 1.03), 90, 0, 0.15, 0.25),
     (318, 350, (TX, 0.25, 1.98), 90, 0, 1.12, 1.0),
     (371, 371, (TX, -1.3, 1.52), 90, 0, 0.66, 1.0)]
LP = {}
for i, (f0, f1_, pos, rx, rz, w, sz) in enumerate(S):
    for f in range(f0, f1_ + 1):
        ww, rr, pp = w * (1 + (0.09 * math.exp(-(f - f0) / 3.0) * math.cos((f - f0) * 0.9) if i else 0)), rz, pos
        if i == 0: rr = -38 + 46 * ez(f / 44.0)                                          # 出だし：ゆっくりこちらを向く
        if i == 6: rr = 14 * math.sin((f - f0) * 0.13)                                   # 3人の上：ゆっくり左右に振れる
        if i == 2:                                                                      # スマホ：アイコンに入って消える → アプリの画面から出てくる
            if f > 121: ww = w * (1 - ez((f - 121) / 6)) + 0.0004
            if f >= 142: pp = ph_world(0, 0.06); ww = 0.0004 + 0.13 * ez((f - 142) / 8) * (1 + 0.5 * math.sin(math.pi * min(1, (f - 142) / 8)) * 0.3)
            elif f > 128: pp = ph_world(0, 0.06)
        LP[f] = (pp, rx, rr, ww, sz)
    if i + 1 < len(S):
        g0, _, pos2, rx2, rz2, w2, sz2 = S[i + 1]; pos_, rz_, w_ = LP[f1_][0], LP[f1_][2], LP[f1_][3]
        for f in range(f1_ + 1, g0):
            u = ez((f - f1_) / (g0 - f1_)); arc = math.sin(math.pi * u); last = i + 2 == len(S); zz = lerp(sz, sz2, u)
            p = (lerp(pos_[0], pos2[0], u), lerp(pos_[1], pos2[1], u) - (0 if last else 0.36 * arc), lerp(pos_[2], pos2[2], u) + (0 if last else 0.3 * arc))
            LP[f] = (p, lerp(rx, rx2, u), lerp(rz_, rz2, u) + (0 if last else 360 * u), lerp(w_, w2, u) * (1 + (0 if last else 0.25 * arc)) + (0.18 * arc if w_ < 0.3 and w2 < 0.3 else 0), zz + (1 - zz) * arc)
for f in range(F1 + 1):
    pos, rx, rz, w, sz = LP[f]; n = nrm(rx, rz); off = E * w * sz + 0.002
    logo.location = tuple(p + q * off for p, q in zip(pos, n)); logo.rotation_euler = (R(rx), 0, R(rz)); logo.scale = (w, w, w * sz)
    for d in ("location", "rotation_euler", "scale"): logo.keyframe_insert(d, frame=f)

# ── カメラ（ロゴを追う。止まっている間も、ゆっくり寄る） ──
K = [(0,   (HX - 0.05, -3.35, 1.30), (HX, 0.1, 1.36), 50), (40,  (HX + 0.05, -2.85, 1.34), (HX, 0.1, 1.38), 50),
     (62,  (0.10, -3.35, 1.45), (-0.16, 0.3, 1.42), 46),   (86,  (0.14, -3.05, 1.47), (-0.14, 0.3, 1.46), 46),
     (110, (2.44, -1.85, 1.24), (2.40, -0.2, 1.17), 50),   (150, (2.52, -1.50, 1.21), (2.47, -0.2, 1.15), 50),
     (174, (4.52, -1.25, 1.78), (4.53, -0.05, 0.80), 50),  (196, (4.56, -1.12, 1.70), (4.54, -0.05, 0.80), 50),
     (218, (5.92, -1.95, 1.16), (6.02, 0.1, 1.03), 50),    (242, (5.98, -1.75, 1.15), (6.04, 0.1, 1.04), 50),
     (266, (BX + 0.06, -1.80, 1.22), (BX, 0, 1.17), 50),   (290, (BX + 0.10, -1.58, 1.20), (BX, 0, 1.16), 50),
     (318, (TX, -3.15, 1.42), (TX, 0.3, 1.50), 42),        (350, (TX, -2.98, 1.44), (TX, 0.3, 1.53), 42),
     (371, (TX, -2.9, 1.48), (TX, 0.0, 1.54), 42)]
cam, focus = camera(sc, fstop=2.4); CAM = {}
for i in range(len(K) - 1):
    a, b = K[i], K[i + 1]
    for f in range(a[0], b[0] + 1):
        u = (f - a[0]) / (b[0] - a[0]); hold = i % 2 == 0; e = u if hold else ez(u)
        cl = tuple(lerp(x, y, e) for x, y in zip(a[1], b[1])); fl = tuple(lerp(x, y, e) for x, y in zip(a[2], b[2]))
        if not hold and i < 13: cl = (cl[0], cl[1] - 0.25 * math.sin(math.pi * e), cl[2] + 0.12 * math.sin(math.pi * e))    # 移るあいだは少し引く
        CAM[f] = cl; key_cam(cam, focus, f, cl, fl, a[3] + (b[3] - a[3]) * e)

# ── 人の動き ──
def hopf(f, f0, amp=0.07): a = f - f0; return amp * math.exp(-a / 7.0) * abs(math.sin(a * 0.42)) if a >= 0 else 0
for f in range(F1 + 1):
    lp = LP[f][0]
    # ポスターの子：見上げていて、ロゴが出ていくと目で追う
    d = max(-1.2, min(1.2, math.atan2(lp[0] - p0["x"], lp[1] - p0["y"]))); up = math.atan2(lp[2] - 1.4, math.hypot(lp[0] - p0["x"], lp[1] - p0["y"])); k = ez((f - 44) / 18) * (1 - ez((f - 100) / 30))
    p0["head"].rotation_euler = (max(-0.1, min(0.6, up)) * 0.8 * k + 0.3 * (1 - k) + 0.02 * math.sin(f * 0.12), 0, -d * 0.7 * k); p0["root"].rotation_euler = (0, 0, -d * 0.3 * k + 0.02 * math.sin(f * 0.05))
    # スマホの子：ロゴが着くとはずみ、アプリが開くと目が大きく
    p1["root"].location = (2.12, 0.15, 0.70 + hopf(f, 110) + hopf(f, 128, 0.05)); big = 1 + 0.45 * ez((f - 124) / 6) * (1 - ez((f - 168) / 20))
    p1["head"].rotation_euler = (-0.30 + 0.08 * ez((f - 110) / 8), 0, -0.3 + 0.03 * math.sin(f * 0.1))
    for e_ in p1["eyes"]: e_.scale = (0.022 * big, 0.012, 0.03 * big); e_.keyframe_insert("scale", frame=f)
    # パソコンの子：ロゴが着くと、ふたの上からにゅっとのぞく
    p2["root"].location = (LX, 0.72, 0.66 + 0.10 * ez((f - 216) / 10) + 0.006 * math.sin(f * 0.2)); p2["head"].rotation_euler = (-0.12 + 0.02 * math.sin(f * 0.11), 0, 0.06 * math.sin(f * 0.07))
    # バッジの子：着くと胸を張ってはずむ
    p3["root"].location = (BX, 0.1, 0.70 + hopf(f, 266, 0.09)); p3["head"].rotation_euler = (-0.28 * ez((f - 250) / 14) * (1 - ez((f - 276) / 10)) + 0.02 * math.sin(f * 0.1), 0, 0.05 * math.sin(f * 0.08))
    for bb in (b1, b2): bb.location = (BX, bb.location[1], 1.03 + hopf(f, 266, 0.09)); bb.keyframe_insert("location", frame=f)
    if 266 <= f <= 290: logo.location = (BX, LP[f][0][1] - (E * LP[f][3] * LP[f][4] + 0.002), 1.03 + hopf(f, 266, 0.09)); logo.keyframe_insert("location", frame=f)
    # 机の3人：ロゴが来ると見上げて、順にはずむ
    upk = ez((f - 298) / 22)
    for j, q in enumerate(team):
        q["root"].location = (q["x"], 0.82, 0.74 + hopf(f, 320 + j * 4, 0.06))
        q["head"].rotation_euler = (-0.1 + 0.62 * upk + 0.02 * math.sin(f * 0.1 + j), 0, (0.25, 0, -0.25)[j] * (1 - upk) + 0.04 * math.sin(f * 0.06 + j * 2))
        q["root"].keyframe_insert("location", frame=f); q["head"].keyframe_insert("rotation_euler", frame=f)
    for o in (p0, p1, p2, p3): o["head"].keyframe_insert("rotation_euler", frame=f)
    p0["root"].keyframe_insert("rotation_euler", frame=f)
    for o in (p1, p2, p3): o["root"].keyframe_insert("location", frame=f)
render(sc, args[0], OUT, F1, args)
