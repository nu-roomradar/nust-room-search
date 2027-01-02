"""リール41「空きコマ、あるある。2」（2027-01-02。2月の1週目。docs/instagram_review.md「2月の進め方の案」）の 3D。24コマ/秒・9秒＝216コマで、切れ目なくくり返す。
  <blendervenv>/bin/python blender/r32_loop2.py preview 0.2,1.45,4.45,7.1,7.7     # 下書き
  <blendervenv>/bin/python blender/r32_loop2.py render [はじめ おわり]              # 本番 → frames32/（0〜215コマ）
リール17（r12_loop.py）と同じ作り（自分の目線で廊下のドアを開けていく）で、中の教室だけを新しくした。時間は夕方。
  1つ目：まっくら。スクリーンの光だけ（上映中）。みんながまぶしそうに振り向く
  2つ目：テスト中。みんな下を向いて書いている。見回りの先生だけがこっちを向いて「しーっ」
  3つ目：だれもいない……と思ったら、机の下から1人、ひょこっ
札の教室名は演出（その教室の実際の様子ではない）。"""
import bpy, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
from story_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.path.join(HERE, "..", "frames32"); FPS = 24; F1 = 215; P = 2.4
chibi_lib.QUALITY.update(world="#4a3f5e", world_strength=0.16)
sc, M = init(FPS)

# ── 廊下（x 方向にのびる。壁は y=0、カメラは y<0） ──
HG = 2.75; X0, X1 = -2 * P, 6 * P
box("cfloor", (X1 - X0, 6, 0.1), ((X0 + X1) / 2, -3, -0.05), M["floor"]); box("cceil", (X1 - X0, 6, 0.1), ((X0 + X1) / 2, -3, HG + 0.05), M["ceil"])
box("cback", (X1 - X0, 0.1, HG), ((X0 + X1) / 2, -3.2, HG / 2), M["wall"])
NAMES = ["S501", "S502", "S503"]; font = bpy.data.fonts.load(FONT); hinges = {}
for k in range(-2, 6):
    dx = k * P
    xa, xb = dx + 0.53, dx + P - 0.53; w = xb - xa                      # ドアとドアのあいだの壁
    box("wall", (w, 0.14, HG), ((xa + xb) / 2, 0, HG / 2), M["wall"]); box("wain", (w, 0.02, 0.95), ((xa + xb) / 2, -0.08, 0.475), M["wain"])
    box("rail", (w, 0.03, 0.04), ((xa + xb) / 2, -0.085, 0.97), M["frame"])
    box("walltop", (1.06, 0.14, HG - 2.16), (dx, 0, (HG + 2.16) / 2), M["wall"])
    for sx in (-0.5, 0.5): box("fr", (0.06, 0.18, 2.16), (dx + sx, 0, 1.08), M["frame"], bevel=0.008)
    box("frtop", (1.06, 0.18, 0.06), (dx, 0, 2.13), M["frame"], bevel=0.008)
    box("plate", (0.62, 0.02, 0.3), (dx, -0.085, 2.42), M["plate"], bevel=0.006)
    bpy.ops.object.text_add(location=(dx, -0.1, 2.405), rotation=(math.radians(90), 0, 0)); t = bpy.context.object
    t.data.body = NAMES[k % 3]; t.data.font = font; t.data.size = 0.24; t.data.align_x = "CENTER"; t.data.align_y = "CENTER"; t.data.extrude = 0.002; t.data.materials.append(M["ink"])
    box("sw", (0.08, 0.012, 0.12), (dx - 0.78, -0.08, 1.25), M["plate"], bevel=0.004)
    bpy.ops.object.light_add(type="AREA", location=(dx, -1.6, HG - 0.06)); L = bpy.context.object
    L.data.shape = "RECTANGLE"; L.data.size = 0.5; L.data.size_y = 1.3; L.data.energy = 62; L.data.color = (1.0, 0.88, 0.74)
    box("panel", (0.5, 1.3, 0.02), (dx, -1.6, HG - 0.012), M["panel"])
    h = empty((dx - 0.46, 0.02, 0)); hinges[k] = h                       # ドア（左のちょうつがいで、部屋の中へ開く）
    for o in [box("leaf", (0.92, 0.045, 2.05), (dx, 0.02, 1.035), M["door"], bevel=0.006), box("dwinf", (0.36, 0.05, 1.01), (dx + 0.2, 0.02, 1.45), M["frame"], bevel=0.004),
              box("dwin", (0.3, 0.055, 0.95), (dx + 0.2, 0.02, 1.45), M["frost"], bevel=0.004), box("kick", (0.92, 0.05, 0.22), (dx, 0.02, 0.13), M["metal"]),
              box("hbase", (0.05, 0.06, 0.2), (dx + 0.37, -0.01, 1.0), M["metal"], bevel=0.004), box("hneck", (0.02, 0.07, 0.02), (dx + 0.37, -0.05, 1.02), M["metal"]),
              box("hlever", (0.14, 0.02, 0.022), (dx + 0.31, -0.085, 1.02), M["metal"], bevel=0.008)]:
        o.parent = h; o.matrix_parent_inverse = h.matrix_world.inverted()

