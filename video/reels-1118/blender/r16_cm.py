"""リール21「アプリの CM」（2026-12-13 運営「もうちょっと綺麗な3Dロゴにして、スマホは iPhone、なんかアプリの CM 感を出して」）の 3D。24コマ/秒・372コマ（0〜371）。
  <blendervenv>/bin/python blender/r16_cm.py -- preview 0.8,3.4,4.6,6.5,8.5,10.8,13.5,15.3     # 下書き
  <blendervenv>/bin/python blender/r16_cm.py -- render [はじめ おわり]                         # 本番 → frames16/
流れ（カットなし）：立体のロゴ → 宙に浮く iPhone 風のスマホ（ホーム画面）。ロゴがアイコンに入る → アプリが開く → 画面いっぱいまで寄って、空き教室の札を見せる
  → 画面からロゴが出て、スマホを持つ子へ → スマホを前に置いた3人の上に大きく → 手前へ来て、しめの札（r16.html）。
スマホは角の丸い板・上の黒い丸い帯・横のボタンだけ。実在の会社の印は付けない。画面はホーム（色の四角）とアプリの実画面（make_logo_assets.py）。ロゴは自分たちのものだけ。"""
import bpy, math, os, random, sys, json
from mathutils import Euler, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.environ.get("R16_OUT") or os.path.join(HERE, "..", "frames16"); FPS = 24; F1 = 371
chibi_lib.QUALITY.update(pct=int(os.environ.get("R16_PCT", "100")), samples=int(os.environ.get("R16_SMP", "40")), world="#f2ede4", world_strength=0.22, exposure=-0.22)
sc, M = init(FPS); rnd = random.Random(7); R = math.radians
st = mat("studio", srgb("#e9e2d5"), rough=0.32, coat=0.35); navy = mat("navy", srgb("#0b1730"), rough=0.55)
white = mat("white", srgb("#f7f5f0"), rough=0.5); alu = mat("alu", srgb("#c3c9d2"), rough=0.3, metal=0.9); wood = mat("wood", srgb("#e2cba6"), rough=0.35, coat=0.3)
ti = mat("ti", srgb("#9a9ba0"), rough=0.3, metal=1.0); glass = mat("glass", srgb("#040506"), rough=0.06, coat=0.8)
box("floor", (80, 24, 0.1), (4.2, 2, -0.05), st); box("back", (80, 0.1, 9), (4.2, 5.5, 4.4), st)
def area(loc, rot, size, size_y, energy, color=(1, 0.97, 0.93)):
    bpy.ops.object.light_add(type="AREA", location=loc, rotation=rot); L = bpy.context.object
    L.data.shape = "RECTANGLE"; L.data.size = size; L.data.size_y = size_y; L.data.energy = energy; L.data.color = color; L.visible_glossy = os.environ.get("R16_LG", "0") == "1"
area((4.2, -3.0, 5.0), (R(38), 0, 0), 20, 3.5, 1650); area((4.2, 3.6, 4.2), (R(-60), 0, 0), 20, 1.6, 520, (1.0, 0.93, 0.84)); area((-3.5, -1.5, 2.2), (0, R(-75), 0), 3, 3, 90, (0.88, 0.93, 1.0))

# つやの映りこみ用の光の帯（つやにだけ映る。カメラにも、ものの明るさにも出ない）
def strip(z, w, e, y=-3.2, tilt=0.0):
    m = bpy.data.materials.new("strip"); m.use_nodes = True; nt_ = m.node_tree; nt_.nodes.clear()
    em_ = nt_.nodes.new("ShaderNodeEmission"); em_.inputs["Strength"].default_value = e; o_ = nt_.nodes.new("ShaderNodeOutputMaterial"); nt_.links.new(em_.outputs[0], o_.inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(4.2, y, z), rotation=(R(90), R(tilt), 0)); P = bpy.context.object; P.scale = (30, w, 1); P.data.materials.append(m)
    P.visible_camera = False; P.visible_diffuse = False; P.visible_transmission = False; P.visible_shadow = False
