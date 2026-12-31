"""2026年のふりかえり（カルーセル5枚、2026-12-31 運営「リール動画じゃない投稿として今年の振り返り用のもの」）の 3D。
  <blendervenv>/bin/python blender/r30_year.py <出力フォルダ> [枚（0〜4、カンマ区切り）] [倍率%] [サンプル数]   → s0.png〜s4.png（背景は透明。左右に 20px の余り）
横につながる1枚の長い絵を、5枚に分けて描く。左から右へ、1月 → 5・6月 → 10月 → 11・12月 → 年末。子ども3人と今年の干支のうまが歩いて、さいごに来年のひつじへバトンを渡す。
空と文字は ../../ai-real/year2026.html で重ねる。窓のあかりは出さない（正式な再開まで取っておく）。
座標：u＝左から右（1枚が 4、全部で 20）。世界の x は -u。カメラは +y の側から、少し見下ろす平行投影。"""
import bpy, math, os, sys, random
from mathutils import noise as mn, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
from story_lib import *
args = sys.argv[1:]; OUT = args[0]; WHICH = [int(x) for x in (args[1] if len(args) > 1 else "0,1,2,3,4").split(",")]; PCT = int(args[2]) if len(args) > 2 else 100; SMP = int(args[3]) if len(args) > 3 else 48
os.makedirs(OUT, exist_ok=True); Rd = math.radians; sc, M = init(24); R = random.Random(5); ROUND = os.path.join(HERE, "..", "fonts", "MPLUSRounded1c-Black.ttf")
# ── 部品を速く置く：ops を使わず、球と箱の形を使い回す（ops は物が増えるほど遅くなる） ──
bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=1.0, location=(0, 0, -90)); _b = bpy.context.object; bpy.ops.object.shade_smooth(); BALL = _b.data; bpy.data.objects.remove(_b); BC = {}
def _link(name, data, loc, parent):
    o = bpy.data.objects.new(name, data); bpy.context.collection.objects.link(o); o.location = loc
    if parent: o.parent = parent
    return o
def ball(name, scale, loc, m, parent=None):
    if m.name not in BC: me = BALL.copy(); me.materials.append(m); BC[m.name] = me
    o = _link(name, BC[m.name], loc, parent); o.scale = scale; return o
