"""リール20（r15_logo.py）の下ごしらえ。video/reels-1118 で `python3 blender/make_logo_assets.py`（要 opencv-python-headless・Pillow）。
  blender/logo_shape.json … assets/logo.png の輪かく（立体のロゴのもと。幅を1にそろえる）
  assets/phone_home.png …… スマホのホーム画面（アイコンは色の四角だけ。実在の会社の印は描かない。まん中に RoomRadar のアイコンの枠）
  assets/phone_app.png …… アプリの実画面（assets/app_main.png）をスマホの形に切ったもの
assets/ は .gitignore なので、環境が作り直されたらこれで作り直す。"""
import cv2, numpy as np, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter
im = cv2.imread('assets/logo.png', cv2.IMREAD_UNCHANGED); a = cv2.GaussianBlur(im[:, :, 3], (0, 0), 2.2)
m = (a > 128).astype(np.uint8) * 255
cs, h = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
x0, y0, w, hh = cv2.boundingRect(np.vstack(cs)); cx, cy = x0 + w / 2, y0 + hh / 2
polys = []
for c in cs:
    if cv2.contourArea(c) < 60: continue
    p = cv2.approxPolyDP(c, 0.9, True)[:, 0, :]
    polys.append([[round((x - cx) / w, 5), round(-(y - cy) / w, 5)] for x, y in p.tolist()])
json.dump(dict(polys=polys, bbox=[x0, y0, w, hh], size=[im.shape[1], im.shape[0]]), open('blender/logo_shape.json', 'w'))
W, H = 720, 1500; F = 'fonts/NotoSansCJKjp-Bold.otf'
bg = Image.new('RGB', (W, H)); px = bg.load()
for y in range(H):
    for x in range(W):
        t = y / H; u = x / W
        px[x, y] = (int(18 + 40 * t + 30 * u), int(40 + 70 * t), int(110 + 90 * (1 - t) + 20 * u))
bg = bg.filter(ImageFilter.GaussianBlur(2)); d = ImageDraw.Draw(bg, 'RGBA')
d.text((W / 2, 118), '13:40', font=ImageFont.truetype(F, 150), fill=(255, 255, 255, 235), anchor='mm')
d.text((W / 2, 232), '12月15日 火曜日', font=ImageFont.truetype(F, 36), fill=(255, 255, 255, 210), anchor='mm')
COL = ['#ff8a65', '#ffd54f', '#81c784', '#64b5f6', '#ba68c8', '#4dd0e1', '#f06292', '#a1887f', '#90a4ae', '#aed581', '#ffb74d', '#7986cb']
S = 132; GX = (W - 4 * S) / 5; k = 0
for r in range(4):
    for c in range(4):
        x = GX + c * (S + GX); y = 400 + r * 215
        if (r, c) == (1, 2):                                    # RoomRadar のアイコンの枠（中心は 445.2, 681。r15_logo.py の IC と合わせる）
            d.rounded_rectangle((x, y, x + S, y + S), 32, fill='#0b1730', outline=(120, 170, 255, 200), width=3)
            d.text((x + S / 2, y + S + 30), 'RoomRadar', font=ImageFont.truetype('fonts/NotoSansCJKjp-Medium.otf', 25), fill=(255, 255, 255, 240), anchor='mm')
        else:
            d.rounded_rectangle((x, y, x + S, y + S), 32, fill=COL[k % 12]); k += 1
            sh = k % 3
            if sh == 0: d.ellipse((x + 40, y + 40, x + S - 40, y + S - 40), fill=(255, 255, 255, 200))
            elif sh == 1: d.rounded_rectangle((x + 36, y + 46, x + S - 36, y + S - 46), 10, fill=(255, 255, 255, 200))
            else: d.polygon([(x + S / 2, y + 36), (x + S - 38, y + S - 40), (x + 38, y + S - 40)], fill=(255, 255, 255, 200))
            d.rounded_rectangle((x + 26, y + S + 22, x + S - 26, y + S + 36), 7, fill=(255, 255, 255, 110))
