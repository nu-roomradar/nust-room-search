"""リール10「空いてるはずの教室が使われてたこと、ある？」の 3D（Blender / Cycles）。この動画のために新しく作った場面。
  <blendervenv>/bin/python blender/r10_door.py preview busy 0.3,2.0,2.8,3.6     # 下書き
  <blendervenv>/bin/python blender/r10_door.py render busy                       # 本番 → frames10a/（0〜129コマ）
  <blendervenv>/bin/python blender/r10_door.py render free                       # 本番 → frames10b/（0〜89コマ）
busy：教室のドアへ寄る → 開ける → 中は明かりがつき、机にノートPC・ノート・飲み物、いすが引かれ、前のスクリーンが映っている（使われている）。
free：同じドアを開ける → だれもいない、片づいた教室に窓の光（空いている）。
人・大学のロゴ・実在の会社のロゴは置かない。札の教室名は演出（その教室が実際に使われていたという意味ではない）。"""
import bpy, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "fonts", "NotoSansCJKjp-Black.otf")
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
mode, kind = args[0], args[1]
BUSY = kind == "busy"
OUT = os.path.join(HERE, "..", "frames10a" if BUSY else "frames10b")
FPS = 30; F1 = 129 if BUSY else 149
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS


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


def box(name, size, loc, m, bevel=0.0, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size
    if rot: o.rotation_euler = rot
    bpy.ops.object.transform_apply(scale=True, rotation=False)
    if bevel:
        md = o.modifiers.new("bevel", "BEVEL"); md.width = bevel; md.segments = 3
    o.data.materials.append(m)
    return o


def cyl(name, r, h, loc, m):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=24, location=loc); o = bpy.context.object; o.name = name
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o


M_FLOOR = mat("floor", srgb("#8f9aa6"), rough=0.16, coat=0.6)
M_WALL = mat("wall", srgb("#d6d1c6"), rough=0.8)
M_WAIN = mat("wain", srgb("#3f5878"), rough=0.55)
M_CEIL = mat("ceil", srgb("#dddcd6"), rough=0.9)
M_DOOR = mat("door", srgb("#a06e3e"), rough=0.36, coat=0.35)
M_FRAME = mat("frame", srgb("#39424f"), rough=0.4, metal=0.6)
M_METAL = mat("metal", srgb("#d5d9de"), rough=0.25, metal=1.0)
M_PLATE = mat("plate", srgb("#ffffff"), rough=0.4, emit=srgb("#ffffff"), strength=0.08)
M_INK = mat("ink", srgb("#0b1730"), rough=0.6)
M_FROST = mat("frost", srgb("#cdd6e2"), rough=0.75, emit=srgb("#ffe2b0") if BUSY else srgb("#cfe0f5"), strength=0.9 if BUSY else 0.35)
M_DESK = mat("desk", srgb("#d9c3a0"), rough=0.4, coat=0.2); M_LEG = mat("leg", srgb("#6b7686"), rough=0.4, metal=0.7)
M_SEAT = mat("seat", srgb("#4f6fae"), rough=0.6)

# ── 廊下側（カメラは y<0。壁は y=0） ──
WW, HG = 6.0, 2.75
box("cfloor", (WW, 6, 0.1), (0, -3, -0.05), M_FLOOR); box("cceil", (WW, 6, 0.1), (0, -3, HG + 0.05), M_CEIL)
for x0, x1 in ((-WW / 2, -0.53), (0.53, WW / 2)):
    w = x1 - x0; box("wall", (w, 0.14, HG), ((x0 + x1) / 2, 0, HG / 2), M_WALL)
    box("wain", (w, 0.02, 0.95), ((x0 + x1) / 2, -0.08, 0.475), M_WAIN); box("rail", (w, 0.03, 0.04), ((x0 + x1) / 2, -0.085, 0.97), M_FRAME)
