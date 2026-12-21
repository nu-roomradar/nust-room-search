"""リール28「机の上のピタゴラ装置」（2026-12-21 運営「営業してる感なしの面白いリール」）の 3D。24コマ/秒、0〜299コマ（12.5秒）。
  <blendervenv>/bin/python blender/r25_pita.py preview 0.5,2.2,4.0,5.6,6.6,7.6,9.5
  <blendervenv>/bin/python blender/r25_pita.py render [はじめ おわり]        # → frames25/
A   0〜61 ：本の山から、ものさしの坂をビー玉が転がる
B  62〜135：消しゴムのドミノが順に倒れる。4つ目だけ、消しゴムのふりをして並んでいた子（押されてよろけ、次の消しゴムを手で押す）
C 132〜140：さいごの消しゴムがシーソー（ものさし＋チョーク）を押し、反対側の紙の玉がとぶ
D 138〜222：紙の玉が、タワー・スコラのまわりを2周まわりながら上がり、屋上へ（あり得ない動き。2026-12-21 運営「あり得ない感じも」）
E 222〜299：屋上の小さな子が受けとって、とびはねる。旗があがる
アプリの話はしない。窓のあかりは出さない（あかりは再開の日まで取っておく）。動きは手づけ（物理の計算は使わない）。"""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
from story_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.environ.get("R25_OUT") or os.path.join(HERE, "..", "frames25"); FPS = 24; F1 = 299
chibi_lib.QUALITY.update(pct=int(os.environ.get("R25_PCT", "100")), samples=int(os.environ.get("R25_SMP", "16")), world="#cfd8e6", world_strength=0.7, exposure=0.15)
Rd = math.radians
sc, M = init(FPS)
box("ground", (14, 9, 0.2), (0, -1.5, -0.1), mat("gwood", srgb("#c9a878"), rough=0.35, coat=0.3))
box("back", (40, 0.1, 9), (0, -4.5, 3.4), mat("backw", srgb("#e6dccb"), rough=0.9))
C0 = empty((0, 0, 0)); G = mini_campus(C0); Z0 = G["Z0"]; TT = G["tt"]
bpy.ops.object.light_add(type="SUN", location=(0, 3, 4), rotation=(Rd(48), 0, Rd(-28))); SL = bpy.context.object; SL.data.energy = 3.2; SL.data.angle = Rd(8); SL.data.color = (1.0, 0.95, 0.88)
bpy.ops.object.light_add(type="AREA", location=(-1.2, 2.4, 1.2), rotation=(Rd(-66), 0, Rd(-25))); FL = bpy.context.object; FL.data.size = 2.5; FL.data.energy = 60; FL.data.color = (0.85, 0.9, 1.0)
Y = 0.62                                                                     # しかけを並べる線（模型の手前）
# 本の山と、ものさしの坂
for n, (c, w) in enumerate((("#5b7fb8", 0.34), ("#d9705f", 0.3), ("#e9c46a", 0.32), ("#6aa58a", 0.28))):
    box("book", (w, 0.24, 0.05), (1.34 + 0.01 * (n % 2), Y, 0.025 + n * 0.05), mat(f"bk{n}", srgb(c), rough=0.6), bevel=0.006)
    box("page", (w - 0.02, 0.242, 0.036), (1.34 + 0.01 * (n % 2) - 0.006, Y, 0.025 + n * 0.05), mat(f"pg{n}", srgb("#f3efe4"), rough=0.9))
