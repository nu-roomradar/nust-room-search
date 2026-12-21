"""リール28「机の上のピタゴラ装置」v2（2026-12-21 運営「もうちょっと物理演算をちゃんとやって」）の 3D。24コマ/秒。
  <blendervenv>/bin/python blender/r25_pita.py sim                         # 物理の計算だけして、できごとのコマを出す（r25_events.json に書く）
  <blendervenv>/bin/python blender/r25_pita.py preview 0.5,2.2,...         # 下書き
  <blendervenv>/bin/python blender/r25_pita.py render [はじめ おわり]        # → frames25/
ビー玉・消しゴムのドミノ・シーソー・紙の玉は、Blender の剛体の計算（Bullet）で動かす（重力と ぶつかりを計算。見やすいよう 0.35 倍速のスローで計算）。
手づけなのは2か所だけ：列にまぎれた子（押されたあと、自分で次の消しゴムを押して立ち直る）と、とんだ玉がタワー・スコラのまわりを2周する所（運営「あり得ない感じも」）。
計算は2回：1回目で、3つ目の消しゴムが子の背中に当たるコマを調べ、2回目でそのコマから子が動く。計算した動きをコマごとに写してから描く。
窓のあかりは出さない（あかりは再開の日まで取っておく）。アプリの話はしない。"""
import bpy, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
from story_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.environ.get("R25_OUT") or os.path.join(HERE, "..", "frames25"); FPS = 24; SIMF = 190
EV = os.path.join(HERE, "r25_events.json")
chibi_lib.QUALITY.update(pct=int(os.environ.get("R25_PCT", "100")), samples=int(os.environ.get("R25_SMP", "16")), world="#cfd8e6", world_strength=0.7, exposure=0.15)
Rd = math.radians
Y = 0.62                                                                     # しかけを並べる線（模型の手前）
DN = 7; DH, DT, DW, DSP = 0.14, 0.022, 0.075, 0.08; DX = [0.815 - i * DSP for i in range(DN)]; DK = 3     # DK：列にまぎれた子の場所
RX0, RZ0, RX1, RZ1 = 1.24, 0.23, 0.86, 0.05; MR = 0.026                      # 坂の上と下（下は台の上。玉が消しゴムのまん中あたりに当たる）
PX, PZ, AH, AB = 0.13, 0.035, 0.12, 0.26                                     # シーソー：支点、当たる側のうで、玉の側のうで
BR = 0.02


