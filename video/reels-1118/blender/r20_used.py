"""リール23「時間割だけじゃ、分からない。」（2026-12-15 運営の指示）の 3D。24コマ/秒。
  <blendervenv>/bin/python blender/r20_used.py preview 1.0,3.8,5.5,6.5,7.6,8.5,13.5,16.2,17.5     # 絵コンテ（秒＝コマ/24）
  <blendervenv>/bin/python blender/r20_used.py render [はじめ おわり]                            # 本番 → frames20/（0〜348コマ）
A  0〜71：廊下。スマホを持った子が S402 の前へ。ドアが開く
B1 72〜119：教室の中から。席はうまっている（授業以外で使われている）。戸口からのぞく
B2 120〜167：黒板の前の先生っぽい人が、ふり向いてじろり（2026-12-15 運営「教授っぽい人が黒板の前に立ってて、睨まれる場面も追加」）
B3 168〜203：びっくりして、はねて、下がる
C  204：廊下でスマホを見る1コマ（HTML で4秒止めて、アプリの実画面を重ねる）
D1 205〜268：となりの S403 へ歩いて入る
D2 269〜348：だれもいない教室の窓ぎわで、のびをして、ほっとひと息（運営「ほっと一息を表情と仕草両方で表現」）
人はデフォルメ（だれか分かる顔にはしない）。札の教室名は演出。文字は HTML（r20.html）で重ねる。"""
import bpy, math, os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.environ.get("R20_OUT") or os.path.join(HERE, "..", "frames20"); FPS = 24; F1 = 348; P = 2.4
chibi_lib.QUALITY.update(pct=int(os.environ.get("R20_PCT", "100")), samples=int(os.environ.get("R20_SMP", "16")))
sc, M = init(FPS); Rd = math.radians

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

# ── 教室（1つだけ。廊下が映っていないあいだに、次のドアの後ろへ動かす） ──
RM = empty((0, 0, 0)); seats = classroom(M, parent=RM)
SX, SY = [(x, y) for (r, c, sx, x, y) in seats if r == 1 and c == 0 and sx < 0][0]        # 窓ぎわ・後ろから2列目の席（部屋の中の座標）
screen_m = mat("phone_scr", srgb("#0d1a30"), rough=0.2, emit=srgb("#49e39a"), strength=3.0); body_m = mat("phone_body", srgb("#22262e"), rough=0.3, metal=0.6)
def phone(parent, loc, rot):
    b = box("ph", (0.115, 0.014, 0.2), loc, body_m, bevel=0.006, rot=rot, parent=parent); s = box("phs", (0.098, 0.004, 0.18), (loc[0], loc[1] + (0.009 if rot is None else 0), loc[2] + (0 if rot is None else 0.009)), screen_m, rot=rot, parent=parent); return b, s

def arms(i, R0, z):
    out = []
    for sx in (-1, 1):
        ap = empty((sx * 0.2, 0, z), R0); ball(f"ar{i}{sx}", (0.05, 0.055, 0.14), (0, 0, -0.12), bpy.data.materials[f"cl{i}"], ap); ball(f"hd{i}{sx}", (0.048, 0.048, 0.048), (0, 0, -0.26), bpy.data.materials[f"sk{i}"], ap); out.append(ap)
    return out
