"""キャラの絵を PNG にする。  python3 shot.py page.html out.png 幅 高さ [倍率] [--clear 背景を透明に]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from _browser import find_chrome
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
def shot(page, out, w, h, scale=1, clear=False):
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=find_chrome(), args=["--allow-file-access-from-files"]); pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=scale)
        pg.on("pageerror", lambda e: print("JS エラー:", e)); pg.goto("file://" + os.path.join(HERE, page)); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(600)
        pg.screenshot(path=out, omit_background=clear); b.close()
if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--clear"]; shot(a[0], a[1], int(a[2]), int(a[3]), float(a[4]) if len(a) > 4 else 1, "--clear" in sys.argv)
