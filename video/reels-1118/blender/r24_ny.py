"""リール27「あけましておめでとうございます」（2026-12-21 運営。1/1 に出す年賀のあいさつ）の 3D。24コマ/秒、0〜287コマ（12.0秒）。
  <blendervenv>/bin/python blender/r24_ny.py preview 0.6,2.6,4.6,6.6,9.0,11.4
  <blendervenv>/bin/python blender/r24_ny.py render [はじめ おわり]        # → frames24/
A   0〜95 ：夜明け前。机の上の駿河台の模型のうしろから、初日の出がのぼりはじめる
B  96〜191：日がのぼり、模型に朝の光。屋上と広場の小さな子が出てくる
C 192〜287：小さな子たちが、そろっておじぎ。入口の両わきに門松
v2（2026-12-21 運営「富士山を背景にして、来年度の干支も」）：うしろに富士山、広場に小さなひつじ（2027年は未年）。
窓のあかりは出さない（あかりは再開の日まで取っておく。2026-12-21 運営）。文字は HTML（r24.html）で重ねる。"""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
from story_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.environ.get("R24_OUT") or os.path.join(HERE, "..", "frames24"); FPS = 24; F1 = 287
chibi_lib.QUALITY.update(pct=int(os.environ.get("R24_PCT", "100")), samples=int(os.environ.get("R24_SMP", "16")), world="#6a6f95", world_strength=0.35, exposure=-0.3)
Rd = math.radians
sc, M = init(FPS)
box("ground", (14, 9, 0.2), (0, -1.5, -0.1), mat("gwood", srgb("#b99a72"), rough=0.35, coat=0.3))
C0 = empty((0, 0, 0)); G = mini_campus(C0); Z0 = G["Z0"]
# 門松（入口の両わき。竹3本と、わらの台）
bamboo = mat("bamboo", srgb("#5f9d55"), rough=0.5); straw = mat("straw", srgb("#d8b675"), rough=0.8); pine = mat("pine", srgb("#2f6b3c"), rough=0.9); red = mat("kred", srgb("#d6453d"), rough=0.6)
for sx in (-1, 1):
    x, y = TX + sx * 0.085, 0.2
    box("kbase", (0.032, 0.032, 0.022), (x, y, Z0 + 0.011), straw, bevel=0.004, parent=C0); box("kband", (0.034, 0.034, 0.004), (x, y, Z0 + 0.013), red, parent=C0)
    for n, (dx, h) in enumerate(((0, 0.07), (-0.008, 0.055), (0.008, 0.045))): box("ktake", (0.007, 0.007, h), (x + dx, y + (0 if n == 0 else 0.005), Z0 + 0.022 + h / 2), bamboo, bevel=0.002, parent=C0)
    for dx in (-0.012, 0.012): ball("kmatsu", (0.008, 0.008, 0.012), (x + dx, y, Z0 + 0.03), pine, C0)
# 小さな子たち（顔はカメラ＝+y のほう）
TINY = [tiny(1, 41, M, C0, (TX - 0.04, 0.06, G["tt"] + 0.004)), tiny(2, 42, M, C0, (TX + 0.05, 0.06, G["tt"] + 0.004)),
        tiny(3, 43, M, C0, (PLX - 0.03, 0.17, Z0 + 0.002)), tiny(4, 44, M, C0, (PLX + 0.05, 0.16, Z0 + 0.002)), tiny(5, 45, M, C0, (IX - 0.02, 0.05, G["it"] + 0.003))]