def empty(loc=(0, 0, 0), parent=None): return _link("e", None, loc, parent)
def box(name, size, loc, m, bevel=0.0, rot=None, parent=None):
    x, y, z = (v / 2 for v in size); vs = [(sx * x, sy * y, sz * z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]; me = bpy.data.meshes.new(name); me.from_pydata(vs, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); me.materials.append(m); o = _link(name, me, loc, parent)
    if rot: o.rotation_euler = rot
    if bevel: md = o.modifiers.new("bevel", "BEVEL"); md.width = bevel; md.segments = 3
    return o
import story_lib
for _m in (chibi_lib, story_lib): _m.ball, _m.box, _m.empty = ball, box, empty
def lerp(a, b, k): return a + (b - a) * k
def mixc(c1, c2, k): a, b = srgb(c1), srgb(c2); return tuple(lerp(p, q, k) for p, q in zip(a, b))
def ramp_at(stops, u):
    for (u0, c0), (u1, c1) in zip(stops, stops[1:]):
        if u <= u1: return mixc(c0, c1, min(1, max(0, (u - u0) / (u1 - u0))))
    return srgb(stops[-1][1])
# ── 地面：季節で色が変わる、なだらかな丘 ──
GC = [(-1, "#f4f7fc"), (2.4, "#f0f5f6"), (4.2, "#cfe6b0"), (6.5, "#9fd08a"), (8.2, "#a9cf74"), (9.7, "#e6bd6a"), (11.4, "#dca45c"), (12.0, "#e6cfae"), (12.9, "#f2f5fb"), (21, "#f4f3fa")]
def hill(u, y):
    b = max(0.0, -y - 1.15); return b * (.16 + .20 * (mn.noise(Vector((u * .42, y * .3, 3))) + .35)) + .035 * mn.noise(Vector((u * 1.1, y * 1.1, 1)))
def pathy(u): return .55 + .34 * math.sin(u * .93 + .5)
nu, ny = 660, 200; V = []; C = []; F = []
for j in range(ny + 1):
    y = -4.6 + 12.4 * j / ny
    for i in range(nu + 1):
        u = -1.2 + 22.4 * i / nu; w = .15 * mn.noise(Vector((u * 2, y * 2, 7))); c = ramp_at(GC, u + w * 2.2); d = abs(y - pathy(u)); k = min(1, max(0, (.36 + .03 * mn.noise(Vector((u * 4, y * 4, 2))) - d) / .05)); snowy = u < 3.0 or u > 12.4
        pc = srgb("#d9d6e2") if snowy else srgb("#f3e3c4"); c = tuple(lerp(a, b, k * .92) for a, b in zip(c, pc)); f = min(1, max(0, (-y - 1.0) / 3.4)) * .35; c = tuple(lerp(a, b, f) for a, b in zip(c, srgb("#dfe6f5")))
        V.append((-u, y, hill(u, y) - .035 * k)); C.append((*c, 1))
for j in range(ny):
    for i in range(nu): a = j * (nu + 1) + i; F.append((a + 1, a, a + nu + 1, a + nu + 2))
me = bpy.data.meshes.new("gnd"); me.from_pydata(V, [], F); me.polygons.foreach_set("use_smooth", [True] * len(F)); at = me.color_attributes.new("c", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", [x for c in C for x in c]); o = bpy.data.objects.new("gnd", me); bpy.context.collection.objects.link(o)
gm = mat("gnd", (1, 1, 1), rough=.95); vc = gm.node_tree.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "c"; gm.node_tree.links.new(vc.outputs[0], gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"]); me.materials.append(gm)
def at_(u, y, dz=0): return (-u, y, hill(u, y) + dz)
# ── 小物の部品 ──
def cyl(r, h, loc, m, par=None, rot=(0, 0, 0), v=24): bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=v, location=loc, rotation=rot); o = bpy.context.object; o.data.materials.append(m); o.parent = par; bpy.ops.object.shade_smooth_by_angle(angle=.6); return o
def cone(r1, r2, h, loc, m, par=None): bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=h, vertices=40, location=loc); o = bpy.context.object; o.data.materials.append(m); o.parent = par; bpy.ops.object.shade_smooth_by_angle(angle=.6); return o
trunk = mat("trunk", srgb("#8a644a"), rough=.8); snow = mat("snow", srgb("#fbfbff"), rough=.95); red = mat("kred", srgb("#e0392f"), rough=.5); gold = mat("gold", srgb("#f1c453"), rough=.3, metal=.7); wood = mat("wood", srgb("#c99a63"), rough=.55, coat=.2); whitem = mat("wh", srgb("#ffffff"), rough=.45)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1, location=(0, 0, -90)); _o = bpy.context.object
for v in _o.data.vertices: v.co *= 1 + .13 * mn.noise(v.co * 3.1) + .05 * mn.noise(v.co * 8)
bpy.ops.object.shade_smooth(); LEAF = _o.data; bpy.data.objects.remove(_o)
def leafball(col, x, y, z, r, par):
    me = bpy.data.meshes.get("leaf" + col)
    if not me: me = LEAF.copy(); me.name = "leaf" + col; m = mat("leafm" + col, srgb(col), rough=.95); me.materials.append(m)
    o = bpy.data.objects.new("leaf", me); bpy.context.collection.objects.link(o); o.location = (x, y, z); o.scale = (r, r, r * .92); o.rotation_euler = (R.uniform(0, 6), R.uniform(0, 6), R.uniform(0, 6)); o.parent = par; return o
def tree(u, y, s, cols, n=15):
    h = empty(at_(u, y, -.03)); h.scale = (s,) * 3; cyl(.075, .9, (0, 0, .45), trunk, h)
    for sg in (-1, 1): cyl(.04, .5, (sg * .15, 0, .88), trunk, h, rot=(0, sg * .7, 0))
    for k in range(n): a = k * 2.4; q = .46 * math.sqrt(k / n); leafball(R.choice(cols), q * math.cos(a), q * math.sin(a) * .8, 1.28 + .42 * (1 - (q / .46) ** 2) * R.uniform(.4, 1) - .10 * R.random(), R.uniform(.24, .34), h)
    return h
def bush(u, y, s, col):
    h = empty(at_(u, y)); h.scale = (s,) * 3
    for k in range(5): leafball(col, (k - 2) * .16, R.uniform(-.08, .08), .12 + .06 * (2 - abs(k - 2)), R.uniform(.15, .2), h)
def text3d(s, size, loc, m, depth=.10, rz=0, bevel=.018):
    cu = bpy.data.curves.new("tx", "FONT"); cu.body = s; cu.font = bpy.data.fonts.load(ROUND, check_existing=True); cu.size = size; cu.extrude = depth; cu.bevel_depth = bevel; cu.bevel_resolution = 4; cu.align_x = "CENTER"
    o = bpy.data.objects.new("tx", cu); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = (Rd(90), 0, Rd(180 + rz)); cu.materials.append(m); return o
