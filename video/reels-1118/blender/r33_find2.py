"""リール42「この教室に、1人だけ。2」（2027-01-02。2月の1週目。さがし絵の第2弾）の 3D。24コマ/秒・17秒＝408コマ。
  <blendervenv>/bin/python blender/r33_find2.py preview 1.0,6.2,8.6,14.2,15.6     # 下書き
  <blendervenv>/bin/python blender/r33_find2.py render [はじめ おわり]             # 本番 → frames33/（0〜407コマ）
カットを入れず、カメラが1回の流れで見せる（リール18 r13_find.py と同じ考え方。教室・問い・道は新しい）：
  後ろから教室を見わたす（第1問：1人だけ、ヘッドホンの人）→ その子の横へすべりこむ → 引いて、また後ろから見わたす
  （第2問：1ぴきだけ、ねこがいます。はじめからずっと居る）→ ねこの前へ回りこむ → ねこがこっちを向く。
人はデフォルメ（だれか分かる顔にはしない）。文字は HTML（r33.html）で重ねる。ねこは2ひき目も教卓の上に居る（日曜の「答え合わせ」の画像で使う）。"""
import bpy, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.path.join(HERE, "..", "frames33"); FPS = 24; F1 = 407; CX = 1.6; Rd = math.radians
chibi_lib.QUALITY.update(world="#5b6f8f", world_strength=0.32)
sc, M = init(FPS)
seats = classroom(M, cx=CX, back_wall=True, lights=66)
bpy.data.materials["sky"].node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (*srgb("#cfe6ff"), 1)          # 昼の窓
rnd = random.Random(33)
HP = next(s for s in seats if s[0] == 3 and s[1] == 2 and s[2] < 0)            # ヘッドホンの子：4列目の右の机（見わたしの画面に入る所）
CAT = next(s for s in seats if s[0] == 4 and s[1] == 0 and s[2] > 0)           # ねこ：いちばん前の列の、左の机の席（遠くて小さい）
free = [s for s in seats if s not in (HP, CAT) and not (s[0] == 0 and s[1] == 1)]       # いちばん後ろのまん中は、カメラが通るので空ける
rnd.shuffle(free)
PPL = [dict(person(i, x, y, 0.445, rnd, M), j=rnd.random()) for i, (r, c, sx, x, y) in enumerate(free[:23])]
hp = dict(person(50, HP[3], HP[4], 0.445, rnd, M), j=0.35); HX, HY = HP[3], HP[4]; KX, KY = CAT[3], CAT[4]
# ヘッドホン（頭の上の帯と、両耳のまるい当て）
hm = mat("hphone", srgb("#e94f3d"), rough=0.35, coat=0.4); hk = mat("hpad", srgb("#2b2d36"), rough=0.6)
bpy.ops.mesh.primitive_torus_add(major_radius=0.215, minor_radius=0.02, major_segments=48, minor_segments=10, location=(0, -0.01, 0.0), rotation=(Rd(90), 0, 0)); band = bpy.context.object; band.data.materials.append(hm); band.parent = hp["head"]; bpy.ops.object.shade_smooth()
for v in band.data.vertices:                                                   # 下半分は耳当てにかくれるので、つぶす
    if v.co.y < -0.02: v.co.y = -0.02
for sx in (-1, 1):
    ball("hcup", (0.035, 0.07, 0.075), (sx * 0.212, -0.01, -0.03), hm, hp["head"]); ball("hcupk", (0.022, 0.06, 0.065), (sx * 0.196, -0.01, -0.03), hk, hp["head"])
# ねこ（茶色。まわりの子の髪の色に近い。後ろからは耳だけが手がかり）
def cat(x, y, z, col, s=1.0, rz=0.0):
    fur = mat("fur" + col, srgb(col), rough=0.95); pink = mat("catpink", srgb("#f4a6b0"), rough=0.8); h = empty((x, y, z)); h.scale = (s, s, s); h.rotation_euler = (0, 0, rz)
    ball("cb", (0.13, 0.15, 0.17), (0, 0, 0.16), fur, h); ball("cbf", (0.075, 0.05, 0.10), (0, 0.11, 0.13), mat("furw" + col, srgb("#fff6ea"), rough=0.95), h)
    hd = empty((0, 0.02, 0.40), h); ball("ch", (0.125, 0.115, 0.105), (0, 0, 0), fur, hd)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.05, radius2=0.004, depth=0.11, location=(sx * 0.075, -0.005, 0.105), rotation=(0, sx * 0.28, 0)); e = bpy.context.object; e.data.materials.append(fur); e.parent = hd; bpy.ops.object.shade_smooth()
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.028, radius2=0.002, depth=0.07, location=(sx * 0.075, 0.018, 0.098), rotation=(0, sx * 0.28, 0)); e = bpy.context.object; e.data.materials.append(pink); e.parent = hd
        ball("ce", (0.02, 0.012, 0.026), (sx * 0.05, 0.105, 0.012), M["eye"], hd); ball("cw", (0.04, 0.03, 0.03), (sx * 0.025, 0.105, -0.035), mat("furw" + col, srgb("#fff6ea")), hd)
    ball("cn", (0.013, 0.01, 0.009), (0, 0.128, -0.018), pink, hd)
    tail = [ball("ct", (0.028, 0.028, 0.028), (0.11 + 0.035 * k, -0.10 - 0.012 * k, 0.05 + 0.006 * k * k), fur, h) for k in range(7)]
    return dict(h=h, hd=hd)