# ── 教室（1つだけ。ドアが閉まっているあいだに、次のドアの後ろへ動かす） ──
R = empty((0, 0, 0)); before = set(bpy.data.objects); seats = classroom(M, parent=R); new = [o for o in bpy.data.objects if o not in before]
CEIL = [o for o in new if o.type == "LIGHT" and abs(o.location.z - (RH - 0.05)) < 0.01]; WIN = [o for o in new if o.type == "LIGHT" and o not in CEIL]
rpan = mat("rpanel", srgb("#ffffff"), emit=srgb("#fff6e6"), strength=2.5); sky = bpy.data.materials["sky"]
for o in new:
    if o.name.startswith("rpan"): o.data.materials[0] = rpan
def em(m): return m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
sky.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (*srgb("#ff9a58"), 1); sky.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*srgb("#f2b07a"), 1)
for L in WIN: L.data.color = (1.0, 0.58, 0.32)
scr = mat("screen", srgb("#eef4ff"), emit=srgb("#cfe2ff"), strength=4.0); SC = empty((0, 0, -60), R)          # 上映中のスクリーン（1つ目のドアのあいだだけ出す）
box("scr", (3.3, 0.03, 1.86), (1.6, RD - 0.09, 1.62), scr, parent=SC); box("scrbar", (3.4, 0.05, 0.06), (1.6, RD - 0.09, 2.58), M["frame"], parent=SC)
bpy.ops.object.light_add(type="AREA", location=(1.6, RD - 0.3, 1.6), rotation=(math.radians(90), 0, 0)); SL = bpy.context.object; SL.data.shape = "RECTANGLE"; SL.data.size = 3.2; SL.data.size_y = 1.8; SL.data.color = (0.72, 0.84, 1.0); SL.parent = SC
cur = mat("curtain", srgb("#3b3550"), rough=0.9); box("curtain", (0.06, RD, 1.9), (1.6 - RW / 2 + 0.12, RD / 2, 1.75), cur, parent=SC)      # 暗幕
paper = mat("paper", srgb("#ffffff"), rough=0.6); pencil = mat("pencil", srgb("#f2c14e"), rough=0.5)
rnd = random.Random(11); G = [empty((0, 0, 0), R) for _ in range(3)]; PPL = [[], [], []]
for g, (n, seed) in enumerate(((14, 4), (15, 9))):                            # 1つ目・2つ目の教室の子（手前の列を先に埋める）
    rr = random.Random(seed); near = [s for s in seats if s[0] <= 2]; far = [s for s in seats if s[0] > 2]; rr.shuffle(near); rr.shuffle(far)
    for i, (r, c, sx, x, y) in enumerate((near[:n - 3] + far)[:n]):
        PPL[g].append(dict(person(g * 40 + i, x, y, 0.445, rr, M, parent=G[g]), r=r, j=rr.random()))
        if g == 1:                                                            # テスト：答案と鉛筆
            box("ans", (0.26, 0.19, 0.004), (x, y + 0.5, 0.742), paper, rot=(0, 0, rr.uniform(-0.2, 0.2)), parent=G[g]); box("pen", (0.012, 0.13, 0.012), (x + 0.16, y + 0.5, 0.746), pencil, rot=(0, 0, rr.uniform(-0.6, 0.6)), parent=G[g])