def snowcap(r, loc, par, sq=.35): o = ball("sc", (r, r, r * sq), loc, snow, par); return o
# ── みんな（青・緑・ピンクの3人。1年じゅう同じ子）。rz：0＝こちら向き、+90＝右へ歩く ──
FS = .80                                                                        # 人とうまの大きさ（数字と校舎が見えるように少し小さく）
KID = {"b": (44, "#8ec5ff", "#f1a93a"), "g": (49, "#9fe0b4", "#e0392f"), "p": (61, "#ffc0a8", "#e0392f")}; NK = [0]
def kid(who, u, y, s=1.0, rz=35, walk=0.0, a0=None, a1=None, scarf=False, tilt=0, dz=0):
    i = NK[0]; NK[0] += 1; seed, col, sc_col = KID[who]; h = empty(at_(u, y, dz)); h.scale = (s * FS,) * 3; h.rotation_euler = (0, 0, Rd(rz)); st = stand(i, seed, M, parent=h); tint(f"cl{i}", col); tint(f"hr{i}", {"b": "#7a4a33", "g": "#4a3428", "p": "#8a4a30"}[who])
    for n, lp in enumerate(st["legs"]): lp.rotation_euler = (Rd(28 * walk * (1 if n else -1)), 0, 0)
    A0, A1 = st["arms"]; A0.rotation_euler = a0 or (Rd(34 * walk), Rd(12), 0); A1.rotation_euler = a1 or (Rd(-34 * walk), Rd(-12), 0); st["head"].rotation_euler = (0, Rd(tilt), 0)
    if scarf:
        m = mat(f"scarf{i}", srgb(sc_col), rough=.95); bpy.ops.mesh.primitive_torus_add(major_radius=.115, minor_radius=.048, location=(0, 0, .555), major_segments=40, minor_segments=14); o = bpy.context.object; o.scale = (1.12, 1.0, .85); o.data.materials.append(m); o.parent = st["root"]; bpy.ops.object.shade_smooth()
        box("sct", (.075, .03, .2), (.075, .165, .43), m, bevel=.012, rot=(Rd(-8), Rd(8), 0), parent=st["root"])
    st["h"] = h; return st
UP = lambda s, d=150, f=0: (Rd(f), Rd(s * d), 0)                                  # うでを上げる（s：+1＝画面の右のうで a0、-1＝左 a1）
dark = mat("sdark", srgb("#4a3f4c"), rough=.6); horn = mat("horn", srgb("#e3c08c"), rough=.55); white = mat("sw", srgb("#ffffff"), rough=.3); black = mat("sk_", srgb("#17131a"), rough=.15); wool = mat("wool", srgb("#fffaf0"), rough=1.0, emit=srgb("#ffe3d2"), strength=.05)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1, location=(0, 0, -90)); wo = bpy.context.object
for v in wo.data.vertices: v.co *= 1 + .10 * mn.noise(v.co * 2.6)
bpy.ops.object.shade_smooth(); wo.data.materials.append(wool); WM = wo.data; bpy.data.objects.remove(wo)
def wp(x, y, z, r, par): o = bpy.data.objects.new("wp", WM); bpy.context.collection.objects.link(o); o.location = (x, y, z); o.scale = (r,) * 3; o.rotation_euler = (R.uniform(0, 6), R.uniform(0, 6), 0); o.parent = par
def face(hd, ex, ey, ez_, r=1.0, cheek=True):
    for sx_ in (-1, 1):
        ball("ew", (.036 * r, .02, .042 * r), (sx_ * ex, ey, ez_), white, hd); ball("ek", (.023 * r, .012, .029 * r), (sx_ * (ex - .002), ey + .016, ez_ - .002), black, hd); ball("eh", (.007, .005, .008), (sx_ * (ex - .008), ey + .027, ez_ + .010), white, hd)
def sheep(u, y, s, rz=0, hx=0, hz=0):
    h = empty(at_(u, y)); h.scale = (s * FS * 1.06,) * 3; h.rotation_euler = (0, 0, Rd(rz)); b = empty((0, 0, 0), h); ball("bd", (.27, .33, .25), (0, 0, .47), wool, b)
    for k in range(110): z = 1 - 2 * (k + .5) / 110; q = math.sqrt(1 - z * z); a = k * 2.39996; wp(.27 * q * math.cos(a), .34 * q * math.sin(a), .47 + .25 * z, R.uniform(.075, .105), b)
    hd = empty((0, .31, .62), b); hd.rotation_euler = (Rd(hx), 0, Rd(hz)); ball("hf", (.125, .15, .14), (0, .06, 0), dark, hd); ball("hn", (.085, .05, .06), (0, .175, -.045), mat("snose", srgb("#6b5a66"), rough=.6), hd)
    for k in range(16): a = k * 2.4; q = .10 * math.sqrt(k / 16); wp(q * math.cos(a) * 1.1, .02 + q * math.sin(a) * .7, .125 - .25 * q, R.uniform(.05, .07), hd)
    face(hd, .062, .182, .03)
    for sx_ in (-1, 1):
        ball("ec", (.026, .012, .018), (sx_ * .092, .165, -.028), M["cheek"], hd); ear = ball("er", (.085, .03, .042), (sx_ * .175, .02, .02), dark, hd); ear.rotation_euler = (0, sx_ * .45, 0)
        for k in range(9): a = k * .62; q = .085 - k * .0055; ball("hr", (.034 - k * .0022,) * 3, (sx_ * (.135 + k * .006), -.01 - q * math.sin(a) + .02, .085 + q * math.cos(a) - .03), horn, hd)
        for yy in (-.16, .16): cyl(.045, .28, (sx_ * .13, yy, .13), dark, b)
    wp(0, -.36, .5, .075, b); return dict(h=h, b=b, hd=hd)