SE = float(os.environ.get("R16_SE", "5"))
if SE > 0: strip(2.05, 0.22, SE); strip(0.55, 0.10, SE * 0.7); strip(3.2, 0.5, SE * 0.5)

def curve_mesh(name, polys, extrude=0.0, bevel=0.0, res=4, parent=None):
    """閉じた線（XY 平面）を面にして、厚み（±extrude）と丸いふちを付ける"""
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
    """面の上の位置（物の座標）から絵を貼る、自分で光る素材（スマホの画面）"""
    im = bpy.data.images.load(os.path.join(HERE, "..", "assets", path)); m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = (0.5, 0.5, 0); mp.inputs["Scale"].default_value = (1 / w, 1 / h, 1)
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = im; tx.extension = "EXTEND"; e = nt.nodes.new("ShaderNodeEmission"); e.inputs[1].default_value = strength; o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"]); nt.links.new(tx.outputs["Color"], e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0]); return m
IP = json.load(open(os.path.join(HERE, "ip_shape.json")))
def phone(name, PW, loc, rx, rz, home=True):
    """iPhone 風のスマホ。物の座標は x＝横、y＝縦、z＝画面の向き。戻り値 (親, アプリの画面, 画面の高さ, 手前の面の z)"""
    PH = PW * IP["size"][1] / IP["size"][0]; b = 0.022 * PW; e = 0.038 * PW; bv = 0.014 * PW; zf = e + bv
    ph = empty(loc); ph.rotation_euler = (R(rx), 0, R(rz))
    curve_mesh(name + "body", rrect(PW + 2 * b - 2 * bv, PH + 2 * b - 2 * bv, 0.165 * PW), e, bv, 5, ph).data.materials.append(ti)
    g = curve_mesh(name + "glass", rrect(PW + 2 * b - 0.006 * PW, PH + 2 * b - 0.006 * PW, 0.17 * PW), 0, 0, 0, ph); g.data.materials.append(glass); g.location = (0, 0, zf + 0.0002)
    def scr(n, path, dz):
        s = curve_mesh(name + n, rrect(PW, PH, 0.135 * PW), 0, 0, 0, ph); s.data.materials.append(tex_mat(name + n, path, PW, PH)); s.location = (0, 0, zf + dz); return s
    if home: scr("home", "ip_home.png", 0.0004)
    app = scr("app", "ip_app.png", 0.0006)
    isl = curve_mesh(name + "isl", rrect(0.27 * PW, 0.082 * PW, 0.0409 * PW), 0, 0, 0, ph); isl.data.materials.append(glass); isl.location = (0, PH / 2 - 62 / 1560 * PH, zf + 0.0008)
    for sx, y, hh in ((1, 0.14, 0.2), (-1, 0.26, 0.11), (-1, 0.12, 0.11)): box(name + "btn", (0.012 * PW, hh * PW, 0.03 * PW), (sx * (PW / 2 + b + 0.002 * PW), y * PH, 0), ti, bevel=0.002 * PW, parent=ph)
    return ph, app, PH, zf
def on(loc, rx, rz, x, y, z): return tuple(Vector(loc) + Euler((R(rx), 0, R(rz))).to_matrix() @ Vector((x, y, z)))

# ── 0. 出だし：台の上に、立体のロゴ（x=-2.3） ──
HX = -2.3
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.8, depth=0.07, location=(HX, 0.1, 0.035)); bpy.context.object.data.materials.append(white); bpy.ops.object.shade_smooth()
# ── 1. 宙に浮くスマホ（x=2.6）。ホーム画面のアイコン → アプリが開く ──
AL, ARX, ARZ, APW = (2.6, 0.0, 1.32), 86, 0, 0.36
phA, appA, APH, AZF = phone("a", APW, AL, ARX, ARZ)
IC = ((IP["icon"][0] / 720 - 0.5) * APW, (0.5 - IP["icon"][1] / 1560) * APH); OPEN = 96
for f in range(F1 + 1):
    u = ez((f - OPEN) / 9); k = 0.0005 + (1 - 0.0005) * u
    appA.location = (IC[0] * (1 - u), IC[1] * (1 - u), AZF + 0.0006); appA.scale = (k, k, 1); appA.keyframe_insert("location", frame=f); appA.keyframe_insert("scale", frame=f)
