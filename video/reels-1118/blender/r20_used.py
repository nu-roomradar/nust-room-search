"""リール23「時間割だけじゃ、分からない。」（2026-12-15 運営「『時間割だけじゃ、分からない。』をリールで作って」）の 3D。24コマ/秒。
  <blendervenv>/bin/python blender/r20_used.py preview 1.0,2.6,3.6,4.6,6.0,7.0,8.4,10.5     # 絵コンテ（秒＝コマ/24）
  <blendervenv>/bin/python blender/r20_used.py render [はじめ おわり]                      # 本番 → frames20/（0〜288コマ）
A 0〜71：廊下。スマホを持った子が S402 の前へ。ドアが開く
B 72〜143：教室の中から。席はうまっている（授業以外で使われている）。ドアからのぞいた子がびっくりして下がる
C 144：廊下でスマホを見る1コマ（HTML で4秒止めて、アプリの実画面を重ねる）
D 145〜208：となりの S403 へ歩いて入る ／ 209〜288：だれもいない教室の窓ぎわでひと息
人はデフォルメ（だれか分かる顔にはしない）。札の教室名は演出。文字は HTML（r20.html）で重ねる。"""
import bpy, math, os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.environ.get("R20_OUT") or os.path.join(HERE, "..", "frames20"); FPS = 24; F1 = 288; P = 2.4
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

def stand(i, seed, cl, hr):
    st = person(i, 0, 0, 0.70, random.Random(seed), M, standing=True); phone(st["root"], (0.15, 0.3, 0.3), None)
    bpy.data.objects.remove(bpy.data.objects[f"leg{i}"], do_unlink=True)
    R0 = st["root"]; pm = bpy.data.materials[f"lg{i}"]; sh = mat(f"shoe{i}", srgb("#f4f1ea"), rough=0.6)
    ball(f"hip{i}", (0.185, 0.16, 0.13), (0, 0, -0.07), pm, R0); st["legs"], st["arms"] = [], []
    for sx in (-1, 1):
        lp = empty((sx * 0.085, 0, -0.14), R0); ball(f"lg{i}{sx}", (0.07, 0.075, 0.17), (0, 0, -0.15), pm, lp); ball(f"sh{i}{sx}", (0.08, 0.12, 0.055), (0, 0.035, -0.31), sh, lp); st["legs"].append(lp)
        ap = empty((sx * 0.2, 0, 0.38), R0); ball(f"ar{i}{sx}", (0.05, 0.055, 0.14), (0, 0, -0.12), bpy.data.materials[f"cl{i}"], ap); ball(f"hd{i}{sx}", (0.048, 0.048, 0.048), (0, 0, -0.26), bpy.data.materials[f"sk{i}"], ap); st["arms"].append(ap)
    return st
def tint(i, cl, hr):
    bpy.data.materials[f"cl{i}"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*srgb(cl)[:3], 1)
    bpy.data.materials[f"hr{i}"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*srgb(hr)[:3], 1)
ST = stand(0, 21, None, None); SI = person(10, SX, SY, 0.445, random.Random(21), M, parent=RM)
for i in (0, 10): tint(i, "#b9e6c9", "#4a3428")
box("deskphone", (0.115, 0.2, 0.014), (SX + 0.28, SY + 0.42, 0.745), body_m, bevel=0.006, parent=RM); box("deskphone_s", (0.098, 0.18, 0.004), (SX + 0.28, SY + 0.42, 0.754), screen_m, parent=RM)
# 使われている教室の人たち（B だけ。前の3列）
AUD = []; rnd = random.Random(5)
for n, (r, c, sx, x, y) in enumerate([q for q in seats if q[0] <= 2]):
    if rnd.random() < 0.72: AUD.append((person(20 + n, x, y, 0.445, random.Random(100 + n), M, parent=RM), rnd.random() * 6))