hm = mat("horse", srgb("#c98a55"), rough=.75); hm2 = mat("horse2", srgb("#f3dcc0"), rough=.8); mane = mat("mane", srgb("#5b3a2a"), rough=.9); hoof = mat("hoof", srgb("#4b3a36"), rough=.6)
def horse(u, y, s, rz=60, walk=0.0, hx=0, hz=0, baton=False):
    """今年の干支のうま。丸い体・太い足・たてがみ。頭は +y"""
    h = empty(at_(u, y)); h.scale = (s * FS * 1.06,) * 3; h.rotation_euler = (0, 0, Rd(rz)); b = empty((0, 0, 0), h); ball("hb", (.235, .37, .235), (0, 0, .60), hm, b); ball("hbb", (.19, .30, .12), (0, .02, .47), hm2, b)
    for n, (sx_, yy) in enumerate(((-1, -.22), (1, -.22), (-1, .22), (1, .22))): lp = empty((sx_ * .125, yy, .48), b); lp.rotation_euler = (Rd(24 * walk * (1 if n in (0, 3) else -1)), 0, 0); cyl(.068, .38, (0, 0, -.19), hm, lp); cyl(.075, .11, (0, 0, -.42), hoof, lp)
    nk = ball("nk", (.13, .15, .30), (0, .33, .84), hm, b); nk.rotation_euler = (Rd(-28), 0, 0)
    hd = empty((0, .46, 1.10), b); hd.rotation_euler = (Rd(hx), 0, Rd(hz)); ball("hh", (.155, .17, .165), (0, 0, .02), hm, hd); ball("hz", (.115, .15, .105), (0, .16, -.055), hm2, hd)
    for sx_ in (-1, 1):
        ball("ns", (.014, .008, .018), (sx_ * .045, .300, -.030), hoof, hd); ball("ec", (.032, .014, .022), (sx_ * .118, .115, -.012), M["cheek"], hd); e = ball("er", (.042, .025, .085), (sx_ * .088, -.03, .19), hm, hd); e.rotation_euler = (Rd(-10), sx_ * .28, 0); e = ball("er2", (.024, .012, .055), (sx_ * .088, -.012, .19), M["cheek"], hd); e.rotation_euler = (Rd(-10), sx_ * .28, 0)
    face(hd, .085, .128, .055, 1.05)
    for k in range(5): ball("mn", (.055, .06, .06), ((k % 2 - .5) * .05, .03 - k * .035, .17 - .008 * k * k + .02), mane, hd)
    for k in range(8): t = k / 7; ball("mn", (.055, .075, .085), (0, .36 - .30 * t - .02, 1.12 - .40 * t), mane, b)
    for k in range(6): ball("tl", (.062 - .004 * k, .065, .085), (0, -.38 - .045 * k + .004 * k * k, .68 - .075 * k), mane, b)
    if baton: BT = cyl(.042, .50, (0, .27, -.115), red, hd, rot=(0, Rd(90), 0)); [cyl(.045, .05, (dx, .27, -.115), gold, hd, rot=(0, Rd(90), 0)) for dx in (-.21, .21)]
    return dict(h=h, b=b, hd=hd)
def phone(par, loc, rot): box("ph", (.085, .014, .155), loc, mat("phb", srgb("#20242e"), rough=.3), bevel=.008, rot=rot, parent=par)
def rot2(p, d): a = Rd(d); return (p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a))
fy = mat("fy", srgb("#ffc93c"), rough=.7); fb = mat("fb", srgb("#7a4a2a"), rough=.9); fg = mat("fg", srgb("#5da353"), rough=.8)
# ── 足あと（道にそって1年ぶん）と、手前の草花 ──
for k in range(150):
    u = .2 + k * .115; y = pathy(u) + (.075 if k % 2 else -.075) + .10; c = "#b9b7cc" if (u < 3 or u > 12.4) else "#d9bf95"; m = bpy.data.materials.get("ft" + c) or mat("ft" + c, srgb(c), rough=1.0); o = ball("ft", (.052, .030, .006), (-u, y, hill(u, y) - .031), m); o.rotation_euler = (0, 0, .1 * (1 if k % 2 else -1))
stem = mat("stem", srgb("#6fb35a"), rough=.9)
def tuft(u, y, s, col=None):
    h = empty(at_(u, y)); h.scale = (s,) * 3
    for k in range(6): a = k * 1.05; o = ball("tf", (.018, .010, .10), (.05 * math.cos(a), .05 * math.sin(a), .08), stem, h); o.rotation_euler = (-.45 * math.sin(a), .45 * math.cos(a), 0)
    if col:
        m = bpy.data.materials.get("fl" + col) or mat("fl" + col, srgb(col), rough=.8); [ball("fp", (.032, .014, .032), (.045 * math.cos(q * 1.2566), .09, .23 + .045 * math.sin(q * 1.2566)), m, h) for q in range(5)]; ball("fc", (.022, .018, .022), (0, .098, .23), fy, h)