d.rounded_rectangle((40, H - 230, W - 40, H - 50), 56, fill=(255, 255, 255, 60))
for c in range(4):
    x = GX + c * (S + GX); d.rounded_rectangle((x, H - 206, x + S, H - 206 + S), 32, fill=COL[(c * 3 + 5) % 12])
bg.save('assets/phone_home.png')
ap = Image.open('assets/app_main.png').convert('RGB'); ap.crop((0, 0, ap.width, int(ap.width * H / W))).resize((W, H)).save('assets/phone_app.png')
print('ok')

# ── リール21（r16_cm.py）用：きれいな立体ロゴのもとと、iPhone 風の画面 ──
#   blender/logo_shape2.json … 輪かくを3倍に拡大してなめらかにしたもの    assets/logo_tex.png … ふちの暗い色を消して色を外へのばした絵（側面まできれいに色がのる）
#   assets/ip_home.png・ip_app.png … 720x1560 の画面（上に時計などの帯。実在の会社の印は描かない）
def smooth_contour(P, s_hi=42.0, s_lo=4.0, span=40, ang=40.0):
    """輪かくの点をならす。まっすぐな所・ゆるい曲線は強く、角のまわりは弱く（元の絵が小さく、ふちが階段のようになっているため）"""
    def g(sig, V=None):
        V = P if V is None else V; k = int(sig * 3); x = np.arange(-k, k + 1); wgt = np.exp(-x * x / (2 * sig * sig)); wgt /= wgt.sum()
        return np.stack([np.convolve(np.concatenate([V[-k:, i], V[:, i], V[:k, i]]), wgt, 'valid') for i in range(V.shape[1])], 1)
    hi, lo = g(s_hi), g(s_lo); m = g(12.0)
    a = m - np.roll(m, span, 0); b = np.roll(m, -span, 0) - m
    turn = np.degrees(np.abs(np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1))))
    c = np.clip(g(span / 3.0, (turn > ang).astype(float)[:, None]) * 2.2, 0, 1)
    return (c * lo + (1 - c) * hi)[::4]
