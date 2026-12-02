"""クリスマスモードの画像の投稿（1枚、1080×1350）。10/31 のハロウィーンの投稿（assets/instagram/halloween-2026.png）と同じ組み立てで作る。
2026-12-02 運営「ハロウィンモードの投稿を参考にしたものも作って」。左に題と3つの札、右に絵（扉）、下に注意と必須の表記。
  python3 single.py <出力.png>
題の「Room for you.」は、アプリのクリスマスの帯の言葉。決まり：必須の表記、「予約」「確保」・船橋・「12/25 まで」と書かない。"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from _browser import find_chrome
from playwright.sync_api import sync_playwright
out = sys.argv[1]; F = os.path.join(ROOT, "video", "reels-1118", "fonts")
COL = ["#ff5a64", "#ffcd50", "#50dc82", "#5a96ff"]
bulbs = "".join(f"<i style='left:{-14 + (k % 2) * 322}px;top:{30 + (k // 2) * 78}px;background:{COL[k % 4]};box-shadow:0 0 18px 6px {COL[k % 4]}99'></i>" for k in range(12))
html = f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><style>
@font-face{{font-family:'S';font-weight:500;src:url('file://{F}/NotoSansCJKjp-Medium.otf')}}
@font-face{{font-family:'S';font-weight:700;src:url('file://{F}/NotoSansCJKjp-Bold.otf')}}
@font-face{{font-family:'S';font-weight:900;src:url('file://{F}/NotoSansCJKjp-Black.otf')}}
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{width:1080px;height:1350px;overflow:hidden}}
body{{font-family:'S';color:#fff;position:relative;background:radial-gradient(700px 600px at 100% 62%,rgba(40,150,100,.42),transparent 70%),radial-gradient(600px 500px at 0% 100%,rgba(190,50,60,.30),transparent 70%),linear-gradient(170deg,#0a1830 0%,#0a2038 55%,#0a2a2e 100%)}}
.snow{{position:absolute;inset:0;background-image:radial-gradient(circle,rgba(255,255,255,.8) 0 2.4px,transparent 3px),radial-gradient(circle,rgba(255,255,255,.5) 0 1.6px,transparent 2.2px);background-size:210px 230px,140px 160px;background-position:30px 50px,90px 20px;opacity:.55}}
.pill{{position:absolute;left:64px;top:54px;padding:10px 28px;border-radius:99px;background:linear-gradient(90deg,#d8323c,#f06a4a);font-weight:900;font-size:24px;letter-spacing:.3em;color:#fff}}
.brand{{position:absolute;right:64px;top:60px;font-weight:900;font-size:36px}} .brand b{{color:#ffcf6a}}
.star{{position:absolute;left:800px;top:120px;width:170px;height:170px;font-size:150px;line-height:170px;text-align:center;filter:drop-shadow(0 0 40px rgba(255,220,120,.85))}}
.date{{position:absolute;left:64px;top:160px;font-weight:900;font-size:34px;color:#ffcf8a;letter-spacing:.02em}}
h1{{position:absolute;left:64px;top:214px;font-weight:900;font-size:120px;line-height:1.0;letter-spacing:-.02em}} h1 b{{color:#ffc24a}}
.sub{{position:absolute;left:64px;top:486px;width:560px;font-weight:700;font-size:28px;line-height:1.5}}
.card{{position:absolute;left:64px;width:600px;padding:22px 26px 22px 76px;border-radius:20px;background:rgba(255,255,255,.07);border:1.5px solid rgba(255,255,255,.18)}}
.card span{{position:absolute;left:22px;top:50%;margin-top:-22px;font-size:38px;line-height:44px}}
.card b{{display:block;font-weight:900;font-size:27px;line-height:1.4}} .card p{{margin-top:2px;font-weight:500;font-size:20px;line-height:1.45;color:#bfe0d2;white-space:nowrap}}
.bubble{{position:absolute;left:700px;top:330px;padding:14px 24px;border-radius:26px;background:#fff;color:#222;font-weight:900;font-size:27px;white-space:nowrap}}
.bubble:after{{content:'';position:absolute;left:44px;bottom:-16px;border:10px solid transparent;border-top-color:#fff;border-left-color:#fff}}
.door{{position:absolute;left:680px;top:500px;width:340px;height:448px;border-radius:6px;background:linear-gradient(90deg,#5b3620,#7a4a2a 18%,#6c4126 55%,#7d4c2c 85%,#5a351f);box-shadow:0 0 0 6px #3a2415,0 30px 60px rgba(0,0,0,.5)}}
.door .win{{position:absolute;left:54px;top:50px;width:232px;height:182px;border-radius:10px;border:8px solid #3a2415;background:linear-gradient(135deg,#ffe9a8,#ffc35a);overflow:hidden;text-align:center;font-size:120px;line-height:200px}}
.door .knob{{position:absolute;right:42px;top:268px;width:20px;height:60px;border-radius:10px;background:linear-gradient(90deg,#f6d27a,#c79a3a)}}
.door .knob:before{{content:'';position:absolute;right:10px;top:8px;width:50px;height:13px;border-radius:7px;background:linear-gradient(180deg,#f6d27a,#c79a3a)}}
.door .sign{{position:absolute;left:70px;top:262px;padding:8px 18px;background:#f7f4ec;color:#333;font-weight:900;font-size:25px;transform:rotate(-3deg);box-shadow:0 3px 8px rgba(0,0,0,.4);border-radius:3px}}
.door .panel{{position:absolute;left:54px;right:54px;top:344px;height:78px;border:3px solid rgba(58,36,21,.55);border-radius:4px}}
.door .wreath{{position:absolute;left:50%;top:-74px;margin-left:-40px;font-size:78px;line-height:1}}
.door i{{position:absolute;width:18px;height:24px;border-radius:50%}}
.em{{position:absolute;line-height:1}}
.cau{{position:absolute;left:64px;right:64px;top:1206px;font-weight:900;font-size:24px;color:#ffcf8a}}
.note{{position:absolute;left:64px;right:64px;top:1244px;font-weight:500;font-size:22px;line-height:1.5;color:#b9d6e6}}
</style></head><body><div class="snow"></div>
<div class="pill">CHRISTMAS</div><div class="brand">Room<b>Radar</b></div><div class="star">⭐</div>
<div class="date">12月　Merry Christmas！</div>
<h1>Room<br><b>for you.</b></h1>
<div class="sub">「開けたら、空いてる」を、12月も。<br>いま、クリスマスモードです。</div>
<div class="card" style="top:660px"><span>🎄</span><b>検索画面が、クリスマスの見た目に</b><p>電球と雪の飾りつき。いつもの見た目にも戻せます</p></div>
<div class="card" style="top:780px"><span>🔔</span><b>開ける前に、ドア越しにチラッと</b><p>時間割にない授業や、先に使う人がいることも</p></div>
<div class="card" style="top:900px"><span>🔍</span><b>プレゼントより、空き教室を</b><p>曜日・時限・校舎を選ぶだけ。プロフィールのリンクへ</p></div>
<div class="bubble">メリークリスマス⛄</div>
<div class="door">{bulbs}<div class="wreath">🎄</div><div class="win">⛄</div><div class="sign">空き教室？</div><div class="knob"></div><div class="panel"></div></div>
<div class="em" style="left:650px;top:900px;font-size:104px">🎁</div><div class="em" style="left:952px;top:912px;font-size:78px">🎅</div>
<div class="cau">時間割にない授業もあります。使う前にドア越しに確認を。</div>
<div class="note">本サービスは、学生が「自主創造プロジェクト」の一環として開発・運営している<br>試験運用中のサービスです。大学が公式に提供するサービスではありません。</div>
</body></html>"""
tmp = os.path.abspath(out) + ".html"; open(tmp, "w", encoding="utf-8").write(html)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=find_chrome()); pg = b.new_page(viewport={"width": 1080, "height": 1350})
    pg.goto("file://" + tmp); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(600); pg.screenshot(path=out); b.close()
os.remove(tmp); print(out)
