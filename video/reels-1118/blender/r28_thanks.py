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
chibi_lib.QUALITY.update(pct=int(os.environ.get("R28_PCT", "100")), samples=int(os.environ.get("R28_SMP", "20")), world="#0c1220", world_strength=0.15, exposure=0.55)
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
FNT = bpy.data.fonts.load(FONT); TXT = "今年もありがとう"; CH0, CHD = 5.0, 0.3; CHARS = []
# 黒板の字：2行にして大きく、白く光らせる（2026-12-30 運営「黒板の字が見ずらい」）
CHK = mat("chalkw", srgb("#ffffff"), rough=0.8, emit=srgb("#ffffff"), strength=1.3)
CPOS = [(CX - 0.75 + (k - 1) * 0.8, 1.86) for k in range(3)] + [(CX - 0.75 + (k - 2) * 0.74, 1.2) for k in range(5)]
for k, c in enumerate(TXT):
    bpy.ops.object.text_add(location=(CPOS[k][0], RD - 0.035, CPOS[k][1]), rotation=(Rd(90), 0, 0)); t = bpy.context.object
    t.data.body = c; t.data.font = FNT; t.data.size = 0.7; t.data.align_x = "CENTER"; t.data.align_y = "CENTER"; t.data.extrude = 0.004; t.data.materials.append(CHK); CHARS.append(t)
N = 6; AX = CX + 1.3
TG = [(CX - 2.0, 9.75)] + [(CX - 1.5 + i * 0.75, 8.5 + 0.25 * (i % 2)) for i in range(1, N)]
CAST = []
for n in range(N):
    st = stand(n, 40 + n * 7, M); CAST.append(st)
for n, c in enumerate(["#b9e6c9", "#a9d4ff", "#ffb3a7", "#ffe08a", "#d6c2ff", "#ffc9de"]): tint(f"cl{n}", c)
def path(n, t):
    """t 秒のときの (x, y, 向き度, 歩いているか)。向き 0＝黒板のほう（背中がカメラ）"""
    s = 1.5 + n * 0.45; tx, ty = TG[n]
    P = [(AX, -0.6), (AX, 6.3), (tx, ty)]; L = [6.9, math.hypot(tx - AX, ty - 6.3)]; T = 3.0; tot = sum(L)
    def along(u):
        d = max(0.0, min(1.0, u)) * tot
        if d <= L[0]: return P[0][0], P[0][1] + d, 0.0
        k = (d - L[0]) / L[1]; return P[1][0] + (tx - P[1][0]) * k, P[1][1] + (ty - P[1][1]) * k, math.degrees(math.atan2(-(tx - AX), ty - 6.3))
    if t < 9.8 + n * 0.04:
        u = (t - s) / T; x, y, a = along(u)
        if n == 0 and t >= CH0: q = min(len(TXT) - 1.001, max(0.0, (t - CH0) / CHD)); i = int(q); x = CPOS[i][0] + (CPOS[i + 1][0] - CPOS[i][0]) * ez(q - i) - 0.35; a = 0.0
        return x, y, (a if u < 1 else 0.0), 0.0 < u < 1.0
    u = 1 - (t - 9.8 - n * 0.04) / 0.95; x, y, a = along(u)                   # 逃げる：来た道を速くもどる
    if n == 0 and u > L[0] / tot: x0 = CPOS[-1][0] - 0.35; k = (max(0.0, min(1.0, u)) * tot - L[0]) / L[1]; x = P[1][0] + (x0 - P[1][0]) * k
    return x, y, 180.0, True
def kf(o, p, F): o.keyframe_insert(p, frame=F)
CAMP = (CX + 2.7, 5.6, 2.7)
for F in range(0, F1 + 1):
    t = F / FPS
    for k, c in enumerate(CHARS): c.hide_render = t < CH0 + (k + 0.6) * CHD; c.keyframe_insert("hide_render", frame=F)
    look = ez((t - 7.9) / 0.35); bow = ez((t - 8.45) / 0.35) * (1 - ez((t - 9.25) / 0.3)); run = t >= 9.8
    for n, st in enumerate(CAST):
        x, y, a, walk = path(n, t); ph = n * 1.7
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
