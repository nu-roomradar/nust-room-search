"""リール39「今年一年、ありがとう。」防犯カメラ風（2026-12-30 運営「流れが前作ったのと近いから違うもので」「最近の流行も踏まえて」→ 案A「Aで見せて」）。
天井のすみの固定カメラ。防犯カメラらしく 12コマ/秒、0〜143コマ（12.0秒）。画面の日時・REC・走査線・色は HTML（video/ai-real/thanks.html）で重ねる。
  <blendervenv>/bin/python blender/r28_thanks.py preview 1.0,3.0 ／ render [はじめ おわり]   → frames28/
0〜1.5秒 だれもいない夜の教室 ／ 1.5〜5 そろりそろりと1人ずつ入ってくる ／ 5〜7.4 先頭の子が黒板に「今年もありがとう」と書く
7.6 1人がカメラに気づく → みんなこっちを向く ／ 8.4〜9.6 おじぎ ／ 9.8（0:00:00 になった瞬間）ぱっと散って逃げる ／ 10.9〜 だれもいない教室（黒板の字は残る）
窓に明かりが灯る校舎の絵は使わない（正式な再開まで取っておく）。"""
import bpy, math, os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
from story_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.environ.get("R28_OUT") or os.path.join(HERE, "..", "frames28"); FPS = 12; F1 = 143
chibi_lib.QUALITY.update(pct=int(os.environ.get("R28_PCT", "100")), samples=int(os.environ.get("R28_SMP", "14")), world="#0c1220", world_strength=0.15, exposure=0.55)
sc, M = init(FPS)
classroom(M, back_wall=True, rows=3)
CX = 1.6
for k in range(3): bpy.data.objects.remove(bpy.data.objects[f"ch{k}"], do_unlink=True)
# 夜：天井のあかりは消えていて、窓からの月あかりと、非常灯くらいの弱い光だけ
for o in bpy.data.objects:
    if o.type != "LIGHT": continue
    if o.data.size < 1.5: o.data.energy = 9; o.data.color = (0.75, 0.85, 1.0)
    else: o.data.energy = 95; o.data.color = (0.62, 0.74, 1.0)
emit_key(M["panel"], 0.05, 0); emit_key(M["sky"], 0.5, 0); M["sky"].node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (*srgb("#4a66b0"), 1)
# ── 黒板の字：手書きの字を、板の面にぴったり付けて、かすれたチョークの質感にする（2026-12-30 運営「黒板から字が浮いてて不自然」） ──
def nodes(m): return m.node_tree.nodes, m.node_tree.links.new, m.node_tree.nodes["Principled BSDF"]
def chalk_mat(name, col, lo, hi):
    """チョーク：細かいざらざらの所だけ色が付き、ほかは下の板が見える"""
    m = mat(name, srgb(col), rough=1.0); N, L, P = nodes(m); tc = N.new("ShaderNodeTexCoord")
    n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 95; n1.inputs["Detail"].default_value = 4; L(tc.outputs["Object"], n1.inputs["Vector"])
    r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = lo; r.color_ramp.elements[1].position = hi; r.color_ramp.elements[0].color = (.28, .28, .28, 1); L(n1.outputs[0], r.inputs[0]); L(r.outputs[0], P.inputs["Alpha"]); return m
def noise_col(m, c1, c2, scale, stretch=(1, 1, 1), bump=0.0, detail=6):
    N, L, P = nodes(m); tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch; L(tc.outputs["Object"], mp.inputs[0])
    n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail; L(mp.outputs[0], n.inputs["Vector"])
    r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = .35; r.color_ramp.elements[1].position = .7; r.color_ramp.elements[0].color = (*srgb(c1), 1); r.color_ramp.elements[1].color = (*srgb(c2), 1); L(n.outputs[0], r.inputs[0]); L(r.outputs[0], P.inputs["Base Color"])
    if bump: q = N.new("ShaderNodeBump"); q.inputs["Strength"].default_value = bump; q.inputs["Distance"].default_value = .004; L(n.outputs[0], q.inputs["Height"]); L(q.outputs[0], P.inputs["Normal"])
