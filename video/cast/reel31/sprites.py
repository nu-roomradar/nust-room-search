"""リール31 の部品を PNG にする。  python3 sprites.py [名前 名前 …]   → sp/<名前>.png と sp/meta.js"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts"))
from _browser import find_chrome
from playwright.sync_api import sync_playwright
os.makedirs(os.path.join(HERE, "sp"), exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=find_chrome(), args=["--allow-file-access-from-files"]); pg = b.new_page(viewport={"width": 1800, "height": 3100})
    pg.on("pageerror", lambda e: print("JS エラー:", e)); pg.goto("file://" + os.path.join(HERE, "sprites.html")); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(500)
    names = sys.argv[1:] or pg.evaluate("Object.keys(SP)")
    for n in names:
        w, h = pg.evaluate("n => put(n)", n); pg.wait_for_timeout(60 if n == "brand" else 0)
        pg.screenshot(path=os.path.join(HERE, "sp", n + ".png"), omit_background=True, clip={"x": 0, "y": 0, "width": w, "height": h})
    meta = pg.evaluate("Object.fromEntries(Object.entries(SP).map(([n, s]) => [n, [s.ox, s.oy, s.w, s.h]]))")
    open(os.path.join(HERE, "sp", "meta.js"), "w").write("const META = " + json.dumps(meta) + ";\n"); print(len(names), "枚"); b.close()
