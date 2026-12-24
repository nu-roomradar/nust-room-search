"""動画の部品を PNG にする（4つに分けて同時に）。  python3 sprites.py フォルダ [名前 …]   → フォルダ/sp/<名前>.png と sp/meta.js
フォルダには sprites.html（cast.js と sprites.js を読む）を置く。window.OWN があれば、その名前だけを書き出す。"""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..", "scripts")); D = os.path.join(HERE, sys.argv[1])
def work(names):
    from _browser import find_chrome
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=find_chrome(), args=["--allow-file-access-from-files"]); pg = b.new_page(viewport={"width": 1800, "height": 3100}); err = []
        pg.on("pageerror", lambda e: err.append(str(e))); pg.goto("file://" + os.path.join(D, "sprites.html")); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(500)
        own = pg.evaluate("window.OWN || Object.keys(SP)"); meta = pg.evaluate("Object.fromEntries(Object.entries(SP).map(([n, s]) => [n, [s.ox, s.oy, s.w, s.h]]))")
        for n in names or []:
            w, h = pg.evaluate("n => put(n)", n); pg.wait_for_timeout(700 if n == "brand" else 0)
            pg.screenshot(path=os.path.join(D, "sp", n + ".png"), omit_background=True, clip={"x": 0, "y": 0, "width": w, "height": h})
        b.close()
    return own, meta, err
if __name__ == "__main__":
    os.makedirs(os.path.join(D, "sp"), exist_ok=True); own, meta, err = work(None)
    if err: print("JS エラー:", err[:3]); sys.exit(1)
    names = sys.argv[2:] or own
    with ProcessPoolExecutor(4) as ex:
        for _, _, e in ex.map(work, [names[i::4] for i in range(4) if names[i::4]]):
            if e: print("JS エラー:", e[:3])
    nm = os.path.basename(D.rstrip("/")); var = {"reel31": "META", "xmas": "META_X"}.get(nm, "META_" + nm.upper())
    open(os.path.join(D, "sp", "meta.js"), "w").write(f"const {var} = " + json.dumps({n: meta[n] for n in own}) + ";\n"); print(len(names), "枚")
