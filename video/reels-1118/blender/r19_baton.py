"""リール22「バトン」（2026-12-14 運営「場面が切り替わるストーリーがあってループした方がいい」→ 案B）の 3D。24コマ/秒・18秒＝432コマで、切れ目なくくり返す。
  <blendervenv>/bin/python blender/r19_baton.py preview 0.4,1.6,3.6,6.4,9.6,12.4,15.6     # 絵コンテ
  <blendervenv>/bin/python blender/r19_baton.py render [はじめ おわり]                    # 本番 → frames19/（0〜431コマ）
3人が同じ流れを順番にくり返す（1人 144コマ＝6秒）：
  廊下（64コマ）：前の子が教室から出てくる → スマホを持った次の子とすれ違って、ぴょんとはねる（バトン）→ 前の子は去り、次の子が教室へ入る
  教室（80コマ）：その子が窓ぎわの席でひと息 → ドアのほうを見る → （次の廊下へ。こんどはこの子が出てくる側）
3人目のあとは1人目に戻るので、432コマ目は 0コマ目と同じ絵になる。廊下は 2.4m ごとに同じドアが並び、1人ごとに隣のドアへ移る。
人はデフォルメ（だれか分かる顔にはしない）。札の教室名は演出（その教室の実際の様子ではない）。文字は HTML（r19.html）で重ねる。"""
import bpy, math, os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.environ.get("R19_OUT") or os.path.join(HERE, "..", "frames19"); FPS = 24; SEG = 144; F1 = 3 * SEG - 1; P = 2.4; COR = 64
chibi_lib.QUALITY.update(pct=int(os.environ.get("R19_PCT", "100")), samples=int(os.environ.get("R19_SMP", "16")))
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
STAND, SIT = [], []
for g, seed in enumerate((21, 34, 47)):
    st = person(g, 0, 0, 0.70, random.Random(seed), M, standing=True); phone(st["root"], (0.15, 0.3, 0.3), None); STAND.append(st)
    # 下半身はデフォルメの作り直し：長い卵1つをやめ、短い足2本＋丸いくつ＋小さな腕（歩くと前後にふれる）
    bpy.data.objects.remove(bpy.data.objects[f"leg{g}"], do_unlink=True)
    R0 = st["root"]; pm = bpy.data.materials[f"lg{g}"]; sh = mat(f"shoe{g}", srgb("#f4f1ea"), rough=0.6)
    ball(f"hip{g}", (0.185, 0.16, 0.13), (0, 0, -0.07), pm, R0)
    st["legs"], st["arms"] = [], []
    for sx in (-1, 1):
        lp = empty((sx * 0.085, 0, -0.14), R0); ball(f"lg{g}{sx}", (0.07, 0.075, 0.17), (0, 0, -0.15), pm, lp); ball(f"sh{g}{sx}", (0.08, 0.12, 0.055), (0, 0.035, -0.31), sh, lp); st["legs"].append(lp)
        ap = empty((sx * 0.2, 0, 0.38), R0); ball(f"ar{g}{sx}", (0.05, 0.055, 0.14), (0, 0, -0.12), bpy.data.materials[f"cl{g}"], ap); ball(f"hd{g}{sx}", (0.048, 0.048, 0.048), (0, 0, -0.26), bpy.data.materials[f"sk{g}"], ap); st["arms"].append(ap)
    si = person(10 + g, SX, SY, 0.445, random.Random(seed), M, parent=RM); SIT.append(si)
for g, (cl, hr) in enumerate((("#b9e6c9", "#4a3428"), ("#ffc9de", "#2b2630"), ("#ffe08a", "#8a5a3c"))):          # 3人を見分けられるよう、服と髪の色を決めておく（緑・ピンク・黄）
    for i in (g, 10 + g):
        bpy.data.materials[f"cl{i}"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*srgb(cl)[:3], 1)
        bpy.data.materials[f"hr{i}"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*srgb(hr)[:3], 1)
box("deskphone", (0.115, 0.2, 0.014), (SX + 0.28, SY + 0.42, 0.745), body_m, bevel=0.006, parent=RM); box("deskphone_s", (0.098, 0.18, 0.004), (SX + 0.28, SY + 0.42, 0.754), screen_m, parent=RM)