TH_ = empty((1.25, 2.9, 0), G[1]); TH_.rotation_euler = (0, 0, math.radians(180 - 22)); TCH = teacher(99, M, parent=TH_)      # 見回りの先生（通路に立って、ドアのほうを向く）
HIDE = next(s for s in seats if s[0] == 0 and s[1] == 1 and s[2] < 0)          # 3つ目：机の下から出てくる子
pop = dict(person(120, HIDE[3], HIDE[4] + 0.1, 0.445, random.Random(5), M, parent=G[2]), j=0.4); PPL[2].append(pop)
for k in range(3):                                                           # 3つ目の教室は、机の上にわすれ物が少し
    x, y = 1.6 - 2.6 + k * 2.6, 1.9 + 1.65 * (k + 1); box("note", (0.2, 0.27, 0.02), (x + 0.3, y, 0.75), mat(f"nb{k}", srgb(["#6fa8dc", "#f6b26b", "#93c47d"][k]), rough=0.7), rot=(0, 0, 0.3 * k - 0.2), parent=G[2])

# ── 動き。3つのドアを同じ間合いでくり返す（1つ 72コマ＝3秒） ──
SEG = 72; OPEN_A, OPEN_B, CLOSE_A, CLOSE_B, MOVE_A = 8, 20, 50, 58, 58
def door_angle(u): return 96 * ez((u - OPEN_A) / (OPEN_B - OPEN_A)) * (1 - ez((u - CLOSE_A) / (CLOSE_B - CLOSE_A)))
for k in range(3):
    for f in range(0, F1 + 2):
        hinges[k].rotation_euler = (0, 0, math.radians(door_angle(f - k * SEG))); hinges[k].keyframe_insert("rotation_euler", frame=f)
for f, x in ((0, 0), (SEG - 6, P), (2 * SEG - 6, 2 * P)):
    R.location = (x, 0, 0); R.keyframe_insert("location", frame=f)
constant(R)
for g in range(3):
    keys = [(0, g == 0)] + ([(g * SEG - 6, True)] if g else []) + [((g + 1) * SEG - 6, False)]
    for f, on in keys:
        G[g].location = (0, 0, 0) if on else (0, 0, -60); G[g].keyframe_insert("location", frame=f)
    constant(G[g])
# 明かり：1つ目は暗い（スクリーンだけ）。2つ目は蛍光灯。3つ目は夕日だけ
LIT = [dict(ceil=0, pan=0.0, win=0, sky=0.02, scr=True), dict(ceil=72, pan=2.5, win=80, sky=1.3, scr=False), dict(ceil=10, pan=0.3, win=230, sky=2.0, scr=False)]
for g, q in enumerate(LIT):
    f = 0 if g == 0 else g * SEG - 6
    for L in CEIL: L.data.energy = q["ceil"]; L.data.keyframe_insert("energy", frame=f)
    for L in WIN: L.data.energy = q["win"]; L.data.keyframe_insert("energy", frame=f)
    em(rpan).default_value = q["pan"]; em(rpan).keyframe_insert("default_value", frame=f); em(sky).default_value = q["sky"]; em(sky).keyframe_insert("default_value", frame=f)
    SC.location = (0, 0, 0) if q["scr"] else (0, 0, -60); SC.keyframe_insert("location", frame=f); SL.data.energy = 300 if q["scr"] else 0; SL.data.keyframe_insert("energy", frame=f)
for o in CEIL + WIN + [SL]: constant(o.data, "energy")
constant(SC)
for m in (rpan, sky):
    for fc in m.node_tree.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