def walk(u): return 0.035 * abs(math.sin(u * 0.75))
def mix(p, q, k): return tuple(a + (b - a) * k for a, b in zip(p, q))
HIDE = (0, 0, -60)
for F in range(0, F1 + 1):
    wk = False; hop = 0.0; loc, rz = HIDE, 0.0; ang0 = ang1 = 0.0
    if F < 72:                                                      # A：左から来て、S402 の前で止まる。ドアを開ける
        k = ez(F / 44); loc, rz = mix((-1.9, -1.0, 0.7), (-0.05, -0.75, 0.7), k), -90 + 90 * ez((F - 36) / 10); wk = F < 44
        ang0 = 70 * ez((F - 50) / 14)
    elif F < 144:                                                   # B：戸口からのぞく → びっくり → 下がる
        u = F - 72; ang0 = 70
        y = -0.75 + 0.75 * ez(u / 14) - 0.95 * ez((u - 44) / 16)
        hop = max(0.0, math.sin((u - 22) / 10 * math.pi)) if 22 <= u <= 32 else 0.0
        loc, rz = (-0.05, y, 0.7 + 0.16 * hop), 0.0; wk = u < 14 or 44 <= u < 60
    elif F == 144: loc, rz = (0.55, -0.95, 0.7), 180 - 28            # C：廊下でスマホを見る（こちら向き）
    elif F < 209:                                                   # D1：となりのドアへ歩いて、入る
        u = F - 145; ang1 = 96 * ez((u - 14) / 12)
        if u < 30: loc, rz = mix((0.55, -0.95, 0.7), (P - 0.1, -0.95, 0.7), ez(u / 30)), -90
        else: loc, rz = mix((P - 0.1, -0.95, 0.7), (P + 0.05, 1.0, 0.7), ez((u - 30) / 26)), -90 + 90 * ez((u - 28) / 8)
        wk = u < 56
    else: ang1 = 96 * (1 - ez((F - 209) / 10))
    if wk: loc = (loc[0], loc[1], loc[2] + walk(F))
    sw = 34 * math.cos(F * 0.75) if wk else 0.0
    L0, L1 = ST["legs"]; A0, A1 = ST["arms"]
    L0.rotation_euler = (Rd(sw), 0, 0); L1.rotation_euler = (Rd(-sw), 0, 0)
    A0.rotation_euler = (Rd(-sw * 0.8), Rd(12 + 100 * hop), 0); A1.rotation_euler = (Rd(62), Rd(8), 0)
    for o in (L0, L1, A0, A1): o.keyframe_insert("rotation_euler", frame=F)
    r = ST["root"]; r.location = loc if loc is HIDE else (loc[0], loc[1], loc[2] - 0.195); r.rotation_euler = (0, 0, Rd(rz)); r.keyframe_insert("location", frame=F); r.keyframe_insert("rotation_euler", frame=F)
    hinges[0].rotation_euler = (0, 0, Rd(ang0)); hinges[0].keyframe_insert("rotation_euler", frame=F)
    hinges[1].rotation_euler = (0, 0, Rd(ang1)); hinges[1].keyframe_insert("rotation_euler", frame=F)
    on = F >= 209; v = F - 209
    SI["root"].location = (SX, SY, 0.445 + 0.05 * (1 - ez(v / 8))) if on else (SX, SY, -60); SI["root"].keyframe_insert("location", frame=F)
    if on: SI["head"].rotation_euler = (0.1 * math.sin(v * 0.16), 0.07 * math.sin(v * 0.11), Rd(18 * math.sin(v * 0.09))); SI["head"].keyframe_insert("rotation_euler", frame=F)
    for a, ph in AUD:                                               # 聞いている人たち：小さくゆれる。のぞかれたら何人かがふり向く
        a["root"].location = (a["x"], a["y"], 0.445 if F < 144 else -60); a["root"].keyframe_insert("location", frame=F)
        tn = ez((F - 92) / 10) * (1 - ez((F - 128) / 10)) if ph > 3.4 else 0.0
        a["head"].rotation_euler = (0.06 * math.sin(F * 0.13 + ph), 0, Rd(10 * math.sin(F * 0.07 + ph) + (150 if a["x"] > 0.3 else -150) * tn * 0.55)); a["head"].keyframe_insert("rotation_euler", frame=F)
    RM.location = (0 if F < 145 else P, 0, 0); RM.keyframe_insert("location", frame=F)
constant(RM)

cam, focus = camera(sc, fstop=4.0)
for F in range(0, F1 + 1):
    if F < 72: k = F / 71; key_cam(cam, focus, F, (-0.75 + 0.3 * k, -3.05, 1.2), (-0.1, -0.3, 0.95), 21)
    elif F < 144: k = (F - 72) / 71; key_cam(cam, focus, F, (1.9 - 0.2 * k, 7.3 - 0.35 * k, 2.0), (0.5, 1.4, 0.8), 30)
    elif F == 144: key_cam(cam, focus, F, (0.75, -2.7, 1.05), (0.55, -0.95, 0.95), 30)
    elif F < 209: k = (F - 145) / 63; key_cam(cam, focus, F, (P - 1.0 + 0.5 * k, -3.05, 1.2), (P - 0.3 + 0.25 * k, -0.3, 0.95), 21)
    else: k = (F - 209) / 79; key_cam(cam, focus, F, (P + SX + 1.15 - 0.15 * k, SY + 2.1 - 0.2 * k, 1.25), (P + SX + 0.05, SY, 0.92), 30)
for o in (cam, focus):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
render(sc, args[0], OUT, F1, args)
