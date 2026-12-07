"""「実は使われていた」の知らせを受けて直した、という画像の投稿（カルーセル3枚、1080×1350）。2026-12-07 運営の依頼。
  python3 video/report-1207/carousel.py <出力フォルダ>   → report-post-1.png〜3.png
絵はアプリの実画面（assets/modal.png＝教室をタップしたときの「実は使われていた」ボタン。fakeapp.py で撮った）。
決まり：3枚とも必須の表記。「予約」「確保」「公式」「リアルタイム」と書かない。何の情報をもとにしたかは書かない
（一般の学生が見られないもの。言い方は学生課に確認中）。船橋を出さない。利用の数字（件数）は出さない。"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from _browser import find_chrome
from playwright.sync_api import sync_playwright
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
F = os.path.join(ROOT, "video", "reels-1118", "fonts"); A = os.path.join(HERE, "assets")
LOGO = os.path.join(ROOT, "video", "cm-ai", "rr_logo_hd.png")
NOTE = "本サービスは、学生が「自主創造プロジェクト」の一環として開発・運営している試験運用中のサービスです。大学が公式に提供するサービスではありません。"
CSS = f"""
@font-face{{font-family:'S';font-weight:500;src:url('file://{F}/NotoSansCJKjp-Medium.otf')}}
@font-face{{font-family:'S';font-weight:700;src:url('file://{F}/NotoSansCJKjp-Bold.otf')}}
@font-face{{font-family:'S';font-weight:900;src:url('file://{F}/NotoSansCJKjp-Black.otf')}}
@font-face{{font-family:'Syne';font-weight:400 800;src:url('file://{F}/Syne-wght.ttf')}}
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{width:1080px;height:1350px;overflow:hidden}}
body{{font-family:'S';color:#fff;position:relative;background:radial-gradient(1000px 900px at 30% 18%,#16264d,#080d1c 72%)}}
.grid{{position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.035) 1px,transparent 1px);background-size:90px 90px}}
.note{{position:absolute;left:70px;right:70px;bottom:44px;text-align:center;font-weight:500;font-size:22px;line-height:1.6;color:rgba(220,230,244,.78)}}
.brand{{position:absolute;left:60px;top:60px;display:flex;align-items:center;gap:16px}} .brand img{{width:92px}} .brand b{{font-family:Syne;font-weight:800;font-size:38px}}
.pg{{position:absolute;right:60px;top:78px;font-family:Syne;font-weight:700;font-size:26px;color:rgba(255,255,255,.6)}}
h1{{font-weight:900;line-height:1.32;letter-spacing:.02em}} h1 em{{font-style:normal;color:#ff8f8f}} h1 u{{text-decoration:none;color:#8fb4ff}}
.shot{{position:absolute;border-radius:36px;overflow:hidden;box-shadow:0 0 0 2px #3a4055,0 30px 80px rgba(0,0,0,.6)}} .shot img{{display:block;width:100%}}
.li{{display:flex;gap:26px;align-items:flex-start;padding:24px 34px;border-radius:28px;background:rgba(255,255,255,.07);border:2px solid rgba(143,180,255,.35);margin-bottom:20px}}
.li i{{flex:none;font-style:normal;width:62px;height:62px;border-radius:50%;background:#3d6bff;display:flex;align-items:center;justify-content:center;font-size:36px;font-weight:900}}
.li b{{display:block;font-weight:900;font-size:44px;line-height:1.35}} .li span{{display:block;margin-top:8px;font-weight:500;font-size:29px;line-height:1.5;color:#cfd9f2}}
"""
HEAD = f'<div class="grid"></div><div class="brand"><img src="file://{LOGO}"><b>RoomRadar</b></div>'
P1 = f"""{HEAD}<div class="pg">1 / 3</div>
<div style="position:absolute;left:60px;top:250px;font-size:150px;line-height:1">🚪</div>
<h1 style="position:absolute;left:60px;right:50px;top:440px;font-size:104px">空いてるはずの<br>教室が<br><em>使われてた</em>こと、<br>ある？</h1>
<div style="position:absolute;left:64px;top:1070px;font-weight:700;font-size:36px;color:#cfd9f2">その知らせで、直しています。</div>
<div style="position:absolute;left:64px;top:1136px;font-weight:700;font-size:30px;color:#ffd9b0">→ スワイプ</div>
<div class="note">{NOTE}</div>"""
P2 = f"""{HEAD}<div class="pg">2 / 3</div>
<h1 style="position:absolute;left:60px;right:50px;top:200px;font-size:68px">そんなときの<br><em>「実は使われていた」</em>ボタン。</h1>
<div class="shot" style="left:150px;top:440px;width:780px"><img src="file://{A}/modal.png"></div>
<div style="position:absolute;left:60px;right:60px;top:1102px;text-align:center;font-weight:900;font-size:40px;line-height:1.5">毎週、たくさんの知らせが届いています。<br><span style="color:#ffd9b0">ありがとうございます！</span></div>
<div class="note">{NOTE}</div>"""
P3 = f"""{HEAD}<div class="pg">3 / 3</div>
<h1 style="position:absolute;left:60px;right:50px;top:200px;font-size:72px">だから、12月から<br><u>空きの出し方を<br>見直しました。</u></h1>
<div style="position:absolute;left:60px;right:60px;top:520px">
 <div class="li"><i>✓</i><div><b>授業以外で使われている<br>教室も、空きに出にくく</b></div></div>
 <div class="li"><i>✓</i><div><b>各時限の前に、情報を更新</b></div></div>
 <div class="li" style="border-color:rgba(255,217,176,.4)"><i style="background:#c7772a">!</i><div><b style="font-size:38px">そのぶん、空きに出る教室は少し減ります</b><span>でも「開けたら、空いてる」には近づいたはずです。</span></div></div>
</div>
<div style="position:absolute;left:60px;right:60px;top:1080px;text-align:center;font-weight:900;font-size:33px;line-height:1.5;color:#ffd9b0">それでも急な変更はあります。<br>入る前に、ドア越しの確認を 🚪</div>
<div class="note">{NOTE}</div>"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=find_chrome()); pg = b.new_page(viewport={"width": 1080, "height": 1350})
    for i, body in enumerate((P1, P2, P3), 1):
        tmp = os.path.join(OUT, f"_p{i}.html"); open(tmp, "w", encoding="utf-8").write(f"<!doctype html><html lang='ja'><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>")
        pg.goto("file://" + tmp); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(600)
        pg.screenshot(path=os.path.join(OUT, f"report-post-{i}.png")); os.remove(tmp)
    b.close()
print("ok")
