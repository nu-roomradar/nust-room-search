"""リール24「ちいさな校舎ツアー」・リール25「またね」で共通に使う部品（2026-12-16）。
立つ人形（2本足）・机にのる校舎の模型・光の強さを時間で変える小さな道具。
模型は about ページの模型と同じ考え方（公開されている階数をもとにした模式図。実測ではない）。船橋校舎は入れない。"""
import bpy, math, random
from chibi_lib import *
Rd = math.radians


def tint(name, col):
    bpy.data.materials[name].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*srgb(col)[:3], 1)


def arms(i, R0, z):
    out = []
    for sx in (-1, 1):
        ap = empty((sx * 0.2, 0, z), R0); ball(f"ar{i}{sx}", (0.05, 0.055, 0.14), (0, 0, -0.12), bpy.data.materials[f"cl{i}"], ap); ball(f"hd{i}{sx}", (0.048, 0.048, 0.048), (0, 0, -0.26), bpy.data.materials[f"sk{i}"], ap); out.append(ap)
    return out


def stand(i, seed, M, parent=None):
    """2本足で立つ人形。足の裏が z=0 になるよう root を 0.505 に置く。返り値に legs・arms を足す"""
    st = person(i, 0, 0, 0.505, random.Random(seed), M, parent=parent, standing=True)
    bpy.data.objects.remove(bpy.data.objects[f"leg{i}"], do_unlink=True)
    R0 = st["root"]; pm = bpy.data.materials[f"lg{i}"]; sh = mat(f"shoe{i}", srgb("#f4f1ea"), rough=0.6)
    ball(f"hip{i}", (0.185, 0.16, 0.13), (0, 0, -0.07), pm, R0); st["legs"] = []
    for sx in (-1, 1):
        lp = empty((sx * 0.085, 0, -0.14), R0); ball(f"lg{i}{sx}", (0.07, 0.075, 0.17), (0, 0, -0.15), pm, lp); ball(f"sh{i}{sx}", (0.08, 0.12, 0.055), (0, 0.035, -0.31), sh, lp); st["legs"].append(lp)
    st["arms"] = arms(i, R0, 0.38)
    return st


def teacher(i, M, parent=None):
    """先生っぽい人（リール23と同じ見た目：白髪まじり・こい色の上着・ひげ・めがね・まゆ）。brows を返り値に足す"""
    PR = stand(i, 77, M, parent); tint(f"cl{i}", "#3d4558"); tint(f"hr{i}", "#b9bcc4"); tint(f"lg{i}", "#2c3140")
    for nm in (f"bun{i}", f"tw{i}-1", f"tw{i}1", f"ah{i}"):
        if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm], do_unlink=True)
    brow_m = mat("brow", srgb("#2e3036"), rough=0.7); PR["brows"] = []
    for sx in (-1, 1): PR["brows"].append((sx, box(f"brow{sx}", (0.095, 0.02, 0.026), (sx * 0.075, 0.2 * 0.96, 0.04), brow_m, rot=(0, Rd(-sx * 30), 0), parent=PR["head"])))
    ball("stache", (0.06, 0.02, 0.018), (0, 0.2 * 0.95, -0.085), bpy.data.materials[f"hr{i}"], PR["head"])
    for sx in (-1, 1): box(f"gl{sx}", (0.075, 0.008, 0.055), (sx * 0.075, 0.2 * 0.99, -0.015), mat(f"glass{sx}", srgb("#dfe9f5"), rough=0.15), bevel=0.01, parent=PR["head"])
    return PR


def emit_key(m, s, F):
    p = m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]; p.default_value = s; p.keyframe_insert("default_value", frame=F)


K = 0.0072                                   # 模型の縮尺（タワー・スコラ 約83m → 約60cm）
TX, IX, PLX = -0.27, 0.36, 0.011              # タワー・スコラ／駿河台校舎1号館／広場（CST SPHERE）の中心（模型の中の x）