box("walltop", (1.06, 0.14, HG - 2.16), (0, 0, (HG + 2.16) / 2), M_WALL)
for sx in (-0.5, 0.5): box("fr", (0.06, 0.18, 2.16), (sx, 0, 1.08), M_FRAME, bevel=0.008)
box("frtop", (1.06, 0.18, 0.06), (0, 0, 2.13), M_FRAME, bevel=0.008)
box("plate", (0.62, 0.02, 0.3), (0, -0.085, 2.42), M_PLATE, bevel=0.006)
bpy.ops.object.text_add(location=(0, -0.1, 2.405), rotation=(math.radians(90), 0, 0)); t = bpy.context.object
t.data.body = "S402"; t.data.font = bpy.data.fonts.load(FONT); t.data.size = 0.24; t.data.align_x = "CENTER"; t.data.align_y = "CENTER"; t.data.extrude = 0.002; t.data.materials.append(M_INK)
# 掲示板と消火器の赤い箱（廊下らしさ）
box("pin", (1.1, 0.03, 0.8), (1.7, -0.09, 1.55), mat("pinb", srgb("#b58c5a"), rough=0.9), bevel=0.01)
for k, (dx, dz, w, h) in enumerate([(-0.3, 0.12, 0.28, 0.4), (0.08, 0.1, 0.28, 0.4), (0.36, -0.12, 0.2, 0.28)]):
    box(f"pp{k}", (w, 0.004, h), (1.7 + dx, -0.11, 1.55 + dz), mat(f"pap{k}", srgb(("#f4f1ea", "#e8eef7", "#f7eedc")[k]), rough=0.8))
box("sw", (0.08, 0.012, 0.12), (-0.78, -0.08, 1.25), M_PLATE, bevel=0.004)
bpy.ops.object.light_add(type="AREA", location=(0, -1.6, HG - 0.06)); L = bpy.context.object
L.data.shape = "RECTANGLE"; L.data.size = 0.5; L.data.size_y = 1.3; L.data.energy = 75; L.data.color = (1.0, 0.95, 0.88)
box("panel", (0.5, 1.3, 0.02), (0, -1.6, HG - 0.012), mat("pan", srgb("#ffffff"), emit=srgb("#fff6e6"), strength=2.5))

# ── ドア（左のちょうつがいで、部屋の中へ開く） ──
bpy.ops.object.empty_add(location=(-0.46, 0.02, 0)); hinge = bpy.context.object
parts = [box("leaf", (0.92, 0.045, 2.05), (0, 0.02, 1.035), M_DOOR, bevel=0.006),
         box("dwinf", (0.36, 0.05, 1.01), (0.2, 0.02, 1.45), M_FRAME, bevel=0.004),
         box("dwin", (0.3, 0.055, 0.95), (0.2, 0.02, 1.45), M_FROST, bevel=0.004),
         box("kick", (0.92, 0.05, 0.22), (0, 0.02, 0.13), M_METAL),
         box("hbase", (0.05, 0.06, 0.2), (0.37, -0.01, 1.0), M_METAL, bevel=0.004),
         box("hneck", (0.02, 0.07, 0.02), (0.37, -0.05, 1.02), M_METAL),
         box("hlever", (0.14, 0.02, 0.022), (0.31, -0.085, 1.02), M_METAL, bevel=0.008)]
for o in parts: o.parent = hinge; o.matrix_parent_inverse = hinge.matrix_world.inverted()
OPEN0, OPEN1 = (68, 90) if BUSY else (50, 80)
for f, a in ((0, 0), (OPEN0, 0), (OPEN0 + 5, 12), (OPEN1, 96)):
    hinge.rotation_euler = (0, 0, math.radians(a)); hinge.keyframe_insert("rotation_euler", frame=f)

