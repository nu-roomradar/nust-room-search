"""リール38 v3「AIの進化が、すごいぞ。」の 3D（2026-12-26 運営「C だね」＝実写に見える3DCG）。24コマ/秒。
だんだん大きくなるドミノ（1枚ごとに約1.4倍、5cm → 約1.4m）を、剛体の計算で倒す。昼の部屋、窓からの日ざし。
  <blendervenv>/bin/python domino.py -- sim | preview 0.5,2.0 | render [はじめ おわり]   → frames/
映像は CG なので「AI がつくった映像」とは書かない。"""
import bpy, math, os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "reels-1118", "blender"))
import chibi_lib; from chibi_lib import *
HERE = os.path.dirname(os.path.abspath(__file__))                                          # chibi_lib の HERE で上書きされるので戻す
args = sys.argv[sys.argv.index("--") + 1:]; OUT = os.environ.get("D_OUT") or os.path.join(HERE, "frames"); FPS = 24; F1 = 287; SIMF = 287; Rd = math.radians
chibi_lib.QUALITY.update(pct=100, samples=int(os.environ.get("D_SMP", "14")), world="#bcd3ee", world_strength=0.5, exposure=-0.12)
sc, M = init(FPS); sc.frame_start = 0; sc.frame_end = SIMF
def tex(name, c1, c2, scale, rough=(.5, .6), bump=.0, stretch=(1, 1, 1), coat=0.0, detail=8):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]; L = nt.links.new; N = nt.nodes.new
    tc = N("ShaderNodeTexCoord"); mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch; L(tc.outputs["Object"], mp.inputs[0]); n = N("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail; n.inputs["Roughness"].default_value = .62; L(mp.outputs[0], n.inputs["Vector"])
    r = N("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = .32; r.color_ramp.elements[1].position = .7; r.color_ramp.elements[0].color = (*srgb(c1), 1); r.color_ramp.elements[1].color = (*srgb(c2), 1); L(n.outputs[0], r.inputs[0]); L(r.outputs[0], p.inputs["Base Color"])
    mr = N("ShaderNodeMapRange"); mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = rough; L(n.outputs[0], mr.inputs[0]); L(mr.outputs[0], p.inputs["Roughness"]); p.inputs["Coat Weight"].default_value = coat
    if bump: b = N("ShaderNodeBump"); b.inputs["Strength"].default_value = bump; b.inputs["Distance"].default_value = .002; L(n.outputs[0], b.inputs["Height"]); L(b.outputs[0], p.inputs["Normal"])
    return m
# ── 部屋：みがいたコンクリートの床、しっくいの壁、大きな窓（日ざしが桟の影を落とす） ──
floor = box("floor", (18, 16, .2), (2, -1.5, -.1), tex("conc", "#8d8a85", "#aba79f", 1.6, (.18, .42), .12, coat=.15))
plaster = tex("plaster", "#d9d4ca", "#e6e2d9", 3.0, (.85, .95), .25)
box("wallB", (16, .2, 7), (2, 3.2, 3.5), plaster); box("skirt", (16, .03, .12), (2, 3.09, .06), mat("sk", srgb("#f0ede6"), rough=.4))
box("wallL", (.2, 16, 7), (-3.2, -1.5, 3.5), plaster)
wf = mat("wf", srgb("#3a3d42"), rough=.35, metal=.7)                                       # 窓は手前左（画面の外）。桟だけ置いて影を作る
for k in range(6): box("mv", (.07, .07, 3.4), (-1.6 + k * 1.15, -5.8, 1.9), wf)
for z in (.35, 1.45, 2.55, 3.55): box("mh", (6.4, .07, .07), (1.2, -5.8, z), wf)
box("wt", (16, .2, .8), (2, -5.9, 4.0), plaster); box("wr", (6, .2, 4.4), (7.6, -5.9, 2.2), plaster); box("wl", (3, .2, 4.4), (-3.4, -5.9, 2.2), plaster)
bpy.ops.object.light_add(type="SUN", rotation=(Rd(66), 0, Rd(20))); SL = bpy.context.object; SL.data.energy = 4.6; SL.data.angle = Rd(.9); SL.data.color = (1, .93, .82)
bpy.ops.object.light_add(type="AREA", location=(1.2, -5.4, 2.0), rotation=(Rd(88), 0, 0)); A = bpy.context.object; A.data.shape = "RECTANGLE"; A.data.size = 6; A.data.size_y = 3; A.data.energy = 190; A.data.color = (.86, .93, 1)
# ── ドミノ ──
N = 11; Q = 1.4; H = [.05 * Q ** i for i in range(N)]; XC = [0.0]
for i in range(1, N): XC.append(XC[-1] + H[i - 1] * (.065 + .56) + H[i] * .065)
LBL = {1: "文章", 3: "翻訳", 5: "絵", 6: "音楽", 7: "動画", 8: "プログラム", 9: "相談", 10: "？"}
wood = tex("paint", "#ece8df", "#f6f3ec", 9, (.42, .55), .08); red = tex("paintr", "#cf4a3c", "#d9594a", 9, (.38, .5), .08); ink = mat("inkd", srgb("#1b1e26"), rough=.55); inkw = mat("inkw", srgb("#fbf8f1"), rough=.5)
font = bpy.data.fonts.load(FONT)
bpy.ops.rigidbody.world_add(); rw = sc.rigidbody_world; rw.substeps_per_frame = 80; rw.solver_iterations = 50; rw.time_scale = .55; rw.point_cache.frame_start = 0; rw.point_cache.frame_end = SIMF
def rb(o, kind="ACTIVE", shape="BOX", mass=1., fr=.7, rest=.05):
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    bpy.ops.rigidbody.object_add(type=kind); r = o.rigid_body; r.collision_shape = shape; r.mass = mass; r.friction = fr; r.restitution = rest; r.use_margin = True; r.collision_margin = .0003; r.linear_damping = .01; r.angular_damping = .02; return o
rb(floor, "PASSIVE"); DOM = []
for i in range(N):
    h = H[i]; d = box(f"d{i}", (h * .13, h * .52, h), (XC[i], 0, h / 2), red if i == N - 1 else wood, bevel=h * .012); d.modifiers["bevel"].segments = 4; rb(d, mass=600 * h ** 3 * .13 * .52)
    if i in LBL:
        bpy.ops.object.text_add(); t = bpy.context.object; t.data.body = "\n".join(LBL[i]) if len(LBL[i]) > 1 else LBL[i]; t.data.font = font; t.data.align_x = "CENTER"; t.data.align_y = "CENTER"; n = len(LBL[i]); t.data.size = h * (.42 if n <= 2 else .215); t.data.space_line = .74; t.data.extrude = h * .0008
        t.data.materials.append(inkw if i == N - 1 else ink); t.parent = d; t.location = (h * .0665, 0, 0); t.rotation_euler = (Rd(90), 0, Rd(90))      # 倒れる向き（+x）の面に書く
    DOM.append(d)
MR = float(os.environ.get("MR", ".024")); ball_ = ball("steel", (MR, MR, MR), (-.5, 0, MR + .0004), mat("steelb", srgb("#dfe3e8"), rough=.06, metal=1)); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); rb(ball_, shape="SPHERE", mass=float(os.environ.get("BM", ".03")), fr=.4)
HIT = 26; x1 = XC[0] - H[0] * .065 - MR; v = .0135                                          # 鉄の玉が転がってきて、1枚目に当たる
for F in range(0, HIT): ball_.location.x = x1 - .002 - v * (HIT - 1 - F); ball_.keyframe_insert("location", frame=F); ball_.rotation_euler = (0, ball_.location.x / MR, 0); ball_.keyframe_insert("rotation_euler", frame=F)
for fc in ball_.animation_data.action.fcurves:
    for k in fc.keyframe_points: k.interpolation = "LINEAR"
rr = ball_.rigid_body; rr.kinematic = True; rr.keyframe_insert("kinematic", frame=0); rr.keyframe_insert("kinematic", frame=HIT - 1); rr.kinematic = False; rr.keyframe_insert("kinematic", frame=HIT)
bpy.context.view_layer.update(); rec = {}
for F in range(SIMF + 1): sc.frame_set(F); rec[F] = [o.matrix_world.copy() for o in DOM + [ball_]]
tilt = lambda m: math.degrees(math.acos(max(-1, min(1, m.to_3x3().col[2].z))))
ST = [next((F for F in range(SIMF + 1) if tilt(rec[F][i]) > 4), None) for i in range(N)]; END = next((F for F in range(SIMF + 1) if tilt(rec[F][N - 1]) > 86), None); print("倒れはじめ", ST, "最後が倒れきる", END, "高さ", [round(h, 2) for h in H], "x", [round(x, 2) for x in XC], flush=True)
lean = lambda m: m.to_3x3().col[2].x; print("前後（+が前）", [round(min(lean(rec[F][i]) for F in range(SIMF + 1)), 2) for i in range(4)], [round(lean(rec[60][i]), 2) for i in range(4)], "玉の位置", round(rec[80][N].translation.x, 3), flush=True)
json.dump(dict(st=ST, end=END), open(os.path.join(HERE, "events.json"), "w"))
if args[0] == "sim": sys.exit(0)
for j, o in enumerate(DOM + [ball_]):
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; o.animation_data_clear(); bpy.ops.rigidbody.object_remove(); o.rotation_mode = "QUATERNION"; o.scale = (1, 1, 1)
    for F in range(F1 + 1): o.matrix_world = rec[min(F, SIMF)][j]; o.keyframe_insert("location", frame=F); o.keyframe_insert("rotation_quaternion", frame=F)
bpy.ops.rigidbody.world_remove()
# ── カメラ：先頭の札を、斜め前から追う。大きさに合わせて引いていく ──
cam, focus = camera(sc, fstop=2.8); S = [(F or 999) for F in ST]
def lead(F):
    if F <= S[0]: return 0.0
    for i in range(N - 1):
        if S[i] <= F < S[i + 1]: return i + (F - S[i]) / (S[i + 1] - S[i])
    return N - 1.0
LD = [lead(F) for F in range(F1 + 1)]; LD = [sum(LD[max(0, F - 10):F + 11]) / len(LD[max(0, F - 10):F + 11]) for F in range(F1 + 1)]
for F in range(F1 + 1):
    st = ez((F - 14) / 40); a = min(N - 1.0, LD[F] + .9 * st); h = .05 * Q ** a; i = int(a); f = a - i; x = XC[i] + (XC[min(i + 1, N - 1)] - XC[i]) * f; hd = 1 + .012 * math.sin(F * .11)
    off = -.022 * (1 - st) + .75 * ez((F - S[-1] - 8) / 40); cam.data.dof.aperture_fstop = 11 - 7.5 * ez((F - 50) / 90); cam.data.dof.keyframe_insert("aperture_fstop", frame=F); key_cam(cam, focus, F, (x + off + h * 2.1 * hd, -h * 2.5, h * (1.05 + .03 * math.sin(F * .07)) + .01), (x + off - h * .15, 0, h * .46), 40)
for o in (cam, focus):
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = "LINEAR"
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .4
render(sc, args[0], OUT, F1, args)
