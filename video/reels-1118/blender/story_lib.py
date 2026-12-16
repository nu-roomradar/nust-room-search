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


FH = 0.032                                    # 模型の1階ぶんの高さ
TX, IX = -0.17, 0.25                          # タワー・スコラ／1号館の中心（模型の中の x）


def mini_campus(parent, lit=()):
    """机にのる校舎の模型。parent（empty）の原点が台の底の中心。lit は最初から光らせる階 [('T', 階), ('I', 階)]。
    返り値は {('T', 階) / ('I', 階): 窓の帯の材質}（emit_key で光らせる）"""
    P = dict(parent=parent)
    paper = mat("m_paper", srgb("#ece7db"), rough=0.7); frame = mat("m_frame", srgb("#4a4f59"), rough=0.5); base = mat("m_base", srgb("#262a33"), rough=0.5)
    road = mat("m_road", srgb("#3a3f4a"), rough=0.8); green = mat("m_green", srgb("#6fae6a"), rough=0.9)
    box("mbase", (0.9, 0.52, 0.025), (0.04, 0, 0.0125), base, bevel=0.004, **P); box("mroad", (0.86, 0.07, 0.002), (0.04, 0.2, 0.026), road, **P)
    Z0 = 0.025; W = {}
    def floors(tag, cx, w, d, f0, f1, z0):
        for k, f in enumerate(range(f0, f1 + 1)):
            z = z0 + k * FH
            box(f"mw{tag}{f}", (w, d, FH), (cx, 0, z + FH / 2), paper, **P)
            m = mat(f"mwin{tag}{f}", srgb("#6f7f95"), rough=0.25, emit=srgb("#ffc97a"), strength=5.0 if (tag, f) in lit else 0.0)
            box(f"mg{tag}{f}", (w + 0.004, d + 0.004, FH * 0.42), (cx, 0, z + FH * 0.55), m, **P); W[(tag, f)] = m
        return z0 + (f1 - f0 + 1) * FH
    zp = floors("T", TX, 0.36, 0.26, 1, 5, Z0)                              # 低層（1〜5階）
    zt = floors("T", TX, 0.2, 0.18, 6, 18, zp)                              # 高層（6〜18階）
    box("mtcap", (0.21, 0.19, 0.012), (TX, 0, zt + 0.006), frame, **P); box("mtpent", (0.09, 0.08, 0.03), (TX + 0.03, 0, zt + 0.027), paper, **P)
    for sx in (-1, 1):                                                       # 高層の角の柱
        for sy in (-1, 1): box("mcol", (0.008, 0.008, zt - zp), (TX + sx * 0.1, sy * 0.09, (zp + zt) / 2), frame, **P)
    box("mtgreen", (0.07, 0.2, 0.004), (TX - 0.135, 0, zp + 0.002), green, **P)   # 低層の屋上の緑
    zi = floors("I", IX, 0.3, 0.2, 1, 6, Z0)                                 # 駿河台校舎 1号館
    box("micap", (0.31, 0.21, 0.01), (IX, 0, zi + 0.005), frame, **P); box("migreen", (0.12, 0.1, 0.004), (IX - 0.06, 0.02, zi + 0.012), green, **P)
    for x, y in ((0.04, 0.16), (0.04, -0.16), (0.44, 0.2), (-0.38, 0.2), (-0.38, -0.2), (0.45, -0.2)):
        box("mtrunk", (0.006, 0.006, 0.02), (x, y, Z0 + 0.01), frame, **P); ball("mtree", (0.02, 0.02, 0.024), (x, y, Z0 + 0.036), green, parent)
    return dict(W=W, zp=zp, zt=zt, zi=zi, Z0=Z0)


def tiny(i, seed, M, parent, loc, s=0.05, rz=0.0):
    """模型の上の小さな人形。loc は模型の中の位置（足もと）。返り値は stand() のもの＋ holder"""
    h = empty(loc, parent); h.scale = (s, s, s); h.rotation_euler = (0, 0, Rd(rz))
    st = stand(i, seed, M, parent=h); st["holder"] = h
    return st
