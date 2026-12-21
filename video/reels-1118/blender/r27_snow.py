"""リール30「ちいさな駿河台の冬」（2026-12-21 運営「営業してる感なしの面白いリール」）の 3D。24コマ/秒、0〜263コマ（11.0秒）。
  <blendervenv>/bin/python blender/r27_snow.py preview 0.5,3.0,5.5,7.5,9.2,10.5
  <blendervenv>/bin/python blender/r27_snow.py render [はじめ おわり]        # → frames27/
A   0〜71 ：机の上の駿河台の模型に、雪がふりはじめる
B  72〜167：屋上と広場に雪がつもる。広場の小さな子ふたりが雪だるまを作る
C 168〜263：できた！とはねた子が、すべってころぶ。もうひとりが手をふる
昼の場面。窓のあかりは出さない（あかりは再開の日まで取っておく）。アプリの話はしない。"""
import bpy, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
from story_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.environ.get("R27_OUT") or os.path.join(HERE, "..", "frames27"); FPS = 24; F1 = 263
chibi_lib.QUALITY.update(pct=int(os.environ.get("R27_PCT", "100")), samples=int(os.environ.get("R27_SMP", "16")), world="#dfe6f0", world_strength=0.9, exposure=0.0)
Rd = math.radians
sc, M = init(FPS)
box("ground", (14, 9, 0.2), (0, -1.5, -0.1), mat("gwood", srgb("#c9a878"), rough=0.35, coat=0.3))
box("back", (40, 0.1, 9), (0, -4.5, 3.4), mat("backw", srgb("#aebbd0"), rough=0.9))
C0 = empty((0, 0, 0)); G = mini_campus(C0); Z0 = G["Z0"]; TT = G["tt"]; IT = G["it"]
bpy.ops.object.light_add(type="SUN", location=(0, 3, 4), rotation=(Rd(50), 0, Rd(-24))); SL = bpy.context.object; SL.data.energy = 2.2; SL.data.angle = Rd(20); SL.data.color = (0.95, 0.97, 1.0)
snow = mat("snow", srgb("#f7f9fc"), rough=0.9)
# つもる雪：屋上・広場・台のふち・木の上（下から出てくる＝だんだん厚くなる）
LAY = []
def layer(size, loc, f0, f1):
    p = empty((0, 0, 0)); box("snowl", size, loc, snow, bevel=min(size[2] * 0.45, 0.006), parent=p); LAY.append((p, size[2], f0, f1))
layer((44 * K, 32 * K, 0.02), (TX, 0, TT + 0.016), 60, 190); layer((58 * K, 24 * K, 0.018), (IX, 0, IT + 0.012), 60, 190)
layer((30 * K, 0.3, 0.008), (PLX, 0.01, Z0 + 0.004), 80, 200); layer((1.08, 0.07, 0.008), (0.07, 0.225, Z0 + 0.004), 80, 200)
for x in [IX + k * K for k in range(-26, 30, 9)] + [TX + k * K for k in (-20, -8, 12, 20)]:
    b = ball("snowt", (0.013, 0.013, 0.008), (x, 0.185, Z0 + 0.047), snow); LAY.append((b, 0, 90, 180))
# ふる雪
rnd = random.Random(7); FLK = []
for n in range(170):
    r = rnd.uniform(0.004, 0.008); o = ball("flake", (r, r, r), (0, 0, 0), snow)
    FLK.append((o, rnd.uniform(-0.75, 0.85), rnd.uniform(-0.25, 0.9), rnd.uniform(0, 1.3), rnd.uniform(0.18, 0.3), rnd.uniform(0, 6.3), rnd.uniform(0, 60)))
