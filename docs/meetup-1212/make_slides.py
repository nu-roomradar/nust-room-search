"""12/12 自主創造プロジェクト メンバー募集交流会：当日の説明（5分）に使うスライドを作る。
提出期限 12/11（金）12:00（概要の資料と同じフォーム）。ファイル名に所属学部と氏名。
  python3 docs/meetup-1212/make_slides.py <出力フォルダ>
  → 理工学部_二川航大_RoomRadar説明資料.pdf（16:9・6枚。提出はこれ）・同 .pptx（同じ絵を貼ったもの）・s1〜s6.png
決まりは make_overview.py と同じ：必須の表記（ルール1）を全部のスライドに、「予約」「確保」と書かない、船橋を出さない、
利用の数字は公開済みのもの（検索数1,000回）だけ、12/19 のあとも続けるとは書かない（学生課と協議中）、
運営は複数人のチーム（6名・3学部）、教室数は 2026-12-06 からの45室。
授業以外の使用予定の反映（v2.11.0）は「授業以外の教室の使用予定も反映・1日6回更新」と書く。もとの情報は
「教員や団体が教室を使うときの大学のデータベース。一般の学生は見られない」とだけ言う（2026-12-06 運営者の判断）。
「公式」「リアルタイム」「予約」と書かない。サイトの名前・場所・画面・中身は出さない（言い方は学生課にも確認中。返事で直す）。"""
import base64, io, os, sys
import qrcode
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from _browser import find_chrome
from playwright.sync_api import sync_playwright
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
BASE = "理工学部_二川航大_RoomRadar説明資料"
F = os.path.join(ROOT, "video", "desk-3d", "fonts")
NOTE = "本サービスは、学生が「自主創造プロジェクト」の一環として開発・運営している試験運用中のサービスです。大学が公式に提供するサービスではありません。"

def uri(x, fmt="PNG"):
    im = x if isinstance(x, Image.Image) else Image.open(x)
    b = io.BytesIO(); (im if im.mode == "RGBA" and fmt == "PNG" else im.convert("RGB")).save(b, fmt); return f"data:image/{fmt.lower()};base64," + base64.b64encode(b.getvalue()).decode()
qr = qrcode.QRCode(border=1, box_size=10); qr.add_data("https://nu-roomradar.github.io/nust-room-search/intro.html"); qr.make(fit=True)
QR = uri(qr.make_image(fill_color="#0b1b3f", back_color="white").get_image())
IGQR = uri(os.path.join(ROOT, "assets", "lp", "instagram-qr.png"))
LOGO = uri(os.path.join(ROOT, "video", "cm-ai", "rr_logo_hd.png"))
SCR = uri(Image.open(os.path.join(ROOT, "video", "xmas-1124", "assets", "s_main_n.png")).resize((780, 1688)))