# 初日の出：うしろ（-y）の地平からのぼる円と、同じ向きからの光
sunm = mat("sun", srgb("#ffd9a0"), emit=srgb("#ff9a3c"), strength=4.0)
# 空：上は紺、下は朝焼け（うしろに立てた大きな板。高さで色を変える）
skym = bpy.data.materials.new("dawn"); skym.use_nodes = True; nt = skym.node_tree; nt.nodes.clear()
tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); rp = nt.nodes.new("ShaderNodeValToRGB"); em = nt.nodes.new("ShaderNodeEmission"); ou = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(tc.outputs["Generated"], sp.inputs[0]); nt.links.new(sp.outputs["Z"], rp.inputs[0]); nt.links.new(rp.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], ou.inputs[0])
el = rp.color_ramp.elements; el[0].position = 0.12; el[0].color = (*srgb("#ffb46e"), 1); el[1].position = 0.62; el[1].color = (*srgb("#1c2a5a"), 1)
e2 = rp.color_ramp.elements.new(0.3); e2.color = (*srgb("#e8788a"), 1)
box("dawn", (40, 0.1, 9), (0, -7.0, 3.4), skym)
halo = mat("halo", srgb("#ffb070"), emit=srgb("#ff8a4a"), strength=1.2); ball("halo", (1.15, 0.05, 1.15), (-0.2, -6.6, 0), halo).parent = None
HALO = bpy.data.objects["halo"]
# 富士山（うしろ。左手＝+x に置いて、日は肩のあたりからのぼる）。すそは青むらさき、上は雪
fujim = mat("fuji", srgb("#3b4a86"), rough=0.9, emit=srgb("#3b4a86"), strength=0.35); fsnow = mat("fsnow", srgb("#f4f6fb"), rough=0.8, emit=srgb("#ffe9dc"), strength=1.1)
def cone(name, r1, r2, h, loc, m, sy=0.08):
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=r1, radius2=r2, depth=h, location=loc); o = bpy.context.object; o.name = name; o.scale = (1, sy, 1); o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
FX, FY, FB, FH = 0.95, -5.9, -0.55, 2.15
cone("fuji", 2.5, 0.3, FH, (FX, FY, FB + FH / 2), fujim)
cone("fujicap", 0.3 + (2.5 - 0.3) * 0.3, 0.305, FH * 0.3, (FX, FY + 0.03, FB + FH - FH * 0.15), fsnow)
for k in range(9):                                                            # 雪のふちのぎざぎざ
    a = -1 + k * 0.25; cone(f"fz{k}", 0.12, 0.0, 0.3 + 0.1 * (k % 2), (FX + a * 0.9, FY + 0.05, FB + FH * 0.7 - 0.05), fsnow).rotation_euler = (0, math.pi, 0)
# ひつじ（2027年の干支）：広場の手前。白いもこもこの体、こい色の顔と足
wool = mat("wool", srgb("#f6f1e6"), rough=0.95); dark = mat("sdark", srgb("#3a3440"), rough=0.7); horn = mat("horn", srgb("#d9b98a"), rough=0.6)
SH = empty((PLX + 0.0, 0.215, Z0 + 0.002), C0); SH.scale = (1.5, 1.5, 1.5)
ball("sb", (0.02, 0.026, 0.018), (0, 0, 0.026), wool, SH)
for k in range(9): ball("sw", (0.009, 0.009, 0.009), (0.016 * math.cos(k * 0.7), 0.02 * math.sin(k * 1.3) - 0.004, 0.03 + 0.008 * math.sin(k * 2.1)), wool, SH)
SHD = empty((0, 0.026, 0.036), SH); ball("sf", (0.01, 0.012, 0.011), (0, 0.004, 0), dark, SHD); ball("st", (0.011, 0.008, 0.008), (0, -0.004, 0.009), wool, SHD)
for sx in (-1, 1):
    ball("se", (0.004, 0.003, 0.006), (sx * 0.011, 0.0, 0.003), dark, SHD); ball("sh", (0.004, 0.004, 0.006), (sx * 0.008, -0.004, 0.011), horn, SHD)
    ball("sy", (0.0018, 0.0012, 0.0022), (sx * 0.0045, 0.0145, 0.003), mat(f"sye{sx}", srgb("#ffffff"), rough=0.4), SHD)
    for sy in (-0.014, 0.014): box("sl", (0.005, 0.005, 0.014), (sx * 0.011, sy, 0.007), dark, bevel=0.0015, parent=SH)