for k in range(40): u = R.uniform(4.1, 8.9); y = R.choice((R.uniform(1.45, 2.5), R.uniform(-1.3, -.2))); tuft(u, y, R.uniform(.8, 1.35), R.choice((None, "#ffffff", "#ff9db0", "#ffd84d", "#b9a2ff")))
# ════ 1枚目（u 0〜4）：大きな 2026 と、机でつくりはじめた子 ════
num = mat("num", srgb("#ff6f61"), rough=.35, coat=.4)
for k, (ch, c) in enumerate(zip("2026", ("#f0503f", "#f59a1c", "#2f97e0", "#3fae66"))):
    m = mat("num" + str(k), srgb(c), rough=.35, coat=.5); u = .56 + k * .97; text3d(ch, 1.86, (-u, -1.0, hill(u, -1.0) - .02), m, rz=(-4, 3, -3, 4)[k])
d = empty(at_(1.14, .80)); d.rotation_euler = (0, 0, Rd(24)); d.scale = (FS,) * 3
box("dt", (1.0, .5, .05), (0, 0, .47), wood, bevel=.012, parent=d); [box("dl", (.05, .05, .46), (sx * .44, sy * .19, .23), wood, bevel=.008, parent=d) for sx in (-1, 1) for sy in (-1, 1)]
lap = mat("lap", srgb("#d4d9e2"), rough=.3, metal=.5); box("lb", (.40, .27, .018), (.02, -.02, .504), lap, bevel=.006, parent=d); box("ls", (.40, .016, .27), (.02, .135, .635), lap, bevel=.006, rot=(Rd(-14), 0, 0), parent=d)
mug = mat("mug", srgb("#ff8f7d"), rough=.35, coat=.3); cyl(.05, .10, (-.36, .08, .545), mug, d)
[box("pp", (.17, .22, .006), (.34 + .03 * k, -.02 - .02 * k, .498 + .007 * k), whitem, rot=(0, 0, Rd(8 + 9 * k)), parent=d) for k in range(3)]
p = rot2((0, -.32), 24); kid("b", 1.14 - p[0], .80 + p[1], rz=24, a0=(Rd(62), Rd(10), 0), a1=(Rd(62), Rd(-10), 0), scarf=True, tilt=4)
kid("p", 2.02, .70, rz=58, walk=1.0, scarf=True, a1=(Rd(110), Rd(-14), 0), tilt=-4); horse(3.02, .85, .88, rz=66, walk=1.0, hz=-26)
[bush(u, y, s, "#dfe9e6") for u, y, s in ((.25, -1.5, 1.2), (3.85, -1.3, 1.0))]
# ════ 2枚目（u 4〜8）：桜・ロゴの看板・若葉 ════
SK, WK = ["#ffc1d4", "#ffb0c8", "#ffd3e0"], ["#7cc56a", "#93d178", "#6ab65f"]
tree(4.55, -.95, 1.12, SK, 17); tree(5.45, -1.75, .85, SK, 13); tree(7.55, -1.1, 1.12, WK, 17); tree(8.35, -1.8, .85, WK, 13)
sg = empty(at_(6.35, -.35)); sg.rotation_euler = (0, 0, Rd(-6)); [cyl(.045, 1.0, (sx * .52, 0, .5), wood, sg) for sx in (-1, 1)]; box("sb", (1.36, .07, .92), (0, .02, 1.12), wood, bevel=.03, parent=sg); box("sw", (1.24, .02, .80), (0, .066, 1.12), whitem, bevel=.012, parent=sg)
lm = bpy.data.materials.new("logo"); lm.use_nodes = True; nt = lm.node_tree; P = nt.nodes["Principled BSDF"]; tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(os.path.join(HERE, "..", "assets", "logo.png")); nt.links.new(tx.outputs[0], P.inputs["Base Color"]); nt.links.new(tx.outputs[1], P.inputs["Alpha"]); P.inputs["Roughness"].default_value = .5
iw, ih = tx.image.size; LW = 1.02; LH = LW * ih / iw
if LH > .66: LW *= .66 / LH; LH = .66
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, .082, 1.12), rotation=(Rd(90), 0, Rd(180))); o = bpy.context.object; o.scale = (LW, LH, 1); o.data.materials.append(lm); o.parent = sg
kid("g", 5.42, .30, rz=-38, a0=UP(1, 140), a1=UP(-1, 30), tilt=5); kid("p", 7.28, .42, rz=30, a0=UP(1, 25), a1=UP(-1, 145), tilt=-6); kid("b", 4.55, .85, rz=62, walk=1.0); horse(6.35, 1.0, .80, rz=74, walk=1.0, hz=-34)
for k in range(150):                                                              # 花びら（地面と空中）
    u = R.gauss(4.9, .75); up = R.random() < .35; y = R.uniform(-1.6, -.5) if up else R.uniform(-1.6, 2.6); z = hill(u, y) + (R.uniform(.3, 1.75) if up else .012); o = ball("pt", (.034, .024, .006), (-u, y, z), bpy.data.materials["leafm" + R.choice(SK)]); o.rotation_euler = (R.uniform(-1, 1) if up else 0, R.uniform(-1, 1) if up else 0, R.uniform(0, 6))