def build(hit):
    """場面を作って剛体の計算をし、コマごとの位置を返す。hit＝子が押されるコマ（None なら調べるための1回目）"""
    sc, M = init(FPS); sc.frame_start = 0; sc.frame_end = SIMF
    ground = box("ground", (14, 9, 0.2), (0, -1.5, -0.1), mat("gwood", srgb("#c9a878"), rough=0.35, coat=0.3))
    box("back", (40, 0.1, 9), (0, -4.5, 3.4), mat("backw", srgb("#e6dccb"), rough=0.9))
    C0 = empty((0, 0, 0)); G = mini_campus(C0)
    bpy.ops.object.light_add(type="SUN", location=(0, 3, 4), rotation=(Rd(48), 0, Rd(-28))); SL = bpy.context.object; SL.data.energy = 3.2; SL.data.angle = Rd(8); SL.data.color = (1.0, 0.95, 0.88)
    bpy.ops.object.light_add(type="AREA", location=(-1.2, 2.4, 1.2), rotation=(Rd(-66), 0, Rd(-25))); FL = bpy.context.object; FL.data.size = 2.5; FL.data.energy = 60; FL.data.color = (0.85, 0.9, 1.0)
    bpy.ops.rigidbody.world_add(); rw = sc.rigidbody_world; rw.substeps_per_frame = 60; rw.solver_iterations = 40; rw.time_scale = 0.35
    rw.point_cache.frame_start = 0; rw.point_cache.frame_end = SIMF

    def rb(o, kind="ACTIVE", shape="BOX", mass=0.02, fr=0.9, rest=0.1):
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")           # box() は位置をメッシュに焼きこむので、重心を物のまん中に戻す
        bpy.ops.rigidbody.object_add(type=kind); r = o.rigid_body; r.collision_shape = shape; r.mass = mass; r.friction = fr; r.restitution = rest
        r.use_margin = True; r.collision_margin = 0.0005; r.linear_damping = 0.02; r.angular_damping = 0.05; return o
    rb(ground, "PASSIVE")
    # 本の山・ものさしの坂・坂の下の台
    for n, (c, w) in enumerate((("#5b7fb8", 0.34), ("#d9705f", 0.3), ("#e9c46a", 0.32), ("#6aa58a", 0.28))):
        b = box("book", (w, 0.24, 0.05), (1.36 + 0.01 * (n % 2), Y, 0.025 + n * 0.05), mat(f"bk{n}", srgb(c), rough=0.6), bevel=0.006)
        box("page", (w - 0.02, 0.242, 0.036), (1.36 + 0.01 * (n % 2) - 0.006, Y, 0.025 + n * 0.05), mat(f"pg{n}", srgb("#f3efe4"), rough=0.9))
    RL = math.hypot(RX0 - RX1, RZ0 - RZ1); RA = math.atan2(RZ0 - RZ1, RX0 - RX1)
    rb(box("ramp", (RL + 0.04, 0.07, 0.008), ((RX0 + RX1) / 2, Y, (RZ0 + RZ1) / 2), mat("ruler", srgb("#f0e2a8"), rough=0.35, coat=0.4), rot=(0, -RA, 0)), "PASSIVE")
    for sy in (-1, 1): rb(box("rail", (RL + 0.04, 0.004, 0.012), ((RX0 + RX1) / 2, Y + sy * 0.037, (RZ0 + RZ1) / 2 + 0.008), mat(f"rail{sy}", srgb("#d9c98c"), rough=0.4), rot=(0, -RA, 0)), "PASSIVE")
    box("rampblock", (0.07, 0.09, RZ1 - 0.006), (RX1 + 0.035, Y, (RZ1 - 0.006) / 2), mat("rblk", srgb("#a9d4ff"), rough=0.75), bevel=0.006)
    marb = ball("marble", (MR, MR, MR), (RX0 - 0.03, Y, RZ0 - 0.03 * math.tan(RA) + MR / math.cos(RA) + 0.006), mat("marb", srgb("#4f8fe0"), rough=0.08, coat=1.0))
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); rb(marb, "ACTIVE", "SPHERE", mass=0.03, fr=0.5)
    # 消しゴムのドミノ（DK 番目は、まぎれた子。当たりの箱は見せず、子の人形をその子どもにする）
    DCOL = ["#ffb3a7", "#a9d4ff", "#b9e6c9", "#ffe08a", "#d6c2ff", "#ffc9de", "#9fdcd6"]; DOM = []; kid = None; KC = None
    for i, x in enumerate(DX):
        if i == DK:
            KC = box("kidbox", (DT + 0.012, DW, DH - 0.01), (x, Y, (DH - 0.01) / 2), mat("kidbox", srgb("#ffffff")), bevel=0.0); KC.hide_render = True
            rb(KC, "PASSIVE"); KC.rigid_body.kinematic = True
            kid = tiny(9, 44, M, None, (0, 0, 0), s=0.115, rz=90); kid["holder"].parent = KC; kid["holder"].location = (0, 0, -(DH - 0.01) / 2); DOM.append(None); continue
        d = box("dom", (DT, DW, DH), (x, Y, DH / 2), mat(f"dm{i}", srgb(DCOL[i]), rough=0.75), bevel=0.004)
        rb(d, mass=0.02 if i < DN - 1 else 0.06)
        box("domb", (DT + 0.002, DW + 0.002, 0.05), (0, 0, -0.025), mat(f"db{i}", srgb("#f4f1ea"), rough=0.8), bevel=0.003, parent=d); DOM.append(d)
    # シーソー（チョークの支点に、ものさし。ちょうつがいでつなぐ）と紙の玉
    piv = rb(box("pivot", (0.03, 0.13, PZ - 0.006), (PX, Y, (PZ - 0.006) / 2), M["chalk"], bevel=0.008), "PASSIVE")
    a0 = math.asin((PZ - 0.004) / AB)                                              # 玉の側が机についた傾き
    pm = mat("ruler2", srgb("#9fd0c0"), rough=0.35, coat=0.4); cx = (AH - AB) / 2; L = AH + AB
    def onp(x, up): return (PX + x * math.cos(a0) + up * math.sin(a0), Y, PZ - x * math.sin(a0) + up * math.cos(a0))     # ものさしの上の点（x は支点から。+x が当たる側）
    parts = [box("plank", (L, 0.07, 0.008), onp(cx, 0), pm, rot=(0, a0, 0)),
             box("lipE", (0.006, 0.07, 0.03), onp(-AB + 0.003, 0.015), pm, rot=(0, a0, 0)), box("lipI", (0.006, 0.07, 0.014), onp(-AB + 0.06, 0.009), pm, rot=(0, a0, 0))]
    for sy in (-1, 1): parts.append(box("lipS", (0.06, 0.006, 0.03), (onp(-AB + 0.03, 0.015)[0], Y + sy * 0.032, onp(-AB + 0.03, 0.015)[2]), pm, rot=(0, a0, 0)))
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); see = parts[0]
    rb(see, "ACTIVE", "MESH", mass=0.012, fr=0.8); see.rigid_body.mesh_source = "BASE"
    bpy.ops.object.empty_add(location=(PX, Y, PZ), rotation=(Rd(90), 0, 0)); he = bpy.context.object
    bpy.ops.rigidbody.constraint_add(type="HINGE"); he.rigid_body_constraint.object1 = see; he.rigid_body_constraint.object2 = piv; he.rigid_body_constraint.disable_collisions = True
    bp = onp(-AB + 0.03, 0.004 + BR + 0.002)
    pb = ball("paper", (BR, BR, BR), bp, mat("paperb", srgb("#fbf7ee"), rough=0.95)); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    rb(pb, "ACTIVE", "SPHERE", mass=0.004, fr=0.6, rest=0.2)
    # 子の当たりの箱：押されたら前にたおれこんで次を押し、立ち直る（下の前のふちを軸に回す）
    def kid_pose(F):
        if hit is None: return 0.0, 0.0
        lean = ez((F - hit) / 9) * (1 - ez((F - hit - 22) / 16)); return Rd(30 * lean), 0.02 * ez((F - hit) / 9)
    h2 = (DH - 0.01) / 2; w2 = (DT + 0.012) / 2
    bpy.context.view_layer.update()
    rec = {}; track = dict(marble=marb, paper=pb, see=see, kid=KC, **{f"d{i}": d for i, d in enumerate(DOM) if d})
    for F in range(0, SIMF + 1):
        a, sl = kid_pose(F); px = DX[DK] - w2 - sl                                 # 軸：前（-x）の下のふち
        KC.location = (px + w2 * math.cos(a) - h2 * math.sin(a), Y, w2 * math.sin(a) + h2 * math.cos(a)); KC.rotation_euler = (0, -a, 0)
        KC.keyframe_insert("location", frame=F); KC.keyframe_insert("rotation_euler", frame=F)
    for F in range(0, SIMF + 1):
        sc.frame_set(F); rec[F] = {k: o.matrix_world.copy() for k, o in track.items()}
    return dict(sc=sc, M=M, G=G, C0=C0, rec=rec, track=track, DOM=DOM, kid=kid, KC=KC, marb=marb, pb=pb, see=see, he=he)


