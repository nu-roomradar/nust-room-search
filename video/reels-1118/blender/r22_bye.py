"""リール25「またね」（2026-12-16 運営「1、5作って」の 1。テスト運用の最終日 12/19 に出す）の 3D。24コマ/秒、0〜383コマ（16.0秒）。
  <blendervenv>/bin/python blender/r22_bye.py preview 1.5,3.0,4.6,6.3,8.5,11.0,12.5,14.0,15.6
  <blendervenv>/bin/python blender/r22_bye.py render [はじめ おわり]        # → frames22/
A   0〜95 ：教室にみんなが集合。手をふる。黒板に「ありがとう！」。教卓にはリール24の校舎の模型
B  96〜167：先生に寄る。「じろり…」→ まゆがゆるんで、にこっ。手をふる
C 168〜239：みんなでおじぎ
D 240〜311：だれもいない教室。あかりが順に消えて、夜の色になる
E 312〜383：暗い教室で、模型にゆっくり寄る。窓がひとつだけ、ぽっと灯る
          （これからへの伏線。2026-12-16 運営「もうちょっと強い伏線」。約束の言葉は入れない）
文字は HTML（r22.html）で重ねる。"""
import bpy, math, os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
from story_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.environ.get("R22_OUT") or os.path.join(HERE, "..", "frames22"); FPS = 24; F1 = 383
chibi_lib.QUALITY.update(pct=int(os.environ.get("R22_PCT", "100")), samples=int(os.environ.get("R22_SMP", "16")))
sc, M = init(FPS)
classroom(M, back_wall=True, rows=3)
for k in range(3):                                                # 黒板の横線がふちにはみ出すので、短くして内側へ（2026-12-17 運営）
    o = bpy.data.objects[f"ch{k}"]; o.scale.x = 0.7; o.location.x = 0.72   # box() は位置を形に焼きこむので、原点は教室の原点。0.7倍にちぢめてから 0.72 右へ＝中心 x 2.75、幅は元の7割
LIGHTS = [o for o in bpy.data.objects if o.type == "LIGHT"]; E0 = {o.name: o.data.energy for o in LIGHTS}
CX = 1.6
# 黒板の文字
bpy.ops.object.text_add(location=(CX - 0.75, RD - 0.03, 1.62), rotation=(Rd(90), 0, 0)); t = bpy.context.object
t.data.body = "ありがとう！"; t.data.font = bpy.data.fonts.load(FONT); t.data.size = 0.72; t.data.align_x = "CENTER"; t.data.align_y = "CENTER"; t.data.extrude = 0.002; t.data.materials.append(M["chalk"])
# 教卓の上の模型（リール24と同じ）
LX, LY = CX + 2.9, RD - 1.2
MS, MA = 0.8, Rd(180 + 14); C0 = empty((LX - 0.02, LY, 1.0)); C0.scale = (MS, MS, MS); C0.rotation_euler = (0, 0, MA); G = mini_campus(C0); W = G["W"]
def mw(p): return (LX - 0.02 + MS * (p[0] * math.cos(MA) - p[1] * math.sin(MA)), LY + MS * (p[0] * math.sin(MA) + p[1] * math.cos(MA)), 1.0 + MS * p[2])   # 模型の中の位置 → 教室の位置
GLOWS = [(("T", 12), 0, 9.0)]                 # 灯る窓：(どこ, 何コマ目から, 強さ)。1つだけ（2026-12-16 運営「1個のライトがつくだけでいい」。はじめは3つに増やしていた）
GL = []
for key, v0, st_ in GLOWS:
    q = (TX, 0.16, G["fz"][key]) if key[0] == "T" else (IX + 0.02, 0.14, 0.025 + 15 * K)
    bpy.ops.object.light_add(type="POINT", location=mw(q)); L_ = bpy.context.object; L_.data.color = (1.0, 0.78, 0.45); L_.data.shadow_soft_size = 0.05; GL.append(L_)
TN = tiny(70, 33, M, C0, (TX - 0.05, 0.085, G["tt"] + 0.004), s=0.045)                     # タワーの屋上の小さな子（最後に手をふる）

# みんな（顔は -y＝カメラのほう）。3列に8人。前のまん中がいつもの子、右はしが先生
POS = [(CX - 0.9, 7.0), (CX - 0.25, 6.95), (CX + 0.4, 7.0), (CX - 1.2, 7.6), (CX - 0.55, 7.65), (CX + 0.1, 7.6), (CX - 0.9, 8.25), (CX - 0.2, 8.3)]
CAST = []
for n, (x, y) in enumerate(POS):
    st = stand(n, 40 + n * 7, M); st["p"] = (x, y); CAST.append(st)
for n, c in enumerate(["#a9d4ff", "#b9e6c9", "#ffb3a7", "#ffe08a", "#d6c2ff", "#ffc9de", "#9fdcd6", "#a9d4ff"]): tint(f"cl{n}", c)   # 服の色をばらけさせる（まん中の子はいつもの緑）
tint("hr1", "#4a3428")
PX, PY = CX + 1.05, 7.45
PR = teacher(60, M); PR["p"] = (PX, PY)
PR["smile"] = ball("psmile", (0.03, 0.008, 0.01), (0, 0.2 * 0.955, -0.105), mat("mouth", srgb("#b8505a"), rough=0.6), PR["head"])