noise_col(M["board"], "#1c4335", "#335e4e", 1.6, (1, 1, 2.6))                                # 消したあとが残る黒板
FNT = bpy.data.fonts.load(os.path.join(HERE, "..", "fonts", "YuseiMagic-Regular.ttf")); FNB = bpy.data.fonts.load(FONT)
TXT = "今年もありがとう"; CH0, CHD = 5.0, 0.3; CHARS = []; CHK = chalk_mat("chalkw", "#fbfbf4", .3, .46); CHP = chalk_mat("chalkp", "#f3b6bd", .34, .5); BY = RD - 0.0212
def flat(txt, x, y, z, size, m, font=None, rot=(90, 0, 0), bold=0.0):
    bpy.ops.object.text_add(location=(x, y, z), rotation=tuple(Rd(v) for v in rot)); t = bpy.context.object
    t.data.body = txt; t.data.font = font or FNT; t.data.size = size; t.data.align_x = "CENTER"; t.data.align_y = "CENTER"; t.data.offset = bold; t.data.materials.append(m); return t
CPOS = [(CX - 0.95 + (k - 1) * 0.66, 1.9) for k in range(3)] + [(CX - 0.7 + (k - 2) * 0.62, 1.25) for k in range(5)]; JR = random.Random(5)
# 字と消しあとは、チョークの質感の画像（blender/r28_chalk.py → assets/chalk/）を板の面にはる。3Dの文字だと線の重なりが抜けて「今」「年」「あ」「が」の形がくずれた（2026-12-31）
def decal(img, x, z, w, h, deg=0.0, y=BY):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x, y, z), rotation=(Rd(90), Rd(deg), 0)); o = bpy.context.object; o.scale = (w, h, 1); m = mat("dc_" + img, (.96, .96, .93), rough=1.0); N, L, P = nodes(m)
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(HERE, "..", "assets", "chalk", img + ".png")); t.extension = "CLIP"; L(t.outputs["Color"], P.inputs["Base Color"]); L(t.outputs["Alpha"], P.inputs["Alpha"]); o.data.materials.append(m); return o
for k in range(len(TXT)): CHARS.append(decal(f"c{k}", CPOS[k][0], CPOS[k][1] + JR.uniform(-.02, .02), .8, .8, JR.uniform(-4, 4), BY - .0004 * k))
decal("smear", CX + 1.45, 1.42, 1.7, 1.0, y=RD - .0204)
flat("12/31", CX + 1.1, BY, 2.05, .17, CHP); flat("日直：みんな", CX + 1.35, BY, 1.86, .13, CHK)

