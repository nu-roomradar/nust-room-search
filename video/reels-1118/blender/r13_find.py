"""リール18「この教室に、1人だけ」（案B。2026-12-10 運営「すごいシームレスに場面転換して作ってみて」）の 3D。24コマ/秒・11秒＝264コマ。
  <blendervenv>/bin/python blender/r13_find.py preview 0.5,3.0,5.8,6.9,8.5,10.3     # 下書き
  <blendervenv>/bin/python blender/r13_find.py render [はじめ おわり]                  # 本番 → frames13/（0〜263コマ）
カットを1つも入れず、カメラが1回の流れで全部を見せる：
  後ろから教室を見わたす（第1問）→ すべるように回りこんで、寝ている子の正面へ → そのまま黒板へ寄って、緑で画面がうまる（ここで場面を入れ替える）
  → 黒板から引いて、また後ろから見わたす（第2問。こんどは1人だけこっちを見ている）→ その子へ寄る → 目の中へ入って暗くなる（終わりの札へ）。
人はデフォルメ（だれか分かる顔にはしない）。文字は HTML（r13.html）で重ねる。"""
import bpy, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chibi_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.path.join(HERE, "..", "frames13"); FPS = 24; F1 = 263; CX = 1.6; SW = 166      # SW：黒板で画面がうまるコマ（ここで入れ替える）
sc, M = init(FPS)
seats = classroom(M, cx=CX, back_wall=True, lights=62)
rnd = random.Random(21)
SLEEP = next(s for s in seats if s[0] == 2 and s[1] == 1 and s[2] > 0)       # 寝ている子：3列目のまん中
WATCH = next(s for s in seats if s[0] == 1 and s[1] == 1 and s[2] < 0)       # こっちを見る子：2列目のまん中（後ろから見わたす画面に入る所）
free = [s for s in seats if s not in (SLEEP, WATCH) and not (s[0] == 0 and s[1] == 1)   # カメラが通る所は空けておく
        and not (s[0] == 3 and s[1] == 1)]                                    # 寝ている子の前（カメラが回りこむ所）も空ける
rnd.shuffle(free)
PPL = [dict(person(i, x, y, 0.445, rnd, M), j=rnd.random()) for i, (r, c, sx, x, y) in enumerate(sorted(free, key=lambda s: (s[1] != 1, rnd.random()))[:22])]            # まん中の列を先に埋める
sl = dict(person(50, SLEEP[3], SLEEP[4], 0.445, rnd, M), j=0.3); wt = dict(person(51, WATCH[3], WATCH[4], 0.445, rnd, M), j=0.7)
SX, SY, WX, WY = SLEEP[3], SLEEP[4], WATCH[3], WATCH[4]

# ── カメラの道（点と点のあいだを、なめらかな曲線でつなぐ。止まらずに流れる） ──
def face_dir(cx_, cy_):                                                       # こっちを見る子の顔の向き（カメラの位置から）
    return math.atan2(WX - cx_, -(WY - cy_))
K = [(0,   (CX, 0.6, 2.1),              (CX, 7.0, 0.8),            18),
     (106, (CX, 1.5, 2.0),              (CX + 0.15, 6.6, 0.8),     19),
     (124, (SX + 1.9, SY - 0.4, 1.5),   (SX, SY + 0.1, 0.95),      26),
     (140, (SX + 0.85, SY + 0.8, 1.1),  (SX + 0.05, SY + 0.2, 0.86), 30),
     (148, (SX + 0.75, SY + 0.9, 1.12), (SX + 0.05, SY + 0.2, 0.86), 30),
     (160, (CX, 9.3, 1.55),             (CX, 10.5, 1.55),          24),
     (166, (CX, 10.22, 1.55),           (CX, 10.5, 1.55),          24),
     (172, (CX, 10.22, 1.55),           (CX, 10.5, 1.55),          24),
     (200, (CX, 1.0, 2.05),             (CX, 10.5, 1.0),           19),
     (212, (CX + 0.05, 0.8, 2.05),      (CX, 7.0, 0.8),            18),
     (240, (WX - 0.25, WY - 1.05, 1.16), (WX, WY, 0.97),           30),
     (248, (WX - 0.2, WY - 0.95, 1.14), (WX, WY, 0.97),            30)]
