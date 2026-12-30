"""リール39 の黒板の字と消しあとの画像（→ assets/chalk/c0〜c7.png・smear.png）。字は YuseiMagic、粉のかすれ付き。 python3 blender/r28_chalk.py"""
import os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
H = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(H, "..", "assets", "chalk"); os.makedirs(O, exist_ok=True); R = np.random.default_rng(4); N = 640
F = ImageFont.truetype(os.path.join(H, "..", "fonts", "YuseiMagic-Regular.ttf"), int(N * .6 / .8))
def noise(n, r): a = np.asarray(Image.fromarray((R.random((n, n)) * 255).astype("uint8")).resize((N, N), Image.BICUBIC).filter(ImageFilter.GaussianBlur(r))).astype(float); return (a - a.min()) / (a.max() - a.min())
for k, c in enumerate("今年もありがとう"):
    g = Image.new("L", (N, N), 0); ImageDraw.Draw(g).text((N / 2, N / 2), c, font=F, fill=255, anchor="mm", stroke_width=6, stroke_fill=255)
    m = np.asarray(g.filter(ImageFilter.GaussianBlur(2.2))) / 255.; grain = noise(N // 3, .6); big = noise(26, 6)
    a = np.clip((m - .5 + (grain - .5) * .5) * 5 + .5, 0, 1) * m ** .3                       # ふちがざらっとする
    a *= np.clip(.62 + grain * .75 - (big < .33) * .18, .3, 1)                                 # 粉のかすれ
    halo = np.asarray(g.filter(ImageFilter.GaussianBlur(9))) / 255. * .13                      # まわりに少しだけ粉
    a = np.maximum(a, halo * (.5 + grain)); rgb = np.full((N, N, 3), (247, 247, 240)); Image.fromarray(np.dstack([rgb, a * 255]).astype("uint8"), "RGBA").save(f"{O}/c{k}.png")
W2, H2 = 1100, 650; g = Image.new("L", (W2, H2), 0); d = ImageDraw.Draw(g)
for y0, x0, ln, br, am in ((150, 120, 760, 60, 70), (260, 40, 900, 74, 60), (370, 200, 700, 66, 72), (490, 90, 820, 58, 50)):      # 黒板消しでふいた、うすい弧
    for t in np.linspace(0, 1, 160): x = x0 + ln * t; y = y0 + 34 * np.sin(t * 3.1) + 26 * t; d.ellipse((x - br / 2, y - br / 2, x + br / 2, y + br / 2), fill=int(am * (1 - .45 * t)))
g = np.asarray(g.filter(ImageFilter.GaussianBlur(13))).astype(float); st = np.asarray(Image.fromarray((R.random((90, 8)) * 255).astype("uint8")).resize((W2, H2), Image.BICUBIC)) / 255.
a = g * (.35 + .9 * st); Image.fromarray(np.dstack([np.full((H2, W2, 3), (214, 226, 218)), np.clip(a, 0, 255)]).astype("uint8"), "RGBA").save(f"{O}/smear.png"); print("ok")
