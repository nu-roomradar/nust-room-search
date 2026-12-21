"""リール26「空き教室の出しかた」（2026-12-21 運営「12/25 のも出そう」。つくる側の話）の 3D。24コマ/秒、0〜311コマ（13.0秒）。
  <blendervenv>/bin/python blender/r23_how.py preview 1.2,2.6,4.4,6.4,8.6,11.5
  <blendervenv>/bin/python blender/r23_how.py render [はじめ おわり]        # → frames23/
A   0〜71 ：机の上の時間割の盤（よこ＝1〜5限、たて＝教室）。授業のブロックが、ことことと置かれていく
B  72〜143：黄色のわくが「いまの時限」の列へ動く
C 144〜227：その列の、ブロックのないマスに緑の旗が立つ（＝授業のない教室）。小さな子が旗のとなりで手をふる
D 228〜311：引くと教室の机の上。机の向こうから子が顔を出して手をふる
夜の校舎・窓のあかりは出さない（あかりは再開の日まで取っておく。2026-12-21 運営）。文字は HTML（r23.html）で重ねる。"""
import bpy, math, os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
from story_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.environ.get("R23_OUT") or os.path.join(HERE, "..", "frames23"); FPS = 24; F1 = 311
chibi_lib.QUALITY.update(pct=int(os.environ.get("R23_PCT", "100")), samples=int(os.environ.get("R23_SMP", "16")), exposure=-0.75)
Rd = math.radians
sc, M = init(FPS)
seats = classroom(M, back_wall=True)
DX, DY, ZT = 1.6, 1.9 + 1.65, 0.7375                               # 盤をのせる机（まん中の列・後ろから2つ目）と、机の上の高さ
CW, CH, NC, NR, NOW = 0.074, 0.07, 5, 5, 2                          # マスの大きさ、列（時限）と行（教室）の数、「いま」の列
def cell(c, r):                                                    # カメラは黒板側（+y）から見るので、画面の左＝+x、画面の上＝-y
    return DX + (NC / 2 - 0.5 - c) * CW + 0.03, DY + (r - NR / 2 + 0.5) * CH + 0.01
wood = mat("bwood", srgb("#e9e2d2"), rough=0.6); line = mat("bline", srgb("#b9b2a2"), rough=0.6); head = mat("bhead", srgb("#3f5878"), rough=0.5)
box("tb", (NC * CW + 0.1, NR * CH + 0.07, 0.012), (DX + 0.01, DY - 0.005, ZT + 0.006), wood, bevel=0.004)
for c in range(NC + 1): box("tl", (0.002, NR * CH, 0.001), (cell(c, 0)[0] + CW / 2, DY + 0.01, ZT + 0.0125), line)
for r in range(NR + 1): box("tl", (NC * CW, 0.002, 0.001), (DX + 0.03, cell(0, r)[1] - CH / 2, ZT + 0.0125), line)
for c in range(NC): box("th", (CW - 0.012, 0.022, 0.006), (cell(c, 0)[0], cell(0, 0)[1] - CH / 2 - 0.02, ZT + 0.015), head, bevel=0.002)      # 時限の見出し
for r in range(NR): box("tr", (0.03, CH - 0.012, 0.006), (cell(0, r)[0] + CW / 2 + 0.024, cell(0, r)[1], ZT + 0.015), head, bevel=0.002)      # 教室の見出し

rnd = random.Random(7); FREE = {(NOW, 1), (NOW, 3), (0, 4), (4, 0), (1, 2), (3, 3), (4, 4)}
BLK = []
for r in range(NR):
    for c in range(NC):
        if (c, r) in FREE: continue
        x, y = cell(c, r); col = ['#ff9d8f', '#8fc4ff', '#ffd166', '#c9b3ff', '#8fd9c4', '#ffb3d1'][(c * 2 + r * 3 + rnd.randrange(2)) % 6]
        o = box("blk", (CW - 0.016, CH - 0.014, 0.026), (x, y, ZT + 0.012 + 0.013), mat("mb", srgb(col), rough=0.5), bevel=0.006); BLK.append(o)
rnd.shuffle(BLK)
ring = empty((0, 0, 0)); glow = mat("ring", srgb("#ffd24a"), rough=0.4, emit=srgb("#ffc21a"), strength=1.6)
x0, y0 = cell(NOW, 0); yc = DY + 0.01; RZ = ZT + 0.03
for sx in (-1, 1): box("rg", (0.006, NR * CH + 0.012, 0.036), (x0 + sx * CW / 2, yc, RZ), glow, bevel=0.002, parent=ring)
for sy in (-1, 1): box("rg", (CW + 0.006, 0.006, 0.036), (x0, yc + sy * (NR * CH / 2 + 0.003), RZ), glow, bevel=0.002, parent=ring)
green = mat("flag", srgb("#35c98a"), rough=0.4, emit=srgb("#35c98a"), strength=0.5); pole = mat("pole", srgb("#f2f2f2"), rough=0.4)
FLAG = []
for n, r in enumerate((1, 3)):
    x, y = cell(NOW, r); h = empty((0, 0, 0))
    box("fp", (0.004, 0.004, 0.07), (x + 0.02, y, ZT + 0.012 + 0.035), pole, parent=h); box("ff", (0.034, 0.003, 0.024), (x + 0.001, y, ZT + 0.012 + 0.056), green, bevel=0.001, parent=h)
    box("ft", (CW - 0.02, CH - 0.018, 0.003), (x, y, ZT + 0.0135), green, bevel=0.001, parent=h); FLAG.append(h)
B0 = empty((0, 0, 0)); tx, ty = cell(NOW, 3)
T1 = tiny(1, 31, M, B0, (tx - 0.02, ty + 0.004, ZT + 0.014), s=0.05, rz=180)

