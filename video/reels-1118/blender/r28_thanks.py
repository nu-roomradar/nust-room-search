"""リール39「今年一年、ありがとう。」3D版（2026-12-30 運営「今年はとりあえず3Dの方で行こう 作り込んで」）。24コマ/秒、0〜251コマ（10.5秒）。r22_bye.py の教室とみんなを元にした。
  <blendervenv>/bin/python blender/r28_thanks.py preview 1.0,3.0 ／ render [はじめ おわり]   → frames28/
A 0〜83 みんなが手をふる（黒板「2026 ありがとう！」・旗）／B 84〜143 先生「じろり…にこっ」／C 144〜203 みんなでおじぎ／D 204〜251 ばんざいで跳ねる・紙ふぶき
灯りのともる夜の校舎の絵は使わない（正式な再開まで取っておく）。文字は HTML で重ねる。"""
import bpy, math, os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi_lib
from chibi_lib import *
from story_lib import *
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.environ.get("R28_OUT") or os.path.join(HERE, "..", "frames28"); FPS = 24; F1 = 251
chibi_lib.QUALITY.update(pct=int(os.environ.get("R28_PCT", "100")), samples=int(os.environ.get("R28_SMP", "16")))
sc, M = init(FPS)
classroom(M, back_wall=True, rows=3)
for k in range(3):                                                # 黒板の横線がふちにはみ出すので、短くして内側へ（2026-12-17 運営）
    o = bpy.data.objects[f"ch{k}"]; o.scale.x = 0.7; o.location.x = 0.72   # box() は位置を形に焼きこむので、原点は教室の原点。0.7倍にちぢめてから 0.72 右へ＝中心 x 2.75、幅は元の7割
CX = 1.6
FNT = bpy.data.fonts.load(FONT)
def chalk(txt, x, z, size):
    bpy.ops.object.text_add(location=(x, RD - 0.03, z), rotation=(Rd(90), 0, 0)); t = bpy.context.object
    t.data.body = txt; t.data.font = FNT; t.data.size = size; t.data.align_x = "CENTER"; t.data.align_y = "CENTER"; t.data.extrude = 0.002; t.data.materials.append(M["chalk"]); return t
chalk("ありがとう！", CX - 0.75, 1.66, 0.6); y26 = chalk("2026年", CX - 0.75, 2.03, 0.32); y26.data.materials[0] = mat("chalky", srgb("#ffe08a"), rough=0.9)
# 黒板の上の三角の旗
FL = ["#ff8f7a", "#ffd166", "#8fd6a3", "#8ec5ff", "#d6b3ff"]
for k in range(13):
    x = CX - 2.25 + k * 0.375; z = 2.68 - 0.12 * math.sin(k / 12 * math.pi)
    f = box(f"flag{k}", (0.24, 0.006, 0.24), (x, RD - 0.06, z), mat(f"fl{k}", srgb(FL[k % 5]), rough=0.8), rot=(0, Rd(45), 0)); f.scale = (0.75, 1, 1)
box("string", (4.7, 0.004, 0.012), (CX, RD - 0.055, 2.76), M["chalk"])
POS = [(CX - 0.9, 7.0), (CX - 0.25, 6.95), (CX + 0.4, 7.0), (CX - 1.2, 7.6), (CX - 0.55, 7.65), (CX + 0.1, 7.6), (CX - 0.9, 8.25), (CX - 0.2, 8.3)]
CAST = []
for n, (x, y) in enumerate(POS):
    st = stand(n, 40 + n * 7, M); st["p"] = (x, y); CAST.append(st)
for n, c in enumerate(["#a9d4ff", "#b9e6c9", "#ffb3a7", "#ffe08a", "#d6c2ff", "#ffc9de", "#9fdcd6", "#a9d4ff"]): tint(f"cl{n}", c)
tint("hr1", "#4a3428")
PX, PY = CX + 1.05, 7.45
PR = teacher(60, M); PR["p"] = (PX, PY)
PR["smile"] = ball("psmile", (0.03, 0.008, 0.01), (0, 0.2 * 0.955, -0.105), mat("mouth", srgb("#b8505a"), rough=0.6), PR["head"])
# 紙ふぶき（D の少し前から降る）
rnd = random.Random(7); CONF = []
CM = [mat(f"cf{k}", srgb(c), rough=0.6) for k, c in enumerate(["#ff6b5e", "#ffd166", "#6fd3a0", "#6db6ff", "#c59bff", "#ffffff"])]
for k in range(170):
    o = box(f"cf{k}", (0.055, 0.035, 0.003), (0, 0, 0), CM[k % 6]); CONF.append((o, CX - 0.2 + rnd.uniform(-2.3, 2.3), rnd.uniform(5.2, 8.6), rnd.uniform(0, 40), rnd.uniform(0.9, 1.5), rnd.uniform(0, 6.3), rnd.uniform(2, 5)))