def tilt(m): return math.degrees(math.acos(max(-1.0, min(1.0, m.to_3x3().col[2].z))))        # 立っている向きからの傾き
def events(rec, hit):
    e = dict(hit=hit)
    e["marble"] = next(F for F in rec if tilt(rec[F]["d0"]) > 2)
    e["dom"] = [next((F for F in rec if tilt(rec[F][f"d{i}"]) > 12), None) if i != DK else hit for i in range(DN)]
    e["flip"] = next((F for F in rec if F > 20 and abs(tilt(rec[F]["see"]) - tilt(rec[20]["see"])) > 3), None)
    zs = [rec[F]["paper"].translation.z for F in rec]; e["apex"] = max(range(len(zs)), key=lambda F: zs[F]); e["apex_z"] = round(zs[e["apex"]], 3)
    e["apex_xy"] = [round(v, 3) for v in rec[e["apex"]]["paper"].translation[:2]]
    return e


if args[0] == "sim":
    r1 = build(None); rec = r1["rec"]
    xk = DX[DK] + (DT + 0.012) / 2                                                 # 子の背中の面
    hit = next(F for F in rec if tilt(rec[F][f"d{DK - 1}"]) > math.degrees(math.asin((DSP - DT / 2 - (DT + 0.012) / 2) / DH)) - 2)
    print("1回目：子の背中に当たるコマ", hit, [round(tilt(rec[F][f"d{DK - 1}"])) for F in range(hit - 4, hit + 12, 2)])
    r2 = build(hit); rec = r2["rec"]; e = events(rec, hit); json.dump(e, open(EV, "w")); print(e)
    for F in range(30, SIMF + 1, 10):
        print(F, "玉 %.2f %.2f" % (rec[F]["marble"].translation.x, rec[F]["marble"].translation.z), " ".join("%3.0f" % tilt(rec[F][f"d{i}"]) if i != DK else " 子" for i in range(DN)),
              "シーソー %.0f" % tilt(rec[F]["see"]), "紙 %.2f %.2f %.2f" % tuple(rec[F]["paper"].translation))
    sys.exit(0)


