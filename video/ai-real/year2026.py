"""2026年のふりかえり（カルーセル5枚、1080×1350）を切り出す。  python3 video/ai-real/year2026.py <3Dの絵のフォルダ> <出力フォルダ>   → year2026-1.png〜5.png と、つなげた pano.png"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..", "scripts"))
from _browser import find_chrome
from playwright.sync_api import sync_playwright
D, OUT = (os.path.abspath(x) for x in sys.argv[1:3]); os.makedirs(OUT, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=find_chrome(), args=["--allow-file-access-from-files"]); g = b.new_page(viewport={"width": 5400, "height": 1350})
    g.goto(f"file://{HERE}/year2026.html?d=file://{D}"); g.evaluate("window.READY"); g.wait_for_timeout(300)
    for n in range(5): g.screenshot(path=os.path.join(OUT, f"year2026-{n + 1}.png"), clip=dict(x=n * 1080, y=0, width=1080, height=1350))
    g.screenshot(path=os.path.join(OUT, "pano.png")); b.close()
print("ok")