def sunflower(u, y, s):
    h = empty(at_(u, y)); h.scale = (s,) * 3; h.rotation_euler = (0, 0, Rd(R.uniform(-15, 15))); cyl(.022, .8, (0, 0, .4), fg, h); f = empty((0, .03, .86), h); f.rotation_euler = (Rd(-8), 0, 0); ball("fc", (.10, .035, .10), (0, .03, 0), fb, f)
    for k in range(14): a = k * 6.2832 / 14; o = ball("fp", (.075, .012, .032), (.15 * math.cos(a), .01, .15 * math.sin(a)), fy, f); o.rotation_euler = (0, -a, 0)
    [setattr(ball("lf", (.11, .05, .02), (sx * .10, 0, .32 + .1 * sx), fg, h), "rotation_euler", (0, -sx * .5, 0)) for sx in (-1, 1)]
[sunflower(u, y, s) for u, y, s in ((8.02, .05, .95), (8.34, -.25, 1.1), (8.62, .12, .85))]
# ════ 3枚目（u 8〜12）：駿河台の校舎と、秋 ════
AK, AR = ["#f2a23c", "#f6b84e", "#e98a32"], ["#e4633e", "#ee7f45", "#d9502f"]
S3 = 2.62; C0 = empty((-10.25, -1.1, hill(10.1, -.75) + .0)); C0.scale = (S3,) * 3; G = mini_campus(C0); Z0 = G["Z0"]
for f in G["W"].values(): q = f.node_tree.nodes["Principled BSDF"]; q.inputs["Base Color"].default_value = (*srgb("#8fb0d8"), 1); q.inputs["Roughness"].default_value = .12
bpy.data.materials["m_base"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*srgb("#d9cdb8"), 1); bpy.data.materials["m_road"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*srgb("#b9b3ae"), 1)
tree(8.62, -1.75, .92, AK, 14); tree(12.02, -1.55, 1.0, AR, 15); tree(11.72, -2.3, .72, AK, 12)
pk = mat("pk", srgb("#f08a2c"), rough=.5, coat=.2)
def pumpkin(u, y, s):
    h = empty(at_(u, y)); h.scale = (s,) * 3; [ball("pk", (.10, .13, .15), (.11 * math.cos(a), .11 * math.sin(a), .14), pk, h) for a in (k * .7854 for k in range(8))]
    for o in h.children: o.rotation_euler = (0, 0, math.atan2(o.location.y, o.location.x) + 1.571)
    cyl(.022, .09, (0, 0, .30), fg, h)
[pumpkin(u, y, s) for u, y, s in ((9.16, 1.30, 1.0), (9.50, 1.52, .72), (11.75, 1.42, .85))]
kid("p", 9.98, .42, rz=-22, a0=UP(1, 150), a1=UP(-1, 150)); kid("b", 10.50, .66, rz=28, a0=UP(1, 20), a1=UP(-1, 150), tilt=-5); kid("g", 11.52, .60, rz=70, walk=1.0); horse(8.55, .85, .80, rz=72, walk=1.0, hz=-28)
for k in range(130):
    u = R.uniform(8.7, 12.5); up = R.random() < .22; y = R.uniform(-1.0, -.3) if up else R.uniform(-1.4, 2.6); z = hill(u, y) + (R.uniform(.4, 2.0) if up else .012); o = ball("pt", (.045, .03, .006), (-u, y, z), bpy.data.materials["leafm" + R.choice(AK + AR)]); o.rotation_euler = (R.uniform(-1, 1) if up else 0, R.uniform(-1, 1) if up else 0, R.uniform(0, 6))
