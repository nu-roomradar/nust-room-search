"""リール27 年賀 v3（2026-12-31 運営「動画のクオリティをもっとあげたいかも」「1/1の方をあげたい」）の 3D。24コマ/秒、0〜287コマ（12.0秒）。
  <blendervenv>/bin/python blender/r29_ny3.py preview 0.6,2.8,5.2,8.0,11.0 ／ render [はじめ おわり]   → frames29/
雲海の上に浮かぶ、ちいさな駿河台。A 0〜2.4 雲海と富士山（夜明け前）→ 2.4 頂上から初日の出（ダイヤモンド富士）／B 2.6〜5.2 カメラが下がって校舎があらわれる
／C 4.4〜6.6 雲からひつじ（2027年は未年）とみんながぽこっと出てくる ／D 7.2〜8.8 そろっておじぎ ／E 9〜12 手をふる・折り鶴が飛ぶ
窓のあかりは出さない（正式な再開まで取っておく）。文字と光のにじみは HTML（../../ai-real/newyear.html）で重ねる。日の位置は frames29/sun.js に書き出す。"""
import bpy, math, os, sys, random, json
import numpy as np
from mathutils import noise as mn, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
from story_lib import *
from bpy_extras.object_utils import world_to_camera_view
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.environ.get("R29_OUT") or os.path.join(HERE, "..", "frames29"); FPS = 24; F1 = 287; Rd = math.radians
chibi_lib.QUALITY.update(pct=int(os.environ.get("R29_PCT", "125")), samples=int(os.environ.get("R29_SMP", "16")), world="#b9a3cf", world_strength=0.55, exposure=0.0)
sc, M = init(FPS); R = random.Random(11)
def ramp(nt, stops):
    r = nt.nodes.new("ShaderNodeValToRGB"); e = r.color_ramp.elements; e[0].position, e[0].color = stops[0][0], (*srgb(stops[0][1]), 1); e[1].position, e[1].color = stops[-1][0], (*srgb(stops[-1][1]), 1)
    for p, c in stops[1:-1]: x = e.new(p); x.color = (*srgb(c), 1)
    return r