RX0, RZ0, RX1, RZ1 = 1.24, 0.205, 0.86, 0.006                                # 坂の上と下
RL = math.hypot(RX0 - RX1, RZ0 - RZ1); RA = math.atan2(RZ0 - RZ1, RX0 - RX1)
box("ramp", (RL + 0.04, 0.07, 0.008), ((RX0 + RX1) / 2, Y, (RZ0 + RZ1) / 2), mat("ruler", srgb("#f0e2a8"), rough=0.35, coat=0.4), rot=(0, -RA, 0))
for k in range(9): box("tick", (0.003, 0.03, 0.0085), ((RX0 + (RX1 - RX0) * (k + 0.5) / 9), Y + 0.018, RZ0 + (RZ1 - RZ0) * (k + 0.5) / 9 + 0.0006), mat(f"tk{k}", srgb("#5a5140"), rough=0.6), rot=(0, -RA, 0))
MR = 0.026; MARB = ball("marble", (MR, MR, MR), (0, 0, 0), mat("marb", srgb("#4f8fe0"), rough=0.08, coat=1.0))
# 消しゴムのドミノ
DN = 7; DH, DT, DW = 0.14, 0.03, 0.075; DX = [0.78 - i * 0.08 for i in range(DN)]
DCOL = ["#ffb3a7", "#a9d4ff", "#b9e6c9", "#ffe08a", "#d6c2ff", "#ffc9de", "#9fdcd6"]; DOM = []
DK = 3; dkid = tiny(9, 44, M, None, (DX[DK], Y, 0), s=0.115, rz=90)             # 消しゴムの列にまぎれた子（顔は次の消しゴムのほう）
for i, x in enumerate(DX):
    p = empty((x - DT / 2, Y, 0)); box("dom", (DT, DW, DH), (DT / 2, 0, DH / 2), mat(f"dm{i}", srgb(DCOL[i]), rough=0.75), bevel=0.006, parent=p)
    box("domb", (DT + 0.002, DW + 0.002, 0.05), (DT / 2, 0, 0.045), mat(f"db{i}", srgb("#f4f1ea"), rough=0.8), bevel=0.004, parent=p); DOM.append(p)
    if i == DK:
        for o in p.children: o.hide_render = True
D0, DS, DF = 62, 10, 12                                                      # 倒れはじめ・間・倒れる長さ
# シーソー（チョークの上に、ものさし）と紙の玉
PX, PZ = -0.02, 0.03
box("pivot", (0.03, 0.13, 0.03), (PX, Y, 0.015), M["chalk"], bevel=0.008)
SEE = empty((PX, Y, PZ)); box("plank", (0.42, 0.07, 0.008), (0, 0, 0.004), mat("ruler2", srgb("#9fd0c0"), rough=0.35, coat=0.4), parent=SEE)
box("cup", (0.05, 0.05, 0.006), (-0.19, 0, 0.011), mat("cupm", srgb("#f4f1ea"), rough=0.6), parent=SEE)
A0, A1, FLIP = Rd(-10), Rd(10), 132                                          # 左が下 → 右が下
BR = 0.02; PB = ball("paper", (BR, BR * 0.95, BR * 0.92), (0, 0, 0), mat("paperb", srgb("#fbf7ee"), rough=0.95))
def see_pt(x, a, up=0.0): return (PX + x * math.cos(a) + up * math.sin(a), Y, PZ - x * math.sin(a) + up * math.cos(a))
# 屋上の小さな子と旗
KX, KY = TX + 0.03, 0.05
kid = tiny(1, 41, M, C0, (KX, KY, TT + 0.004)); KH = kid["holder"]
polem = mat("pole", srgb("#d5d9de"), rough=0.3, metal=1.0); flagm = mat("flag", srgb("#ffd45a"), rough=0.6)
FLG = empty((KX + 0.07, KY - 0.02, TT)); box("fpole", (0.004, 0.004, 0.12), (0, 0, 0.06), polem, parent=FLG); box("fflag", (0.05, 0.003, 0.03), (0.027, 0, 0.103), flagm, parent=FLG)
LAUNCH, LAND = 138, 222
def kf(o, path, F): o.keyframe_insert(path, frame=F)
def kids(o): return [o] + [c for ch in o.children for c in kids(ch)]
for F in range(0, F1 + 1):
    # ビー玉：坂を下りて、最初の消しゴムにぶつかって止まる
    if F <= 50:
        k = (F / 50) ** 2; x = RX0 - 0.03 + (RX1 - RX0 + 0.03) * k; z = RZ0 + (RZ1 - RZ0) * max(0.0, (x - RX0) / (RX1 - RX0)) + MR + 0.004
    else:
        k = min(1.0, (F - 50) / 12); x = RX1 + (DX[0] + DT / 2 + MR - RX1) * k; z = MR
        if F > 62: x += 0.012 * ez((F - 62) / 14)                                # はね返って少しもどる
    MARB.location = (x, Y, z); kf(MARB, "location", F)
    # ドミノ
    for i, p in enumerate(DOM):
        k = (F - (D0 + i * DS)) / DF; ang = (44 if i == DK - 1 else 72 if i < DN - 1 else 66 + 14 * ez((F - FLIP) / 8)) * min(1.0, max(0.0, k)) ** 2
        p.rotation_euler = (0, Rd(-ang), 0); kf(p, "rotation_euler", F)
    # 列にまぎれた子：押されてよろける → 次の消しゴムを両手で押す → 立ち直って、頭をかく
    f3 = D0 + DK * DS; hit = ez((F - f3) / 7); back = ez((F - f3 - 16) / 14); lean = hit * (1 - back)
    hh = dkid["holder"]; hh.location = (DX[DK] - 0.022 * lean, Y, 0); kf(hh, "location", F); hh.rotation_euler = (Rd(-30 * lean), 0, Rd(90 - 90 * ez((F - f3 - 30) / 12))); kf(hh, "rotation_euler", F)
    sorry = ez((F - f3 - 40) / 8)
    for n, ap in enumerate(dkid["arms"]):
        ap.rotation_euler = (Rd(95 * lean), Rd((1 if n == 0 else -1) * (12 + (150 + 10 * math.sin(F * 0.6)) * sorry * (n == 0))), 0); kf(ap, "rotation_euler", F)
    # シーソー
    a = A0 + (A1 - A0) * ez((F - FLIP) / 7); SEE.rotation_euler = (0, a, 0); kf(SEE, "rotation_euler", F)
    # 紙の玉：シーソーの上 → とぶ → 屋上の子の手 → 子といっしょにはねる
    jump = 0.02 * abs(math.sin((F - LAND) * 0.28)) * (1 - ez((F - LAND - 40) / 20)) if F > LAND else 0.0
    hand = (KX, KY, TT + 0.004 + 0.066 + jump)
    if F < LAUNCH: PB.location = see_pt(-0.19, a, 0.014 + BR)
    elif F < LAND:
        k = (F - LAUNCH) / (LAND - LAUNCH); p0 = see_pt(-0.19, A1, 0.014 + BR)
        r0 = math.hypot(p0[0] - TX, p0[1]); th = math.atan2(p0[1], p0[0] - TX) - 2 * math.pi * 2.0 * k ** 1.15      # タワーのまわりを2周
        rr = r0 + (0.27 - r0) * ez(k * 3.2); e = ez((k - 0.86) / 0.14); zz = p0[2] + (TT + 0.2 - p0[2]) * ez(k / 0.9)
        sp = (TX + rr * math.cos(th), rr * math.sin(th), zz); PB.location = tuple(a_ + (b_ - a_) * e for a_, b_ in zip(sp, hand))
    else: PB.location = hand
    kf(PB, "location", F)
    # 屋上の子：玉を見上げて手をあげる → 受けとって、はねる
    up = ez((F - (LAND - 22)) / 14)
    for n, ap in enumerate(kid["arms"]): ap.rotation_euler = (0, Rd((1 if n == 0 else -1) * (12 + 158 * up)), 0); kf(ap, "rotation_euler", F)
    KH.location = (KX, KY, TT + 0.004 + jump); kf(KH, "location", F)
    # 旗：受けとったら、あがる
    r = ez((F - (LAND + 6)) / 16); FLG.location = (KX + 0.07, KY - 0.02, TT - 0.13 * (1 - r)); kf(FLG, "location", F)
    for o in kids(FLG): o.hide_render = F < LAND + 6; kf(o, "hide_render", F)