# ── 教室（ドアは教室の後ろ。黒板とスクリーンは奥） ──
RW, RD, RH = 9.0, 10.5, 3.0; cx = 1.6                      # 教室のまん中の x（ドアは後ろの壁の左寄り）
box("rfloor", (RW, RD, 0.1), (cx, RD / 2 + 0.07, -0.05), mat("rfloor", srgb("#c9c2b4"), rough=0.3, coat=0.3))
box("rceil", (RW, RD, 0.1), (cx, RD / 2 + 0.07, RH + 0.05), M_CEIL)
box("rwallF", (RW, 0.1, RH), (cx, RD + 0.07, RH / 2), M_WALL)
box("rwallR", (0.1, RD, RH), (cx + RW / 2, RD / 2, RH / 2), M_WALL)
xl = cx - RW / 2
box("rwl_low", (0.1, RD, 0.9), (xl, RD / 2, 0.45), M_WALL); box("rwl_top", (0.1, RD, 0.5), (xl, RD / 2, 2.75), M_WALL)
for k in range(4): box(f"mull{k}", (0.12, 0.14, 1.7), (xl, 0.6 + k * 3.1, 1.7), M_FRAME)
box("sky", (0.05, RD, 1.7), (xl - 0.4, RD / 2, 1.7), mat("sky", srgb("#dcecff") if not BUSY else srgb("#f3d9b0"), emit=srgb("#dcecff") if not BUSY else srgb("#ffd9a0"), strength=2.4 if not BUSY else 1.2))
box("board", (4.6, 0.04, 1.25), (cx, RD, 1.55), mat("bb", srgb("#1f4a3a"), rough=0.7)); box("boardf", (4.76, 0.03, 1.4), (cx, RD + 0.02, 1.55), M_FRAME)
box("tray", (4.6, 0.09, 0.03), (cx, RD - 0.05, 0.9), M_METAL)
box("lectern", (0.9, 0.5, 1.0), (cx + 2.6, RD - 1.2, 0.5), M_DESK, bevel=0.01)
if BUSY:
    # 前のスクリーンにスライドが映っている（文字は置かず、帯と図の形だけ）
    box("screen", (2.6, 0.02, 1.5), (cx - 0.6, RD - 0.12, 1.75), mat("scr", srgb("#f4f7ff"), emit=srgb("#eaf1ff"), strength=3.2))
    for k, (dx, dz, w, h, col) in enumerate([(-0.55, 0.5, 1.2, 0.14, "#2f6bff"), (-0.35, 0.2, 1.6, 0.07, "#8a94a8"), (-0.45, 0.05, 1.4, 0.07, "#8a94a8"), (-0.6, -0.1, 1.1, 0.07, "#8a94a8"), (0.75, -0.35, 0.7, 0.45, "#ffb866")]):
        box(f"sl{k}", (w, 0.004, h), (cx - 0.6 + dx, RD - 0.135, 1.75 + dz), mat(f"slm{k}", srgb(col), emit=srgb(col), strength=2.0))
    for k, ln in enumerate((1.6, 2.2, 1.1)):                # 黒板のチョークの線
        box(f"ch{k}", (ln, 0.004, 0.02), (cx + 1.5, RD - 0.03, 1.9 - k * 0.22), mat(f"chm{k}", srgb("#e9efe6"), rough=0.9))
