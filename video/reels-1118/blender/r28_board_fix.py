"""リール39：先に描いた frames28_raw/ の黒板だけを、描き直した黒板（plate/ の f0000＝字なし・f0136＝字あり）に差しかえて frames28/ に出す。カメラが固定なので合成で足りる。
人が前にいる所（元の絵と黒板だけの絵がちがう所）は触らない。  python3 blender/r28_board_fix.py <raw> <plate> <out>"""
import sys, os, numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageFilter
RAW, PL, OUT = sys.argv[1:4]; L = lambda p: np.asarray(Image.open(p).convert("RGB")).astype(np.float32) / 255
O0, O1, P0, P1 = L(f"{RAW}/f0000.png"), L(f"{RAW}/f0136.png"), L(f"{PL}/f0000.png"), L(f"{PL}/f0136.png"); H, W, _ = O0.shape
yy, xx = np.mgrid[0:H, 0:W]; u, v = (xx - 270) * 4.0, (yy - 385) * 4.0; reg = np.full((H, W), -1); top = v < 320 + u * .1
for k, (a, b) in enumerate(((-9, 365), (365, 625), (625, 880))): reg[top & (u >= a) & (u < b) & (v > 20)] = k
for k, (a, b) in enumerate(((-9, 265), (265, 450), (450, 712), (712, 965), (965, 1225))): reg[~top & (u >= a) & (u < b) & (v < 860)] = 3 + k
board = (u > 30) & (v > 20 + u * .05) & (v < 575 + u * .17)
def go(f):
    t = f / 12; on = np.zeros((H, W), bool)
    for k in range(8):
        if t >= 5.0 + (k + .6) * .3: on |= reg == k
    F = L(f"{RAW}/f{f:04d}.png"); eo = np.where(on[..., None], O1, O0); tg = np.where(on[..., None], P1, P0)
    hole = np.asarray(Image.fromarray(((eo.max(2) < .13) & on).astype("uint8") * 255).filter(ImageFilter.MaxFilter(5))) > 0; hole &= v < 640          # 前の「が」の抜けた黒い所
    d = np.where(hole & (reg == 5), 0, np.abs(F - eo).max(2)).astype(np.float32); d = np.asarray(Image.fromarray((np.clip(d, 0, 1) * 255).astype("uint8")).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(.8))) / 255.
    occ = Image.fromarray(((d > .11) * 255).astype("uint8")).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))          # 人の形。中の穴（髪の色が板と似た所）は埋める
    occ = np.asarray(occ.filter(ImageFilter.MaxFilter(25)).filter(ImageFilter.MinFilter(25)).filter(ImageFilter.GaussianBlur(.7))) / 255.
    m = np.minimum(np.clip((.15 - d) / .07, 0, 1), 1 - occ) * board; g = np.clip((F + .02) / (eo + .02), .55, 1.25); g = np.where((hole & (reg == 5))[..., None], 1, g)            # 人の影で暗い所は、同じだけ暗くする
    out = F * (1 - m[..., None]) + np.clip(tg * g, 0, 1) * m[..., None]; Image.fromarray((out * 255 + .5).astype("uint8")).save(f"{OUT}/f{f:04d}.png"); return f
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with ProcessPoolExecutor(4) as ex: print(len(list(ex.map(go, [0] + list(range(18, 137))))))