ct = cat(KX, KY + 0.02, 0.445, "#7a5138", 0.98)
ct2 = cat(CX + 2.9, RD - 1.2, 1.0, "#3b3436", 0.85, rz=Rd(180))               # 2ひき目：教卓の上に、黒っぽいねこ（こっち向き。動画では言わない）

# ── カメラの道（止まらずに流れる） ──
OV = ((CX, 0.55, 2.12), (CX, 7.0, 0.78), 18)                                  # 後ろからの見わたし
K = [(0,   (CX, 0.62, 2.10),              (CX, 7.0, 0.80),               18),
     (132, (CX + 0.06, 0.95, 2.06),        (CX, 7.0, 0.80),               18.6),     # 第1問（5.5秒。じわっと寄る）
     (160, (HX + 1.35, HY - 0.25, 1.32),   (HX, HY + 0.05, 0.98),         27),       # ヘッドホンの子の横へ
     (196, (HX + 1.05, HY + 0.35, 1.15),   (HX, HY + 0.08, 0.98),         30),       # 「ここ！」
     (226, (CX + 0.1, 0.8, 2.08),          (CX, 7.0, 0.80),               18),       # 引いて、また見わたす
     (322, (CX - 0.06, 1.1, 2.04),         (CX - 0.3, 7.0, 0.80),         18.8),     # 第2問（4秒）
     (352, (KX + 1.1, KY + 0.75, 1.02),    (KX, KY + 0.05, 0.86),         28),       # ねこの前へ回りこむ
     (407, (KX + 0.62, KY + 0.95, 0.95),   (KX, KY + 0.05, 0.86),         32)]       # ねこ、こっちを向く
def cr(p0, p1, p2, p3, u):
    return tuple(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3) for a, b, c, d in zip(p0, p1, p2, p3))
cam, focus = camera(sc, fstop=3.2); CAM = {}
for i in range(len(K) - 1):
    a, b = K[i], K[i + 1]; p, n = K[max(i - 1, 0)], K[min(i + 2, len(K) - 1)]
    for f in range(a[0], b[0] + 1):
        u = ez((f - a[0]) / (b[0] - a[0])) if i in (1, 3, 5) else (f - a[0]) / (b[0] - a[0])
        cl = cr(p[1], a[1], b[1], n[1], u) if i not in (0, 4) else tuple(x + (y - x) * u for x, y in zip(a[1], b[1])); fl = tuple(x + (y - x) * u for x, y in zip(a[2], b[2]))
        CAM[f] = cl; key_cam(cam, focus, f, cl, fl, a[3] + (b[3] - a[3]) * ez(u))

# ── 動き ──
for f in range(0, F1 + 1):
    for p in PPL:                                                              # ふつうの子：前を向いて、小さくうなずく・ゆれる
        ph = p["j"] * 6.28
        p["head"].rotation_euler = (-0.08 + 0.07 * math.sin(f * 0.13 + ph), 0, 0.12 * math.sin(f * 0.05 + ph * 1.7)); p["root"].rotation_euler = (0.03 * math.sin(f * 0.06 + ph), 0, 0.04 * math.sin(f * 0.04 + ph))
        p["head"].keyframe_insert("rotation_euler", frame=f); p["root"].keyframe_insert("rotation_euler", frame=f)
    bt = f * 2 * math.pi / 12                                                  # ヘッドホンの子：音楽にのって、頭を小さくふる（2拍で1往復）
    hp["head"].rotation_euler = (-0.04 + 0.05 * abs(math.sin(bt)), 0.10 * math.sin(bt), 0.05 * math.sin(bt / 2)); hp["root"].rotation_euler = (0, 0, 0.03 * math.sin(bt / 2))
    hp["head"].keyframe_insert("rotation_euler", frame=f); hp["root"].keyframe_insert("rotation_euler", frame=f)
    k = ez((f - 362) / 14); cx_, cy_, _ = CAM[f]; th = math.atan2(-(cx_ - KX), (cy_ - KY))      # ねこ：しっぽと耳をゆらし、さいごにこっちを向く
    ct["hd"].rotation_euler = (0.05 * math.sin(f * 0.09), 0.10 * math.sin(f * 0.07) * (1 - k), th * k); ct["hd"].keyframe_insert("rotation_euler", frame=f)
    ct2["hd"].rotation_euler = (0, 0.08 * math.sin(f * 0.06), 0.25 * math.sin(f * 0.03)); ct2["hd"].keyframe_insert("rotation_euler", frame=f)
render(sc, args[0], OUT, F1, args)