COLS = ["#2b2f3a", "#c7ccd6", "#3a4a6b", "#8b2f39", "#2f5d4a", "#d8b26a"]
for r in range(5):
    for c in range(3):
        x, y = cx - 2.6 + c * 2.6, 1.9 + r * 1.65
        box("dtop", (1.8, 0.5, 0.035), (x, y, 0.72), M_DESK, bevel=0.006)
        for sx in (-0.82, 0.82): box("dleg", (0.035, 0.42, 0.7), (x + sx, y, 0.35), M_LEG)
        for sx in (-0.45, 0.45):
            used = BUSY and random.random() < 0.9
            oy = (random.uniform(-0.22, -0.05) if used else 0.0); rz = math.radians(random.uniform(-16, 16)) if used else 0
            sxj = sx + (random.uniform(-0.05, 0.05) if used else 0)
            st = box("seat", (0.4, 0.38, 0.03), (x + sxj, y - 0.48 + oy, 0.43), M_SEAT, bevel=0.01, rot=(0, 0, rz))
            box("sback", (0.4, 0.03, 0.34), (x + sxj + 0.19 * math.sin(rz), y - 0.67 + oy - 0.0, 0.68), M_SEAT, bevel=0.01, rot=(0, 0, rz))
            box("sleg", (0.03, 0.03, 0.43), (x + sxj, y - 0.5 + oy, 0.215), M_LEG)
            if not used: continue
            pick = random.random()
            if pick < 0.55:                                  # ノートPC（画面が光る。ロゴなし）
                a = math.radians(random.uniform(-8, 8))
                box("lapb", (0.32, 0.22, 0.014), (x + sxj, y - 0.05, 0.745), mat("lap", srgb("#aeb4bd"), rough=0.35, metal=0.8), bevel=0.004, rot=(0, 0, a))
                box("laps", (0.32, 0.012, 0.21), (x + sxj - 0.0, y + 0.075, 0.845), mat("lapsc", srgb("#dfe9ff"), emit=srgb(random.choice(["#cfe0ff", "#e8f0ff", "#d9f0e6"])), strength=2.2), bevel=0.003, rot=(math.radians(-14), 0, a))
            else:                                             # ノートとペン
                box("note", (0.21, 0.29, 0.012), (x + sxj, y - 0.05, 0.744), mat("nt", srgb("#f6f3ea"), rough=0.8), rot=(0, 0, math.radians(random.uniform(-20, 20))))
                box("pen", (0.012, 0.14, 0.012), (x + sxj + 0.16, y - 0.05, 0.745), mat("pn", srgb(random.choice(["#2f6bff", "#e5484d", "#1f2937"]))), rot=(0, 0, math.radians(random.uniform(-40, 40))))
            if random.random() < 0.55: cyl("bottle", 0.033, 0.2, (x + sxj + random.choice([-0.2, 0.2]), y + 0.1, 0.84), mat("bt", srgb(random.choice(["#7fc4e8", "#e9eef2", "#f0b35a", "#6fbf8a"])), rough=0.25, coat=0.5))
            if random.random() < 0.75:                        # 足もとのかばん
                box("bag", (0.3, 0.16, 0.36), (x + sxj + random.uniform(-0.1, 0.1), y - 0.25, 0.18), mat("bg", srgb(random.choice(COLS)), rough=0.7), bevel=0.04, rot=(0, 0, math.radians(random.uniform(-30, 30))))
            if random.random() < 0.6:                         # いすの背の上着
                box("coat", (0.44, 0.07, 0.3), (x + sxj + 0.19 * math.sin(rz), y - 0.69 + oy, 0.74), mat("ct", srgb(random.choice(COLS)), rough=0.85), bevel=0.03, rot=(0, 0, rz))
# ── 人（デフォルメ。顔は描かない：頭・髪・胴だけ）。使われている教室にだけ置いて動かす ──
def ball(name, scale, loc, m, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=1.0, location=loc); o = bpy.context.object
    o.name = name; o.scale = scale; o.data.materials.append(m); bpy.ops.object.shade_smooth()
    if parent: o.parent = parent
    return o
def person(i, x, y, seat_z, rnd, standing=False):
    # かわいい寄りのデフォルメ：頭を大きく（2頭身くらい）、体は丸く、色はやわらかく。顔は点の目とほっぺだけ
    cloth = mat(f"cl{i}", srgb(rnd.choice(["#ffb3a7", "#a9d4ff", "#b9e6c9", "#ffe08a", "#d6c2ff", "#ffc9de", "#9fdcd6", "#ffd1a6"])), rough=0.9)
    skin = mat(f"sk{i}", srgb(rnd.choice(["#ffe1c8", "#fbd6b8", "#ffe8d6"])), rough=0.7)
    hair = mat(f"hr{i}", srgb(rnd.choice(["#3a2c26", "#4a3428", "#2b2630", "#6b4a35", "#8a5a3c"])), rough=0.6)
    eye = mat(f"ey{i}", srgb("#2a2330"), rough=0.3); cheek = mat(f"ck{i}", srgb("#ff9fa8"), rough=0.9)
    bpy.ops.object.empty_add(location=(x, y, seat_z)); root = bpy.context.object
    th = 0.30 if standing else 0.21
    if standing: ball(f"leg{i}", (0.16, 0.14, 0.36), (0, 0, -0.34), mat(f"lg{i}", srgb("#5b6b8c"), rough=0.8), root)
    ball(f"torso{i}", (0.2, 0.17, th), (0, 0, th - 0.05), cloth, root)
    bpy.ops.object.empty_add(location=(0, 0, th * 2 + 0.1)); head = bpy.context.object; head.parent = root
    R = 0.2
    ball(f"head{i}", (R, R * 0.96, R * 0.92), (0, 0, 0), skin, head)
    ball(f"hair{i}", (R * 1.05, R * 1.0, R * 0.95), (0, -0.035, 0.035), hair, head)
    style = rnd.random()
    if style < 0.3:                                          # おだんご
        ball(f"bun{i}", (0.075, 0.075, 0.075), (0, -0.05, R + 0.05), hair, head)
    elif style < 0.55:                                       # ふたつ結び
        for sx in (-1, 1): ball(f"tw{i}{sx}", (0.065, 0.065, 0.085), (sx * (R + 0.02), -0.06, -0.06), hair, head)
    elif style < 0.75:                                       # ぴょんと立った毛
        ball(f"ah{i}", (0.022, 0.022, 0.07), (0.02, 0.0, R + 0.06), hair, head)
    for sx in (-1, 1):                                       # 点の目とほっぺ（前＝+y 側）
        ball(f"eye{i}{sx}", (0.022, 0.012, 0.03), (sx * 0.075, R * 0.93, -0.015), eye, head)
        ball(f"chk{i}{sx}", (0.035, 0.01, 0.022), (sx * 0.115, R * 0.86, -0.065), cheek, head)
    return root, head