# ── 2. スマホを持つ子（x=5.3） ──
CX = 5.3
p1 = person(1, CX - 0.16, 0.15, 0.70, rnd, M, standing=True); p1["root"].rotation_euler = (0, 0, R(180 - 14))
BL, BRX, BRZ, BPW = (CX + 0.30, -0.26, 1.13), 84, -8, 0.23
phone("b", BPW, BL, BRX, BRZ, home=False)
ball("hand", (0.055, 0.05, 0.055), (CX + 0.19, -0.17, 0.87), mat("hs", srgb("#ffe1c8"), rough=0.7))
# ── 3. 机を囲む3人（x=8.6）。机の上にそれぞれのスマホ、上にロゴが大きく浮かぶ ──
TX = 8.6
box("ttop", (2.3, 0.7, 0.045), (TX, 0.25, 0.75), wood, bevel=0.008)
for sx in (-1.0, 1.0): box("tleg", (0.05, 0.56, 0.73), (TX + sx, 0.25, 0.365), alu)
team = []
for k, dx in enumerate((-0.68, 0, 0.68)):
    q = person(3 + k, TX + dx, 0.82, 0.74, rnd, M); q["root"].rotation_euler = (0, 0, R(180 + (-8, 0, 8)[k])); team.append(q)
    phone(f"t{k}", 0.13, (TX + dx * 0.9, 0.06, 0.7725 + 0.132), 68, (10, 0, -10)[k], home=False)
    box(f"stand{k}", (0.07, 0.07, 0.13), (TX + dx * 0.9, 0.125, 0.7725 + 0.06), white, bevel=0.01, rot=(R(-22), 0, R((10, 0, -10)[k])))

# ── 立体のロゴ：なめらかにした輪かく（logo_shape2.json）に厚みと丸いふち。色はふちの黒ずみを消した絵（logo_tex.png）を正面から貼り、側面は少し濃く ──
SH = json.load(open(os.path.join(HERE, "logo_shape2.json"))); E = 0.055; BV = 0.011
logo = curve_mesh("logo", SH["polys"], E, BV, 6)
img = bpy.data.images.load(os.path.join(HERE, "..", "assets", "logo_tex.png")); x0, y0, bw, bh = SH["bbox"]; IW, IH = SH["size"]
lm = bpy.data.materials.new("logo"); lm.use_nodes = True; nt = lm.node_tree; pb = nt.nodes["Principled BSDF"]
tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img; tex.extension = "EXTEND"; tex.interpolation = "Cubic"
mp.inputs["Location"].default_value = ((x0 + bw / 2) / IW, 1 - (y0 + bh / 2) / IH, 0); mp.inputs["Scale"].default_value = (bw / IW, bw / IH, 1)
gm = nt.nodes.new("ShaderNodeGamma"); gm.inputs["Gamma"].default_value = float(os.environ.get("R16_G", "1.85")); hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = float(os.environ.get("R16_S", "1.08"))
sx_ = nt.nodes.new("ShaderNodeSeparateXYZ"); ab = nt.nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; mr = nt.nodes.new("ShaderNodeMapRange"); vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "SCALE"
mr.inputs["From Min"].default_value = 0.35; mr.inputs["From Max"].default_value = 0.9; mr.inputs["To Min"].default_value = 0.42; mr.inputs["To Max"].default_value = 1.0
L_ = nt.links.new
L_(tc.outputs["Object"], mp.inputs["Vector"]); L_(mp.outputs["Vector"], tex.inputs["Vector"]); L_(tex.outputs["Color"], gm.inputs["Color"]); L_(gm.outputs["Color"], hs.inputs["Color"])
L_(tc.outputs["Normal"], sx_.inputs[0]); L_(sx_.outputs["Z"], ab.inputs[0]); L_(ab.outputs[0], mr.inputs["Value"]); L_(hs.outputs["Color"], vm.inputs[0]); L_(mr.outputs["Result"], vm.inputs["Scale"])
L_(vm.outputs["Vector"], pb.inputs["Base Color"])
pb.inputs["Roughness"].default_value = float(os.environ.get("R16_R", "0.1")); pb.inputs["Coat Weight"].default_value = float(os.environ.get("R16_C", "1.0")); pb.inputs["Coat Roughness"].default_value = float(os.environ.get("R16_CR", "0.02"))
logo.data.materials.append(lm)
def lerp(a, b, u): return a + (b - a) * u
def nrm(rx, rz): return (math.sin(R(rx)) * math.sin(R(rz)), -math.sin(R(rx)) * math.cos(R(rz)), math.cos(R(rx)))
IW_ = APW * IP["icon_px"] / 720 * 0.8                                                   # アイコンの中のロゴの幅
# 止まる所：(着くコマ, 離れるコマ, 面の位置, 傾き x 度, 回り z 度, 幅, 厚みの割合)
S = [(0, 44, (HX, 0.1, 1.42), 90, 0, 1.05, 1.0),
     (72, 224, on(AL, ARX, ARZ, IC[0], IC[1], AZF + 0.001), ARX, ARZ, IW_, 0.22),
     (248, 272, (CX + 0.30, -0.26, 1.50), 90, 0, 0.24, 1.0),
     (300, 350, (TX, 0.25, 1.98), 90, 0, 1.12, 1.0),
     (371, 371, (TX, -1.3, 1.52), 90, 0, 0.66, 1.0)]