NTOP = .672                                                                      # 「1,000」の 0 の上の高さ
# ════ 4枚目（u 12〜16）：1,000回と、雪とツリー ════
n1k = mat("num1k", srgb("#f0503f"), rough=.35, coat=.5); GZ1 = hill(13.6, -.55) - .02
for ch, u, dy, up in (("1", 12.57, 0, 0), (",", 12.99, .10, .20), ("000", 14.03, 0, 0)): text3d(ch, 1.22, (-u, -.55 + dy, GZ1 + up), n1k, rz=2 if ch != "," else 0, depth=.11)     # コンマは少し上げる（しっぽが雪にうもれると 1.000 に見える）
xg = mat("xg", srgb("#3f8f5c"), rough=.9); T = empty(at_(15.48, -1.0)); T.scale = (.92,) * 3; cyl(.09, .3, (0, 0, .15), trunk, T)
for k, (r, z) in enumerate(((.66, .62), (.54, .98), (.41, 1.31), (.27, 1.60))): cone(r, .04, .56, (0, 0, z), xg, T); [ball("sn", (.10, .10, .035), ((r - .06) * math.cos(a), (r - .06) * math.sin(a), z - .245), snow, T) for a in (q * 6.2832 / (9 - k) + k for q in range(9 - k))]
ORN = [mat("orn" + c, srgb(c), rough=.2, coat=.6) for c in ("#e0392f", "#f1c453", "#5fb8f0", "#ffffff")]
for k in range(26): t = k / 26; z = .48 + 1.12 * t; r = (.66 - .47 * t) * .82; a = k * 2.4; ball("or", (.045,) * 3, (r * math.cos(a), r * math.sin(a), z), ORN[k % 4], T)
bpy.ops.mesh.primitive_cone_add(vertices=5, radius1=.14, radius2=0, depth=.05, location=(0, .02, 1.96), rotation=(Rd(-90), Rd(18), 0)); o = bpy.context.object; o.parent = T
SV = []; [SV.extend([(.17 * math.sin(k * .6283 * 2), .0, .17 * math.cos(k * .6283 * 2)), (.075 * math.sin(k * .6283 * 2 + .6283), 0, .075 * math.cos(k * .6283 * 2 + .6283))]) for k in range(5)]; bpy.data.objects.remove(o)
me = bpy.data.meshes.new("star"); me.from_pydata(SV + [(0, .05, 0), (0, -.05, 0)], [], [(k, (k + 1) % 10, 10) for k in range(10)] + [((k + 1) % 10, k, 11) for k in range(10)]); o = bpy.data.objects.new("star", me); bpy.context.collection.objects.link(o); o.location = (0, 0, 1.98); o.parent = T; me.materials.append(gold)
def gift(u, y, s, c1, c2, rz): h = empty(at_(u, y)); h.scale = (s,) * 3; h.rotation_euler = (0, 0, Rd(rz)); m1 = mat("g" + c1, srgb(c1), rough=.5); m2 = mat("g" + c2, srgb(c2), rough=.4); box("gb", (.36, .36, .28), (0, 0, .14), m1, bevel=.015, parent=h); box("gr", (.07, .37, .29), (0, 0, .142), m2, bevel=.006, parent=h); box("gr", (.37, .07, .29), (0, 0, .142), m2, bevel=.006, parent=h); [setattr(ball("rb", (.085, .03, .05), (sx * .075, 0, .32), m2, h), "rotation_euler", (0, -sx * .5, 0)) for sx in (-1, 1)]
gift(15.30, .05, .95, "#5fb8f0", "#ffffff", 14); gift(15.80, -.05, .8, "#ff9db0", "#f1c453", -12); gift(15.62, .32, .62, "#ffd166", "#e0392f", 30)
s_ = empty(at_(12.32, 1.0)); s_.scale = (.85,) * 3; ball("s1", (.27, .27, .25), (0, 0, .22), snow, s_); ball("s2", (.185, .185, .175), (0, 0, .58), snow, s_); nz = cone(.028, .004, .16, (0, .22, .59), mat("carrot", srgb("#f08a3c"), rough=.6), s_); nz.rotation_euler = (Rd(-90), 0, 0); [ball("se", (.022, .012, .026), (sx * .065, .165, .64), black, s_) for sx in (-1, 1)]; [ball("sbt", (.02, .012, .02), (0, .262 - .012 * k, .30 - .09 * k), black, s_) for k in range(2)]
cyl(.17, .025, (0, 0, .735), mat("hat", srgb("#4a5a8c"), rough=.8), s_); cyl(.115, .17, (0, 0, .82), bpy.data.materials["hat"], s_)
kid("b", 13.47, -.55, rz=6, a0=UP(1, 20), a1=UP(-1, 150), scarf=True, dz=NTOP); kid("p", 14.60, -.55, dz=NTOP, rz=-6, a0=UP(1, 150), a1=UP(-1, 20), scarf=True, tilt=5); kid("g", 14.035, -.55, dz=NTOP, rz=0, scarf=True, a0=UP(1, 150), a1=UP(-1, 150)); horse(15.02, 1.15, .85, rz=74, walk=1.0, hz=-34)
# ════ 5枚目（u 16〜20）：うまから、ひつじへ ════
bamboo = mat("bamboo", srgb("#6fae58"), rough=.35, coat=.3); bcut = mat("bcut", srgb("#f1e6b8"), rough=.7); straw = mat("straw", srgb("#dcb873"), rough=.85); pine = mat("pine", srgb("#2f7a45"), rough=.9)
def kadomatsu(u, y, s):
    h = empty(at_(u, y)); h.scale = (s,) * 3; cyl(.20, .30, (0, 0, .15), straw, h); [cyl(.208, .028, (0, 0, zz), red, h) for zz in (.07, .15, .23)]
    for dx, dy, ht in ((0, -.02, 1.0), (-.10, .06, .80), (.10, .06, .64)):
        o = cyl(.062, ht, (dx, dy, .24 + ht / 2), bamboo, h)
        for v in o.data.vertices:
            if v.co.z > 0: v.co.z += -v.co.y * 1.9 - .06
        c = cyl(.05, .012, (dx, dy + .004, .24 + ht - .055), bcut, h, rot=(-1.09, 0, 0)); c.scale = (1, 2.1, 1); [cyl(.066, .018, (dx, dy, .24 + ht * zz), bamboo, h) for zz in (.33, .62)]
    for k in range(26): a = k * 2.4; q = R.uniform(.10, .2); ball("pn", (.030, .030, .10), (q * math.cos(a), q * math.sin(a) + .03, .36 + R.uniform(-.04, .08)), pine, h).rotation_euler = (R.uniform(-.7, .7), R.uniform(-.7, .7), 0)
    [ball("um", (.028, .02, .028), (.045 * math.cos(a), .215, .33 + .045 * math.sin(a)), red, h) for a in (k * 1.256 for k in range(5))]; ball("um", (.022, .02, .022), (0, .232, .33), gold, h)