if BUSY:
    prnd = random.Random(42); people = []
    for r in range(5):
        for c in range(3):
            for sx in (-0.45, 0.45):
                if prnd.random() < 0.55:
                    x, y = cx - 2.6 + c * 2.6 + sx, 1.9 + r * 1.65 - 0.5
                    people.append((r, *person(len(people), x, y, 0.445, prnd)))
    for i, (r, root, head) in enumerate(people):
        ph = prnd.uniform(0, 6.28); base = prnd.uniform(-0.25, 0.25); down = prnd.uniform(0.05, 0.35)
        px, py = root.location.x, root.location.y
        turn = (r <= 3 and prnd.random() < 0.7); t0 = 86 + prnd.randint(0, 14) + r * 3
        ang = max(-2.2, min(2.2, math.atan2(px - 0.1, -py)))        # ドアのほうを向く角度
        for f in range(0, F1 + 1, 6):                               # ふだん：書く・聞くの小さなゆれ
            head.rotation_euler = (down + 0.06 * math.sin(f * 0.11 + ph), 0, base + 0.10 * math.sin(f * 0.07 + ph * 1.7))
            root.rotation_euler = (0.05 * math.sin(f * 0.05 + ph), 0, 0.04 * math.sin(f * 0.06 + ph))
            if turn and f >= t0:                                    # ドアが開いたら振り向く
                k = min(1.0, (f - t0) / 12.0); k = k * k * (3 - 2 * k)
                head.rotation_euler = (down * (1 - k), 0, base * (1 - k) + ang * 0.72 * k)
                root.rotation_euler = (0, 0, ang * 0.28 * k)
            head.keyframe_insert("rotation_euler", frame=f); root.keyframe_insert("rotation_euler", frame=f)
    # 前で話している人（立っている。スクリーンのほうを指して、少し歩く）
    root, head = person(99, cx + 1.3, RD - 1.3, 0.7, prnd, standing=True)
    arm = ball("arm99", (0.055, 0.055, 0.2), (0, 0, 0.2), root.children[1].data.materials[0])
    bpy.ops.object.empty_add(location=(-0.2, 0, 0.5)); sh = bpy.context.object; sh.parent = root; arm.parent = sh
    for f in range(0, F1 + 1, 6):
        root.location = (cx + 1.3 + 0.25 * math.sin(f * 0.035), RD - 1.3, 0.7); root.keyframe_insert("location", frame=f)
        k = min(1.0, max(0.0, (f - 100) / 12.0))
        root.rotation_euler = (0, 0, math.radians(200) * (1 - k) + math.radians(165) * k + 0.1 * math.sin(f * 0.05)); root.keyframe_insert("rotation_euler", frame=f)
        sh.rotation_euler = (0, math.radians(-95 - 18 * math.sin(f * 0.16)) * (1 - 0.8 * k), 0); sh.keyframe_insert("rotation_euler", frame=f)
        head.rotation_euler = (0, 0, 0.25 * math.sin(f * 0.06) * (1 - k)); head.keyframe_insert("rotation_euler", frame=f)