B, C, D, E = 96, 168, 240, 312
def kf(o, path, F): o.keyframe_insert(path, frame=F)
for F in range(0, F1 + 1):
    bow = ez((F - C - 14) / 12) * (1 - ez((F - C - 44) / 12))
    gone = F >= D
    for n, st in enumerate(CAST + [PR]):
        x, y = st["p"]; ph = n * 1.3
        hop = max(0.0, math.sin(F * 0.26 + ph)) ** 2 * (1 - ez((F - 70) / 16)) if st is not PR else 0.0
        r = st["root"]; r.location = (x, y, -60) if gone else (x, y, 0.505 + 0.07 * hop); r.rotation_euler = (Rd(-38 * bow), 0, Rd(180 + (x - CX) * -6)); kf(r, "location", F); kf(r, "rotation_euler", F)
        wave = (1 - ez((F - C + 6) / 10)) if st is not PR else 0.78 * ez((F - B - 44) / 8) * (1 - ez((F - C + 6) / 10))
        a0, a1 = st["arms"]
        a0.rotation_euler = (0, Rd(12 + wave * (138 + 24 * math.sin(F * 0.5 + ph))), 0); a1.rotation_euler = (0, Rd(-12 - (wave * (138 + 24 * math.sin(F * 0.5 + ph + 1.5)) if n % 3 == 0 and st is not PR else 0)), 0)
        for o in (a0, a1): kf(o, "rotation_euler", F)
        st["head"].rotation_euler = (0, Rd(7 * math.sin(F * 0.2 + ph) * (1 - bow)) if st is not PR else 0, 0); kf(st["head"], "rotation_euler", F)
    # 先生：じろり（B の前半）→ にこっ
    sm = ez((F - B - 34) / 10)
    for sx, b in PR["brows"]: b.rotation_euler = (0, Rd(-sx * 30 * (1 - sm) + sx * 12 * sm), 0); b.location.z = 0.04 + 0.022 * sm; kf(b, "rotation_euler", F); kf(b, "location", F)
    for e in PR["eyes"]: e.scale = (0.022 + 0.008 * sm, 0.012, 0.03 * (1 - 0.82 * sm)); kf(e, "scale", F)
    PR["smile"].scale = (0.012 + 0.03 * sm, 0.008, 0.004 + 0.008 * sm); kf(PR["smile"], "scale", F)
    lean = ez((F - B) / 8) * (1 - sm)
    PR["head"].rotation_euler = (Rd(-10 * lean + 5 * math.sin(F * 0.3) * sm), 0, 0); kf(PR["head"], "rotation_euler", F)
    # あかり：D で奥から順に消える。窓の外は夕方 → 夜
    for o in LIGHTS:
        if o in GL: continue
        k = ez((F - D - 14 - (10 * (2 - min(2, int(o.location.y // 3.2))) if o.data.size < 1.5 else 34)) / (6 if o.data.size < 1.5 else 30))
        o.data.energy = E0[o.name] * (1 - k) + (34.0 if o.data.size >= 1.5 else 0.0) * k; o.data.keyframe_insert("energy", frame=F)
    night = ez((F - D - 14) / 44)
    emit_key(M["panel"], 2.5 * (1 - ez((F - D - 14) / 30)), F); emit_key(M["sky"], 1.2 - 0.75 * night, F)
    pc = M["sky"].node_tree.nodes["Principled BSDF"].inputs["Emission Color"]; a, b_ = srgb("#ffd9a0"), srgb("#5f7fd0"); pc.default_value = (*[u + (v - u) * night for u, v in zip(a, b_)], 1); pc.keyframe_insert("default_value", frame=F)
    # 模型の窓がひとつ灯る（ちらちらっ → ぽっ）
    for (key, v0, st_), L_ in zip(GLOWS, GL):
        v = F - E - 14 - v0; g = 0.0 if v < 0 else (0.5 if v in (0, 1, 4, 5) else 0.0) if v < 9 else ez((v - 9) / 10)
        emit_key(W[key], st_ * g, F); L_.data.energy = 0.18 * st_ * g; L_.data.keyframe_insert("energy", frame=F)
    wv = 0.0                                                         # 屋上の子は手をふらない（あかり1つだけを見せる）
    TN["arms"][0].rotation_euler = (0, Rd(12 + wv * (140 + 22 * math.sin(F * 0.55))), 0); TN["arms"][1].rotation_euler = (0, Rd(-12), 0)
    for o in TN["arms"]: kf(o, "rotation_euler", F)

cam, focus = camera(sc, fstop=4.0)
MC = mw((0.0, 0.0, 0.3)); MT = mw((TX, 0.0, G["fz"][("T", 12)]))
for F in range(0, F1 + 1):
    if F < B: k = F / 95; key_cam(cam, focus, F, (CX - 0.1, 4.0 + 0.35 * k, 1.62), (CX - 0.1, 7.5, 0.98), 24)
    elif F < C: k = (F - B) / 71; key_cam(cam, focus, F, (PX - 0.2, PY - 2.3 + 0.3 * ez(k * 1.4), 1.2), (PX, PY, 1.12), 62)
    elif F < D: k = (F - C) / 71; key_cam(cam, focus, F, (CX - 0.1, 4.35 - 0.25 * k, 1.62), (CX - 0.1, 7.5, 0.95), 24)
    elif F < E: k = (F - D) / 71; key_cam(cam, focus, F, (CX - 0.1, 4.1 - 0.3 * k, 1.62), (CX + 0.3, 7.5, 1.05), 24)
    else: k = ez((F - E) / 71); key_cam(cam, focus, F, (MC[0] - 0.25 + 0.2 * k, MC[1] - 1.75 + 0.4 * k, 1.42), (MC[0] + (MT[0] - MC[0]) * 0.5 * k, MC[1], MC[2] + 0.02), 40)
for o in (cam, focus):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
render(sc, args[0], OUT, F1, args)
