"""リール20「ロゴ、いろんな所へ」（2026-12-13 運営「Apple くらいの高品質な1と2両方」の案2）の 3D。24コマ/秒・11秒＝264コマ。
  <blendervenv>/bin/python blender/r15_logo.py -- preview 0.5,3.0,5.4,7.4,9.8,10.8     # 下書き
  <blendervenv>/bin/python blender/r15_logo.py -- render [はじめ おわり]                  # 本番 → frames15/（0〜263コマ）
明るいスタジオに物を並べ、ロゴが1回の流れで移っていく（カットなし）：
  ポスター → 子の持つスマホ → ノートの表紙 → ノートパソコンのふた → 机を囲む子たちの上に大きく浮かぶ → 手前へ来て、しめの札へ。
ロゴは自分たちのもの（assets/logo.png）だけ。大学のロゴ・実在の会社のロゴは置かない。人はデフォルメ。文字は HTML（r15.html）で重ねる。"""
import bpy, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.path.join(HERE, "..", "frames15"); FPS = 24; F1 = 263
chibi_lib.QUALITY.update(pct=100, samples=16, world="#f2ede4", world_strength=0.22, exposure=-0.22)
sc, M = init(FPS); rnd = random.Random(7); R = math.radians
st = mat("studio", srgb("#e9e2d5"), rough=0.32, coat=0.35); navy = mat("navy", srgb("#0b1730"), rough=0.55)
white = mat("white", srgb("#f7f5f0"), rough=0.5); cream = mat("cream", srgb("#f3e2ae"), rough=0.7); alu = mat("alu", srgb("#c3c9d2"), rough=0.3, metal=0.9)
wood = mat("wood", srgb("#e2cba6"), rough=0.35, coat=0.3); line = mat("line", srgb("#7f93bd"), rough=0.6); scr = mat("scr", srgb("#0b1730"), rough=0.2, emit=srgb("#0e2250"), strength=0.6)
box("floor", (60, 24, 0.1), (4.2, 2, -0.05), st); box("back", (60, 0.1, 9), (4.2, 5.5, 4.4), st)
def area(loc, rot, size, size_y, energy, color=(1, 0.97, 0.93)):
    bpy.ops.object.light_add(type="AREA", location=loc, rotation=rot); L = bpy.context.object
    L.data.shape = "RECTANGLE"; L.data.size = size; L.data.size_y = size_y; L.data.energy = energy; L.data.color = color
area((4.2, -3.0, 5.0), (R(38), 0, 0), 16, 3.5, 1300)                              # 大きくやわらかい主の光（手前の上から）
area((4.2, 3.6, 4.2), (R(-60), 0, 0), 16, 1.6, 420, (1.0, 0.93, 0.84))           # 後ろからのふちの光
area((-3.5, -1.5, 2.2), (0, R(-75), 0), 3, 3, 160, (0.88, 0.93, 1.0))             # 左からのうすい青

# ── 1. ポスター（x=0）と見上げる子 ──
box("pframe", (0.80, 0.03, 1.12), (0, 0.33, 1.72), white, bevel=0.006); box("poster", (0.72, 0.03, 1.04), (0, 0.31, 1.72), navy)
box("pole", (0.05, 0.05, 1.2), (0, 0.36, 0.6), alu); box("pfoot", (0.5, 0.36, 0.03), (0, 0.36, 0.015), alu, bevel=0.01)
for k, w in enumerate((0.46, 0.38, 0.42)): box(f"pl{k}", (w, 0.004, 0.022), (0, 0.292, 1.46 - k * 0.07), line)
p0 = person(0, -0.50, -0.2, 0.70, rnd, M, standing=True)
# ── 2. スマホを持つ子（x=2.3。こっち向き） ──
p1 = person(1, 2.12, 0.15, 0.70, rnd, M, standing=True); p1["root"].rotation_euler = (0, 0, R(180 - 14))
ph = empty((2.52, -0.22, 1.02)); ph.rotation_euler = (R(-8), 0, R(-10))
box("phone", (0.19, 0.02, 0.38), (0, 0, 0), navy, bevel=0.012, parent=ph); box("pscr", (0.172, 0.004, 0.36), (0, -0.011, 0), scr, parent=ph)
ball("hand", (0.05, 0.045, 0.05), (2.44, -0.14, 0.86), mat("hs", srgb("#ffe1c8"), rough=0.7))
# ── 3・4. 机、ノート（x=4.5）、ノートパソコンと子（x=6.0） ──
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
# ── 5. 机を囲む3人（x=8.6）。上にロゴが大きく浮かぶ ──
TX = 8.6
box("ttop", (2.3, 0.7, 0.045), (TX, 0.25, 0.75), wood, bevel=0.008)
for sx in (-1.0, 1.0): box("tleg", (0.05, 0.56, 0.73), (TX + sx, 0.25, 0.365), alu)
team = []
for k, dx in enumerate((-0.68, 0, 0.68)):
    q = person(3 + k, TX + dx, 0.82, 0.74, rnd, M); q["root"].rotation_euler = (0, 0, R(180 + (-8, 0, 8)[k])); team.append(q)