def stand(i, seed, with_phone=True):
    st = person(i, 0, 0, 0.70, random.Random(seed), M, standing=True)
    if with_phone:                                                   # 画面は自分のほう（内側）へ。少し顔に向けてかたむける（2026-12-15 運営）
        pb, ps = phone(st["root"], (0.2, 0.2, 0.5), None); ps.location.y -= 0.018
        for o in (pb, ps): o.rotation_euler = (Rd(-22), 0, 0)
    bpy.data.objects.remove(bpy.data.objects[f"leg{i}"], do_unlink=True)
    R0 = st["root"]; pm = bpy.data.materials[f"lg{i}"]; sh = mat(f"shoe{i}", srgb("#f4f1ea"), rough=0.6)
    ball(f"hip{i}", (0.185, 0.16, 0.13), (0, 0, -0.07), pm, R0); st["legs"] = []
    for sx in (-1, 1):
        lp = empty((sx * 0.085, 0, -0.14), R0); ball(f"lg{i}{sx}", (0.07, 0.075, 0.17), (0, 0, -0.15), pm, lp); ball(f"sh{i}{sx}", (0.08, 0.12, 0.055), (0, 0.035, -0.31), sh, lp); st["legs"].append(lp)
    st["arms"] = arms(i, R0, 0.38)
    return st
def tint(name, col):
    bpy.data.materials[name].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*srgb(col)[:3], 1)
ST = stand(0, 21); SI = person(10, SX, SY, 0.445, random.Random(21), M, parent=RM)
for i in (0, 10): tint(f"cl{i}", "#b9e6c9"); tint(f"hr{i}", "#4a3428")
SI["arms"] = arms(10, SI["root"], 0.27)
mouth_m = mat("mouth", srgb("#b8505a"), rough=0.6)
SI["mouth"] = ball("mouth10", (0.02, 0.008, 0.012), (0, 0.2 * 0.955, -0.075), mouth_m, SI["head"])
box("deskphone", (0.115, 0.2, 0.014), (SX + 0.28, SY + 0.42, 0.745), body_m, bevel=0.006, parent=RM); box("deskphone_s", (0.098, 0.18, 0.004), (SX + 0.28, SY + 0.42, 0.754), screen_m, parent=RM)
# 使われている教室の人たち（B だけ。前の3列）
AUD = []; rnd = random.Random(5)
for n, (r, c, sx, x, y) in enumerate([q for q in seats if q[0] <= 2]):
    if rnd.random() < 0.72: AUD.append((person(20 + n, x, y, 0.445, random.Random(100 + n), M, parent=RM), rnd.random() * 6))
# 先生っぽい人（黒板の前。白髪まじり・こい色の上着・ひげ・つり上がったまゆ）
PX, PY = 1.6 - 0.9, RD - 1.5
PR = stand(60, 77, with_phone=False); tint("cl60", "#3d4558"); tint("hr60", "#b9bcc4"); tint("lg60", "#2c3140")
for nm in ("bun60", "tw60-1", "tw601", "ah60"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm], do_unlink=True)
brow_m = mat("brow", srgb("#2e3036"), rough=0.7)
for sx in (-1, 1): box(f"brow{sx}", (0.095, 0.02, 0.026), (sx * 0.075, 0.2 * 0.96, 0.04), brow_m, rot=(0, Rd(-sx * 30), 0), parent=PR["head"])
ball("stache", (0.06, 0.02, 0.018), (0, 0.2 * 0.95, -0.085), bpy.data.materials["hr60"], PR["head"])
for sx in (-1, 1): box(f"gl{sx}", (0.075, 0.008, 0.055), (sx * 0.075, 0.2 * 0.99, -0.015), mat(f"glass{sx}", srgb("#dfe9f5"), rough=0.15), bevel=0.01, parent=PR["head"])

