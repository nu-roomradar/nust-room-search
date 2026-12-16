"""リール24「ちいさな校舎ツアー」（2026-12-16 運営「1、5作って」の 5）の 3D。24コマ/秒、0〜311コマ（13.0秒）。
  <blendervenv>/bin/python blender/r21_tour.py preview 1.0,2.6,4.5,6.5,8.2,9.2,10.5,12.5
  <blendervenv>/bin/python blender/r21_tour.py render [はじめ おわり]        # → frames21/
A   0〜71 ：机の上の駿河台の模型（タワー・スコラと1号館）に寄った絵。小さな子が入口の前へ歩いてきて、手をふる
B  72〜167：タワーを下から上へ。通りすぎる階の窓が、ぽっぽっと光る（空き教室のイメージ）。屋上の子が手をふる
C 168〜227：となりの 1号館へ。屋上の子たちが手をふる
D 228〜311：ぐっと引くと、教室の机の上の模型だった。机の向こうから子が「ひょこっ」と顔を出して、にっこり手をふる（A〜C のあいだは机の下にかくれている）
文字は HTML（r21.html）で重ねる。"""
import bpy, math, os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
from story_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.environ.get("R21_OUT") or os.path.join(HERE, "..", "frames21"); FPS = 24; F1 = 311
chibi_lib.QUALITY.update(pct=int(os.environ.get("R21_PCT", "100")), samples=int(os.environ.get("R21_SMP", "16")))
sc, M = init(FPS)
seats = classroom(M, back_wall=True)
DX, DY = 1.6, 1.9 + 1.65                                          # 模型をのせる机（まん中の列・後ろから2つ目）
C0 = empty((DX - 0.07, DY, 0.74)); G = mini_campus(C0); W = G["W"]
def cw(p): return (DX - 0.07 + p[0], DY + p[1], 0.74 + p[2])            # 模型の中の位置 → 教室の位置

# 小さな子たち
T1 = tiny(1, 31, M, C0, (-0.02, 0.22, G["Z0"]), rz=90)             # 入口へ歩く子
T2 = tiny(2, 32, M, C0, (PLX + 0.05, 0.1, G["Z0"] + 0.002), rz=0)   # 広場（多面体のとなり）
T3 = tiny(3, 33, M, C0, (TX - 0.05, 0.085, G["tt"] + 0.004), rz=0)  # タワーの屋上
T4 = tiny(4, 34, M, C0, (IX + 0.07, 0.04, G["it"] + 0.003), rz=0)   # 1号館の屋上
T5 = tiny(5, 35, M, C0, (IX - 0.01, 0.045, G["it"] + 0.003), rz=0)
TINY = [T1, T2, T3, T4, T5]
# 模型をながめる子（机の席。顔は +y＝黒板のほう）
SX, SY = [(x, y) for (r, c, sx, x, y) in seats if r == 1 and c == 1 and sx < 0][0]
BIGX = DX + 0.33                                                         # 1号館の後ろに立たせる（机で足はかくれる）
SI = person(10, BIGX, SY - 0.05, 0.445, random.Random(21), M); tint("cl10", "#b9e6c9"); tint("hr10", "#4a3428")
SI["arms"] = arms(10, SI["root"], 0.27)
SI["mouth"] = ball("mouth10", (0.02, 0.008, 0.012), (0, 0.2 * 0.955, -0.075), mat("mouth", srgb("#b8505a"), rough=0.6), SI["head"])