# ── 教室の作り込み（2026-12-30 運営「もっと教室のディティールあげてもいいかも」） ──
xl = CX - RW / 2; white = mat("wh", srgb("#e9e8e2"), rough=.6); dark = mat("dk", srgb("#23272e"), rough=.5); wood = mat("wd", srgb("#8a6440"), rough=.5, coat=.2); noise_col(wood, "#7a5636", "#9c7450", 3, (1, 1, 14)); steel = M["metal"]
noise_col(M["wall"], "#c9c4b8", "#d8d3c8", 2.2, bump=.15); noise_col(M["rfloor"], "#a9a294", "#c4bdae", 5, bump=.05)
line = mat("jl", srgb("#7d776b"), rough=.8)
for k in range(15): box("fl", (.006, 7, .002), (xl + .3 + k * .6, 8.0, .0012), line)                         # 床のタイルの目地
for k in range(12): box("fl", (RW, .006, .002), (CX, 4.6 + k * .55, .0012), line)
cl = mat("cl", srgb("#a9a8a2"), rough=.9)
for k in range(15): box("ct", (.008, 7, .004), (xl + .3 + k * .6, 8.0, RH - .002), cl)                       # 天井板の目地
for k in range(12): box("ct", (RW, .008, .004), (CX, 4.6 + k * .55, RH - .002), cl)
box("skF", (RW, .03, .11), (CX, RD, .055), dark); box("skL", (.03, RD, .11), (xl + .065, RD / 2, .055), dark)   # 巾木
box("rail", (RW, .025, .035), (CX, RD + .008, 2.42), wood)                                                    # 長押
for sx in (-1, 1): box("bfr", (.07, .05, 1.46), (CX + sx * 2.36, RD - .012, 1.55), wood)                      # 黒板の木枠
for z in (.87, 2.23): box("bfr", (4.8, .05, .07), (CX, RD - .012, z), wood)
box("tray2", (4.6, .11, .02), (CX, RD - .07, .905), wood)
for k, c in enumerate(["#ffffff", "#ffffff", "#f3a8b0", "#ffe08a", "#ffffff"]): bpy.ops.mesh.primitive_cylinder_add(radius=.011, depth=.075, location=(CX - 1.7 + k * .13, RD - .085, .927), rotation=(0, Rd(90), Rd(8 * k))); bpy.context.object.data.materials.append(mat(f"ck{k}", srgb(c), rough=.9))
for x in (CX - .6, CX + 1.4): box("er", (.16, .07, .035), (x, RD - .08, .935), mat("erb", srgb("#3a4f8a"), rough=.9), bevel=.006); box("er2", (.16, .07, .02), (x, RD - .08, .962), wood, bevel=.004)
# 時計（23時59分）
KX, KZ = CX - 1.2, 2.7
bpy.ops.mesh.primitive_cylinder_add(radius=.19, depth=.05, location=(KX, RD - .01, KZ), rotation=(Rd(90), 0, 0)); bpy.context.object.data.materials.append(dark)
bpy.ops.mesh.primitive_cylinder_add(radius=.17, depth=.054, location=(KX, RD - .012, KZ), rotation=(Rd(90), 0, 0)); bpy.context.object.data.materials.append(white)
for k in range(12): a = Rd(30 * k); box("tk", (.01, .003, .028), (KX + .145 * math.sin(a), RD - .041, KZ + .145 * math.cos(a)), dark, rot=(0, a, 0))
def hand(ln, w, deg): a = Rd(deg); box("hd", (w, .004, ln), (KX + ln * .45 * math.sin(a), RD - .044, KZ + ln * .45 * math.cos(a)), dark, rot=(0, a, 0))
hand(.09, .014, -1); hand(.14, .009, -6)
box("spk", (.34, .12, .2), (CX + .4, RD - .03, 2.7), wood, bevel=.01); box("spg", (.28, .01, .14), (CX + .4, RD - .096, 2.7), dark)      # スピーカー
# 左の壁ぎわ：掲示板・ごみ箱・そうじ用具入れ
box("nb", (1.2, .03, .95), (CX - 3.35, RD, 1.6), wood); cork = mat("cork", srgb("#b58a5a"), rough=.95); noise_col(cork, "#a07646", "#c39a6a", 60); box("nbc", (1.12, .034, .87), (CX - 3.35, RD - .002, 1.6), cork)
PR_ = random.Random(3)
for k, (px, pz, pw, ph, pc) in enumerate([(-.36, .2, .3, .4, "#f7f5ee"), (.02, .22, .26, .34, "#dbe8f7"), (.36, .17, .28, .38, "#fdf0c8"), (-.3, -.25, .36, .26, "#f9d9d4"), (.16, -.22, .4, .3, "#f7f5ee")]):
    bx = CX - 3.35 + px; bz = 1.6 + pz; r_ = Rd(PR_.uniform(-4, 4)); box("pp", (pw, .003, ph), (bx, RD - .022, bz), mat(f"pp{k}", srgb(pc), rough=.9), rot=(0, r_, 0)); ball("pin", (.012, .012, .012), (bx, RD - .028, bz + ph * .42), mat(f"pn{k}", srgb(["#d9483b", "#3b7dd9"][k % 2]), rough=.4))
    for j in range(4): box("pl", (pw * (.72 if j else .5), .001, .012), (bx, RD - .0245, bz + ph * .25 - j * .055), mat("pli", srgb("#8b8f98"), rough=.9))
box("lk", (.55, .5, 1.75), (xl + .4, RD - .24, .875), mat("lk", srgb("#9aa3ab"), rough=.45, metal=.4), bevel=.01); box("lkh", (.02, .02, .14), (xl + .6, RD - .5, .95), dark)
for k in range(4): box("lks", (.3, .004, .012), (xl + .4, RD - .492, 1.5 - k * .05), dark)
bpy.ops.mesh.primitive_cone_add(radius1=.13, radius2=.17, depth=.38, location=(CX - 3.3, RD - .3, .19)); bpy.context.object.data.materials.append(mat("bin", srgb("#5f86b8"), rough=.5))
# 窓：桟・カーテン・外の夜（まっ暗な建物の影と月。明かりのついた窓は描かない）
for y in (5.2, 6.75, 8.35, 9.6): box("sash", (.05, .05, 1.7), (xl + .02, y, 1.7), steel)
box("sill", (.2, RD, .04), (xl + .12, RD / 2, .87), wood); box("crl", (.03, RD - .4, .03), (xl + .16, RD / 2, 2.62), steel)
sil = mat("sil", srgb("#121a30"), rough=1); R9 = random.Random(9)
for k in range(9): h_ = R9.uniform(.25, .8); box("bd", (.02, R9.uniform(.5, 1.0), h_), (xl - .33, 4.4 + k * .75, .85 + h_ / 2), sil)
ball("moon", (.02, .13, .13), (xl - .34, 8.75, 2.2), mat("moon", srgb("#fff3cf"), emit=srgb("#fff0c4"), strength=3.0))
cur = mat("cur", srgb("#c9b48f"), rough=.95)
for y0 in (9.75, 7.55):                                                                       # ひだのあるカーテン（まとめてある）
    for k in range(7): ball("cu", (.05, .055, .95), (xl + .17 + .025 * (k % 2), y0 - k * .075, 1.68), cur)