cam, focus = camera(sc, fstop=8.0)
CK = [(0, (1.2, 2.05, 0.5), (1.12, Y, 0.12)), (50, (0.95, 1.95, 0.4), (0.9, Y, 0.06)), (D0 + DS * 6, (0.32, 1.9, 0.36), (0.3, Y, 0.06)),
      (FLIP + 6, (-0.02, 1.95, 0.38), (-0.06, Y, 0.08)), (LAUNCH + 26, (-0.24, 2.15, 0.5), (-0.26, 0.1, 0.34)), (LAND - 14, (-0.24, 2.1, 0.62), (-0.26, 0.05, 0.42)), (LAND + 26, (-0.22, 1.2, 0.74), (-0.25, 0.05, 0.6)), (F1, (-0.2, 1.1, 0.75), (-0.25, 0.05, 0.61))]
def mixp(p, q, k): return tuple(a + (b - a) * k for a, b in zip(p, q))
for F in range(0, F1 + 1):
    j = max(n for n, c in enumerate(CK) if c[0] <= F); j = min(j, len(CK) - 2); k = ez((F - CK[j][0]) / (CK[j + 1][0] - CK[j][0]))
    key_cam(cam, focus, F, mixp(CK[j][1], CK[j + 1][1], k), mixp(CK[j][2], CK[j + 1][2], k), 40)
for o in (cam, focus):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
render(sc, args[0], OUT, F1, args)
