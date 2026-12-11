"""リール17「開けても、開けても」（案A。2026-12-10 運営「Aはそのまま作って」）の 3D。24コマ/秒・9秒＝216コマで、切れ目なくくり返す。
  <blendervenv>/bin/python blender/r12_loop.py preview 0.2,1.4,4.4,7.2     # 下書き
  <blendervenv>/bin/python blender/r12_loop.py render [はじめ おわり]        # 本番 → frames12/（0〜215コマ）
自分の目線で廊下のドアを開ける → 授業中の子が一斉に振り向く → 閉めて隣のドアへ → また振り向く → 3つ目は1人だけ → 次のドアへ。
廊下は 2.4m ごとに同じドアが並ぶ（札は S402・S403・S404 のくり返し）ので、4つ目のドアの前（216コマ目）は 0コマ目と同じ絵になる。
教室は1つだけ作って、ドアが閉まっているあいだに次のドアの後ろへ動かす。札の教室名は演出（その教室の実際の様子ではない）。"""
import bpy, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chibi_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.path.join(HERE, "..", "frames12"); FPS = 24; F1 = 215; P = 2.4
sc, M = init(FPS)

# ── 廊下（x 方向にのびる。壁は y=0、カメラは y<0） ──
HG = 2.75; X0, X1 = -2 * P, 6 * P
box("cfloor", (X1 - X0, 6, 0.1), ((X0 + X1) / 2, -3, -0.05), M["floor"]); box("cceil", (X1 - X0, 6, 0.1), ((X0 + X1) / 2, -3, HG + 0.05), M["ceil"])
box("cback", (X1 - X0, 0.1, HG), ((X0 + X1) / 2, -3.2, HG / 2), M["wall"])
NAMES = ["S402", "S403", "S404"]; font = bpy.data.fonts.load(FONT); hinges = {}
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
    L.data.shape = "RECTANGLE"; L.data.size = 0.5; L.data.size_y = 1.3; L.data.energy = 75; L.data.color = (1.0, 0.95, 0.88)
    box("panel", (0.5, 1.3, 0.02), (dx, -1.6, HG - 0.012), M["panel"])
    h = empty((dx - 0.46, 0.02, 0)); hinges[k] = h                       # ドア（左のちょうつがいで、部屋の中へ開く）
    for o in [box("leaf", (0.92, 0.045, 2.05), (dx, 0.02, 1.035), M["door"], bevel=0.006), box("dwinf", (0.36, 0.05, 1.01), (dx + 0.2, 0.02, 1.45), M["frame"], bevel=0.004),
              box("dwin", (0.3, 0.055, 0.95), (dx + 0.2, 0.02, 1.45), M["frost"], bevel=0.004), box("kick", (0.92, 0.05, 0.22), (dx, 0.02, 0.13), M["metal"]),
              box("hbase", (0.05, 0.06, 0.2), (dx + 0.37, -0.01, 1.0), M["metal"], bevel=0.004), box("hneck", (0.02, 0.07, 0.02), (dx + 0.37, -0.05, 1.02), M["metal"]),
              box("hlever", (0.14, 0.02, 0.022), (dx + 0.31, -0.085, 1.02), M["metal"], bevel=0.008)]:
        o.parent = h; o.matrix_parent_inverse = h.matrix_world.inverted()

# ── 教室（1つだけ。ドアが閉まっているあいだに、次のドアの後ろへ動かす） ──
R = empty((0, 0, 0)); seats = classroom(M, parent=R)
rnd = random.Random(11); G = [empty((0, 0, 0), R) for _ in range(3)]; PPL = [[], [], []]
for g, (n, seed) in enumerate(((13, 3), (15, 8), (1, 5))):
    rr = random.Random(seed)                                               # 手前の3列を先に埋める（戸口から見て、近くの子が大きく映る）
    near = [s for s in seats if s[0] <= 2]; far = [s for s in seats if s[0] > 2]; rr.shuffle(near); rr.shuffle(far)
    pool = near[:n - 2] + far if g < 2 else [s for s in seats if s[0] == 0 and s[1] == 1 and s[2] < 0]
    for i, (r, c, sx, x, y) in enumerate(pool[:n]):
        PPL[g].append(dict(person(g * 40 + i, x, y, 0.445, rr, M, parent=G[g]), r=r, j=rr.random()))