def walk(u): return 0.035 * abs(math.sin(u * 0.75))
def mix(p, q, k): return tuple(a + (b - a) * k for a, b in zip(p, q))
HIDE = (0, 0, -60); B1, B2, B3, C, D1, D2 = 72, 120, 168, 204, 205, 269
def kf(o, path, F): o.keyframe_insert(path, frame=F)
for F in range(0, F1 + 1):
    wk = False; hop = 0.0; loc, rz = HIDE, 0.0; ang0 = ang1 = 0.0; big = 0.0
    if F < B1:                                                      # A：左から来て、S402 の前で止まる。ドアを開ける
        k = ez(F / 44); loc, rz = mix((-1.9, -1.0, 0.7), (-0.05, -0.75, 0.7), k), -90 + 90 * ez((F - 36) / 10); wk = F < 44
        ang0 = 70 * ez((F - 50) / 14)
    elif F < C:                                                     # B：戸口からのぞく →（じろり）→ びっくりして、はねて、下がる
        u = F - B1; ang0 = 70; v = F - B3
        y = -0.75 + 0.75 * ez(u / 14) - 0.95 * ez((v - 14) / 16)
        hop = max(0.0, math.sin((v - 2) / 10 * math.pi)) if 2 <= v <= 12 else 0.0
        big = ez((F - B2 - 30) / 6)
        loc, rz = (-0.05, y, 0.7 + 0.16 * hop), 0.0; wk = u < 14 or 14 <= v < 30
    elif F == C: loc, rz = (0.55, -0.95, 0.7), 180 - 28              # C：廊下でスマホを見る（こちら向き）
    elif F < D2:                                                    # D1：となりのドアへ歩いて、入る
        u = F - D1; ang1 = 96 * ez((u - 14) / 12)
        if u < 30: loc, rz = mix((0.55, -0.95, 0.7), (P - 0.1, -0.95, 0.7), ez(u / 30)), -90
        else: loc, rz = mix((P - 0.1, -0.95, 0.7), (P + 0.05, 1.0, 0.7), ez((u - 30) / 26)), -90 + 90 * ez((u - 28) / 8)
        wk = u < 56
    else: ang1 = 96 * (1 - ez((F - D2) / 10))
    if wk: loc = (loc[0], loc[1], loc[2] + walk(F))
    sw = 34 * math.cos(F * 0.75) if wk else 0.0
    L0, L1 = ST["legs"]; A0, A1 = ST["arms"]
    L0.rotation_euler = (Rd(sw), 0, 0); L1.rotation_euler = (Rd(-sw), 0, 0)
    A0.rotation_euler = (Rd(-sw * 0.8), Rd(12 + 100 * hop), 0); A1.rotation_euler = (Rd(80), Rd(4), 0)
    for o in (L0, L1, A0, A1): kf(o, "rotation_euler", F)
    for e in ST["eyes"]: e.scale = (0.022 * (1 + 0.5 * big), 0.012, 0.03 * (1 + 0.6 * big)); kf(e, "scale", F)   # びっくりで目が大きく
    r = ST["root"]; r.location = loc if loc is HIDE else (loc[0], loc[1], loc[2] - 0.195); r.rotation_euler = (0, 0, Rd(rz)); kf(r, "location", F); kf(r, "rotation_euler", F)
    hinges[0].rotation_euler = (0, 0, Rd(ang0)); kf(hinges[0], "rotation_euler", F)
    hinges[1].rotation_euler = (0, 0, Rd(ang1)); kf(hinges[1], "rotation_euler", F)
    # 先生：黒板のほうを向いていて、B2 でふり向いてにらむ（少し前のめり）
    tk = ez((F - B2 - 6) / 12); inB = B1 <= F < C
    pr = PR["root"]; pr.location = (PX, PY, 0.505) if inB else HIDE; pr.rotation_euler = (Rd(-7 * tk), 0, Rd(20 + 152 * tk)); kf(pr, "location", F); kf(pr, "rotation_euler", F)
    PR["head"].rotation_euler = (Rd(-8 * tk), 0, Rd(6 * math.sin(F * 0.1) * (1 - tk))); kf(PR["head"], "rotation_euler", F)
    PR["arms"][0].rotation_euler = (0, Rd(16), 0); PR["arms"][1].rotation_euler = (Rd(120 * (1 - tk)), Rd(-16), 0)   # 板書の手を下ろして、腰に
    for o in PR["arms"]: kf(o, "rotation_euler", F)
    # 空いた教室の子：すわる → のび → ふぅ（目をとじて、肩が下がる）
    on = F >= D2; v = F - D2
    st_ = ez((v - 8) / 12) * (1 - ez((v - 34) / 12))                # のび
    sg = ez((v - 44) / 10)                                           # ひと息（そのまま最後まで）
    SI["root"].location = (SX, SY, 0.445 + 0.05 * (1 - ez(v / 8)) + 0.03 * st_ - 0.02 * sg) if on else (SX, SY, -60); kf(SI["root"], "location", F)
    SI["head"].rotation_euler = (Rd(-16 * st_ + 7 * sg + 2 * math.sin(v * 0.12) * sg), Rd(5 * sg), Rd(10 * math.sin(v * 0.09) * (1 - st_) * (1 - sg))); kf(SI["head"], "rotation_euler", F)
    for sx, a in zip((-1, 1), SI["arms"]): a.rotation_euler = (Rd(20 * (1 - st_) + 50 * sg), Rd(-sx * (10 + 150 * st_)), 0); kf(a, "rotation_euler", F)
    cl = max(st_, sg)
    for e in SI["eyes"]: e.scale = (0.022 + 0.008 * cl, 0.012, 0.03 * (1 - 0.82 * cl)); kf(e, "scale", F)                 # 目をとじる（にっこりの線）
    oo = ez((v - 44) / 5) * (1 - ez((v - 58) / 6))                  # 「ふぅ」の口 → にっこり
    SI["mouth"].scale = (0.02 + 0.006 * oo + 0.018 * sg * (1 - oo), 0.008, 0.008 + 0.018 * oo); kf(SI["mouth"], "scale", F)
    for a, ph in AUD:                                               # 聞いている人たち：小さくゆれる。のぞかれたら何人かがふり向く
        a["root"].location = (a["x"], a["y"], 0.445 if F < C else -60); kf(a["root"], "location", F)
        tn = ez((F - B1 - 20) / 10) * (1 - ez((F - B3 - 24) / 10)) if ph > 3.4 else 0.0
        a["head"].rotation_euler = (0.06 * math.sin(F * 0.13 + ph), 0, Rd(10 * math.sin(F * 0.07 + ph) + (150 if a["x"] > 0.3 else -150) * tn * 0.55)); kf(a["head"], "rotation_euler", F)
    RM.location = (0 if F < D1 else P, 0, 0); kf(RM, "location", F)
