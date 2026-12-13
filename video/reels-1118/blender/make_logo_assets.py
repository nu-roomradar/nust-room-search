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