A0, A1 = TCH["arms"]
for f in range(0, F1 + 2):
    # 1つ目：スクリーンを見ていて、ドアの光で振り向く。まぶしくて目を細める
    u = f
    for p in PPL[0]:
        ph = p["j"] * 6.28; ang = max(-2.7, min(2.7, math.atan2(p["x"] - 0.1, -p["y"]))); st = 16 + p["j"] * 10 + p["r"] * 1.1; k = ez((u - st) / 8)
        p["head"].rotation_euler = (-0.16 * (1 - k) + 0.03 * math.sin(u * 0.2 + ph) * (1 - k), 0, ang * 0.74 * k); p["root"].rotation_euler = (0, 0, ang * 0.26 * k)
        sq = 1 - 0.72 * ez((u - st - 4) / 5)
        for e in p["eyes"]: e.scale = (0.026, 0.012, 0.03 * sq); e.keyframe_insert("scale", frame=f)
        p["head"].keyframe_insert("rotation_euler", frame=f); p["root"].keyframe_insert("rotation_euler", frame=f)
    # 2つ目：みんな下を向いて書いている。先生だけがこっちを向いて、指を口に
    u = f - SEG
    for p in PPL[1]:
        ph = p["j"] * 6.28
        p["head"].rotation_euler = (0.52 + 0.04 * math.sin(u * 0.5 + ph), 0.05 * math.sin(u * 0.33 + ph), 0.1 * math.sin(ph)); p["root"].rotation_euler = (0.1, 0, 0.05 * math.sin(ph * 2))
        p["head"].keyframe_insert("rotation_euler", frame=f); p["root"].keyframe_insert("rotation_euler", frame=f)
    k = ez((u - 17) / 7); sh = ez((u - 23) / 7); TCH["head"].rotation_euler = (0.25 * (1 - k), 0, math.radians(-40) * (1 - k) + math.radians(22) * k); TCH["root"].rotation_euler = (0, 0, math.radians(-30) * (1 - k))
    A0.rotation_euler = (math.radians(8 + 150 * sh), math.radians(12 - 34 * sh), 0); A1.rotation_euler = (math.radians(8), math.radians(-12), 0)
    for sx, b_ in TCH["brows"]: b_.rotation_euler = (0, math.radians(-sx * (30 - 18 * k)), 0); b_.keyframe_insert("rotation_euler", frame=f)
    for o in (TCH["head"], TCH["root"], A0, A1): o.keyframe_insert("rotation_euler", frame=f)
    # 3つ目：だれもいない……と思ったら、机の下から ひょこっ
    u = f - 2 * SEG; k = 0 if u < 30 else min(1, 1 + 2.2 * ((u - 30) / 7 - 1) ** 3 + 1.2 * ((u - 30) / 7 - 1) ** 2) if u < 37 else 1
    ang = math.atan2(pop["x"] - 0.1, -pop["y"]); pop["root"].location = (pop["x"], pop["y"] + 0.1, 0.445 - 1.5 * (1 - k)); pop["root"].keyframe_insert("location", frame=f)
    pop["root"].rotation_euler = (0, 0, ang * 0.3); pop["head"].rotation_euler = (0, 0.12 * math.sin(u * 0.3) * k, ang * 0.7); big = 1 + 0.5 * ez((u - 36) / 5)
    for e in pop["eyes"]: e.scale = (0.022 * big, 0.012, 0.03 * big); e.keyframe_insert("scale", frame=f)
    pop["root"].keyframe_insert("rotation_euler", frame=f); pop["head"].keyframe_insert("rotation_euler", frame=f)

# ── カメラ（自分の目線）。ドアの前 → 開いたら半歩入る → 閉まったら横へ歩く ──
cam, focus = camera(sc)
for f in range(0, F1 + 2):
    g = min(2, f // SEG) if f < 3 * SEG else 3; u = f - g * SEG if g < 3 else 0
    inn = ez((u - OPEN_A - 3) / 12) * (1 - ez((u - CLOSE_A + 4) / 8)) if g < 3 else 0       # 中をのぞきこむ量
    mv = ez((u - MOVE_A) / (SEG - MOVE_A)) if g < 3 else 0                                    # 隣のドアへ
    x = g * P + mv * P
    bob = 0.018 * math.sin(mv * math.pi * 2)                                                  # 歩くときの上下
    cl = (x + 0.1 - 0.06 * inn, -1.25 + 1.12 * inn, 1.48 + bob - 0.16 * inn)       # 開いたら、戸口まで入って少しかがむ（子どもたちの目の高さへ）
    fl = (x + 0.05 + 0.95 * inn + 0.25 * math.sin(mv * math.pi), 3.4 * inn, 1.4 - 0.62 * inn)
    key_cam(cam, focus, f, cl, fl, 26 - 7 * inn)
render(sc, args[0], OUT, F1, args)
