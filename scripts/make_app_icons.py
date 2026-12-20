#!/usr/bin/env python3
"""検索アプリのホーム画面用アイコン（static/icon-*.png・favicon-32.png）を作る。

背景はアプリの画面と同じ黒（#0a0a0f）、ロゴのまわりをほんのり光らせる（2026-12-20 運営。それまでは白い背景）。
ロゴは中央の安全な範囲（丸く切られても欠けない幅）に収める。紹介ページ（assets/lp/）のアイコンは白のまま。
実行: python scripts/make_app_icons.py
"""
from pathlib import Path
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
LOGO = ROOT / "video/cm-ai/rr_logo_hd.png"     # 背景が透明のロゴ（1636×956。リポジトリに入っているもの）
BG = (10, 10, 15, 255)
GLOW = (90, 200, 170)


def icon(n=1024, frac=0.68):
    logo = Image.open(LOGO).convert("RGBA")
    w = int(n * frac); h = int(w * logo.height / logo.width)
    lg = logo.resize((w, h), Image.LANCZOS)
    pos = ((n - w) // 2, (n - h) // 2)
    im = Image.new("RGBA", (n, n), BG)
    layer = Image.new("RGBA", (n, n), (0, 0, 0, 0)); layer.paste(lg, pos, lg)
    a = layer.split()[3].filter(ImageFilter.GaussianBlur(n * 0.05)).point(lambda v: int(v * 0.45))
    halo = Image.new("RGBA", (n, n), GLOW + (0,)); halo.putalpha(a)
    im = Image.alpha_composite(im, halo); im.paste(lg, pos, lg)
    return im.convert("RGB")


def main():
    base = icon()
    for name, size in (("icon-512.png", 512), ("icon-192.png", 192), ("icon-180.png", 180)):
        base.resize((size, size), Image.LANCZOS).save(ROOT / "static" / name, optimize=True)
    icon(1024, 0.86).resize((32, 32), Image.LANCZOS).save(ROOT / "static/favicon-32.png", optimize=True)
    print("static/icon-512.png ほかを書き出しました")


if __name__ == "__main__":
    main()