# ── 描く：1回目で分かったコマ（r25_events.json）を使って計算しなおし、動きをコマに写す ──
E = json.load(open(EV)); B = build(E["hit"]); sc, M, G, rec = B["sc"], B["M"], B["G"], B["rec"]; TT = G["tt"]; E = events(rec, E["hit"])
LAUNCH = E["apex"]; LAND = LAUNCH + 84; F1 = LAND + 72
bpy.ops.object.select_all(action="DESELECT"); B["he"].select_set(True); bpy.context.view_layer.objects.active = B["he"]; bpy.ops.rigidbody.constraint_remove()
for k, o in B["track"].items():
    if k == "kid": continue
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.rigidbody.object_remove()
    o.rotation_mode = "QUATERNION"
    for F in range(0, SIMF + 1):
        if k == "paper" and F > LAUNCH: break
        o.matrix_world = rec[F][k]; o.keyframe_insert("location", frame=F); o.keyframe_insert("rotation_quaternion", frame=F)
bpy.ops.rigidbody.world_remove()
def kf(o, path, F): o.keyframe_insert(path, frame=F)
def kids(o): return [o] + [c for ch in o.children for c in kids(ch)]
PB = B["pb"]; dkid = B["kid"]; hit = E["hit"]; p0 = tuple(rec[LAUNCH]["paper"].translation)
KX, KY = TX + 0.03, 0.05
kid = tiny(1, 41, M, B["C0"], (KX, KY, TT + 0.004)); KH = kid["holder"]
polem = mat("pole", srgb("#d5d9de"), rough=0.3, metal=1.0); flagm = mat("flag", srgb("#ffd45a"), rough=0.6)
FLG = empty((KX + 0.07, KY - 0.02, TT)); box("fpole", (0.004, 0.004, 0.12), (0, 0, 0.06), polem, parent=FLG); box("fflag", (0.05, 0.003, 0.03), (0.027, 0, 0.103), flagm, parent=FLG)
for F in range(0, F1 + 1):
    # 列にまぎれた子の腕：押すときは前へ、立ち直ったら片手をあげて「すみません」
    lean = ez((F - hit) / 9) * (1 - ez((F - hit - 22) / 16)); sorry = ez((F - hit - 44) / 8) * (1 - ez((F - hit - 90) / 10))
    for n, ap in enumerate(dkid["arms"]):
        ap.rotation_euler = (Rd(95 * lean), Rd((1 if n == 0 else -1) * (12 + (150 + 10 * math.sin(F * 0.6)) * sorry * (n == 0))), 0); kf(ap, "rotation_euler", F)
    dkid["holder"].rotation_euler = (0, 0, Rd(90 - 90 * ez((F - hit - 40) / 12) * (1 - ez((F - hit - 90) / 10)))); kf(dkid["holder"], "rotation_euler", F)
    # 紙の玉：いちばん高い所（計算の結果）から、タワーのまわりを2周して屋上の子の手へ（ここだけ、あり得ない動き）
    jump = 0.02 * abs(math.sin((F - LAND) * 0.28)) * (1 - ez((F - LAND - 40) / 20)) if F > LAND else 0.0
    hand = (KX, KY, TT + 0.004 + 0.066 + jump)
    if LAUNCH < F < LAND:
        k = (F - LAUNCH) / (LAND - LAUNCH); r0 = math.hypot(p0[0] - TX, p0[1]); th = math.atan2(p0[1], p0[0] - TX) - 2 * math.pi * 2.0 * k ** 1.15
        rr = r0 + (0.27 - r0) * ez(k * 3.2); e = ez((k - 0.86) / 0.14); zz = p0[2] + (TT + 0.2 - p0[2]) * ez(k / 0.9)
        sp = (TX + rr * math.cos(th), rr * math.sin(th), zz); PB.location = tuple(a_ + (b_ - a_) * e for a_, b_ in zip(sp, hand)); kf(PB, "location", F)
    elif F >= LAND: PB.location = hand; kf(PB, "location", F)
    up = ez((F - (LAND - 22)) / 14)
    for n, ap in enumerate(kid["arms"]): ap.rotation_euler = (0, Rd((1 if n == 0 else -1) * (12 + 158 * up)), 0); kf(ap, "rotation_euler", F)
    KH.location = (KX, KY, TT + 0.004 + jump); kf(KH, "location", F)
    r = ez((F - (LAND + 6)) / 16); FLG.location = (KX + 0.07, KY - 0.02, TT - 0.13 * (1 - r)); kf(FLG, "location", F)
    for o in kids(FLG): o.hide_render = F < LAND + 6; kf(o, "hide_render", F)