TH = face_dir(K[-1][1][0], K[-1][1][1])                                       # 248コマ目からは顔の向きを止める（目の中へまっすぐ入るため）
fx, fy = -math.sin(TH), math.cos(TH)                                          # 顔の正面の向き
EYE = (WX + 0.075 * math.cos(TH) + 0.186 * fx, WY + 0.075 * math.sin(TH) + 0.186 * fy, 0.445 + 0.52 - 0.015)
K.append((263, (EYE[0] + fx * 0.022, EYE[1] + fy * 0.022, EYE[2]), EYE, 30))
def cr(p0, p1, p2, p3, u):
    return tuple(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3) for a, b, c, d in zip(p0, p1, p2, p3))
cam, focus = camera(sc, fstop=2.8)
CAM = {}
for i in range(len(K) - 1):
    a, b = K[i], K[i + 1]; p, n = K[max(i - 1, 0)], K[min(i + 2, len(K) - 1)]
    for f in range(a[0], b[0] + 1):
        u = (f - a[0]) / (b[0] - a[0])
        if a[0] >= 248: u = u * u                                              # 目の中へは、だんだん速く
        cl = cr(p[1], a[1], b[1], n[1], u); fl = cr(p[2], a[2], b[2], n[2], u)
        CAM[f] = cl; key_cam(cam, focus, f, cl, fl, a[3] + (b[3] - a[3]) * ez(u))

# ── 人の動き ──
for f in range(0, F1 + 1):
    for p in PPL:                                                              # ふつうの子：前を向いて、小さくうなずく・ゆれる
        ph = p["j"] * 6.28
        p["head"].rotation_euler = (-0.08 + 0.07 * math.sin(f * 0.13 + ph), 0, 0.12 * math.sin(f * 0.05 + ph * 1.7))
        p["root"].rotation_euler = (0.03 * math.sin(f * 0.06 + ph), 0, 0.04 * math.sin(f * 0.04 + ph))
        p["head"].keyframe_insert("rotation_euler", frame=f); p["root"].keyframe_insert("rotation_euler", frame=f)
    br = math.sin(f * 0.16)                                                    # 寝ている子：机につっぷして、ゆっくり息をする
    sl["root"].rotation_euler = (-0.42 - 0.03 * br, 0, -0.15); sl["head"].rotation_euler = (-0.12 - 0.02 * br, 0.55, -1.0)   # ほっぺを机につけて、顔は右向き（カメラが回りこむ側）
    sl["root"].keyframe_insert("rotation_euler", frame=f); sl["head"].keyframe_insert("rotation_euler", frame=f)
    for e in sl["eyes"]:
        e.scale = (0.026, 0.012, 0.005); e.keyframe_insert("scale", frame=f)
    if f < SW:                                                                 # こっちを見る子：入れ替えの前は、ふつうに前を向いている
        wt["head"].rotation_euler = (-0.08 + 0.07 * math.sin(f * 0.13 + 2), 0, 0.1 * math.sin(f * 0.05)); wt["root"].rotation_euler = (0, 0, 0)
        big = 1.0
    else:                                                                      # 入れ替えのあと：ずっとカメラを目で追う
        cx_, cy_, _ = CAM[min(f, 248)]; th = face_dir(cx_, cy_) if f < 248 else TH
        wt["head"].rotation_euler = (0, 0, th * 0.75); wt["root"].rotation_euler = (0, 0, th * 0.25); big = 1.35
    for e in wt["eyes"]:
        e.scale = (0.022 * big, 0.012, 0.03 * big); e.keyframe_insert("scale", frame=f)
    wt["head"].keyframe_insert("rotation_euler", frame=f); wt["root"].keyframe_insert("rotation_euler", frame=f)
render(sc, args[0], OUT, F1, args)