kadomatsu(16.45, -.35, 1.25); kadomatsu(19.55, -.35, 1.25)
horse(17.28, 1.02, 1.0, rz=62, hx=-8, hz=-18, baton=True); sheep(18.72, 1.02, 1.12, rz=-62, hx=8, hz=20)
kid("b", 17.05, -.15, rz=6, a0=UP(1, 20), a1=UP(-1, 150), scarf=True, tilt=-5); kid("g", 18.0, -.3, rz=0, a0=UP(1, 150), a1=UP(-1, 150), scarf=True); kid("p", 18.95, -.15, rz=-6, a0=UP(1, 150), a1=UP(-1, 20), scarf=True, tilt=5)
[(lambda t: [snowcap(R.uniform(.12, .2) * s, t.matrix_world @ Vector((R.uniform(-.35, .35), R.uniform(-.1, .3), R.uniform(1.62, 1.82))), None, .4) for _ in range(0)])(tree(u, y, s, ["#e9eef6", "#f7f9fd", "#dfe7f2"], 13)) for u, y, s in ((12.1, -2.2, .62), (14.85, -2.3, .58), (16.15, -1.9, .72), (19.9, -1.9, .78), (-.05, -2.0, .74), (3.95, -2.3, .66))]
for k in range(230):                                                              # ふる雪（1枚目と4〜5枚目）
    u = R.uniform(-.2, 3.0) if k < 60 else R.uniform(12.6, 20.2); r = R.uniform(.012, .026); ball("fl", (r,) * 3, (-u, R.uniform(-1.9, -1.05), R.uniform(.5, 3.3)), snow)
# ── 光 ──
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (*srgb("#dfe9fb"), 1); bg.inputs[1].default_value = .85
bpy.ops.object.light_add(type="SUN", rotation=(Rd(48), 0, Rd(150))); L = bpy.context.object; L.data.energy = 3.6; L.data.angle = Rd(7); L.data.color = (1.0, .93, .84); L.rotation_euler = Vector((.55, 1.0, 1.15)).to_track_quat("Z", "Y").to_euler()
# ── カメラ（平行投影。1枚＝横4・縦5） ──
EL = Rd(14); bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.type = "ORTHO"; PAD = 20; cam.data.sensor_fit = "HORIZONTAL"; cam.data.ortho_scale = 4 * (1080 + 2 * PAD) / 1080; cam.rotation_euler = (Rd(90) - EL, 0, Rd(180)); cam.data.clip_end = 100
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SMP; sc.cycles.adaptive_threshold = .03; sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"; sc.cycles.max_bounces = 5; sc.cycles.diffuse_bounces = 3; sc.cycles.transparent_max_bounces = 8
sc.view_settings.view_transform = "Khronos PBR Neutral"; sc.view_settings.look = "None"; sc.view_settings.exposure = float(os.environ.get("R30_EXP", "-.45"))
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080 + 2 * PAD, 1350, PCT; sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
FOOT = 1.27                                                                       # 足もと（y=0.6, z=0）を、下から 1.27/5 の高さに置く
print("組み立て終わり", len(bpy.data.objects), flush=True)
for n in WHICH:
    c = Vector((-(n * 4 + 2), .6, 0)); up = Vector((0, -math.sin(EL), math.cos(EL))); c = c + up * (2.5 - FOOT); cam.location = c + Vector((0, math.cos(EL), math.sin(EL))) * 30
    sc.render.filepath = os.path.join(OUT, f"s{n}.png"); bpy.ops.render.render(write_still=True); print("描いた", n, flush=True)
os._exit(0)