CSS = f"""
@font-face{{font-family:'S';font-weight:400;src:url('file://{F}/NotoSansCJKjp-Regular.otf')}}
@font-face{{font-family:'S';font-weight:500;src:url('file://{F}/NotoSansCJKjp-Medium.otf')}}
@font-face{{font-family:'S';font-weight:700;src:url('file://{F}/NotoSansCJKjp-Bold.otf')}}
@font-face{{font-family:'S';font-weight:900;src:url('file://{F}/NotoSansCJKjp-Black.otf')}}
@font-face{{font-family:'Syne';font-weight:400 800;src:url('file://{F}/Syne-wght.ttf')}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:'S';color:#14213d;background:#888}}
.s{{width:1600px;height:900px;position:relative;overflow:hidden;background:#fff}}
.hd{{position:absolute;left:0;right:0;top:0;height:92px;display:flex;align-items:center;padding:0 64px;border-bottom:2px solid #e2e8f4}}
.hd img{{height:50px;margin-right:16px}} .hd .nm{{font-family:Syne;font-weight:800;font-size:30px;color:#0b1b3f}}
.hd .pg{{margin-left:auto;font-family:Syne;font-weight:700;font-size:22px;color:#8a94a8}}
.ft{{position:absolute;left:64px;right:64px;bottom:22px;display:flex;gap:14px;align-items:center;padding-top:14px;border-top:2px solid #e2e8f4}}
.ft span{{flex:none;font-family:Syne;font-weight:700;font-size:14px;letter-spacing:2px;padding:3px 9px;border:1.5px solid #b9a595;border-radius:5px;color:#5b4c40}}
.ft p{{font-size:16.5px;line-height:1.5;color:#4a5263}}
.dark .ft{{border-top-color:rgba(255,255,255,.2)}} .dark .ft p{{color:#c7d6f5}} .dark .ft span{{color:#f1dcc8;border-color:#c9b3a0}}
h1{{position:absolute;left:64px;top:128px;font-weight:900;font-size:60px;line-height:1.25;color:#0b1b3f;letter-spacing:.5px}} h1 em{{font-style:normal;color:#1d4ed8}}
.lead{{position:absolute;left:66px;top:214px;font-size:27px;color:#3a455c;font-weight:500}}
.dark{{background:linear-gradient(120deg,#0b1b3f 0%,#13306e 68%,#1d4ed8 100%);color:#fff}}
.cards{{position:absolute;left:64px;right:64px;top:290px;display:flex;gap:28px}} #s4 .card{{padding:24px 34px 26px}} #s4 .card p{{margin-top:6px;font-size:23px}}
.card{{flex:1;background:#f2f6ff;border-radius:26px;padding:34px 34px 36px}}
.card .e{{font-size:64px;line-height:1}} .card b{{display:block;margin-top:18px;font-weight:900;font-size:36px;line-height:1.3;color:#0b1b3f}}
.card p{{margin-top:12px;font-size:25px;line-height:1.55;color:#3a455c}}
.c2{{padding:36px 38px 40px;display:flex;flex-direction:column;justify-content:flex-start;min-height:372px}} .c2 .no{{font-family:Syne;font-weight:800;font-size:44px;line-height:1;color:#1d4ed8;letter-spacing:1px}} .c2 b{{font-size:36px;white-space:nowrap;margin-top:22px}} .c2 p{{font-size:26px}}
.ar{{flex:none;width:56px;display:flex;align-items:center;justify-content:center;font-size:64px;font-weight:900;color:#9db5f0}}
.big{{font-weight:900;font-size:74px;line-height:1.1;color:#1d4ed8;white-space:nowrap}} .big small{{font-size:32px;color:#0b1b3f;margin-left:6px}}
ul.pt{{list-style:none}} ul.pt li{{position:relative;padding-left:52px;font-size:31px;line-height:1.45;margin-bottom:24px;color:#27324a}}
ul.pt li b{{color:#0b1b3f;font-weight:900}} ul.pt li i{{position:absolute;left:0;top:5px;font-style:normal;display:inline-flex;align-items:center;justify-content:center;width:36px;height:36px;border-radius:50%;background:#1d4ed8;color:#fff;font-size:20px;font-weight:700}}
.ph{{position:absolute;border-radius:44px;background:#1b1e25;padding:10px}} .ph img{{width:100%;height:100%;border-radius:36px;object-fit:cover;object-position:top}}
.warn{{position:absolute;font-size:25px;line-height:1.5;color:#5b4c40;background:#fff4e6;border-left:8px solid #ffb866;border-radius:10px;padding:16px 24px}}
"""
def foot(): return f'<div class="ft"><span>TEST</span><p>{NOTE}</p></div>'
def head(n): return f'<div class="hd"><img src="{LOGO}"><div class="nm">RoomRadar</div><div class="pg">{n} / 6</div></div>'