teacher = person(99, 1.6 + 1.0, RD - 1.3, 0.7, rnd, M, parent=G[1], standing=True); teacher["root"].rotation_euler = (0, 0, math.radians(180))
PPL[1].append(dict(teacher, r=5, j=0.0, base=math.radians(180)))

# ── 動き。3つのドアを同じ間合いでくり返す（1つ 72コマ＝3秒） ──
SEG = 72; OPEN_A, OPEN_B, CLOSE_A, CLOSE_B, MOVE_A = 8, 20, 50, 58, 58        # 開けはじめ・開ききり・閉めはじめ・閉まる・横へ動きだす
TURN = [(17, 12, 9), (15, 3, 5), (19, 0, 16)]                                  # 振り向きはじめ・人ごとのずれの幅・振り向く速さ（コマ）
def door_angle(u): return 96 * ez((u - OPEN_A) / (OPEN_B - OPEN_A)) * (1 - ez((u - CLOSE_A) / (CLOSE_B - CLOSE_A)))
for k in range(3):
    for f in range(0, F1 + 2):
        hinges[k].rotation_euler = (0, 0, math.radians(door_angle(f - k * SEG))); hinges[k].keyframe_insert("rotation_euler", frame=f)
for f, x in ((0, 0), (SEG - 6, P), (2 * SEG - 6, 2 * P)):                      # 部屋：ドアが閉まっているあいだに次のドアの後ろへ
    R.location = (x, 0, 0); R.keyframe_insert("location", frame=f)
constant(R)
for g in range(3):                                                           # 人：見えているドアの組だけ置く（ほかは床の下へ）
    keys = [(0, g == 0)] + ([(g * SEG - 6, True)] if g else []) + [((g + 1) * SEG - 6, False)]
    for f, on in keys:
        G[g].location = (0, 0, 0) if on else (0, 0, -60); G[g].keyframe_insert("location", frame=f)
    constant(G[g])
for g in range(3):
    t0, spread, speed = TURN[g]
    for p in PPL[g]:
        ph = p["j"] * 6.28; base = p.get("base", 0.0); down = 0.08 + 0.2 * p["j"]
        ang = math.atan2(p["x"] - 0.1, -p["y"])                                      # ドア（部屋の中の座標で x=0.1, y=0）のほうを向く角度
        ang = ang - base if base else max(-2.7, min(2.7, ang))                       # 前に立つ人は、もともと教室のほうを向いている
        st = t0 + p["j"] * spread + (p["r"] * 1.2 if g == 0 else 0)
        for f in range(g * SEG, (g + 1) * SEG + 1):
            u = f - g * SEG; k = ez((u - st) / speed)
            wob = 0.05 * math.sin(u * 0.21 + ph) * (1 - k)
            p["head"].rotation_euler = (down * (1 - k) + wob, 0, ang * 0.74 * k + (0.06 * math.sin(u * 0.35 + ph) * k if g == 2 else 0))
            p["root"].rotation_euler = (0, 0, base + ang * 0.26 * k)
            big = 1 + (0.55 if g == 2 else 0.3) * ez((u - st - speed * 0.6) / 5)            # 目が合って、目が少し大きくなる
            for e in p["eyes"]:
                e.scale = (0.022 * big, 0.012, 0.03 * big); e.keyframe_insert("scale", frame=f)
            p["head"].keyframe_insert("rotation_euler", frame=f); p["root"].keyframe_insert("rotation_euler", frame=f)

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