constant(RM)

cam, focus = camera(sc, fstop=4.0)
for F in range(0, F1 + 1):
    if F < B1: k = F / 71; key_cam(cam, focus, F, (-0.75 + 0.3 * k, -3.05, 1.2), (-0.1, -0.3, 0.95), 21)
    elif F < B2: k = (F - B1) / 47; key_cam(cam, focus, F, (1.9 - 0.15 * k, 7.3 - 0.25 * k, 2.0), (0.5, 1.4, 0.8), 30)
    elif F < B3: k = (F - B2) / 47; key_cam(cam, focus, F, (0.45, 5.6 + 1.3 * ez(k * 1.3), 1.3), (PX, PY, 1.12), 50)       # 戸口のほうから先生へ寄る
    elif F < C: k = (F - B3) / 35; key_cam(cam, focus, F, (0.9, 3.2 - 0.2 * k, 1.35), (-0.05, 0.0, 0.85), 36)             # びっくりする子（戸口）に寄る
    elif F == C: key_cam(cam, focus, F, (0.75, -2.7, 1.05), (0.55, -0.95, 0.95), 30)
    elif F < D2: k = (F - D1) / 63; key_cam(cam, focus, F, (P - 1.0 + 0.5 * k, -3.05, 1.2), (P - 0.3 + 0.25 * k, -0.3, 0.95), 21)
    else: k = (F - D2) / 79; key_cam(cam, focus, F, (P + SX + 1.05 - 0.2 * k, SY + 1.9 - 0.25 * k, 1.2), (P + SX + 0.02, SY, 0.95), 34)
for o in (cam, focus):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
render(sc, args[0], OUT, F1, args)