SUN = ball("sun", (0.62, 0.1, 0.62), (-0.2, -6.4, 0), sunm)
bpy.ops.object.light_add(type="SUN", location=(0, -4, 2)); SL = bpy.context.object; SL.data.color = (1.0, 0.72, 0.45); SL.data.angle = Rd(6)
bpy.ops.object.light_add(type="AREA", location=(0.2, 2.2, 1.3), rotation=(Rd(-62), 0, 0)); FL = bpy.context.object; FL.data.size = 2.5; FL.data.color = (0.75, 0.82, 1.0)

def kf(o, path, F): o.keyframe_insert(path, frame=F)
def hide(o, h, F): o.hide_render = bool(h); o.keyframe_insert("hide_render", frame=F)
def kids(o): return [o] + [c for ch in o.children for c in kids(ch)]
B, C = 96, 192
for F in range(0, F1 + 1):
    r = ez(F / 170)                                               # 日の出の進みぐあい
    SUN.location = (0.15, -6.4, -0.6 + 1.5 * r); kf(SUN, "location", F); HALO.location = (0.15, -6.6, -0.6 + 1.5 * r); kf(HALO, "location", F)
    em.inputs[1].default_value = 0.35 + 0.75 * r; em.inputs[1].keyframe_insert("default_value", frame=F)
    el = 3 + 15 * r; SL.rotation_euler = (Rd(90 + el), 0, Rd(4)); kf(SL, "rotation_euler", F)      # 低い所からの逆光
    SL.data.energy = 0.3 + 3.2 * r; SL.data.keyframe_insert("energy", frame=F)
    FL.data.energy = 18 + 60 * r; FL.data.keyframe_insert("energy", frame=F)
    emit_key(sunm, 3.0 + 2.5 * r, F)
    k = (F - (B + 60)) / 9; bw = ez((F - (C + 14)) / 12) * (1 - ez((F - (C + 52)) / 12))                # ひつじ：ぴょんと出てきて、いっしょにおじぎ
    for o in kids(SH): hide(o, k <= 0, F)
    SH.location = (PLX, 0.215, Z0 + 0.002 + 0.03 * (1 - ez(k)) + 0.006 * abs(math.sin(F * 0.3)) * (1 - bw) * (k > 1)); kf(SH, "location", F)
    SHD.rotation_euler = (Rd(-40 * bw), 0, 0); kf(SHD, "rotation_euler", F)
    for n, t in enumerate(TINY):
        f0 = B + 10 + n * 9; k = (F - f0) / 9; hp = t["holder"]; z0 = hp.get("z0", hp.location.z); hp["z0"] = z0
        for o in kids(hp): hide(o, k <= 0, F)
        bow = ez((F - (C + 14)) / 12) * (1 - ez((F - (C + 52)) / 12))           # そろって、おじぎ
        hp.location.z = z0 + 0.03 * (1 - ez(k)) + 0.006 * math.sin(min(1.0, max(0.0, k - 1)) * math.pi); kf(hp, "location", F)
        hp.rotation_euler = (Rd(-42 * bow), 0, 0); kf(hp, "rotation_euler", F)
        wv = ez((F - (f0 + 16)) / 8) * (1 - ez((F - (C + 4)) / 8)) + ez((F - (C + 66)) / 8)   # 出てきて手をふる → おじぎ → もういちど手をふる
        t["arms"][0].rotation_euler = (0, Rd(12 + wv * (140 + 22 * math.sin(F * 0.55 + n))), 0); t["arms"][1].rotation_euler = (0, Rd(-12), 0)
        for o in t["arms"]: kf(o, "rotation_euler", F)

cam, focus = camera(sc, fstop=11.0)
def mixp(p, q, k): return tuple(a + (b - a) * k for a, b in zip(p, q))
for F in range(0, F1 + 1):
    k = F / F1; k2 = ez((F - B) / 110)
    cl = mixp((-0.1, 2.1, 0.2), (-0.04, 1.85, 0.44), k2); fl = mixp((-0.12, 0, 0.4), (-0.06, 0, 0.3), k2)
    key_cam(cam, focus, F, (cl[0] + 0.03 * k, cl[1], cl[2]), fl, 40)
for o in (cam, focus):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
render(sc, args[0], OUT, F1, args)