# ── 空：大きな板。高さで色が変わり、夜明け前 → 朝焼けに移る。うすい雲のすじ ──
sky = bpy.data.materials.new("sky3"); sky.use_nodes = True; nt = sky.node_tree; nt.nodes.clear(); L = nt.links.new; N = nt.nodes.new
tc = N("ShaderNodeTexCoord"); sp = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sp.inputs[0]); mr = N("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -1.0; mr.inputs["From Max"].default_value = 26.0; L(sp.outputs["Z"], mr.inputs[0])
r0 = ramp(nt, [(0, "#e8a08f"), (.10, "#c77f9c"), (.26, "#6f5fa3"), (.5, "#2c3a7c"), (1, "#0d1740")]); r1 = ramp(nt, [(0, "#ffd9a8"), (.10, "#ffb98c"), (.24, "#f39aa0"), (.46, "#a98bd0"), (.72, "#5f86d6"), (1, "#2f5fc0")])
L(mr.outputs[0], r0.inputs[0]); L(mr.outputs[0], r1.inputs[0]); mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; L(r0.outputs[0], mx.inputs[6]); L(r1.outputs[0], mx.inputs[7])
mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (.05, 1, .42); L(tc.outputs["Object"], mp.inputs[0]); ns = N("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 1.5; ns.inputs["Detail"].default_value = 7; ns.inputs["Roughness"].default_value = .58; L(mp.outputs[0], ns.inputs["Vector"])
cr = N("ShaderNodeMapRange"); cr.inputs["From Min"].default_value = .52; cr.inputs["From Max"].default_value = .74; L(ns.outputs[0], cr.inputs[0]); fd = N("ShaderNodeMapRange"); fd.inputs["From Min"].default_value = 3.0; fd.inputs["From Max"].default_value = 8.0; L(sp.outputs["Z"], fd.inputs[0])
ml = N("ShaderNodeMath"); ml.operation = "MULTIPLY"; L(cr.outputs[0], ml.inputs[0]); L(fd.outputs[0], ml.inputs[1]); ml2 = N("ShaderNodeMath"); ml2.operation = "MULTIPLY"; ml2.inputs[1].default_value = .62; L(ml.outputs[0], ml2.inputs[0])
mc = N("ShaderNodeMix"); mc.data_type = "RGBA"; L(ml2.outputs[0], mc.inputs[0]); L(mx.outputs[2], mc.inputs[6]); mc.inputs[7].default_value = (*srgb("#ffc3b0"), 1); em = N("ShaderNodeEmission"); L(mc.outputs[2], em.inputs[0]); ou = N("ShaderNodeOutputMaterial"); L(em.outputs[0], ou.inputs[0])
box("skyp", (110, .1, 60), (0, -58, 16), sky)
SKYF, SKYS = mx.inputs[0], em.inputs[1]
# ── 富士山：谷すじのある本物らしい形。上は雪、すそは朝もやにとける ──
FX, FY, FH = 0.2, -16.0, 3.35; NR_, NT = 150, 520
def fbm(x, y, z, o=5):
    s = 0; a = 1
    for _ in range(o): s += a * mn.noise(Vector((x, y, z))); x *= 2.03; y *= 2.03; z *= 2.03; a *= .52
    return s
V, Cc, FA = [], [], []
for i in range(NR_ + 1):
    u = i / NR_; r = .24 + 9.2 * u ** 1.22
    for j in range(NT):
        th = 2 * math.pi * j / NT; cx, sy = math.cos(th), math.sin(th); prof = FH * ((1 - u) ** 2.15)
        env = min(1, u * 7) * (1 - u) ** .8; rid = abs(fbm(cx * 3.4, sy * 3.4, u * .7, 5)); rid2 = fbm(cx * 9, sy * 9, u * 2.2, 4)
        z = prof - env * (.50 * rid + .13 * rid2) - (.16 if i == 0 else 0) + .04 * mn.noise(Vector((cx * 2, sy * 2, 5))) * (1 if i < 3 else 0)
        V.append((FX + r * cx, FY + r * sy, -.35 + z)); h = z / FH; line_ = .50 + .16 * fbm(cx * 5, sy * 5, 1.0, 4) + .55 * (rid - .28) * 0.8; sn = max(0, min(1, (h - line_) * 14 + .5)); Cc.append((sn, h, rid))
for i in range(NR_):
    for j in range(NT): a = i * NT + j; b = i * NT + (j + 1) % NT; FA.append((a, b, b + NT, a + NT))
me = bpy.data.meshes.new("fuji"); me.from_pydata(V, [], FA); me.polygons.foreach_set("use_smooth", [True] * len(FA)); at = me.color_attributes.new("c", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", np.array([(a, max(0, b), c, 1) for a, b, c in Cc], np.float32).ravel()); fo = bpy.data.objects.new("fuji", me); bpy.context.collection.objects.link(fo)
fm = bpy.data.materials.new("fujim"); fm.use_nodes = True; nt = fm.node_tree; L = nt.links.new; N = nt.nodes.new; P = nt.nodes["Principled BSDF"]; P.inputs["Roughness"].default_value = .85
ca = N("ShaderNodeVertexColor"); ca.layer_name = "c"; sx = N("ShaderNodeSeparateColor"); L(ca.outputs[0], sx.inputs[0]); m1 = N("ShaderNodeMix"); m1.data_type = "RGBA"; m1.inputs[6].default_value = (*srgb("#43508f"), 1); m1.inputs[7].default_value = (*srgb("#f7f4fb"), 1); L(sx.outputs[0], m1.inputs[0]); L(m1.outputs[2], P.inputs["Base Color"])
e1 = N("ShaderNodeMix"); e1.data_type = "RGBA"; e1.inputs[6].default_value = (*srgb("#39458a"), 1); e1.inputs[7].default_value = (*srgb("#ffc2bd"), 1); L(sx.outputs[0], e1.inputs[0]); hz = N("ShaderNodeMapRange"); hz.inputs["From Min"].default_value = .34; hz.inputs["From Max"].default_value = .03; hz.interpolation_type = "SMOOTHSTEP"; L(sx.outputs[1], hz.inputs[0])
e2 = N("ShaderNodeMix"); e2.data_type = "RGBA"; e2.inputs[7].default_value = (*srgb("#ffc6a6"), 1); L(hz.outputs[0], e2.inputs[0]); L(e1.outputs[2], e2.inputs[6]); L(e2.outputs[2], P.inputs["Emission Color"]); st = N("ShaderNodeMapRange"); st.inputs["To Min"].default_value = .22; st.inputs["To Max"].default_value = 1.0; L(hz.outputs[0], st.inputs[0]); FJ = N("ShaderNodeMath"); FJ.operation = "MULTIPLY"; L(st.outputs[0], FJ.inputs[0]); L(FJ.outputs[0], P.inputs["Emission Strength"]); FJS = FJ.inputs[1]; me.materials.append(fm)
# ── 雲：もこもこの球（でこぼこを付けた数種類）をたくさん並べる ──
cloud = mat("cloud", srgb("#fff8f6"), rough=1.0, emit=srgb("#ffcfc6"), strength=.30); cloud.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = .25; cloud.node_tree.nodes["Principled BSDF"].inputs["Subsurface Radius"].default_value = (.12, .08, .07); cloud.node_tree.nodes["Principled BSDF"].inputs["Subsurface Scale"].default_value = .6
PUF = []
for k in range(6):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1, location=(0, 0, -90)); o = bpy.context.object
    for v in o.data.vertices:
        n = v.co.normalized(); d = 0; a = .25; f = 1.45
        for _ in range(3): c = mn.voronoi(n * f + Vector((k * 7.3, 1.7, 3.1)))[0][0]; d += a * (1 - 1.7 * c); f *= 2.0; a *= .42
        v.co = n * (.88 + d)
    bpy.ops.object.shade_smooth(); o.data.materials.append(cloud); PUF.append(o.data); bpy.data.objects.remove(o)
CL = []
def puff(x, y, z, s, flat=.62, par=None, k=None):
    o = bpy.data.objects.new("puff", PUF[R.randrange(6) if k is None else k]); bpy.context.collection.objects.link(o); o.location = (x, y, z); o.scale = (s, s, s * flat); o.rotation_euler = (R.uniform(-.3, .3), R.uniform(-.3, .3), R.uniform(0, 6.28)); o.parent = par; CL.append(o); return o
hzm = bpy.data.materials.new("haze"); hzm.use_nodes = True; nt = hzm.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
tc = N("ShaderNodeTexCoord"); sp = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Generated"], sp.inputs[0]); mr2 = N("ShaderNodeMapRange"); mr2.inputs["From Min"].default_value = 1.0; mr2.inputs["From Max"].default_value = .15; mr2.interpolation_type = "SMOOTHSTEP"; mr2.inputs["To Max"].default_value = .42; L(sp.outputs["Z"], mr2.inputs[0])
tr = N("ShaderNodeBsdfTransparent"); he = N("ShaderNodeEmission"); he.inputs[0].default_value = (*srgb("#ffd0c4"), 1); mxs = N("ShaderNodeMixShader"); L(mr2.outputs[0], mxs.inputs[0]); L(tr.outputs[0], mxs.inputs[1]); L(he.outputs[0], mxs.inputs[2]); ou = N("ShaderNodeOutputMaterial"); L(mxs.outputs[0], ou.inputs[0]); HZS = he.inputs[1]
for y, z1 in ((-12.5, 1.0), (-8.5, .55), (-5.0, .28), (-2.6, .10)): o = box("hz", (30, .001, z1 + 1.2), (0, y, (z1 - 1.2) / 2), hzm); o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
# ── 校舎：雲の丘の上 ──
CS = 1.0; CZ = .10; CY = -.40; C0 = empty((-.06, CY, CZ)); G = mini_campus(C0); Z0 = G["Z0"]
bpy.data.materials["m_base"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*srgb("#efe9f2"), 1); bpy.data.materials["m_road"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*srgb("#c9cbdb"), 1)
snow = mat("snow", srgb("#ffffff"), rough=.9); snow.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = .2
box("sn", (44 * K, 32 * K, .016), (TX, 0, G["tt"] + .016), snow, bevel=.006, parent=C0); box("sn", (58 * K, 24 * K, .014), (IX, 0, G["it"] + .012), snow, bevel=.005, parent=C0)
for f in G["W"].values():
    q = f.node_tree.nodes["Principled BSDF"]; q.inputs["Base Color"].default_value = (*srgb("#8fa9d6"), 1); q.inputs["Roughness"].default_value = .08; q.inputs["Emission Color"].default_value = (*srgb("#8fa6dc"), 1); q.inputs["Emission Strength"].default_value = .16     # 空のうつりこみ（明かりではない）
FYY = .72
# ── 門松（手前の左右に大きく1つずつ） ──
bamboo = mat("bamboo", srgb("#6fae58"), rough=.35, coat=.3); bcut = mat("bcut", srgb("#f1e6b8"), rough=.7); straw = mat("straw", srgb("#dcb873"), rough=.85); pine = mat("pine", srgb("#2f7a45"), rough=.9); red = mat("kred", srgb("#e0392f"), rough=.5); gold = mat("gold", srgb("#f1c453"), rough=.3, metal=.8)
def cyl(r, h, loc, m, par, rot=(0, 0, 0), v=24): bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=v, location=loc, rotation=rot); o = bpy.context.object; o.data.materials.append(m); o.parent = par; bpy.ops.object.shade_smooth_by_angle(angle=.6); return o
def kadomatsu(x, y, z, s):
    h = empty((x, y, z)); h.scale = (s, s, s); cyl(.20, .30, (0, 0, .15), straw, h)
    for zz in (.07, .15, .23): cyl(.208, .028, (0, 0, zz), red, h)
    for dx, dy, ht in ((0, -.02, 1.0), (-.10, .06, .80), (.10, .06, .64)):
        o = cyl(.062, ht, (dx, dy, .24 + ht / 2), bamboo, h)
        for v in o.data.vertices:                                                  # 上をななめに切る
            if v.co.z > 0: v.co.z += -v.co.y * 1.9 - .06
        c = cyl(.05, .012, (dx, dy + .004, .24 + ht - .055), bcut, h, rot=(-1.09, 0, 0)); c.scale = (1, 2.1, 1)
        for zz in (.33, .62): cyl(.066, .018, (dx, dy, .24 + ht * zz), bamboo, h)
    for k in range(26): a = k * 2.4; q = R.uniform(.10, .2); ball("pn", (.030, .030, .10), (q * math.cos(a), q * math.sin(a) + .03, .36 + R.uniform(-.04, .08)), pine, h).rotation_euler = (R.uniform(-.7, .7), R.uniform(-.7, .7), 0)
    for k in range(5): a = k * 1.256; ball("um", (.028, .02, .028), (.045 * math.cos(a), .215, .33 + .045 * math.sin(a)), red, h)
    ball("um", (.022, .02, .022), (0, .232, .33), gold, h); return h
kadomatsu(.47, .42, .015, .30); kadomatsu(-.47, .42, .015, .30)
# ── みんな：子ども3人（赤いマフラー）とひつじ3びき ──
def kid(i, seed, col, x, y, s):
    h = empty((x, y, 0)); h.scale = (s,) * 3; st_ = stand(i, seed, M, parent=h); tint(f"cl{i}", col); sc_ = mat(f"scarf{i}", srgb(["#e0392f", "#f1a93a", "#e0392f"][i % 3]), rough=.95)
    bpy.ops.mesh.primitive_torus_add(major_radius=.115, minor_radius=.048, location=(0, 0, .555), major_segments=40, minor_segments=14); o = bpy.context.object; o.scale = (1.12, 1.0, .85); o.data.materials.append(sc_); o.parent = st_["root"]; bpy.ops.object.shade_smooth()
    box("sct", (.075, .03, .2), (.075, .165, .43), sc_, bevel=.012, rot=(Rd(-8), Rd(8), 0), parent=st_["root"]); st_["h"] = h; return st_
wool = mat("wool", srgb("#fffaf0"), rough=1.0, emit=srgb("#ffe3d2"), strength=.06); wool.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = .3; wool.node_tree.nodes["Principled BSDF"].inputs["Subsurface Scale"].default_value = .05
dark = mat("sdark", srgb("#4a3f4c"), rough=.6); horn = mat("horn", srgb("#e3c08c"), rough=.55); white = mat("sw", srgb("#ffffff"), rough=.3); black = mat("sk", srgb("#17131a"), rough=.15)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1, location=(0, 0, -90)); wo = bpy.context.object
for v in wo.data.vertices: v.co *= 1 + .10 * mn.noise(v.co * 2.6)
bpy.ops.object.shade_smooth(); wo.data.materials.append(wool); WM = wo.data; bpy.data.objects.remove(wo)
def wp(x, y, z, r, par): o = bpy.data.objects.new("wp", WM); bpy.context.collection.objects.link(o); o.location = (x, y, z); o.scale = (r,) * 3; o.rotation_euler = (R.uniform(0, 6), R.uniform(0, 6), 0); o.parent = par
def sheep(x, y, s, face="#4a3f4c"):
    h = empty((x, y, 0)); h.scale = (s,) * 3; b = empty((0, 0, 0), h); ball("bd", (.27, .33, .25), (0, 0, .47), wool, b); dk = mat("sdark" + face, srgb(face), rough=.6)
    for k in range(110):
        z = 1 - 2 * (k + .5) / 110; q = math.sqrt(1 - z * z); a = k * 2.39996; wp(.27 * q * math.cos(a), .34 * q * math.sin(a), .47 + .25 * z, R.uniform(.075, .105), b)
    hd = empty((0, .31, .62), b); ball("hf", (.125, .15, .14), (0, .06, 0), dk, hd); ball("hn", (.085, .05, .06), (0, .175, -.045), mat("snose", srgb("#6b5a66"), rough=.6), hd)
    for k in range(16): a = k * 2.4; q = .10 * math.sqrt(k / 16); wp(q * math.cos(a) * 1.1, .02 + q * math.sin(a) * .7, .125 - .25 * q, R.uniform(.05, .07), hd)
    for sx_ in (-1, 1):
        ball("ew", (.036, .02, .042), (sx_ * .062, .182, .03), white, hd); ball("ek", (.022, .012, .028), (sx_ * .060, .198, .028), black, hd); ball("eh", (.007, .005, .008), (sx_ * .054, .209, .040), white, hd); ball("ec", (.026, .012, .018), (sx_ * .092, .165, -.028), M["cheek"], hd)
        ear = ball("er", (.085, .03, .042), (sx_ * .175, .02, .02), dk, hd); ear.rotation_euler = (0, sx_ * .45, 0)
        for k in range(9): a = k * .62; q = .085 - k * .0055; ball("hr", (.034 - k * .0022,) * 3, (sx_ * (.135 + k * .006), -.01 - q * math.sin(a) + .02, .085 + q * math.cos(a) - .03), horn, hd)   # くるっと巻いた角
        for yy in (-.16, .16): cyl(.042, .26, (sx_ * .13, yy, .13), dk, b)
    wp(0, -.36, .5, .075, b); return dict(h=h, b=b, hd=hd)