box("cup", (0.07, 0.07, 0.09), (TX - 0.45, 0.1, 0.82), white, bevel=0.02); box("tnote", (0.3, 0.22, 0.012), (TX + 0.35, 0.12, 0.779), cream, bevel=0.003, rot=(0, 0, R(-12)))

# ── ロゴ（絵をそのまま光らせる板。光の当たり方で色が変わらないようにする） ──
img = bpy.data.images.load(os.path.join(HERE, "..", "assets", "logo.png")); ASP = img.size[1] / img.size[0]
lm = bpy.data.materials.new("logo"); lm.use_nodes = True; nt = lm.node_tree; nt.nodes.clear()
tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img; em = nt.nodes.new("ShaderNodeEmission"); em.inputs[1].default_value = 1.15
tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); out = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(tex.outputs["Color"], em.inputs[0]); nt.links.new(tex.outputs["Alpha"], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
lm.blend_method = "BLEND"
bpy.ops.mesh.primitive_plane_add(size=1); logo = bpy.context.object; logo.data.materials.append(lm); logo.visible_shadow = False
# 止まる所：(着くコマ, 離れるコマ, 位置, 傾き x 度, 回り z 度, 幅)
S = [(0, 34, (0, 0.288, 1.90), 90, 0, 0.56),
     (58, 88, (2.5215, -0.2335, 1.03), 82, -10, 0.15),
     (112, 140, (4.531, -0.057, 0.8065), 0, 9, 0.25),
     (162, 192, (LX, -0.139, 0.985), 104, 0, 0.27),
     (220, 246, (TX, 0.25, 1.98), 90, 0, 1.25),
     (263, 263, (TX, -1.3, 1.52), 90, 0, 0.72)]
def lerp(a, b, u): return a + (b - a) * u
LP = {}
for i, (f0, f1_, pos, rx, rz, w) in enumerate(S):
    for f in range(f0, f1_ + 1): LP[f] = (pos, rx, rz, w * (1 + 0.07 * math.exp(-(f - f0) / 3.0) * math.cos((f - f0) * 0.9)) if i else w)   # 着いたとき、少しはずむ
    if i + 1 < len(S):
        g0, _, pos2, rx2, rz2, w2 = S[i + 1]
        for f in range(f1_ + 1, g0):
            u = ez((f - f1_) / (g0 - f1_)); arc = math.sin(math.pi * u); last = i + 2 == len(S)
            p = (lerp(pos[0], pos2[0], u), lerp(pos[1], pos2[1], u) - (0 if last else 0.32 * arc), lerp(pos[2], pos2[2], u) + (0 if last else 0.3 * arc))
            LP[f] = (p, lerp(rx, rx2, u), lerp(rz, rz2, u), lerp(w, w2, u) * (1 + (0 if last else 0.35 * arc)))
for f in range(F1 + 1):
    pos, rx, rz, w = LP[f]
    logo.location = pos; logo.rotation_euler = (R(rx), 0, R(rz)); logo.scale = (w, w * ASP, 1)
    for d in ("location", "rotation_euler", "scale"): logo.keyframe_insert(d, frame=f)

# ── カメラ（ロゴを追う。止まっている間も、ゆっくり寄る） ──
K = [(0,   (0.10, -3.35, 1.45), (-0.16, 0.3, 1.42), 46),
     (34,  (0.14, -3.05, 1.47), (-0.14, 0.3, 1.46), 46),
     (60,  (2.38, -1.95, 1.30), (2.36, 0, 1.24), 50),
     (88,  (2.44, -1.72, 1.28), (2.40, 0, 1.22), 50),
     (114, (4.52, -1.25, 1.78), (4.53, -0.05, 0.80), 50),
     (140, (4.56, -1.12, 1.70), (4.54, -0.05, 0.80), 50),
     (164, (5.92, -1.95, 1.16), (6.02, 0.1, 1.03), 50),
     (192, (5.98, -1.75, 1.15), (6.04, 0.1, 1.04), 50),
     (222, (TX, -3.15, 1.42), (TX, 0.3, 1.50), 42),
     (246, (TX, -2.98, 1.44), (TX, 0.3, 1.53), 42),
     (263, (TX, -2.9, 1.48), (TX, 0.0, 1.54), 42)]
def cr(p0, p1, p2, p3, u):
    return tuple(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3) for a, b, c, d in zip(p0, p1, p2, p3))