LIT = {("T", 3): 56, ("T", 5): 80, ("T", 8): 96, ("T", 9): 102, ("T", 12): 120, ("T", 15): 138, ("T", 17): 150, ("I", 2): 176, ("I", "g"): 186, ("I", 5): 198, ("I", 7): 206}
B, C, D = 72, 168, 228
def kf(o, path, F): o.keyframe_insert(path, frame=F)
for F in range(0, F1 + 1):
    for key, f0 in LIT.items():                                   # 窓がぽっと光る（少し行きすぎてから落ち着く）
        k = (F - f0) / 8; emit_key(W[key], 0.0 if k <= 0 else 6.0 * min(1.0, k) + 3.0 * max(0.0, math.sin(min(1.0, k) * math.pi))  , F)
    # T1：歩いてきて、こちらを向いて手をふる
    k = ez(F / 40); h = T1["holder"]; wk = F < 40
    h.location = (-0.02 - 0.25 * k, 0.22, G["Z0"] + (0.002 * abs(math.sin(F * 0.75)) if wk else 0)); h.rotation_euler = (0, 0, Rd(90 - 90 * ez((F - 36) / 10))); kf(h, "location", F); kf(h, "rotation_euler", F)
    sw = 34 * math.cos(F * 0.75) if wk else 0.0
    T1["legs"][0].rotation_euler = (Rd(sw), 0, 0); T1["legs"][1].rotation_euler = (Rd(-sw), 0, 0)
    for o in T1["legs"]: kf(o, "rotation_euler", F)
    for n, t in enumerate(TINY):                                  # 手をふる（片手を上げて左右に）
        on = ez((F - (44 if n == 0 else 60 + n * 22)) / 8)
        t["arms"][0].rotation_euler = (Rd(-sw * 0.8) if n == 0 else 0, Rd(12 + on * (140 + 22 * math.sin(F * 0.55 + n))), 0); t["arms"][1].rotation_euler = (Rd(sw * 0.8) if n == 0 else 0, Rd(-12), 0)
        for o in t["arms"]: kf(o, "rotation_euler", F)
        if n: hp = t["holder"]; z0 = hp.get("z0", hp.location.z); hp["z0"] = z0; hp.location.z = z0 + 0.004 * abs(math.sin(F * 0.3 + n)) * on; kf(hp, "location", F)
    # ながめる子：模型を見下ろしている → D で顔を上げて、にっこり手をふる
    v = F - D; up = ez((v - 30) / 12); sm = ez((v - 40) / 8); pop = ez((v - 14) / 9)
    SI["root"].location = (BIGX, SY - 0.05, 0.68 - 1.3 * (1 - pop) + 0.05 * math.sin(min(1.0, max(0.0, (v - 14) / 14)) * math.pi)); kf(SI["root"], "location", F)
    SI["head"].rotation_euler = (Rd(-18 * (1 - up) + 2 * math.sin(F * 0.1)), 0, Rd(8 * math.sin(F * 0.05) * (1 - up))); kf(SI["head"], "rotation_euler", F)
    for sx, a in zip((-1, 1), SI["arms"]):
        a.rotation_euler = (Rd(55), Rd(-sx * (8 + (sm * (130 + 20 * math.sin(F * 0.5)) if sx < 0 else 0))), 0); kf(a, "rotation_euler", F)
    for e in SI["eyes"]: e.scale = (0.022 + 0.008 * sm, 0.012, 0.03 * (1 - 0.82 * sm)); kf(e, "scale", F)
    SI["mouth"].scale = (0.02 + 0.02 * sm, 0.008, 0.008 + 0.004 * sm); kf(SI["mouth"], "scale", F)

cam, focus = camera(sc, fstop=11.0)
def mixp(p, q, k): return tuple(a + (b - a) * k for a, b in zip(p, q))
for F in range(0, F1 + 1):
    if F < B: k = F / 71; cl, fl, ln = cw((-0.1 - 0.08 * k, 0.72 - 0.06 * k, 0.07)), cw((-0.22, 0.16, 0.07)), 40
    elif F < C: k = ez((F - B) / 95); z = 0.1 + 0.54 * k; cl, fl, ln = cw((TX + 0.34, 0.74, z + 0.03)), cw((TX, 0.0, z)), 40
    elif F < D:
        k = ez((F - C) / 59); cl = mixp(cw((TX + 0.34, 0.74, 0.67)), cw((IX + 0.1, 0.78, 0.36)), k); fl = mixp(cw((TX, 0, 0.64)), cw((IX, 0.05, 0.16)), k); ln = 40
    else:
        k = ez((F - D) / 50); k2 = (F - D) / 83
        cl = mixp(cw((IX + 0.1, 0.78, 0.36)), (DX + 0.12 - 0.06 * k2, DY + 1.95 + 0.1 * k2, 1.25), k); fl = mixp(cw((IX, 0.05, 0.16)), (DX, DY - 0.1, 1.02), k); ln = 40 - 8 * k
    key_cam(cam, focus, F, cl, fl, ln)
    cam.data.dof.aperture_fstop = 11.0 if F < D else 11.0 - 6.0 * ez((F - D) / 50); cam.data.dof.keyframe_insert("aperture_fstop", frame=F)
for o in (cam, focus):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
render(sc, args[0], OUT, F1, args)