FIG = [("k", kid(1, 44, "#8ec5ff", .37, FYY + .02, .235), 4.55), ("s", sheep(.185, FYY + .16, .26), 4.25), ("k", kid(0, 49, "#9fe0b4", .0, FYY - .13, .24), 5.05), ("s", sheep(-.185, FYY + .16, .26), 4.80), ("k", kid(2, 61, "#ffc0a8", -.37, FYY + .02, .235), 5.30), ("s", sheep(.0, FYY + .30, .175), 5.75)]
tint("hr0", "#4a3428"); GZ = .048
BST = []                                                                          # 出てくるときに飛びちる小さな雲
for typ, o, t0 in FIG:
    for k in range(9): BST.append((puff(0, 0, -9, .02, 1.0), o["h"].location.x, o["h"].location.y, t0, k * .698 + R.uniform(-.2, .2), R.uniform(.7, 1.15)))
# ── 折り鶴 ──
def crane(col, s):
    MS_ = []                                                                      # 折り紙の面ごとに、少しずつ明るさのちがう色（影の計算のざらつきを出さない）
    for k, b_ in enumerate((1.0, .80, .64)): m = mat(f"cr{col}{k}", (0, 0, 0), rough=1.0, emit=tuple(v * b_ for v in srgb(col)[:3]), strength=1.0); MS_.append(m)
    h = empty((0, 0, 0)); h.scale = (s,) * 3
    def tri(vs, fs, par): me_ = bpy.data.meshes.new("cr"); me_.from_pydata(vs, [], fs); o = bpy.data.objects.new("cr", me_); bpy.context.collection.objects.link(o); [me_.materials.append(q) for q in MS_]; me_.polygons.foreach_set("material_index", [i % 3 for i in range(len(fs))]); o.parent = par; return o
    tri([(.30, 0, .02), (-.30, 0, .02), (0, .10, .10), (0, -.10, .10), (0, 0, -.12)], [(0, 2, 4), (0, 4, 3), (1, 4, 2), (1, 3, 4), (0, 3, 2), (1, 2, 3)], h)
    tri([(-.12, .03, 0), (-.12, -.03, 0), (-.52, 0, .46), (-.16, 0, .10), (-.66, 0, .36)], [(0, 2, 3), (1, 3, 2), (0, 1, 2), (2, 4, 3)], h); tri([(.12, .03, 0), (.12, -.03, 0), (.62, 0, .42), (.18, 0, .10)], [(0, 3, 2), (1, 2, 3), (0, 2, 1)], h); W_ = []
    for sg in (-1, 1): p = empty((0, 0, .08), h); tri([(.20, 0, 0), (-.20, 0, 0), (.05, sg * .78, .05), (-.02, sg * .30, .06)], [(0, 3, 1), (0, 2, 3), (1, 3, 2)], p); W_.append((sg, p))
    return h, W_