# 雪だるまと、広場の小さな子ふたり
SX, SY = PLX + 0.0, 0.12
body = ball("sbody", (0.022, 0.022, 0.02), (SX, SY, Z0 + 0.024), snow); head = ball("shead", (0.014, 0.014, 0.013), (SX, SY, Z0 + 0.052), snow)
nose = ball("snose", (0.003, 0.006, 0.003), (SX, SY + 0.015, Z0 + 0.052), mat("carrot", srgb("#f08a3c"), rough=0.6))
eyes = [ball("seye", (0.002, 0.002, 0.002), (SX + s * 0.005, SY + 0.012, Z0 + 0.057), M["eye"]) for s in (-1, 1)]
cap = box("scap", (0.014, 0.014, 0.008), (SX, SY, Z0 + 0.068), mat("capm", srgb("#d6453d"), rough=0.7), bevel=0.003)
ka = tiny(1, 42, M, C0, (SX - 0.05, SY + 0.005, Z0 + 0.008), rz=-60); kb = tiny(2, 43, M, C0, (SX + 0.05, SY + 0.005, Z0 + 0.008), rz=60)
def kf(o, path, F): o.keyframe_insert(path, frame=F)
DONE, SLIP = 168, 206
for F in range(0, F1 + 1):
    for p, th, f0, f1 in LAY:
        r = ez((F - f0) / (f1 - f0))
        if th: p.location = (0, 0, -th * 1.05 * (1 - r)); kf(p, "location", F)
        else: p.scale = tuple(v * r for v in (0.013, 0.013, 0.008)); kf(p, "scale", F)
    dens = ez(F / 60)
    for n, (o, x, y, z, v, ph, t0) in enumerate(FLK):
        zz = 1.35 - ((z + v * (F + t0) / FPS) % 1.35)
        o.location = (x + 0.02 * math.sin(F * 0.09 + ph), y, zz); kf(o, "location", F)
        o.hide_render = (n / len(FLK)) > dens; kf(o, "hide_render", F)
    g1 = ez((F - 80) / 60); g2 = ez((F - 125) / 36); g3 = ez((F - 156) / 10)
    body.scale = tuple(v * g1 for v in (0.022, 0.022, 0.02)); kf(body, "scale", F); head.scale = tuple(v * g2 for v in (0.014, 0.014, 0.013)); kf(head, "scale", F)
    nose.scale = tuple(v * g3 for v in (0.003, 0.006, 0.003)); kf(nose, "scale", F); cap.scale = (g3, g3, g3); kf(cap, "scale", F)
    for e in eyes: e.scale = tuple(0.002 * g3 for _ in range(3)); kf(e, "scale", F)
    # 作っている間は、ぺたぺた。できたら、ばんざい
    work = ez((F - 72) / 10) * (1 - ez((F - DONE + 6) / 8)); yay = ez((F - DONE) / 8)
    for t, sg in ((ka, 1), (kb, -1)):
        for n, ap in enumerate(t["arms"]):
            s = 1 if n == 0 else -1; pat = 55 + 25 * math.sin(F * 0.5 + n * 2 + sg)
            ap.rotation_euler = (Rd(-pat * work * 0.6), Rd(s * (12 + 20 * work + 150 * yay * (1 if t is kb or F < SLIP else 1))), 0); kf(ap, "rotation_euler", F)
    # 左の子：はねる → すべって、あおむけにころぶ
    h = ka["holder"]; hop = 0.012 * abs(math.sin((F - DONE) * 0.35)) * (1 if DONE < F < SLIP else 0)
    fall = ez((F - SLIP) / 9); up = 0.018 * math.sin(min(1.0, max(0.0, (F - SLIP) / 9)) * math.pi)
    h.location = (SX - 0.05 - 0.02 * fall, SY + 0.005, Z0 + 0.008 + hop + up + 0.008 * fall); kf(h, "location", F)
    h.rotation_euler = (0, Rd(-88 * fall), Rd(-60 * (1 - fall))); kf(h, "rotation_euler", F)
    for lp in ka["legs"]: lp.rotation_euler = (0, Rd(-35 * fall * (1 + 0.4 * math.sin(F * 0.6))), 0); kf(lp, "rotation_euler", F)
    # 右の子：ころんだ子のほうを向いて、はねる
    hb = kb["holder"]; hb.location = (SX + 0.05, SY + 0.005, Z0 + 0.008 + 0.01 * abs(math.sin((F - DONE) * 0.35)) * (1 if F > DONE else 0)); kf(hb, "location", F)

cam, focus = camera(sc, fstop=9.0)
def mixp(p, q, k): return tuple(a + (b - a) * k for a, b in zip(p, q))
CK = [(0, (0.1, 2.35, 0.62), (0.05, 0, 0.3)), (72, (0.08, 2.1, 0.5), (0.04, 0, 0.26)), (150, (0.0, 0.8, 0.2), (PLX - 0.02, SY, Z0 + 0.075)), (F1, (-0.03, 0.7, 0.19), (PLX - 0.03, SY, Z0 + 0.075))]
for F in range(0, F1 + 1):
    j = min(max(n for n, c in enumerate(CK) if c[0] <= F), len(CK) - 2); k = ez((F - CK[j][0]) / (CK[j + 1][0] - CK[j][0]))
    key_cam(cam, focus, F, mixp(CK[j][1], CK[j + 1][1], k), mixp(CK[j][2], CK[j + 1][2], k), 40)
for o in (cam, focus):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
render(sc, args[0], OUT, F1, args)