def mini_campus(parent, lit=()):
    """机にのる駿河台の校舎の模型。about ページの模型（assets/lp/rr-campus3d.js の buildTower・buildIchi）と同じ寸法を写した
    （2026-12-16 運営「校舎はディティール含め駿河台だとわかるように」）。
    タワー・スコラ：18階、ガラスの外壁、たての桟、階ごとに向きが変わるななめの制振ブレース、1階の柱とひさし、屋上の緑、広場の多面体（CST SPHERE）。
    1号館：7階、通り側のガラスと桟、6階のホールの帯とフィン、3〜5階にはり出したガラスの箱、左はしの吹き抜けのジグザグ階段。
    parent（empty）の原点が台の底の中心。正面は +y。lit は最初から光らせる階 [('T', 階), ('I', 階)]。
    返り値：W＝{('T'|'I', 階): ガラスの材質}、fz＝{同じ鍵: その階の中心の高さ}、tt・it＝屋上の高さ、Z0＝地面の高さ"""
    paper = mat("m_paper", srgb("#ece7db"), rough=0.7); frame = mat("m_frame", srgb("#474c56"), rough=0.5); base = mat("m_base", srgb("#262a33"), rough=0.5)
    road = mat("m_road", srgb("#3a3f4a"), rough=0.8); green = mat("m_green", srgb("#6fae6a"), rough=0.9); damper = mat("m_damper", srgb("#c9c2b2"), rough=0.4, metal=0.5)
    plaza = mat("m_plaza", srgb("#8d939c"), rough=0.7); steel = mat("m_steel", srgb("#dfe3e8"), rough=0.18, metal=1.0)
    Z0 = 0.025; W = {}; FZ = {}
    box("mbase", (1.08, 0.54, 0.025), (0.07, 0.0, 0.0125), base, bevel=0.004, parent=parent); box("mroad", (1.04, 0.06, 0.002), (0.07, 0.22, 0.026), road, parent=parent)
    def glass(tag, f):
        m = mat(f"mwin{tag}{f}", srgb("#7f90a8"), rough=0.2, emit=srgb("#ffc97a"), strength=5.0 if (tag, f) in lit else 0.0); W[(tag, f)] = m; return m
    def mk(ox, sg):
        def B(m, w, h, d, x, yb, z, rot=None, bevel=0.0):      # 元の模型と同じ並び：幅・高さ・奥行き、x・下の高さ・z（m 単位）
            return box("mm", (w * K, d * K, h * K), (ox + x * K, sg * z * K, Z0 + (yb + h / 2) * K), m, rot=rot, bevel=bevel, parent=parent)
        return B
    # ── タワー・スコラ ──
    B = mk(TX, -1); hw, hd = 22, 16
    fl = [(1, 0, 6)]; y = 6
    for f in range(2, 6): fl.append((f, y, y + 4.4)); y += 4.4
    for f in range(6, 19): fl.append((f, y, y + 4.3)); y += 4.3
    top = y
    B(glass("T", 1), 41, 6, 29, 0, 0, 0); FZ[("T", 1)] = Z0 + 3 * K
    for i in range(7):
        x = -hw + 0.6 + i * (44 - 1.2) / 6
        for z in (-hd + 0.6, hd - 0.6): B(frame, 0.9, 6, 0.9, x, 0, z)
    for i in range(1, 4):
        z = -hd + 0.6 + i * (32 - 1.2) / 4
        for x in (-hw + 0.6, hw - 0.6): B(frame, 0.9, 6, 0.9, x, 0, z)
    B(frame, 18, 0.5, 5, 0, 5.3, -hd - 2.5)                                   # 入口のひさし
    for f, y0, y1 in fl[1:]:
        B(frame, 44, 0.9, 32, 0, y0, 0); B(glass("T", f), 43.5, y1 - y0 - 0.9, 31.5, 0, y0 + 0.9, 0); FZ[("T", f)] = Z0 + (y0 + y1 + 0.9) / 2 * K
    H = top - 6; nx, nz = 24, 18
    for i in range(nx + 1):
        for z in (-hd, hd): B(frame, 0.28, H, 0.6, -hw + i * 44 / nx, 6, z)
    for i in range(1, nz):
        for x in (-hw, hw): B(frame, 0.6, H, 0.28, x, 6, -hd + i * 32 / nz)
    sx, sz = 44 / nx, 32 / nz
    for f, y0, y1 in fl[1:]:                                                  # ななめの制振ブレース（階ごとに向きが入れかわる）
        h = y1 - y0 - 0.9; sgn = 1 if f % 2 else -1
        bw = 2 * sx; L = math.hypot(bw, h); a = math.atan2(h, bw) * sgn
        for bx_ in (-hw + 2 * sx, hw - 2 * sx):
            B(damper, L, 0.34, 0.18, bx_, y0 + 0.9 + h / 2 - 0.17, -hd + 0.13, rot=(0, -a, 0)); B(damper, L, 0.34, 0.18, bx_, y0 + 0.9 + h / 2 - 0.17, hd - 0.13, rot=(0, a, 0))
        bw = 2 * sz; L = math.hypot(bw, h); a = math.atan2(h, bw) * sgn
        for x_, s_ in ((-hw + 0.13, 1), (hw - 0.13, -1)): B(damper, 0.18, 0.34, L, x_, y0 + 0.9 + h / 2 - 0.17, 0, rot=(a * s_, 0, 0))
    B(damper, 8, 3.2, 0.3, 0, 6.95, -hd - 0.05)
    B(frame, 44, 0.9, 32, 0, top, 0); pY = top + 0.9
    for z in (-hd + 0.25, hd - 0.25): B(frame, 44, 2, 0.5, 0, pY, z)
    for x in (-hw + 0.25, hw - 0.25): B(frame, 0.5, 2, 31, x, pY, 0)
    B(paper, 14, 2, 10, 9, pY, 4); B(paper, 7, 2.5, 6, -13, pY, -7); B(green, 18, 0.5, 11, -7, pY, 7); B(green, 10, 0.5, 7, 11, pY, -8)
    tt = Z0 + pY * K
    # ── 広場と CST SPHERE（多面体） ──
    Bp = mk(PLX, -1); Bp(plaza, 30, 0.16, 50, 0, 0, -1); Bp(frame, 3.4, 0.6, 3.4, 0, 0.16, -1)
    for z in range(-23, 24, 5): Bp(frame, 30, 0.04, 0.12, 0, 0.17, z - 1)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=2.5 * K, location=(PLX, 1 * K, Z0 + (0.76 + 2.4) * K), rotation=(0.35, 0.1, 0.5)); o = bpy.context.object; o.data.materials.append(steel); o.parent = parent
    for x, z in ((-7, -13), (7, -13), (-7, 15), (7, 15)): Bp(frame, 6, 0.45, 0.9, x, 0, z)
    # ── 駿河台校舎 1号館 ──
    B = mk(IX, 1); hw, hd = 29, 12
    fl = [(1, 0, 5), (2, 5, 9.2), (3, 9.2, 13.4), (4, 13.4, 17.6), (5, 17.6, 21.8), (6, 21.8, 28.8), (7, 28.8, 32.8)]; top = 32.8
    for f, y0, y1 in fl:
        if f > 1: B(frame, 58, 0.8, 24, 0, y0, 0)
        gy = y0 + 0.8 if f > 1 else y0
        B(glass("I", f), 57.5, y1 - gy, 23.5, 0, gy, 0); FZ[("I", f)] = Z0 + (gy + y1) / 2 * K
    B(paper, 58.6, top, 0.6, 0, 0, -hd - 0.05)
    for k in (-1, 1): B(paper, 0.6, top, 24, k * (hw + 0.05), 0, 0)
    for i in range(39): B(frame, 0.22, top, 0.5, -hw + i * 58 / 38, 0, hd)
    for f, y0, y1 in fl:
        if f < 2 or f == 6: continue
        h = y1 - y0 - 0.8; sgn = 1 if f % 2 else -1; L = math.hypot(3.05, h)
        for x in (-17.6, 2.3, 18.3): B(damper, L, 0.3, 0.16, x, y0 + 0.8 + h / 2 - 0.15, hd - 0.13, rot=(0, -math.atan2(h, 3.05) * sgn, 0))
    B(paper, 57, 6.2, 0.5, 0, 22.6, hd + 0.1)                                 # 6階のホールの帯とフィン
    for i in range(47): B(frame, 0.16, 6.2, 0.5, -hw + 0.5 + i * 57 / 46, 22.6, hd + 0.55)
    gz = hd + 1.1                                                             # 3〜5階のガラスの箱
    B(glass("I", "g"), 30, 12.6, 1.9, 3, 9.2, gz); B(frame, 30.6, 0.45, 2.2, 3, 21.8, gz); B(frame, 30.6, 0.45, 2.2, 3, 8.75, gz)
    for i in range(11): B(frame, 0.2, 12.6, 0.3, -12 + i * 3, 9.2, gz + 0.95)
    for yy in (13.4, 17.6): B(frame, 30, 0.28, 0.3, 3, yy - 0.14, gz + 0.95)
    ax, az = -25.5, hd + 1.2                                                  # 吹き抜けのジグザグ階段
    B(glass("I", "a"), 7, 28.8, 2.2, ax, 0, az); B(frame, 7.4, 0.5, 2.5, ax, 28.8, az)
    for f in range(5):
        y0, y1 = fl[f][1], fl[f + 1][1]; d = -1 if f % 2 else 1
        for i in range(9): t = (i + 0.5) / 9; B(frame, 0.62, 0.3, 0.9, ax + d * (-2.6 + 5.2 * t), y0 + (y1 - y0) * t - 0.15, az + 1.2)
        B(frame, 1.4, 0.3, 1.0, ax + d * 2.7, y1 - 0.15, az + 1.2)
    B(frame, 14, 0.4, 3.5, 12, 4.5, hd + 1.75)
    B(frame, 58.7, 0.6, 24.4, 0, top, 0); rY = top + 0.6
    for z in (hd, -hd): B(frame, 58.7, 1.2, 0.4, 0, rY, z)
    B(frame, 8, 2.2, 5, -10, rY, -6); B(frame, 5, 1.6, 4, 6, rY, -8); B(paper, 6, 3, 5, 20, rY, -8); B(green, 16, 0.4, 8, -2, rY, 5)
    it = Z0 + rY * K
    for x in [IX + k * K for k in range(-26, 30, 9)] + [TX + k * K for k in (-20, -8, 12, 20)]:
        box("mtrunk", (0.005, 0.005, 0.018), (x, 0.185, Z0 + 0.009), frame, parent=parent); ball("mtree", (0.016, 0.016, 0.02), (x, 0.185, Z0 + 0.03), green, parent)
    return dict(W=W, fz=FZ, tt=tt, it=it, Z0=Z0)


def tiny(i, seed, M, parent, loc, s=0.045, rz=0.0):
    """模型の上の小さな人形。loc は模型の中の位置（足もと）。返り値は stand() のもの＋ holder"""
    h = empty(loc, parent); h.scale = (s, s, s); h.rotation_euler = (0, 0, Rd(rz))
    st = stand(i, seed, M, parent=h); st["holder"] = h
    return st
