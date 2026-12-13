"""デフォルメの子の場面で共通に使う部品（リール17「開けても、開けても」r12_loop.py／リール18「この教室に、1人だけ」r13_find.py）。
リール15（r10_door.py）の教室・ドア・人を、部品として使い回せる形に書き直したもの。
人は大きな頭・点の目・ほっぺのデフォルメ。だれか分かる顔にはしない。大学のロゴ・実在の会社のロゴは置かない。"""
import bpy, math, os, random

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "fonts", "NotoSansCJKjp-Black.otf")


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


def mat(name, color, rough=0.5, emit=None, strength=0.0, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1); p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal; p.inputs["Coat Weight"].default_value = coat
    if emit:
        p.inputs["Emission Color"].default_value = (*emit, 1); p.inputs["Emission Strength"].default_value = strength
    return m


def box(name, size, loc, m, bevel=0.0, rot=None, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size
    if rot: o.rotation_euler = rot
    bpy.ops.object.transform_apply(scale=True, rotation=False)
    if bevel:
        md = o.modifiers.new("bevel", "BEVEL"); md.width = bevel; md.segments = 3
    o.data.materials.append(m)
    if parent: o.parent = parent
    return o


def ball(name, scale, loc, m, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=1.0, location=loc); o = bpy.context.object
    o.name = name; o.scale = scale; o.data.materials.append(m); bpy.ops.object.shade_smooth()
    if parent: o.parent = parent
    return o


def empty(loc=(0, 0, 0), parent=None):
    bpy.ops.object.empty_add(location=loc); e = bpy.context.object
    if parent: e.parent = parent
    return e


def init(fps):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.fps = fps
    M = dict(
        floor=mat("floor", srgb("#8f9aa6"), rough=0.16, coat=0.6), wall=mat("wall", srgb("#d6d1c6"), rough=0.8),
        wain=mat("wain", srgb("#3f5878"), rough=0.55), ceil=mat("ceil", srgb("#dddcd6"), rough=0.9),
        door=mat("door", srgb("#a06e3e"), rough=0.36, coat=0.35), frame=mat("frame", srgb("#39424f"), rough=0.4, metal=0.6),
        metal=mat("metal", srgb("#d5d9de"), rough=0.25, metal=1.0), plate=mat("plate", srgb("#ffffff"), rough=0.4, emit=srgb("#ffffff"), strength=0.08),
        ink=mat("ink", srgb("#0b1730"), rough=0.6), frost=mat("frost", srgb("#cdd6e2"), rough=0.75, emit=srgb("#ffe2b0"), strength=0.9),
        desk=mat("desk", srgb("#d9c3a0"), rough=0.4, coat=0.2), leg=mat("leg", srgb("#6b7686"), rough=0.4, metal=0.7),
        seat=mat("seat", srgb("#4f6fae"), rough=0.6), rfloor=mat("rfloor", srgb("#c9c2b4"), rough=0.3, coat=0.3),
        board=mat("bb", srgb("#1f4a3a"), rough=0.7), eye=mat("eye", srgb("#1a1620"), rough=0.3), cheek=mat("cheek", srgb("#ff9fa8"), rough=0.9),
        panel=mat("pan", srgb("#ffffff"), emit=srgb("#fff6e6"), strength=2.5), chalk=mat("chalk", srgb("#e9efe6"), rough=0.9),
        sky=mat("sky", srgb("#f3d9b0"), emit=srgb("#ffd9a0"), strength=1.2),
    )
    return sc, M


CLOTH = ["#ffb3a7", "#a9d4ff", "#b9e6c9", "#ffe08a", "#d6c2ff", "#ffc9de", "#9fdcd6", "#ffd1a6"]
SKIN = ["#ffe1c8", "#fbd6b8", "#ffe8d6"]
HAIRC = ["#3a2c26", "#4a3428", "#2b2630", "#6b4a35", "#8a5a3c"]


def person(i, x, y, z, rnd, M, parent=None, standing=False):
    """デフォルメの子を1人。返り値は {root, head, eyes[2]}。前（顔）は +y 側"""
    cloth = mat(f"cl{i}", srgb(rnd.choice(CLOTH)), rough=0.9); skin = mat(f"sk{i}", srgb(rnd.choice(SKIN)), rough=0.7)
    hair = mat(f"hr{i}", srgb(rnd.choice(HAIRC)), rough=0.6)
    root = empty((x, y, z), parent)
    th = 0.30 if standing else 0.21
    if standing: ball(f"leg{i}", (0.16, 0.14, 0.36), (0, 0, -0.34), mat(f"lg{i}", srgb("#5b6b8c"), rough=0.8), root)
    ball(f"torso{i}", (0.2, 0.17, th), (0, 0, th - 0.05), cloth, root)
    head = empty((0, 0, th * 2 + 0.1), root)
    R = 0.2
    ball(f"head{i}", (R, R * 0.96, R * 0.92), (0, 0, 0), skin, head)
    ball(f"hair{i}", (R * 1.05, R * 1.0, R * 0.95), (0, -0.035, 0.035), hair, head)
    style = rnd.random()
    if style < 0.3: ball(f"bun{i}", (0.075, 0.075, 0.075), (0, -0.05, R + 0.05), hair, head)
    elif style < 0.55:
        for sx in (-1, 1): ball(f"tw{i}{sx}", (0.065, 0.065, 0.085), (sx * (R + 0.02), -0.06, -0.06), hair, head)
    elif style < 0.75: ball(f"ah{i}", (0.022, 0.022, 0.07), (0.02, 0.0, R + 0.06), hair, head)
    eyes = []
    for sx in (-1, 1):
        eyes.append(ball(f"eye{i}{sx}", (0.022, 0.012, 0.03), (sx * 0.075, R * 0.93, -0.015), M["eye"], head))
        ball(f"chk{i}{sx}", (0.035, 0.01, 0.022), (sx * 0.115, R * 0.86, -0.065), M["cheek"], head)
    return dict(root=root, head=head, eyes=eyes, x=x, y=y)


RW, RD, RH = 9.0, 10.5, 3.0


def classroom(M, cx=1.6, parent=None, back_wall=False, rows=5, lights=70, screen=True):
    """教室（後ろの壁は y=0。黒板は奥 y=RD）。席の位置 [(行, 列, 左右, x, y)] を返す。parent があれば全部をその子にする（部屋ごと動かす用）"""
    P = dict(parent=parent)
    box("rfloor", (RW, RD, 0.1), (cx, RD / 2 + 0.07, -0.05), M["rfloor"], **P); box("rceil", (RW, RD, 0.1), (cx, RD / 2 + 0.07, RH + 0.05), M["ceil"], **P)
    box("rwallF", (RW, 0.1, RH), (cx, RD + 0.07, RH / 2), M["wall"], **P); box("rwallR", (0.1, RD, RH), (cx + RW / 2, RD / 2, RH / 2), M["wall"], **P)
    xl = cx - RW / 2
    box("rwl_low", (0.1, RD, 0.9), (xl, RD / 2, 0.45), M["wall"], **P); box("rwl_top", (0.1, RD, 0.5), (xl, RD / 2, 2.75), M["wall"], **P)
    for k in range(4): box(f"mull{k}", (0.12, 0.14, 1.7), (xl, 0.6 + k * 3.1, 1.7), M["frame"], **P)
    box("sky", (0.05, RD, 1.7), (xl - 0.4, RD / 2, 1.7), M["sky"], **P)
    if back_wall: box("rwallB", (RW, 0.1, RH), (cx, 0.02, RH / 2), M["wall"], **P)
    box("board", (4.6, 0.04, 1.25), (cx, RD, 1.55), M["board"], **P); box("boardf", (4.76, 0.03, 1.4), (cx, RD + 0.02, 1.55), M["frame"], **P)
    box("tray", (4.6, 0.09, 0.03), (cx, RD - 0.05, 0.9), M["metal"], **P); box("lectern", (0.9, 0.5, 1.0), (cx + 2.9, RD - 1.2, 0.5), M["desk"], bevel=0.01, **P)
    for k, ln in enumerate((1.6, 2.2, 1.1)): box(f"ch{k}", (ln, 0.004, 0.02), (cx + 1.3, RD - 0.03, 1.9 - k * 0.22), M["chalk"], **P)
    seats = []
    for r in range(rows):
        for c in range(3):
            x, y = cx - 2.6 + c * 2.6, 1.9 + r * 1.65
            box("dtop", (1.8, 0.5, 0.035), (x, y, 0.72), M["desk"], bevel=0.006, **P)
            for sx in (-0.82, 0.82): box("dleg", (0.035, 0.42, 0.7), (x + sx, y, 0.35), M["leg"], **P)
            for sx in (-0.45, 0.45):
                box("seat", (0.4, 0.38, 0.03), (x + sx, y - 0.48, 0.43), M["seat"], bevel=0.01, **P)
                box("sback", (0.4, 0.03, 0.34), (x + sx, y - 0.67, 0.68), M["seat"], bevel=0.01, **P)
                box("sleg", (0.03, 0.03, 0.43), (x + sx, y - 0.5, 0.215), M["leg"], **P)
                seats.append((r, c, sx, x + sx, y - 0.5))
    for k in range(3):
        bpy.ops.object.light_add(type="AREA", location=(cx, 2 + k * 3.2, RH - 0.05)); L = bpy.context.object
        L.data.shape = "RECTANGLE"; L.data.size = 1.4; L.data.size_y = 0.4; L.data.energy = lights; L.data.color = (1.0, 0.96, 0.9)
        if parent: L.parent = parent
        box(f"rpan{k}", (1.4, 0.4, 0.02), (cx, 2 + k * 3.2, RH - 0.012), M["panel"], **P)
    bpy.ops.object.light_add(type="AREA", location=(xl + 0.2, RD / 2, 1.8), rotation=(0, math.radians(-90), 0)); L = bpy.context.object
    L.data.shape = "RECTANGLE"; L.data.size = 1.6; L.data.size_y = RD - 1; L.data.energy = 120; L.data.color = (1.0, 0.9, 0.78)
    if parent: L.parent = parent
    return seats


def camera(sc, lens=26, fstop=3.2):
    focus = empty((0, 0, 1.45))
    bpy.ops.object.camera_add(location=(0, -2.4, 1.5)); cam = bpy.context.object; sc.camera = cam
    cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.lens = lens; cam.data.clip_start = 0.01
    cam.data.dof.use_dof = True; cam.data.dof.focus_object = focus; cam.data.dof.aperture_fstop = fstop
    c = cam.constraints.new("TRACK_TO"); c.target = focus; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    return cam, focus


def key_cam(cam, focus, f, cl, fl, lens):
    cam.location = cl; cam.keyframe_insert("location", frame=f); focus.location = fl; focus.keyframe_insert("location", frame=f)
    cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f)