def door_angle(u): return 96 * ez((u + 12) / 10) * (1 - ez((u - 47) / 8))                 # 廊下が映る前に開けておき、次の子が入ったら閉める
HIDE = (0, 0, -60)
def walk(u): return 0.035 * abs(math.sin(u * 0.75))
def mix(p, q, k): return tuple(a + (b - a) * k for a, b in zip(p, q))
for F in range(0, 3 * SEG + 1):
    g = (F // SEG) % 3; u = F % SEG; dx = g * P; prv = (g - 1) % 3
    for k in range(3):                                                                   # ドア（開くのは、いまの組のドアだけ。前の教室の終わりぎわに開けはじめる）
        uu = u if k == g else (u - SEG if k == (g + 1) % 3 else 999)
        hinges[k].rotation_euler = (0, 0, Rd(door_angle(uu) if uu != 999 else 0)); hinges[k].keyframe_insert("rotation_euler", frame=F)
    for k in range(3):
        st = STAND[k]["root"]; loc, rz = HIDE, 0.0
        if u < COR and k == prv:                                                         # 前の子：ドアから出て、すれ違い、右へ去る
            if u < 14: loc, rz = mix((0.05, 0.95, 0.7), (0.5, -0.8, 0.7), ez(u / 14)), 180 - 55 * ez(u / 14)
            elif u < 28: loc, rz = (0.5, -0.8, 0.7 + 0.14 * abs(math.sin((u - 16) * 0.52)) * (1 if 16 <= u <= 28 else 0)), 125 - 35 * ez((u - 14) / 5)
            else: loc, rz = mix((0.5, -0.8, 0.7), (2.6, -1.15, 0.7), ez((u - 28) / 24)), 90 - 180 * ez((u - 28) / 5)
            if u < 14 or u >= 28: loc = (loc[0], loc[1], loc[2] + walk(u))
        if u < COR and k == g:                                                           # 次の子：左から来て、すれ違い、教室へ入る
            if u < 15: loc, rz = mix((-1.7, -1.0, 0.7), (-0.55, -0.95, 0.7), ez(u / 15)), -90
            elif u < 28: loc, rz = (-0.55, -0.95, 0.7 + 0.14 * abs(math.sin((u - 16) * 0.52)) * (1 if 16 <= u <= 28 else 0)), -90
            else: loc, rz = mix((-0.55, -0.95, 0.7), (0.05, 1.0, 0.7), ez((u - 30) / 16)), -90 + 90 * ez((u - 28) / 6)
            if u < 15 or 30 <= u < 46: loc = (loc[0], loc[1], loc[2] + walk(u))
        wk = loc is not HIDE and ((k == prv and (u < 14 or u >= 28)) or (k == g and (u < 15 or 30 <= u < 46)))
        hop = max(0.0, (loc[2] - 0.7) / 0.14) if (loc is not HIDE and not wk) else 0.0
        sw = 34 * math.cos(u * 0.75) if wk else 0.0
        L0, L1 = STAND[k]["legs"]; A0, A1 = STAND[k]["arms"]
        L0.rotation_euler = (Rd(sw), 0, 0); L1.rotation_euler = (Rd(-sw), 0, 0)
        A0.rotation_euler = (Rd(-sw * 0.8), Rd(12 + 95 * hop), 0); A1.rotation_euler = (Rd(62), Rd(8), 0)     # 左腕はふる（ジャンプで上げる）。右腕はスマホを持つ
        for o in (L0, L1, A0, A1): o.keyframe_insert("rotation_euler", frame=F)
        if loc is not HIDE: loc = (loc[0] + dx, loc[1], loc[2] - 0.195)
        st.location = loc; st.rotation_euler = (0, 0, Rd(rz)); st.keyframe_insert("location", frame=F); st.keyframe_insert("rotation_euler", frame=F)
        si = SIT[k]; v = u - COR
        on = (k == g and u >= COR)
        si["root"].location = (SX, SY, 0.445 + (0.05 * (1 - ez(v / 8)) if on else 0)) if on else (SX, SY, -60); si["root"].keyframe_insert("location", frame=F)
        if on:
            lk = ez((v - 58) / 12)                                                       # 終わりぎわに、ドアのほうを見る
            si["head"].rotation_euler = (0.1 * math.sin(v * 0.16) * (1 - lk), 0.07 * math.sin(v * 0.11), Rd(18 * math.sin(v * 0.09) * (1 - lk) + 62 * lk)); si["head"].keyframe_insert("rotation_euler", frame=F)
            si["root"].rotation_euler = (0, 0, Rd(22 * lk)); si["root"].keyframe_insert("rotation_euler", frame=F)
    RM.location = (dx, 0, 0)
    RM.keyframe_insert("location", frame=F)
constant(RM)

# ── カメラ：廊下はドアをななめ前から。教室は席の子を前から（組ごとに少し違う向き） ──
cam, focus = camera(sc, fstop=4.0)
INS = [((1.15, 2.1, 1.25), 30), ((-0.55, 2.3, 1.05), 28), ((1.6, 1.5, 1.45), 34)]
for F in range(0, 3 * SEG + 1):
    g = (F // SEG) % 3; u = F % SEG; dx = g * P
    if u < COR:
        k = u / (COR - 1); key_cam(cam, focus, F, (dx - 0.5 + 0.25 * k, -3.05, 1.25), (dx - 0.02, -0.3, 1.02), 21)
    else:
        (ox, oy, oz), lens = INS[g]; k = (u - COR) / (SEG - COR - 1)
        key_cam(cam, focus, F, (dx + SX + ox - 0.15 * k, SY + oy - 0.2 * k, oz), (dx + SX + 0.05, SY, 0.92), lens)
for o in (cam, focus):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
render(sc, args[0], OUT, F1, args)