K3 = 3; a3 = cv2.resize(im[:, :, 3], None, fx=K3, fy=K3, interpolation=cv2.INTER_CUBIC); a3 = cv2.GaussianBlur(a3, (0, 0), 5.0)
m3 = cv2.erode((a3 > 128).astype(np.uint8) * 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
cs3, _ = cv2.findContours(m3, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); polys = []
for c in cs3:
    if cv2.contourArea(c) < 60 * K3 * K3: continue
    p = smooth_contour(c[:, 0, :].astype(float)) / K3
    polys.append([[round((x - cx) / w, 5), round(-(y - cy) / w, 5)] for x, y in p.tolist()])
json.dump(dict(polys=polys, bbox=[x0, y0, w, hh], size=[im.shape[1], im.shape[0]]), open('blender/logo_shape2.json', 'w'))
hole = cv2.dilate((im[:, :, 3] < 235).astype(np.uint8) * 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))   # ふちの黒ずんだ線ごと消して、内がわの色をのばす
tex = cv2.inpaint(im[:, :, :3], hole, 7, cv2.INPAINT_TELEA); tex = cv2.resize(tex, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
for _ in range(6): tex = cv2.bilateralFilter(tex, 0, 16, 9)       # 元の絵のざらつき（圧縮のむら）をならす。輪の線の境目は残す
b1 = cv2.GaussianBlur(tex, (0, 0), 4.5).astype(np.float32); b2 = cv2.GaussianBlur(tex, (0, 0), 9.0).astype(np.float32)   # 輪の線の階段をぼかして消し、少しだけ締め直す
tex = np.clip(b1 + 0.6 * (b1 - b2), 0, 255).astype(np.uint8)
cv2.imwrite('assets/logo_tex.png', tex)

W, H = 720, 1560; FB = 'fonts/NotoSansCJKjp-Bold.otf'; FM = 'fonts/NotoSansCJKjp-Medium.otf'
def status(d, col):                                              # 上の帯：時計・電波・電池（形だけ）
    d.text((112, 62), '13:40', font=ImageFont.truetype(FB, 34), fill=col, anchor='mm')
    for i in range(4): d.rounded_rectangle((548 + i * 13, 72 - 8 - i * 6, 557 + i * 13, 74), 3, fill=col)
    d.rounded_rectangle((618, 50, 672, 74), 8, outline=col, width=3); d.rounded_rectangle((623, 55, 660, 69), 4, fill=col)
bg = Image.new('RGB', (W, H)); px = bg.load()
for y in range(H):
    for x in range(W):
        t = y / H; u = x / W
        px[x, y] = (int(30 + 150 * t * t + 40 * u), int(70 + 90 * t), int(170 + 50 * (1 - t) + 20 * u))
bg = bg.filter(ImageFilter.GaussianBlur(3)); d = ImageDraw.Draw(bg, 'RGBA'); status(d, (255, 255, 255, 240))
COL = ['#ff8a65', '#ffd54f', '#81c784', '#64b5f6', '#ba68c8', '#4dd0e1', '#f06292', '#a1887f', '#90a4ae', '#aed581', '#ffb74d', '#7986cb']
S = 128; GX = (W - 4 * S) / 5; k = 0; IC = None
for r in range(5):
    for c in range(4):
        x = GX + c * (S + GX); y = 170 + r * 208
        if (r, c) == (2, 1):                                     # RoomRadar のアイコンの枠（中心は ip_shape.json に書き出す）
            d.rounded_rectangle((x, y, x + S, y + S), 30, fill='#0b1730'); IC = [x + S / 2, y + S / 2]
            d.text((x + S / 2, y + S + 28), 'RoomRadar', font=ImageFont.truetype(FM, 23), fill=(255, 255, 255, 245), anchor='mm')
        else:
            d.rounded_rectangle((x, y, x + S, y + S), 30, fill=COL[k % 12]); k += 1; sh = k % 3
            if sh == 0: d.ellipse((x + 40, y + 40, x + S - 40, y + S - 40), fill=(255, 255, 255, 200))
            elif sh == 1: d.rounded_rectangle((x + 36, y + 44, x + S - 36, y + S - 44), 10, fill=(255, 255, 255, 200))
            else: d.polygon([(x + S / 2, y + 36), (x + S - 38, y + S - 40), (x + 38, y + S - 40)], fill=(255, 255, 255, 200))
            d.rounded_rectangle((x + 26, y + S + 20, x + S - 26, y + S + 33), 6, fill=(255, 255, 255, 120))
d.rounded_rectangle((34, H - 232, W - 34, H - 44), 60, fill=(255, 255, 255, 70))
for c in range(4):
    x = GX + c * (S + GX); d.rounded_rectangle((x, H - 202, x + S, H - 202 + S), 30, fill=COL[(c * 3 + 5) % 12])
bg.save('assets/ip_home.png'); json.dump(dict(icon=IC, size=[W, H], icon_px=S), open('blender/ip_shape.json', 'w'))
ap = Image.open('assets/app_main.png').convert('RGB'); TOP = 96; sc_ = W / ap.width
ap = ap.resize((W, int(ap.height * sc_))); can = Image.new('RGB', (W, H), ap.getpixel((6, 6))); can.paste(ap.crop((0, 0, W, H - TOP)), (0, TOP))
status(ImageDraw.Draw(can, 'RGBA'), (255, 255, 255, 240)); can.save('assets/ip_app.png')
print('ok2', IC)

# ── リール22（r17_cm.py）用：アプリのほかの実画面（教室ごとの1週間・教室の一覧）を同じ形で ──
#   もとの絵は、手もとで動かしたアプリを幅390・4倍で撮ったもの（assets/week_main.png＝/room/132、assets/rooms_main.png＝/room）。無ければ作らない
import os
for src, dst in (('week_main.png', 'ip_week.png'), ('rooms_main.png', 'ip_rooms.png')):
    if not os.path.exists('assets/' + src): continue
    a_ = Image.open('assets/' + src).convert('RGB'); a_ = a_.resize((W, int(a_.height * W / a_.width))); c_ = Image.new('RGB', (W, H), a_.getpixel((6, 6))); c_.paste(a_.crop((0, 0, W, H - TOP)), (0, TOP))
    status(ImageDraw.Draw(c_, 'RGBA'), (255, 255, 255, 240)); c_.save('assets/' + dst)