cam, focus = camera(sc, fstop=2.4); CAM = {}
for i in range(len(K) - 1):
    a, b = K[i], K[i + 1]; p, n = K[max(i - 1, 0)], K[min(i + 2, len(K) - 1)]
    for f in range(a[0], b[0] + 1):
        u = (f - a[0]) / (b[0] - a[0]); hold = i % 2 == 0 and i < 9                 # 止まっている間は、まっすぐゆっくり
        e = u if hold else ez(u)
        cl = tuple(lerp(x, y, e) for x, y in zip(a[1], b[1])); fl = tuple(lerp(x, y, e) for x, y in zip(a[2], b[2]))
        if not hold and i < 9: cl = (cl[0], cl[1] - 0.25 * math.sin(math.pi * e), cl[2] + 0.12 * math.sin(math.pi * e))    # 移るあいだは少し引く
        CAM[f] = cl; key_cam(cam, focus, f, cl, fl, a[3] + (b[3] - a[3]) * e)

# ── 人の動き ──
def look(pp, f, tx, tz, k=1.0, base=180):                                          # ロゴの方を見る（顔は +y が前。base は体の向き）
    hx, hy = pp["x"], pp["y"]; lp = LP[f][0]
    yaw = math.atan2(lp[0] - hx, (lp[1] - hy)) ; pitch = math.atan2(lp[2] - tz, math.hypot(lp[0] - hx, lp[1] - hy))
    return yaw, pitch
for f in range(F1 + 1):
    lp = LP[f][0]
    # 1人目：ポスターを見上げ、ロゴが出ていくと目で追う
    d = math.atan2(lp[0] - p0["x"], lp[1] - p0["y"]); up = math.atan2(lp[2] - 1.4, math.hypot(lp[0] - p0["x"], lp[1] - p0["y"]))
    d = max(-1.2, min(1.2, d)); k = 1 - ez((f - 70) / 30)
    p0["head"].rotation_euler = (max(-0.1, min(0.6, up)) * 0.8 + 0.02 * math.sin(f * 0.12), 0, -d * 0.7 * k); p0["root"].rotation_euler = (0, 0, -d * 0.3 * k + 0.02 * math.sin(f * 0.05))
    # 2人目：スマホを見ている。ロゴが着くと、ぴょんとはずんで目が大きく
    a = max(0.0, f - 58); hop = 0.07 * math.exp(-a / 7.0) * abs(math.sin(a * 0.42)) if f >= 58 else 0
    p1["root"].location = (2.12, 0.15, 0.70 + hop); big = 1 + 0.4 * ez((f - 56) / 6) * (1 - ez((f - 100) / 20))
    p1["head"].rotation_euler = (-0.32 + 0.1 * ez((f - 58) / 8), 0, -0.3 + 0.03 * math.sin(f * 0.1))
    for e_ in p1["eyes"]: e_.scale = (0.022 * big, 0.012, 0.03 * big); e_.keyframe_insert("scale", frame=f)
    # 3人目：パソコンのふたの上からのぞく。ロゴが着くと、にゅっと顔を上げる
    peek = 0.10 * ez((f - 160) / 10)
    p2["root"].location = (LX, 0.72, 0.66 + peek + 0.006 * math.sin(f * 0.2)); p2["head"].rotation_euler = (-0.12 + 0.02 * math.sin(f * 0.11), 0, 0.06 * math.sin(f * 0.07))
    # 机の3人：ロゴが来ると見上げて、順にはずむ
    upk = ez((f - 200) / 22)
    for j, q in enumerate(team):
        a = max(0.0, f - (222 + j * 4)); hop = 0.06 * math.exp(-a / 9.0) * abs(math.sin(a * 0.4)) if f >= 222 + j * 4 else 0
        q["root"].location = (q["x"], 0.82, 0.74 + hop)
        q["head"].rotation_euler = (-0.1 + 0.62 * upk + 0.02 * math.sin(f * 0.1 + j), 0, (0.25, 0, -0.25)[j] * (1 - upk) + 0.04 * math.sin(f * 0.06 + j * 2))
        q["root"].keyframe_insert("location", frame=f); q["head"].keyframe_insert("rotation_euler", frame=f)
    for o in (p0, p1, p2): o["head"].keyframe_insert("rotation_euler", frame=f)
    p0["root"].keyframe_insert("rotation_euler", frame=f); p1["root"].keyframe_insert("location", frame=f); p2["root"].keyframe_insert("location", frame=f)
render(sc, args[0], OUT, F1, args)