CR = [(crane(c, s), x, y, z, t0, v, ph) for c, s, x, y, z, t0, v, ph in (("#ffffff", .60, 0, -5.0, 1.36, 8.2, 1.15, 0), ("#ff6a55", .48, 0, -5.6, 1.62, 8.6, 1.2, 1.1), ("#ffd166", .46, 0, -4.6, 1.10, 8.9, 1.1, 2.0), ("#ffffff", .42, 0, -6.2, 1.80, 9.3, 1.25, 2.9), ("#ff9db0", .40, 0, -5.2, 1.48, 9.6, 1.15, 4.0))]
# ── 日と光 ──
sunm = mat("sunm", srgb("#fff3d0"), emit=srgb("#ffe2a0"), strength=9.0); bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=1, location=(0, -45, 0)); SUN = bpy.context.object; SUN.data.materials.append(sunm); bpy.ops.object.shade_smooth(); SUN.visible_diffuse = False
bpy.ops.object.light_add(type="SUN"); SL = bpy.context.object; SL.data.color = (1.0, .74, .50); SL.data.angle = Rd(3)
bpy.ops.object.light_add(type="AREA", location=(.9, 4.2, 2.6)); FL = bpy.context.object; FL.data.size = 3.4; FL.data.color = (1.0, .86, .84); FL.rotation_euler = (Vector((0, 0, .2)) - FL.location).to_track_quat("-Z", "Y").to_euler()
bpy.ops.object.light_add(type="AREA", location=(-2.2, 2.4, 1.0)); FL2 = bpy.context.object; FL2.data.size = 2.0; FL2.data.color = (.72, .78, 1.0); FL2.rotation_euler = (Vector((0, .3, .2)) - FL2.location).to_track_quat("-Z", "Y").to_euler()
# ── 雲を並べる（物が増えると組み立てが遅くなるので、最後に） ──
FAR = empty((0, 0, 0))
y = -15.0
while y < -1.0:                                                                    # 遠くの雲海（遠いほど大きく）
    d = 3.0 - y; s = .16 + .036 * d; w = d * .30 + 1.0; x = -w + R.uniform(0, s)
    while x < w: puff(x, y + R.uniform(-.3, .3) * s, -.36 - .012 * d + R.uniform(-.10, .16) * s, s * R.uniform(.72, 1.3), .86, par=FAR); x += s * R.uniform(.80, 1.15)
    y += s * .92