box("rad", (.14, 1.6, .5), (xl + .14, 8.4, .42), white, bevel=.01)
for k in range(14): box("rds", (.005, .03, .4), (xl + .213, 7.7 + k * .11, .42), dark)                        # 窓下の暖房
# 天井：エアコン・プロジェクター・蛍光灯のわく・感知器
box("ac", (.85, .85, .03), (CX - 1.5, 7.6, RH - .015), white, bevel=.008); box("ac2", (.5, .5, .034), (CX - 1.5, 7.6, RH - .017), mat("acg", srgb("#b9bab6"), rough=.8))
for sx, sy, w_, h__ in ((0, .34, .6, .05), (0, -.34, .6, .05), (.34, 0, .05, .6), (-.34, 0, .05, .6)): box("acs", (w_, h__, .036), (CX - 1.5 + sx, 7.6 + sy, RH - .018), dark)
for y in (5.2, 8.4): box("lfr", (1.5, .5, .035), (CX, y, RH - .03), white, bevel=.006); box("lfp", (1.38, .38, .04), (CX, y, RH - .031), M["panel"])
ball("smk", (.07, .07, .03), (CX - .2, 9.4, RH - .02), white)
# 机（前の列の左）：いす・置き忘れの本とペン
DX, DY = CX + 0.0, 6.12
box("d2", (1.7, .5, .035), (DX, DY, .72), M["desk"], bevel=.006); box("d2p", (1.55, .02, .4), (DX, DY + .2, .5), M["desk"])
for sx in (-.78, .78): box("d2l", (.035, .42, .7), (DX + sx, DY, .35), M["leg"])
for sx in (-.4, .4): box("c2", (.4, .38, .03), (DX + sx, DY - .42, .43), M["seat"], bevel=.01); box("c2b", (.4, .03, .34), (DX + sx, DY - .6, .68), M["seat"], bevel=.01); box("c2l", (.03, .03, .43), (DX + sx, DY - .42, .215), M["leg"])
for k, c in enumerate(["#c5533f", "#3f6fa8", "#e4c25a"]): box("bk", (.26, .19, .03), (DX + .45, DY, .755 + k * .031), mat(f"bk{k}", srgb(c), rough=.7), rot=(0, 0, Rd(k * 9 - 8)), bevel=.003)
# あかり：黒板灯だけ付いている（字が自然に読める）＋窓の月あかり
box("bl", (2.6, .1, .07), (CX - .4, RD - .42, 2.52), white, bevel=.01)
for sx in (-1, 1): box("bla", (.03, .42, .03), (CX - .4 + sx * 1.1, RD - .21, 2.53), steel)
bpy.ops.object.light_add(type="AREA", location=(CX - .4, RD - .42, 2.47), rotation=(Rd(38), 0, 0)); BL = bpy.context.object; BL.data.shape = "RECTANGLE"; BL.data.size = 2.5; BL.data.size_y = .08; BL.data.energy = 26; BL.data.color = (1.0, .93, .8)
N = 6; AX = CX + 1.3
TG = [(CX - 2.0, 9.75)] + [(CX - 1.75 + i * 0.64, 8.55 + 0.3 * (i % 2)) for i in range(1, N)]
CAST = []
for n in range(N):
    st = stand(n, 40 + n * 7, M); CAST.append(st)