SX, SY = [(x, y) for (r, c, sx, x, y) in seats if r == 1 and c == 1 and sx < 0][0]
BIGX = DX + 0.2
SI = person(10, BIGX, SY - 0.05, 0.445, random.Random(21), M); tint("cl10", "#a9d4ff"); tint("hr10", "#4a3428")
SI["arms"] = arms(10, SI["root"], 0.27)
SI["mouth"] = ball("mouth10", (0.02, 0.008, 0.012), (0, 0.2 * 0.955, -0.075), mat("mouth", srgb("#b8505a"), rough=0.6), SI["head"])

B, C, D = 72, 144, 228
def kf(o, path, F): o.keyframe_insert(path, frame=F)
def hide(o, h, F): o.hide_render = bool(h); o.keyframe_insert("hide_render", frame=F)        # 出番の前は描かない
def kids(o): return [o] + [c for ch in o.children for c in kids(ch)]
for F in range(0, F1 + 1):
    for n, o in enumerate(BLK):                                    # ブロックが上から「ことっ」と置かれる（少しはずむ）
        k = (F - (6 + n * 3)) / 7; hide(o, k <= 0, F); o.location = (0, 0, 0.22 * (1 - ez(k)) + (0.01 * math.sin(min(1.0, max(0.0, k - 1)) * math.pi) if k > 1 else 0)); kf(o, "location", F)
    k = ez((F - B) / 14); s = ez((F - B - 22) / 40)                   # 黄色のわく：左の列に降りてきて、「いま」の列へすべる
    ring.location = ((NOW - 0) * CW * (1 - s), 0, 0.2 * (1 - k)); kf(ring, "location", F)
    for o in ring.children: hide(o, F <= B, F)
    for n, h in enumerate(FLAG):                                   # 旗：机の下から「ぴょこっ」
        k = (F - (C + 8 + n * 20)) / 9; h.location = (0, 0, -0.12 * (1 - ez(k)) + 0.012 * math.sin(min(1.0, max(0.0, k)) * math.pi)); kf(h, "location", F)
    k = (F - (C + 44)) / 10; hp = T1["holder"]
    for o in kids(hp): hide(o, k <= 0, F)                         # 小さな子：旗のとなりに降りて、手をふる
    hp.location = (tx - 0.02, ty + 0.004, ZT + 0.014 + 0.18 * (1 - ez(k)) + 0.004 * abs(math.sin(F * 0.3)) * ez(k - 1)); kf(hp, "location", F)
    on = ez((F - (C + 58)) / 8)
    T1["arms"][0].rotation_euler = (0, Rd(12 + on * (140 + 22 * math.sin(F * 0.55))), 0); T1["arms"][1].rotation_euler = (0, Rd(-12), 0)
    for o in T1["arms"]: kf(o, "rotation_euler", F)
    v = F - D; up = ez((v - 30) / 12); sm = ez((v - 40) / 8); pop = ez((v - 14) / 9)      # 机の向こうの子
    SI["root"].location = (BIGX, SY - 0.05, 0.68 - 1.3 * (1 - pop) + 0.05 * math.sin(min(1.0, max(0.0, (v - 14) / 14)) * math.pi)); kf(SI["root"], "location", F)
    SI["head"].rotation_euler = (Rd(-18 * (1 - up) + 2 * math.sin(F * 0.1)), 0, Rd(8 * math.sin(F * 0.05) * (1 - up))); kf(SI["head"], "rotation_euler", F)
    for sx, a in zip((-1, 1), SI["arms"]):
        a.rotation_euler = (Rd(55), Rd(-sx * (8 + (sm * (130 + 20 * math.sin(F * 0.5)) if sx < 0 else 0))), 0); kf(a, "rotation_euler", F)
    for e in SI["eyes"]: e.scale = (0.022 + 0.008 * sm, 0.012, 0.03 * (1 - 0.82 * sm)); kf(e, "scale", F)
    SI["mouth"].scale = (0.02 + 0.02 * sm, 0.008, 0.008 + 0.004 * sm); kf(SI["mouth"], "scale", F)

cam, focus = camera(sc, fstop=11.0)
def mixp(p, q, k): return tuple(a + (b - a) * k for a, b in zip(p, q))
NEAR, NFL = (DX + 0.02, DY + 0.5, 1.72), (DX + 0.02, DY - 0.02, ZT)
for F in range(0, F1 + 1):
    if F < C: k = F / C; cl, fl, ln = (NEAR[0], NEAR[1] + 0.05 * (1 - k), NEAR[2] + 0.06 * (1 - k)), NFL, 40
    elif F < D: k = ez((F - C) / 60); cl, fl, ln = mixp(NEAR, (DX + 0.02, DY + 0.44, 1.36), k), mixp(NFL, (cell(NOW, 2)[0], DY + 0.03, ZT + 0.03), k), 40 + 14 * k
    else:
        k = ez((F - D) / 50); k2 = (F - D) / 83
        cl = mixp((DX + 0.02, DY + 0.44, 1.36), (DX + 0.12 - 0.06 * k2, DY + 1.95 + 0.1 * k2, 1.25), k); fl = mixp((cell(NOW, 2)[0], DY + 0.03, ZT + 0.03), (DX, DY - 0.1, 1.0), k); ln = 54 - 22 * k
    key_cam(cam, focus, F, cl, fl, ln)
    cam.data.dof.aperture_fstop = 11.0 if F < D else 11.0 - 6.0 * ez((F - D) / 50); cam.data.dof.keyframe_insert("aperture_fstop", frame=F)
for o in (cam, focus):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
render(sc, args[0], OUT, F1, args)