box("cfill", (60, 40, .1), (0, -16, -.62), cloud)
for k in range(9): puff(R.choice((-1, 1)) * R.uniform(1.6, 4.2), R.uniform(-12, -5), R.uniform(-.1, .25), R.uniform(.5, .95), .7, FAR)  # 盛り上がった雲
for a in range(64):                                                                # 台のふちをかくす雲
    t = a / 64 * 6.283; ex = .62 * math.copysign(abs(math.cos(t)) ** .7, math.cos(t)); ey = .36 * math.copysign(abs(math.sin(t)) ** .7, math.sin(t)); puff(ex + .02 + R.uniform(-.03, .03), CY + ey, CZ - (.004 if ey > .1 else .035) + R.uniform(-.015, .012), R.uniform(.075, .125), .72)
for a in range(46): t = R.uniform(0, 6.283); q = R.uniform(1.05, 1.5); puff(.68 * q * math.cos(t), CY + .42 * q * math.sin(t), CZ - .13 - .10 * (q - 1) + R.uniform(-.03, .02), R.uniform(.11, .2), .7)
for a in range(210): x = R.uniform(-1.0, 1.0); y = R.uniform(.30, 1.95); puff(x, y, .010 - .20 * max(0, y - FYY - .12) + R.uniform(-.02, .015), R.uniform(.09, .15), .55)
for a in range(130): yy_ = R.uniform(.3, 2.1); puff(R.uniform(-1.05, 1.05), yy_, -.12 - .20 * max(0, yy_ - .84) + R.uniform(-.03, .02), R.uniform(.15, .22), .6)
for a in range(60): puff(R.uniform(-1.1, 1.1), R.uniform(.05, .5), -.03 + R.uniform(-.03, .03), R.uniform(.1, .17), .6)
# ── カメラ ──
cam, focus = camera(sc, fstop=16.0); cam.data.clip_end = 200
def lerp(p, q, k): return tuple(a + (b - a) * k for a, b in zip(p, q))
def campose(t):
    k = ez((t - 2.55) / 2.75); a = (.10 - .05 * t / 2.6, -1.55 + .16 * min(t, 2.6), 1.08); b = (.02 - .02 * (t - 5) / 7, 3.02 - .11 * max(0, t - 5.3) / 6.7, .50); mid = math.sin(k * math.pi) * .16
    c = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * ez((t - 3.3) / 2.1) + mid * (1 - k)); f = lerp((.14, -16, 1.75), (.0, -16, -.02), k); return c, f, 45 + 3 * (1 - k)
