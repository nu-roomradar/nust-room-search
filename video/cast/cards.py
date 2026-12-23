"""紹介カード14枚・表紙2枚と、背景なしの PNG 14枚を書き出す。  python3 cards.py 出力フォルダ"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from _browser import find_chrome
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=find_chrome(), args=["--allow-file-access-from-files"]); pg = b.new_page(viewport={"width": 1080, "height": 1350})
    pg.on("pageerror", lambda e: print("JS エラー:", e)); pg.goto(f"file://{HERE}/card.html"); ids = pg.evaluate("ORDER")
    for n, c in enumerate(ids, 1):
        pg.goto(f"file://{HERE}/card.html?c={c}"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(250); pg.screenshot(path=f"{OUT}/card{n:02d}-{c}.png")
        r = pg.evaluate("(() => { const b = document.querySelector('.bx').getBoundingClientRect(), n = document.querySelector('.nt').getBoundingClientRect(), l = document.querySelector('.ln').getBoundingClientRect(); return [b.bottom < n.top - 4, l.bottom < 930, document.querySelector('.nm').getBoundingClientRect().width]; })()")
        if not (r[0] and r[1]): print("はみ出し:", c, r)
    for q in (1, 2):
        pg.goto(f"file://{HERE}/cover.html?p={q}"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(300); pg.screenshot(path=f"{OUT}/cover{q}.png")
    pg.set_viewport_size({"width": 740, "height": 1160})
    for n, c in enumerate(ids, 1):                                       # 背景なし（ほかの画像に重ねて使う用）
        pg.evaluate("c => { document.body.style.cssText = 'background:transparent;width:740px;height:1160px'; document.body.innerHTML = charSVG(c, { w: 370, h: 580, attr: 'width=\"740\" height=\"1160\"' }); }", c)
        pg.screenshot(path=f"{OUT}/{c}.png", omit_background=True)
    b.close()