def constant(obj, path="location"):
    for fc in obj.animation_data.action.fcurves:
        if fc.data_path == path:
            for k in fc.keyframe_points: k.interpolation = "CONSTANT"


def ez(k):
    k = min(1.0, max(0.0, k)); return k * k * (3 - 2 * k)


QUALITY = dict(pct=75, samples=12, world="#30405c", world_strength=0.2, exposure=-0.1)      # 場面ごとに変えられる（r15_logo.py は大きく・明るく）


def render(sc, mode, out, f1, args):
    Q = QUALITY
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*srgb(Q["world"]), 1); w.node_tree.nodes["Background"].inputs[1].default_value = Q["world_strength"]
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = Q["samples"]; sc.cycles.adaptive_threshold = 0.05; sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 5; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 3; sc.cycles.transmission_bounces = 0
    sc.cycles.sample_clamp_indirect = 6.0; sc.render.use_persistent_data = True
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = Q["exposure"]
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 720, 1280, Q["pct"]
    sc.render.image_settings.file_format = "PNG"; os.makedirs(out, exist_ok=True)
    if mode == "preview":
        sc.render.resolution_percentage = 50; sc.cycles.samples = 12
        for tt in [float(x) for x in args[1].split(",")]:
            sc.frame_set(int(round(tt * sc.render.fps))); sc.render.filepath = os.path.join(out, f"pv_{tt}.png"); bpy.ops.render.render(write_still=True)
    elif mode == "sub":                                                          # sub はじめ おわり 分け数：コマとコマの間を描く（ゆっくり見せたい所。f0140_2.png のように出る）
        a, b, n = int(args[1]), int(args[2]), int(args[3])
        for f in range(a, b):
            for k in range(1, n):
                path = os.path.join(out, f"f{f:04d}_{k}.png")
                if os.path.exists(path): continue
                sc.frame_set(f, subframe=k / n); sc.render.filepath = path; bpy.ops.render.render(write_still=True); print("コマ", f, k, flush=True)
    else:
        a, b = (int(args[1]), int(args[2])) if len(args) > 2 else (0, f1)        # render [はじめ おわり]：2本に分けて同時に描ける
        for f in range(a, b + 1):
            path = os.path.join(out, f"f{f:04d}.png")
            if os.path.exists(path): continue
            sc.frame_set(f); sc.render.filepath = path; bpy.ops.render.render(write_still=True); print("コマ", f, flush=True)