LP = {}; CEN = on(AL, ARX, ARZ, 0, 0.04, AZF + 0.001)
for i, (f0, f1_, pos, rx, rz, w, sz) in enumerate(S):
    for f in range(f0, f1_ + 1):
        ww, rr, pp, zz = w * (1 + (0.09 * math.exp(-(f - f0) / 3.0) * math.cos((f - f0) * 0.9) if i else 0)), rz, pos, sz
        if i == 0: rr = -40 + 48 * ez(f / 48.0)                                          # 出だし：ゆっくりこちらを向く
        if i == 2: rr = 10 * math.sin((f - f0) * 0.2); pp = (pos[0], pos[1], pos[2] + 0.012 * math.sin((f - f0) * 0.3))
        if i == 3: rr = 14 * math.sin((f - f0) * 0.13)                                   # 3人の上：ゆっくり左右に振れる
        if i == 1:                                                                      # スマホ：アイコンに入って消える → あとでアプリの画面から出てくる
            if f > 90: ww = w * (1 - ez((f - 90) / 6)) + 0.0003
            if f > 98: pp = CEN
            if f >= 212: ww = 0.0003 + 0.2 * ez((f - 212) / 9); zz = 0.22 + 0.5 * ez((f - 212) / 9)
        LP[f] = (pp, rx, rr, ww, zz)
    if i + 1 < len(S):
        g0, _, pos2, rx2, rz2, w2, sz2 = S[i + 1]; pos_, rz_, w_, sz_ = LP[f1_][0], LP[f1_][2], LP[f1_][3], LP[f1_][4]
        for f in range(f1_ + 1, g0):
            u = ez((f - f1_) / (g0 - f1_)); arc = math.sin(math.pi * u); last = i + 2 == len(S); zz = lerp(sz_, sz2, u)
            p = (lerp(pos_[0], pos2[0], u), lerp(pos_[1], pos2[1], u) - (0 if last else 0.36 * arc), lerp(pos_[2], pos2[2], u) + (0 if last else (0.06 if i == 1 else 0.3) * arc))
            LP[f] = (p, lerp(rx, rx2, u), lerp(rz_, rz2, u) + (0 if last else 360 * u), lerp(w_, w2, u) * (1 + (0 if last else 0.25 * arc)), zz + (1 - zz) * arc)