for n, c in enumerate(["#b9e6c9", "#a9d4ff", "#ffb3a7", "#ffe08a", "#d6c2ff", "#ffc9de"]): tint(f"cl{n}", c)
def path(n, t):
    """t 秒のときの (x, y, 向き度, 歩いているか)。向き 0＝黒板のほう（背中がカメラ）"""
    s = 1.5 + n * 0.45; tx, ty = TG[n]
    P = [(AX, 4.3), (AX, 6.3), (tx, ty)]; L = [2.0, math.hypot(tx - AX, ty - 6.3)]; T = 3.0; tot = sum(L)
    def along(u):
        d = max(0.0, min(1.0, u)) * tot
        if d <= L[0]: return P[0][0], P[0][1] + d, 0.0
        k = (d - L[0]) / L[1]; return P[1][0] + (tx - P[1][0]) * k, P[1][1] + (ty - P[1][1]) * k, math.degrees(math.atan2(-(tx - AX), ty - 6.3))
    if t < 9.8 + (5 - n) * 0.09:
        u = (t - s) / T; x, y, a = along(u)
        if n == 0 and t >= CH0: q = min(len(TXT) - 1.001, max(0.0, (t - CH0) / CHD)); i = int(q); x = CPOS[i][0] + (CPOS[i + 1][0] - CPOS[i][0]) * ez(q - i) - 0.42; a = 0.0
        return x, y, (a if u < 1 else 0.0), 0.0 < u < 1.0
    u = 1 - (t - 9.8 - (5 - n) * 0.09) / 0.95; x, y, a = along(u)                   # 逃げる：来た道を速くもどる
    if n == 0 and u > L[0] / tot: x0 = CPOS[-1][0] - 0.42; k = (max(0.0, min(1.0, u)) * tot - L[0]) / L[1]; x = P[1][0] + (x0 - P[1][0]) * k
    return x, y, 180.0, True
def kf(o, p, F): o.keyframe_insert(p, frame=F)
CAMP = (CX + 2.7, 5.6, 2.7)
for F in range(0, F1 + 1):
    t = F / FPS
    for k, c in enumerate(CHARS): c.hide_render = t < CH0 + (k + 0.6) * CHD; c.keyframe_insert("hide_render", frame=F)
    look = ez((t - 7.9) / 0.35); bow = ez((t - 8.45) / 0.35) * (1 - ez((t - 9.25) / 0.3)); 
    for n, st in enumerate(CAST):
        x, y, a, walk = path(n, t); ph = n * 1.7; run = t >= 9.8 + (5 - n) * 0.09
        if x is None: continue
        toCam = math.degrees(math.atan2(-(CAMP[0] - x), CAMP[1] - y))            # カメラのほうを向く角度（顔は +y が正面）
        if not run and not walk: a = a + ((toCam - a + 180) % 360 - 180) * (look if n else ez((t - 8.0) / 0.3))
        bob = abs(math.sin(t * (13 if run else 6.5) + ph)) * (0.12 if run else 0.05) if walk else 0.0
        notice = 0.16 * math.sin(max(0.0, min(1.0, (t - 7.6) / 0.25)) * math.pi) if n == 3 else 0.0
        r = st["root"]; r.location = (x, y, 0.505 + bob + notice); r.rotation_euler = (Rd(-36 * bow), 0, Rd(a)); kf(r, "location", F); kf(r, "rotation_euler", F)
        a0, a1 = st["arms"]; sw = math.sin(t * (13 if run else 6.5) + ph) * (55 if run else 16) if walk else 0.0
        wr = (n == 0 and CH0 <= t < CH0 + CHD * len(TXT) + 0.1)
        a0.rotation_euler = (Rd(sw), Rd(12), 0); a1.rotation_euler = (Rd(-sw) if not wr else Rd(150 + 18 * math.sin(t * 22)), Rd(-12), 0)
        for o in (a0, a1): kf(o, "rotation_euler", F)
        hy = 0.0
        if n == 3 and 7.55 <= t < 8.1 and not walk: hy = 0.0
        st["head"].rotation_euler = (Rd(-10 * (look if not walk and not run else 0)), 0, Rd((25 * math.sin(t * 2.2 + ph)) if walk and not run else 0)); kf(st["head"], "rotation_euler", F)
cam, focus = camera(sc, lens=19, fstop=11)
for F in (0, F1): key_cam(cam, focus, F, CAMP, (CX - 0.35, 9.3, 0.55), 19)
render(sc, args[0], OUT, F1, args)