# カメラ：動いている所を追う（ビー玉 → 倒れている先頭の消しゴム → シーソー → 玉 → 屋上）
def lead(F):
    F = min(F, SIMF)
    if F < E["marble"]: return rec[F]["marble"].translation.x
    xs = [DX[i] for i in range(DN) if (i != DK and tilt(rec[F][f"d{i}"]) > 10) or (i == DK and F >= hit)]
    return min(xs + [DX[0]]) - 0.06
LX = [lead(F) for F in range(0, F1 + 1)]; LX = [sum(LX[max(0, F - 9):F + 10]) / len(LX[max(0, F - 9):F + 10]) for F in range(len(LX))]
cam, focus = camera(sc, fstop=8.0)
def mixp(p, q, k): return tuple(a + (b - a) * k for a, b in zip(p, q))
CK = [(E["flip"] + 4, None, None), (LAUNCH + 20, (-0.24, 2.15, 0.5), (-0.26, 0.1, 0.34)), (LAND - 14, (-0.24, 2.1, 0.62), (-0.26, 0.05, 0.42)), (LAND + 26, (-0.22, 1.2, 0.74), (-0.25, 0.05, 0.6)), (F1, (-0.2, 1.1, 0.75), (-0.25, 0.05, 0.61))]
for F in range(0, F1 + 1):
    x = max(LX[F], PX - 0.1); base = ((x + 0.05, 1.95, 0.4), (x, Y, 0.07))
    if F <= CK[0][0]: cl, fl = base
    else:
        x0 = max(LX[CK[0][0]], PX - 0.1); K2 = [(CK[0][0], (x0 + 0.05, 1.95, 0.4), (x0, Y, 0.07))] + CK[1:]
        j = min(max(n for n, c in enumerate(K2) if c[0] <= F), len(K2) - 2); k = ez((F - K2[j][0]) / (K2[j + 1][0] - K2[j][0])); cl, fl = mixp(K2[j][1], K2[j + 1][1], k), mixp(K2[j][2], K2[j + 1][2], k)
    key_cam(cam, focus, F, cl, fl, 40)
for o in (cam, focus):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
E.update(LAUNCH=LAUNCH, LAND=LAND, F1=F1); json.dump(E, open(EV, "w")); print("できごと", E, flush=True)
render(sc, args[0], OUT, F1, args)