for f in range(F1 + 1):
    pos, rx, rz, w, sz = LP[f]; n = nrm(rx, rz); off = (E + BV) * w * sz + 0.001
    logo.location = tuple(p + q * off for p, q in zip(pos, n)); logo.rotation_euler = (R(rx), 0, R(rz)); logo.scale = (w, w, w * sz)
    for d in ("location", "rotation_euler", "scale"): logo.keyframe_insert(d, frame=f)

# ── カメラ：(コマ, 位置, 見る所, レンズ, 次の区間で少し引くか) ──
K = [(0,   (HX - 0.05, -3.35, 1.30), (HX, 0.1, 1.36), 50, 0), (44,  (HX + 0.05, -2.80, 1.34), (HX, 0.1, 1.38), 50, 1),
     (72,  (1.70, -2.05, 1.46), (2.6, 0, 1.33), 50, 0),       (98,  (2.38, -2.12, 1.36), (2.6, 0, 1.33), 50, 0),      # スマホのまわりを回りこむ
     (122, (2.6, -1.46, 1.33), (2.6, 0, 1.33), 50, 0),        (224, (2.6, -0.98, 1.19), (2.6, 0, 1.17), 50, 1),      # 画面いっぱいへ寄って、札のほうへ下りる
     (248, (CX + 0.18, -2.25, 1.24), (CX + 0.13, -0.1, 1.14), 50, 0), (272, (CX + 0.22, -2.0, 1.22), (CX + 0.15, -0.1, 1.14), 50, 1),
     (300, (TX, -3.15, 1.42), (TX, 0.3, 1.50), 42, 0),        (350, (TX, -2.98, 1.44), (TX, 0.3, 1.53), 42, 0),
     (371, (TX, -2.9, 1.48), (TX, 0.0, 1.54), 42, 0)]
cam, focus = camera(sc, fstop=2.4)
for i in range(len(K) - 1):
    a, b = K[i], K[i + 1]
    for f in range(a[0], b[0] + 1):
        u = (f - a[0]) / (b[0] - a[0]); hold = i % 2 == 0; e = (u if i != 4 else ez(u) * 0.6 + u * 0.4) if hold else ez(u)
        cl = tuple(lerp(x, y, e) for x, y in zip(a[1], b[1])); fl = tuple(lerp(x, y, e) for x, y in zip(a[2], b[2]))
        if a[4]: cl = (cl[0], cl[1] - 0.25 * math.sin(math.pi * e), cl[2] + 0.12 * math.sin(math.pi * e))
        key_cam(cam, focus, f, cl, fl, a[3] + (b[3] - a[3]) * e)

# ── 人の動き ──
def hopf(f, f0, amp=0.07): a = f - f0; return amp * math.exp(-a / 7.0) * abs(math.sin(a * 0.42)) if a >= 0 else 0
for f in range(F1 + 1):
    p1["root"].location = (CX - 0.16, 0.15, 0.70 + hopf(f, 248)); big = 1 + 0.4 * ez((f - 246) / 6)
    p1["head"].rotation_euler = (-0.30 + 0.16 * ez((f - 244) / 8) + 0.02 * math.sin(f * 0.1), 0, -0.3 + 0.03 * math.sin(f * 0.1))
    for e_ in p1["eyes"]: e_.scale = (0.022 * big, 0.012, 0.03 * big); e_.keyframe_insert("scale", frame=f)
    p1["head"].keyframe_insert("rotation_euler", frame=f); p1["root"].keyframe_insert("location", frame=f)
    upk = ez((f - 282) / 20)
    for j, q in enumerate(team):
        q["root"].location = (q["x"], 0.82, 0.74 + hopf(f, 302 + j * 4, 0.06))
        q["head"].rotation_euler = (-0.1 + 0.62 * upk + 0.02 * math.sin(f * 0.1 + j), 0, (0.25, 0, -0.25)[j] * (1 - upk) + 0.04 * math.sin(f * 0.06 + j * 2))
        q["root"].keyframe_insert("location", frame=f); q["head"].keyframe_insert("rotation_euler", frame=f)
render(sc, args[0], OUT, F1, args)
