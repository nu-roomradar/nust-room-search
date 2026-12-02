"""クリスマスモードの画像の投稿（カルーセル3枚、1080×1350）を作る。2026-12-02 運営「クリスマスの投稿も作って、画像の方」。
  python3 carousel.py <出力フォルダ>   → xmas-post-1.png（表紙：飾った扉）・2（3つの画面）・3（切り替えと案内）
絵は 3D（renders/door/f0000.png。teaser.py door final）とアプリの実画面（assets/s_*_x.png・s_main_n.png。capture2.py。船橋は映さない）。
決まり：3枚とも必須の表記を入れる（途中の1枚だけ見られることがある）。「予約」「確保」・船橋・「12/25 まで」と書かない。作り方は書かない。"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from _browser import find_chrome
from playwright.sync_api import sync_playwright
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
F = os.path.join(ROOT, "video", "reels-1118", "fonts"); A = os.path.join(HERE, "assets")
LOGO = os.path.join(ROOT, "video", "cm-ai", "rr_logo_hd.png"); DOOR = os.path.join(HERE, "renders", "door", "f0000.png")
NOTE = "本サービスは、学生が「自主創造プロジェクト」の一環として開発・運営している試験運用中のサービスです。大学が公式に提供するサービスではありません。"
CSS = f"""
@font-face{{font-family:'S';font-weight:500;src:url('file://{F}/NotoSansCJKjp-Medium.otf')}}
@font-face{{font-family:'S';font-weight:700;src:url('file://{F}/NotoSansCJKjp-Bold.otf')}}
@font-face{{font-family:'S';font-weight:900;src:url('file://{F}/NotoSansCJKjp-Black.otf')}}
@font-face{{font-family:'Min';font-weight:700;src:url('file://{F}/NotoSerifCJKjp-Bold.otf')}}
@font-face{{font-family:'Min';font-weight:600;src:url('file://{F}/NotoSerifCJKjp-SemiBold.otf')}}
@font-face{{font-family:'Syne';font-weight:400 800;src:url('file://{F}/Syne-wght.ttf')}}
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{width:1080px;height:1350px;overflow:hidden}}
body{{font-family:'S';color:#fff;position:relative;background:radial-gradient(900px 800px at 50% 30%,#12304a,#061420 75%)}}
.snow{{position:absolute;inset:0;background-image:radial-gradient(circle,rgba(255,255,255,.75) 0 2.5px,transparent 3px),radial-gradient(circle,rgba(255,255,255,.5) 0 1.8px,transparent 2.4px);background-size:190px 210px,130px 150px;background-position:20px 40px,70px 10px;opacity:.5}}
.wire{{position:absolute;left:-20px;right:-20px;top:26px;height:40px;border-bottom:3px solid rgba(220,230,240,.4);border-radius:0 0 50% 50%/0 0 100% 100%}}
.bulbs{{position:absolute;left:0;right:0;top:52px;display:flex;justify-content:space-around;padding:0 30px}}
.bulbs i{{width:22px;height:30px;border-radius:50% 50% 50% 50%/40% 40% 60% 60%}}
.note{{position:absolute;left:70px;right:70px;bottom:44px;text-align:center;font-weight:500;font-size:22px;line-height:1.6;color:rgba(220,230,244,.78)}}
.brand{{position:absolute;left:60px;top:110px;display:flex;align-items:center;gap:16px}} .brand img{{width:92px}} .brand b{{font-family:Syne;font-weight:800;font-size:38px}}
.pg{{position:absolute;right:60px;top:128px;font-family:Syne;font-weight:700;font-size:26px;color:rgba(255,255,255,.6)}}
h1{{font-family:'Min';font-weight:700;line-height:1.3;letter-spacing:.04em}} h1 em{{font-style:normal;color:#ffd79a}}
.ph{{position:absolute;border-radius:54px;background:linear-gradient(145deg,#3a3f48,#14161b 40%,#2a2e36);box-shadow:0 0 0 2px #50555f,0 30px 70px rgba(0,0,0,.55);padding:9px}}
.ph img{{width:100%;height:100%;border-radius:46px;object-fit:cover;object-position:top;display:block}}
.ph:after{{content:'';position:absolute;left:50%;top:20px;width:30%;height:26px;margin-left:-15%;border-radius:13px;background:#000}}
.lb{{position:absolute;text-align:center;font-weight:900;font-size:27px;color:#fff}}
"""
COL = ["#ff5a64", "#ffcd50", "#50dc82", "#5a96ff"]
DECO = "<div class='snow'></div><div class='wire'></div><div class='bulbs'>" + "".join(f"<i style='background:{COL[k % 4]};box-shadow:0 0 22px 6px {COL[k % 4]}88'></i>" for k in range(11)) + "</div>"
P1 = f"""<img src="file://{DOOR}" style="position:absolute;left:0;top:-330px;width:1080px">
<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(4,10,20,.55),rgba(4,10,20,0) 26%,rgba(4,10,20,0) 52%,rgba(4,10,20,.92) 80%)"></div>
<div class="brand" style="top:60px"><img src="file://{LOGO}"><b>RoomRadar</b></div>
<h1 style="position:absolute;left:0;right:0;top:860px;text-align:center;font-size:108px;text-shadow:0 4px 30px rgba(0,0,0,.8)">クリスマス<em>モード</em></h1>
<div style="position:absolute;left:0;right:0;top:1020px;text-align:center;font-weight:900;font-size:44px;text-shadow:0 3px 20px rgba(0,0,0,.8)">空き教室検索が、クリスマスの見た目に。</div>
<div style="position:absolute;left:0;right:0;top:1100px;text-align:center;font-weight:700;font-size:30px;color:#ffd9b0">→ スワイプで、画面を見る</div>
<div class="note">{NOTE}</div>"""
def phone(src, x, y, w, lab):
    h = round(w * 844 / 390)
    return f"<div class='ph' style='left:{x}px;top:{y}px;width:{w}px;height:{h}px'><img src='file://{A}/{src}'></div><div class='lb' style='left:{x}px;width:{w}px;top:{y + h + 16}px'>{lab}</div>"
P2 = f"""{DECO}<div class="brand"><img src="file://{LOGO}"><b>RoomRadar</b></div><div class="pg">2 / 3</div>
<h1 style="position:absolute;left:60px;top:230px;font-size:70px">3つの画面が、<em>クリスマスに。</em></h1>
{phone('s_main_x.png', 44, 400, 316, '検索')}{phone('s_room_x.png', 382, 400, 316, '教室の1週間')}{phone('s_find_x.png', 720, 400, 316, '教室さがし')}
<div class="note">{NOTE}</div>"""
P3 = f"""{DECO}<div class="brand"><img src="file://{LOGO}"><b>RoomRadar</b></div><div class="pg">3 / 3</div>
<h1 style="position:absolute;left:60px;top:230px;font-size:66px">いつもの見た目にも、<br><em>ワンタップで戻せます。</em></h1>
{phone('s_main_n.png', 120, 440, 262, 'いつもの見た目')}{phone('s_main_x.png', 698, 440, 262, 'クリスマスの見た目')}
<div style="position:absolute;left:400px;width:280px;top:610px;text-align:center"><div style="font-size:84px;line-height:1">⇄</div>
  <div style="margin-top:14px;font-weight:900;font-size:27px;line-height:1.5">画面の上の<br><span style="display:inline-block;margin-top:8px;padding:6px 16px;border-radius:99px;background:rgba(255,255,255,.14);border:2px solid rgba(255,255,255,.3)">通常 🎃 🎄</span><br>で切り替え</div></div>
<div style="position:absolute;left:60px;right:60px;top:1096px;text-align:center;font-weight:900;font-size:31px;color:#ffd9b0">使う前には、ドア越しに確認を。時間割にない授業もあります。</div>
<div style="position:absolute;left:0;right:0;top:1156px;text-align:center;font-weight:700;font-size:27px">🔗 プロフィールのリンクから。登録なし・無料</div>
<div class="note">{NOTE}</div>"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=find_chrome()); pg = b.new_page(viewport={"width": 1080, "height": 1350})
    for i, body in enumerate((P1, P2, P3), 1):
        tmp = os.path.join(OUT, f"_p{i}.html"); open(tmp, "w", encoding="utf-8").write(f"<!doctype html><html lang='ja'><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>")
        pg.goto("file://" + tmp); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(600)
        pg.screenshot(path=os.path.join(OUT, f"xmas-post-{i}.png")); os.remove(tmp)
    b.close()
print("ok")