def kf(o, p, F): pass
def emit_set(m, v): m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = v
SUNJ = []; peak = Vector((FX, FY, -.35 + FH - .10))
def apply(F):
    t = F / FPS; c, f, ln = campose(t); cam.location = c; focus.location = f; cam.data.lens = ln; cv = Vector(c); d = (peak - cv).normalized()
    off = -.9 + 1.05 * ez(t / 2.5) + .85 * ez((t - 2.4) / 5.0); el = math.asin(d.z) + Rd(off); az = math.atan2(d.x, -d.y); D = 34
    sp_ = cv + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * D; SUN.location = sp_; SUN.scale = (.50, .50, .50); kf(SUN, "location", F); kf(SUN, "scale", F); globals().__setitem__("SUNP", tuple(sp_))
    on = ez((t - 1.9) / .9); dawn = ez((t - .8) / 4.2); SL.rotation_euler = (sp_ - Vector((0, 0, .3))).to_track_quat("Z", "Y").to_euler(); kf(SL, "rotation_euler", F)
    e_ = math.asin((sp_ - Vector((0, 0, .3))).normalized().z); SL.rotation_euler.x -= max(0, Rd(13) - e_); kf(SL, "rotation_euler", F)      # 影が長くなりすぎないよう、光だけ少し高くから
    SL.data.energy = .25 + 4.8 * on; kf(SL.data, "energy", F); FL.data.energy = 26 + 104 * dawn; kf(FL.data, "energy", F); FL2.data.energy = 14 + 20 * dawn; kf(FL2.data, "energy", F)
    SKYF.default_value = dawn; SKYS.default_value = .62 + .50 * dawn; FJS.default_value = .40 + .62 * dawn; emit_set(sunm, 5 + 7 * on); HZS.default_value = .38 + .62 * dawn
    FAR.location = (.035 * t, 0, 0); kf(FAR, "location", F)
    bow = ez((t - 7.25) / .45) * (1 - ez((t - 8.45) / .45))
    for n, (typ, o, t0) in enumerate(FIG):
        k = (t - t0) / .55; up = 0 if k <= 0 else (1 + 2.2 * (k - 1) ** 3 + 1.2 * (k - 1) ** 2 if k < 1 else 1); h = o["h"]; ph = n * 1.7
        hop = (abs(math.sin((t - t0) * 6.54)) * .020 * (1 - bow) * (1 if typ == "s" else .35)) if k > 1.1 and (t < 7.0 or t > 9.0) else 0
        h.location.z = GZ - .022 - .13 * max(0, h.location.y - FYY - .2) - .36 * (1 - up) + hop; kf(h, "location", F); s0 = h.get("s0") or h.scale.x; h["s0"] = s0; sq = 1 + (.10 * math.sin(k * 9) * math.exp(-k * 2.4) if k > 0 else 0); h.scale = (s0 / math.sqrt(sq), s0 / math.sqrt(sq), s0 * sq); kf(h, "scale", F)
        if typ == "k":
            r = o["root"]; r.rotation_euler = (Rd(-40 * bow), 0, Rd(-math.degrees(math.atan2(h.location.x, 3.0 - h.location.y)) * -1 * .8)); kf(r, "rotation_euler", F); wv = ez((t - t0 - .45) / .3) * (1 - ez((t - 7.0) / .3)) + ez((t - 9.0) / .3); a0, a1 = o["arms"]
            a0.rotation_euler = (0, Rd(12 + wv * (138 + 22 * math.sin(t * 12 + ph))), 0); a1.rotation_euler = (0, Rd(-12 - (wv * (138 + 22 * math.sin(t * 12 + ph + 1.4)) if n == 2 else 0)), 0); [kf(q, "rotation_euler", F) for q in (a0, a1)]
            o["head"].rotation_euler = (0, Rd(7 * math.sin(t * 4.2 + ph) * (1 - bow)), 0); kf(o["head"], "rotation_euler", F)
        else:
            hd = o["hd"]; hd.rotation_euler = (Rd(-34 * bow + 4 * math.sin(t * 5 + ph) * (1 - bow)), Rd(9 * math.sin(t * 3.3 + ph) * (1 - bow)), Rd(8 * math.sin(t * 2.1 + ph) * (1 - bow))); kf(hd, "rotation_euler", F); o["b"].rotation_euler = (Rd(-9 * bow), 0, Rd(-6 * (1 if h.location.x > 0 else -1 if h.location.x < 0 else 0))); kf(o["b"], "rotation_euler", F)
    for q, x, y, t0, a, v in BST:
        u = t - t0 - .02; s_ = .042 * v * (1 - u / .75) if 0 < u < .75 else .0001; q.location = (x + math.cos(a) * .30 * v * u ** .8, y + .06 + math.sin(a) * .12 * v * u, GZ + .05 + .62 * v * u - 1.15 * u * u) if u > 0 else (0, 0, -9); q.scale = (s_,) * 3; kf(q, "location", F); kf(q, "scale", F)
    for (h, W_), x, y, z, t0, v, ph in CR:
        u = t - t0; h.location = (2.6 - v * u * 1.25, y, z + .10 * math.sin(u * 2 + ph) + .06 * u) if u > -.5 else (0, 0, -50); h.rotation_euler = (0, Rd(-6), Rd(14)); kf(h, "location", F); kf(h, "rotation_euler", F)
        for sg, p in W_: p.rotation_euler = (sg * Rd(18 + 34 * math.sin(u * 9 + ph)), 0, 0); kf(p, "rotation_euler", F)
def on_frame(scene, *_): apply(scene.frame_current)
bpy.app.handlers.frame_change_pre.append(on_frame); print("組み立て終わり", len(bpy.data.objects), flush=True)
if args[0] == "sun":                                                              # 日の画面の位置（0〜1）を書き出す
    os.makedirs(OUT, exist_ok=True); J = []
    for F in range(F1 + 1): sc.frame_set(F); bpy.context.view_layer.update(); u = world_to_camera_view(sc, cam, Vector(SUNP)); p = world_to_camera_view(sc, cam, peak); J.append([round(u.x, 4), round(1 - u.y, 4), round(p.x, 4), round(1 - p.y, 4)])
    open(os.path.join(OUT, "sun.js"), "w").write("window.SUNJ=" + json.dumps(J)); print("sun", J[0], J[60], J[-1], flush=True); os._exit(0)
render(sc, args[0], OUT, F1, args)
os._exit(0)                                                                      # 描き終えたあとの片づけで固まる（2時間止まったことがある）ので、すぐ終わる