for k in range(3):
    bpy.ops.object.light_add(type="AREA", location=(cx, 2 + k * 3.2, RH - 0.05)); L = bpy.context.object
    L.data.shape = "RECTANGLE"; L.data.size = 1.4; L.data.size_y = 0.4; L.data.energy = (70 if BUSY else 18); L.data.color = (1.0, 0.96, 0.9)
    box(f"rpan{k}", (1.4, 0.4, 0.02), (cx, 2 + k * 3.2, RH - 0.012), mat(f"rp{k}", srgb("#ffffff"), emit=srgb("#fff6e6"), strength=(2.5 if BUSY else 0.25)))
bpy.ops.object.light_add(type="AREA", location=(xl + 0.2, RD / 2, 1.8), rotation=(0, math.radians(-90), 0)); L = bpy.context.object
L.data.shape = "RECTANGLE"; L.data.size = 1.6; L.data.size_y = RD - 1; L.data.energy = (120 if BUSY else 330); L.data.color = ((1.0, 0.9, 0.78) if BUSY else (0.92, 0.96, 1.0))

# ── カメラ ──
bpy.ops.object.empty_add(location=(0, 0, 1.45)); focus = bpy.context.object
bpy.ops.object.camera_add(location=(0, -2.4, 1.5)); cam = bpy.context.object; sc.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.lens = 26
cam.data.dof.use_dof = True; cam.data.dof.focus_object = focus; cam.data.dof.aperture_fstop = 3.2
c = cam.constraints.new("TRACK_TO"); c.target = focus; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
if BUSY:   # 廊下を歩いてドアへ（少し斜めから）→ 開いたところで止まる → 中へ目が行く
    KEYS = [(0, (0.9, -3.3, 1.52), (0.0, 0, 1.5), 24), (66, (0.12, -1.25, 1.5), (0.05, 0, 1.4), 26),
            (92, (0.12, -0.55, 1.5), (0.9, 4.0, 1.15), 20), (129, (0.16, -0.32, 1.5), (1.1, 5.0, 1.1), 20)]
else:      # 閉まったドアへゆっくり寄る（間をとる）→ 開ける → 中へゆっくり入る（2026-12-07 運営「入るまでの余韻が短い」で 3秒→5秒）
    KEYS = [(0, (0.45, -2.5, 1.5), (0.02, 0, 1.45), 26), (50, (0.1, -1.25, 1.5), (0.05, 0, 1.4), 26), (82, (0.12, -0.6, 1.5), (0.9, 4.0, 1.15), 21), (149, (0.3, 0.45, 1.5), (1.4, 6.5, 1.15), 21)]
for f, cl, fl, lens in KEYS:
    cam.location = cl; cam.keyframe_insert("location", frame=f); focus.location = fl; focus.keyframe_insert("location", frame=f)
    cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f)

w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (*srgb("#30405c"), 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.2
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
sc.cycles.samples = 16; sc.cycles.adaptive_threshold = 0.05; sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 5; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 3; sc.cycles.transmission_bounces = 0
sc.cycles.sample_clamp_indirect = 6.0; sc.render.use_persistent_data = True
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = -0.1
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 720, 1280, 75
sc.render.image_settings.file_format = "PNG"; os.makedirs(OUT, exist_ok=True)
if mode == "preview":
    sc.render.resolution_percentage = 50; sc.cycles.samples = 12
    for tt in [float(x) for x in args[2].split(",")]:
        sc.frame_set(int(round(tt * FPS))); sc.render.filepath = os.path.join(OUT, f"pv_{tt}.png"); bpy.ops.render.render(write_still=True)
else:
    for f in range(0, F1 + 1):
        path = os.path.join(OUT, f"f{f:04d}.png")
        if os.path.exists(path): continue
        sc.frame_set(f); sc.render.filepath = path; bpy.ops.render.render(write_still=True); print("コマ", f, flush=True)