B, C, D = 84, 144, 204
def kf(o, path, F): o.keyframe_insert(path, frame=F)
for F in range(0, F1 + 1):
    bow = ez((F - C - 10) / 12) * (1 - ez((F - C - 40) / 10))
    jmp = max(0.0, math.sin((F - D - 2) / 22 * math.pi)) if D + 2 <= F <= D + 24 else 0.0
    up = ez((F - D) / 5)
    for n, st in enumerate(CAST + [PR]):
        x, y = st["p"]; ph = n * 1.3
        hop = max(0.0, math.sin(F * 0.26 + ph)) ** 2 * (1 - ez((F - 62) / 16)) if st is not PR else 0.0
        late = max(0.0, math.sin(F * 0.3 + ph)) ** 2 * ez((F - D - 26) / 6) * 0.6
        r = st["root"]; r.location = (x, y, 0.505 + 0.07 * hop + (0.34 if st is not PR else 0.12) * jmp + 0.06 * late); r.rotation_euler = (Rd(-38 * bow), 0, Rd(180 + (x - CX) * -6)); kf(r, "location", F); kf(r, "rotation_euler", F)
        wave = (1 - ez((F - C + 6) / 10)) if st is not PR else 0.78 * ez((F - B - 38) / 8) * (1 - ez((F - C + 6) / 10))
        a0, a1 = st["arms"]
        w0 = 12 + wave * (138 + 24 * math.sin(F * 0.5 + ph)); w1 = 12 + (wave * (138 + 24 * math.sin(F * 0.5 + ph + 1.5)) if n % 3 == 0 and st is not PR else 0)
        w0 = w0 * (1 - up) + (150 + 14 * math.sin(F * 0.6 + ph)) * up; w1 = w1 * (1 - up) + (150 + 14 * math.sin(F * 0.6 + ph + 1)) * up
        a0.rotation_euler = (0, Rd(w0), 0); a1.rotation_euler = (0, Rd(-w1), 0)
        for o in (a0, a1): kf(o, "rotation_euler", F)
        st["head"].rotation_euler = (Rd(-8 * up) if st is not PR else 0, Rd(7 * math.sin(F * 0.2 + ph) * (1 - bow)) if st is not PR else 0, 0); kf(st["head"], "rotation_euler", F)
    sm = ez((F - B - 30) / 10)                                       # 先生：じろり → にこっ
    for sx, b in PR["brows"]: b.rotation_euler = (0, Rd(-sx * 30 * (1 - sm) + sx * 12 * sm), 0); b.location.z = 0.04 + 0.022 * sm; kf(b, "rotation_euler", F); kf(b, "location", F)
    for e in PR["eyes"]: e.scale = (0.022 + 0.008 * sm, 0.012, 0.03 * (1 - 0.82 * sm)); kf(e, "scale", F)
    PR["smile"].scale = (0.012 + 0.03 * sm, 0.008, 0.004 + 0.008 * sm); kf(PR["smile"], "scale", F)
    lean = ez((F - B) / 8) * (1 - sm)
    PR["head"].rotation_euler = (Rd(-10 * lean + 5 * math.sin(F * 0.3) * sm), 0, 0); kf(PR["head"], "rotation_euler", F)
    for o, x, y, d, sp, ph, rs in CONF:                              # 紙ふぶき
        u = (F - (D - 14) - d * 0.55) / 24.0
        if u < 0: o.location = (x, y, -50)
        else: z = 2.95 - sp * u * 1.15; o.location = (x + 0.18 * math.sin(u * 3 + ph), y + 0.1 * math.cos(u * 2.3 + ph), z if z > 0.03 else 0.03)
        o.rotation_euler = (u * rs + ph, u * rs * 0.7, ph); kf(o, "location", F); kf(o, "rotation_euler", F)

cam, focus = camera(sc, fstop=4.0)
for F in range(0, F1 + 1):
    if F < B: k = F / 83; key_cam(cam, focus, F, (CX - 0.1 + 0.25 * (k - 0.5), 3.9 + 0.45 * k, 1.62), (CX - 0.1, 7.5, 1.0), 24)
    elif F < C: k = (F - B) / 59; key_cam(cam, focus, F, (PX - 0.2, PY - 2.3 + 0.3 * ez(k * 1.4), 1.2), (PX, PY, 1.12), 62)
    elif F < D: k = (F - C) / 59; key_cam(cam, focus, F, (CX - 0.1, 4.35 - 0.2 * k, 1.62), (CX - 0.1, 7.5, 0.95), 24)
    else: k = (F - D) / 47; key_cam(cam, focus, F, (CX - 0.1 - 0.15 * k, 4.3 - 0.3 * k, 1.6), (CX - 0.1, 7.5, 1.12 + 0.06 * k), 24)
for o in (cam, focus):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
render(sc, args[0], OUT, F1, args)