S = []
S.append(f"""<div class="s dark" id="s1">
<div style="position:absolute;left:64px;top:70px;display:flex;align-items:center;gap:22px"><img src="{LOGO}" style="height:88px"><div style="font-family:Syne;font-weight:800;font-size:58px;line-height:1">RoomRadar</div></div>
<div style="position:absolute;left:66px;top:212px;font-size:30px;font-weight:700;color:#c7d6f5">日大理工の空き教室検索 ／ 自主創造プロジェクト</div>
<div style="position:absolute;left:64px;top:300px;font-weight:900;font-size:80px;line-height:1.3;letter-spacing:1px">「開けたら、空いてる」を<br><span style="color:#ffcf99">当たり前に。</span></div>
<div style="position:absolute;left:66px;top:600px;font-size:32px;line-height:1.6;color:#dbe6fb">いっしょに作るメンバーを募集しています<br><b style="color:#fff;font-size:36px">代表　理工学部 物理学科　二川 航大</b></div>
<div class="ph" style="right:96px;top:74px;width:330px;height:700px;transform:rotate(3deg)"><img src="{SCR}"></div>
{foot()}</div>""")
S.append(f"""<div class="s" id="s2">{head(2)}
<h1>きっかけは、<em>空きコマの「教室さがし」</em></h1>
<div class="cards" style="top:250px;gap:0;align-items:stretch">
 <div class="card c2"><div class="no">01</div><b>空いている教室を<br>探して歩き回る</b><p>どこが空いているかは、<br>行ってみないと分からない。</p></div>
 <div class="ar">›</div>
 <div class="card c2"><div class="no">02</div><b>ドアを開けたら<br>授業中だった</b><p>気まずい思いをして、<br>また次の教室へ。</p></div>
 <div class="ar">›</div>
 <div class="card c2"><div class="no">03</div><b>気づけば<br>空きコマが減っている</b><p>課題や自習に使いたい時間が、<br>移動で消えていく。</p></div>
</div>
<div style="position:absolute;left:64px;right:64px;top:662px;height:112px;border-radius:22px;background:linear-gradient(100deg,#0b1b3f,#1d4ed8);display:flex;align-items:center;justify-content:center;font-weight:900;font-size:40px;color:#fff;letter-spacing:.5px">この時間を減らしたくて、<span style="color:#ffcf99">学生のチームで作りました。</span></div>
{foot()}</div>""")
S.append(f"""<div class="s" id="s3">{head(3)}
<h1>時間割から、<em>いま授業のない教室</em>がすぐ分かる</h1>
<div class="ph" style="left:84px;top:232px;width:262px;height:556px"><img src="{SCR}"></div>
<ul class="pt" style="position:absolute;left:420px;right:64px;top:262px">
 <li><i>1</i><b>スマホで開くだけ。</b>登録なし・無料の Web サービス</li>
 <li><i>2</i>開いた瞬間に、<b>いまの時限に授業のない教室</b>が一覧で出る</li>
 <li><i>3</i>曜日・時限・校舎を変えたり、<b>教室ごとの1週間</b>も見られる</li>
 <li><i>4</i>「実は使われていた」を<b>利用者どうしで知らせ合える</b></li>
</ul>
<div class="warn" style="left:420px;right:64px;top:648px">時間割にない授業や急な変更もあります。<b>入る前に、ドア越しに確認を</b>と、画面とポスターで呼びかけています。</div>
{foot()}</div>""")
S.append(f"""<div class="s" id="s4">{head(4)}
<h1>いまは、<em>駿河台キャンパスで試験運用中</em></h1>
<div class="lead">2026年10月13日〜12月19日　理工学部学生課と協議のうえ実施</div>
<div class="cards" style="top:282px">
 <div class="card"><div class="big">45<small>室</small></div><p>対象の教室<br>（タワー・スコラ／駿河台校舎）</p></div>
 <div class="card"><div class="big">1,000<small>回を突破</small></div><p>検索された回数<br>（11月上旬）</div>
 <div class="card"><div class="big">6<small>名・3学部</small></div><p>統括・開発・会計・広報・CM<br>理工／商／生産工</p></div>
</div>
<div style="position:absolute;left:64px;right:64px;top:548px;background:#fff4e6;border-left:8px solid #ffb866;border-radius:12px;padding:16px 26px;font-size:27px;line-height:1.5;color:#3a2f25"><b style="color:#b45309;font-family:Syne;letter-spacing:1px;margin-right:12px">NEW</b><b>12月から、授業以外の教室の使用予定も反映。</b>各時限の前に、1日6回更新しています。<br><span style="font-size:23px;color:#5b4c40">もとは、教員や団体が教室を使うときの大学のデータベース（一般の学生は見られない情報。空きの判定にだけ使用）</span></div>
<ul class="pt" style="position:absolute;left:64px;right:64px;top:722px">
 <li style="margin-bottom:10px;font-size:26px"><i>✓</i>企画・開発・周知・運営まで、<b>すべて学生</b>。学生課と相談しながら、表示や対象を直しています</li>
 <li style="margin-bottom:0;font-size:26px"><i>✓</i>校内のポスター掲示と Instagram で周知しています</li>
</ul>
{foot()}</div>""")
S.append(f"""<div class="s" id="s5">{head(5)}
<h1>令和9年度にやりたいこと と、<em>募集する人</em></h1>
<div style="position:absolute;left:64px;top:262px;width:640px">
 <div style="font-weight:900;font-size:30px;color:#1d4ed8;margin-bottom:20px">やりたいこと</div>
 <ul class="pt">
  <li style="font-size:31px;margin-bottom:34px"><i>1</i>年度ごとの<b>時間割の取り込み</b>を、手作業から自動に近づける</li>
  <li style="font-size:31px;margin-bottom:34px"><i>2</i><b>使った人の声</b>を聞いて、画面と案内を直していく</li>
  <li style="font-size:31px;margin-bottom:34px"><i>3</i>役割ごとに<b>引き継いで続けられる体制</b>にする</li>
 </ul></div>
<div style="position:absolute;left:760px;right:64px;top:250px;background:#f2f6ff;border:2.5px solid #c9d8fb;border-radius:26px;padding:36px 40px 38px">
 <div style="font-weight:900;font-size:30px;color:#0b1b3f;margin-bottom:8px">こんな人を探しています</div>
 <div style="font-size:25px;line-height:1.5;color:#27324a">
  <p style="padding:17px 0;border-top:2px dashed #c9d8fb"><b style="font-size:28px;color:#0b1b3f">時間割データの取り込み</b>　Python</p>
  <p style="padding:17px 0;border-top:2px dashed #c9d8fb"><b style="font-size:28px;color:#0b1b3f">画面づくり</b>　HTML・CSS、Flask</p>
  <p style="padding:17px 0;border-top:2px dashed #c9d8fb"><b style="font-size:28px;color:#0b1b3f">周知</b>　ポスター・Instagram・動画</p>
  <p style="padding:17px 0;border-top:2px dashed #c9d8fb"><b style="font-size:28px;color:#0b1b3f">企画・大学とのやり取り</b>　使う人の声を集める</p>
 </div>
 <div style="margin-top:8px;font-weight:700;font-size:26px;color:#1d4ed8">学部・学年・経験は問いません。どれか1つ、少しだけでも歓迎です。</div>
</div>
{foot()}</div>""")
S.append(f"""<div class="s dark" id="s6">
<div style="position:absolute;left:64px;top:96px;font-weight:900;font-size:68px;line-height:1.3">いっしょに、<span style="color:#ffcf99">作りませんか。</span></div>
<div style="position:absolute;left:66px;top:270px;font-size:30px;line-height:1.75;color:#dbe6fb">興味を持ってくれた方は、<b style="color:#fff">Instagram の DM</b> へどうぞ。<br>「話を聞いてみたい」だけでも歓迎です。</div>
<div style="position:absolute;left:66px;top:440px;font-family:Syne;font-weight:800;font-size:54px">@roomradar_nust</div>
<div style="position:absolute;left:66px;top:580px;font-size:28px;line-height:1.6;color:#c7d6f5">代表　理工学部 物理学科　二川 航大<br>右の QR から、2分でわかる紹介ページも見られます。</div>
<div style="position:absolute;right:72px;top:250px;display:flex;gap:36px">
 <div style="text-align:center;font-size:24px;line-height:1.5;color:#dbe6fb"><img src="{IGQR}" style="width:250px;height:250px;display:block;border-radius:20px;padding:12px;background:#fff;margin-bottom:14px"><b style="display:block;color:#fff;font-size:28px">Instagram</b>連絡はこちら</div>
 <div style="text-align:center;font-size:24px;line-height:1.5;color:#dbe6fb"><img src="{QR}" style="width:250px;height:250px;display:block;border-radius:20px;padding:12px;background:#fff;margin-bottom:14px"><b style="display:block;color:#fff;font-size:28px">紹介ページ</b>2分でわかる</div>
</div>
{foot()}</div>""")

tmp = os.path.join(OUT, "_slides.html")
open(tmp, "w", encoding="utf-8").write(f'<!doctype html><html lang="ja"><head><meta charset="utf-8"><style>{CSS}</style></head><body>{"".join(S)}</body></html>')
pngs = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=find_chrome())
    pg = b.new_page(viewport={"width": 1600, "height": 900}, device_scale_factor=2)
    pg.goto("file://" + tmp); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(800)
    for i in range(1, 7):
        path = os.path.join(OUT, f"s{i}.png"); pg.locator(f"#s{i}").screenshot(path=path); pngs.append(path)
    b.close()
os.remove(tmp)
ims = [Image.open(x).convert("RGB") for x in pngs]
ims[0].save(os.path.join(OUT, BASE + ".pdf"), "PDF", resolution=3200 / 13.333, save_all=True, append_images=ims[1:])
from pptx import Presentation
from pptx.util import Inches
pr = Presentation(); pr.slide_width, pr.slide_height = Inches(13.333), Inches(7.5)
for x in pngs:
    pr.slides.add_slide(pr.slide_layouts[6]).shapes.add_picture(x, 0, 0, width=pr.slide_width, height=pr.slide_height)
pr.save(os.path.join(OUT, BASE + ".pptx"))
print(os.path.join(OUT, BASE + ".pdf"))
