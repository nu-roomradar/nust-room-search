import os
import re
import sqlite3
import datetime
import hashlib
import secrets
import string
import collections
import functools
import time
import logging
import unicodedata
from flask import Flask, render_template, request, jsonify, redirect, url_for, make_response

import room_scope
import school_bookings   # 教務課の教室使用予定（仮。環境変数が無ければ何もしない）

app = Flask(__name__)
# 送られてくる本文の上限。報告の JSON は数百バイトしかない。上限が無いと、巨大な本文を
# 何本か送るだけでメモリを使い切らせて落とせる（2026-10-22 セキュリティ点検）
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

DB_NAME = "schedule_final.db"
JST = datetime.timezone(datetime.timedelta(hours=9))
PERIODS = {1: ("09:00", "10:40"), 2: ("10:50", "12:30"), 3: ("13:20", "15:00"),
           4: ("15:10", "16:50"), 5: ("17:00", "18:40"), 6: ("18:50", "20:30")}
# 「実は使われていた」報告の置き場所。Render の通常ディスクは再デプロイ・再起動で消えるので、
# 永続ディスク（Render Disk）を付けたら環境変数 DATA_DIR にそのマウント先を入れる。未設定なら従来どおりカレント。
# 仮予約（reservations.db）は 2026-10 に理工学部学生課との協議を受けて廃止した。
DATA_DIR    = os.environ.get("DATA_DIR", ".")
os.makedirs(DATA_DIR, exist_ok=True)
REPORTS_DB  = os.path.join(DATA_DIR, "reports.db")
REPORT_THRESHOLD = 2  # 何人報告でグレーアウトするか
# 1人（接続元）が同じ曜日・時限に報告できる教室の数。上限が無いと、回線を2つ使うだけで
# 全教室を「使用中の可能性」にできてしまう（2026-10 セキュリティ点検）
REPORT_MAX_ROOMS_PER_PERIOD = 3

def init_reports_db():
    conn = sqlite3.connect(REPORTS_DB)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            room        TEXT NOT NULL,
            day         TEXT NOT NULL,
            period      INTEGER NOT NULL,
            cancel_code TEXT NOT NULL,
            expires_at  TEXT NOT NULL,
            reporter    TEXT
        )
    """)
    # 既存の DB（reporter 列が無い頃のもの）にも列を足す
    if "reporter" not in {r[1] for r in conn.execute("PRAGMA table_info(reports)")}:
        conn.execute("ALTER TABLE reports ADD COLUMN reporter TEXT")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_rep ON reports (room, day, period)")
    # 1人が同じコマの同じ教室を2回報告できないようにする（しきい値は「人数」で数える）
    conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_rep_once ON reports (room, day, period, reporter)")
    conn.execute("CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT NOT NULL)")
    conn.commit(); conn.close()

def cleanup_reports():
    now = datetime.datetime.now(JST).isoformat()
    conn = sqlite3.connect(REPORTS_DB)
    conn.execute("DELETE FROM reports WHERE expires_at < ?", (now,))
    conn.commit(); conn.close()

def get_report_counts(day, period):
    """指定曜日・時限の教室ごとの報告**人数**を返す {room: count}

    以前は行数を数えていたため、1人が2回押すだけでしきい値（2件）に達して
    「使用中の可能性」にできた。reporter ごとに1人と数える。
    reporter が無い古い行は1行1人として数える。
    """
    conn = sqlite3.connect(REPORTS_DB)
    rows = conn.execute(
        "SELECT room, COUNT(DISTINCT COALESCE(reporter, 'legacy:' || id)) "
        "FROM reports WHERE day=? AND period=? GROUP BY room",
        (day, period)
    ).fetchall()
    conn.close()
    return {r[0]: r[1] for r in rows}

def reporter_id(ip):
    """報告者の識別子。IP をそのまま保存しないよう、DB ごとの秘密の塩でハッシュ化する

    塩は reports.db 自体に置く（gunicorn のワーカーが複数でも同じ値になるように）。
    報告は時限終了で消えるので、識別子もそれ以上は残らない。
    """
    conn = sqlite3.connect(REPORTS_DB)
    try:
        conn.execute("INSERT OR IGNORE INTO meta (k, v) VALUES ('reporter_salt', ?)",
                     (secrets.token_hex(16),))
        conn.commit()
        salt = conn.execute("SELECT v FROM meta WHERE k='reporter_salt'").fetchone()[0]
    finally:
        conn.close()
    return hashlib.sha256(f"{salt}:{ip}".encode()).hexdigest()[:16]

init_reports_db()

# セキュリティ設定
VALID_DAYS      = {'月','火','水','木','金','土'}
VALID_PERIODS   = {1,2,3,4,5,6}
VALID_BUILDINGS = {'all','tower','main'}      # 船橋校舎は 2026-12-06 から出さない（room_scope.py。学生課の依頼）
VALID_TERMS     = ('前期','後期')
_rate_store = collections.defaultdict(list)
RATE_LIMIT, RATE_WINDOW = 30, 60

# 手前にいる信頼できるプロキシの段数。Render は1段（ロードバランサ）が
# X-Forwarded-For の末尾に接続元 IP を付け足す。段数が違う環境では環境変数で変える。
TRUSTED_PROXY_HOPS = int(os.environ.get("TRUSTED_PROXY_HOPS", "1"))

def client_ip():
    """レート制限・報告者識別に使う接続元 IP

    X-Forwarded-For は「利用者が自分で書いた値, …, プロキシが付け足した値」の順に並ぶ。
    以前は**先頭**を使っていたため、利用者がヘッダを自分で付ければ好きな IP を名乗れ、
    レート制限をすり抜けられた。信頼できるプロキシが付け足した**末尾側**を使う。
    """
    hops = [h.strip() for h in request.headers.get("X-Forwarded-For", "").split(",") if h.strip()]
    if TRUSTED_PROXY_HOPS > 0 and len(hops) >= TRUSTED_PROXY_HOPS:
        return hops[-TRUSTED_PROXY_HOPS]
    return request.remote_addr or ""

RATE_STORE_MAX_KEYS = 10000   # これを超えたら、もう来ていない接続元の記録を捨てる

def is_rate_limited(ip):
    now = time.time()
    if len(_rate_store) > RATE_STORE_MAX_KEYS:
        for k in [k for k, ts in _rate_store.items() if not ts or now - ts[-1] >= RATE_WINDOW]:
            del _rate_store[k]
    _rate_store[ip] = [t for t in _rate_store[ip] if now - t < RATE_WINDOW]
    if len(_rate_store[ip]) >= RATE_LIMIT: return True
    _rate_store[ip].append(now)
    return False

def get_current_term_label():
    """いまの学期。4/1〜9/20 が前期、それ以外は後期

    DB の履修期名は前期/後期の2種に正規化済み（通年の授業は両方に展開されている）。
    """
    now = datetime.datetime.now(JST)
    return '前期' if (4, 1) <= (now.month, now.day) <= (9, 20) else '後期'

def get_current_year():
    """いまの年度。日本の年度は 4/1 始まりなので 1〜3月は前年扱い"""
    now = datetime.datetime.now(JST)
    return now.year if now.month >= 4 else now.year - 1

def get_available_years():
    """DB に入っている年度（新しい順）。年度列が無い古い DB でも落ちないようにする"""
    try:
        conn = sqlite3.connect(f"file:{DB_NAME}?mode=ro", uri=True)
        try:
            cols = {r[1] for r in conn.execute("PRAGMA table_info(schedules)")}
            if "年度" not in cols:
                return []
            return [r[0] for r in conn.execute(
                "SELECT DISTINCT 年度 FROM schedules WHERE 年度 IS NOT NULL ORDER BY 年度 DESC")]
        finally:
            conn.close()
    except Exception:
        return []

def resolve_year(requested, available):
    """選ばれた年度を決める。未指定・不正なら「いまの年度」、無ければいちばん新しい年度"""
    if not available:
        return None
    try:
        if requested is not None and int(requested) in available:
            return int(requested)
    except (TypeError, ValueError):
        pass
    current = get_current_year()
    return current if current in available else available[0]

def resolve_term(requested):
    return requested if requested in VALID_TERMS else get_current_term_label()

MAX_PERIOD = max(PERIODS)

def is_biweekly(subject):
    """時間割表の授業名に付く「【前期隔週】」「{後隔}」などの印で隔週の授業を見分ける"""
    return "隔週" in subject or "後隔" in subject or "前隔" in subject

def room_order_key(name):
    """教室を「階 → 番号」の順に並べるキー（2026-11-11 B5）。名前の最初の数字を数として比べるので、
    S201 < S706 < S1201（2階 < 7階 < 12階）、152 < 701 < 1511 になる。数字で始まらない教室（ホール・製図室など）は最後"""
    m = re.match(r"[A-Za-z]?(\d+)", str(name))
    return (0, int(m.group(1)), str(name)) if m else (1, 0, str(name))


PREF_COOKIE = "rr_pref"
PREF_MAX_AGE = 60 * 60 * 24 * 180   # 半年


def parse_pref(raw):
    """Cookie「校舎|コマ数」を検査して (校舎, コマ数) に。覚えていない・変な値なら (None, 1)"""
    if not raw or "|" not in raw:
        return None, 1
    b, s = raw.split("|", 1)
    if b not in VALID_BUILDINGS:
        return None, 1
    return b, resolve_span(s)


def resolve_span(requested):
    """「続けて使う」コマ数。1〜3。不正な値は1（絞り込みなし）"""
    try:
        n = int(requested)
    except (TypeError, ValueError):
        return 1
    return n if n in (1, 2, 3) else 1

def free_until(room, period, occupied_at):
    """room が period から続けて空いている最後の時限。period 自体が埋まっていれば period - 1"""
    last = period - 1
    for p in range(period, MAX_PERIOD + 1):
        if room in occupied_at.get(p, ()):
            break
        last = p
    return last

def period_end_dt(day_str, period_num):
    """指定の曜日・時限の終了日時（今週分）を返す"""
    day_map = {'月':0,'火':1,'水':2,'木':3,'金':4,'土':5}
    now = datetime.datetime.now(JST)
    target_wd = day_map.get(day_str, 0)
    delta = (target_wd - now.weekday()) % 7
    target_date = (now + datetime.timedelta(days=delta)).date()
    end_str = PERIODS[period_num][1]
    h, m = map(int, end_str.split(':'))
    end = datetime.datetime(target_date.year, target_date.month, target_date.day, h, m, tzinfo=JST)
    # 今日のその時限がもう終わっているなら来週の分。そうしないと、終わった時限に入れた報告が
    # 期限切れとしてすぐ消えていた（月曜 12:30 以降に「月2限」を報告するとすぐ消える、など）
    if end <= now:
        end += datetime.timedelta(days=7)
    return end

CANCEL_CODE_ALPHABET = string.ascii_uppercase + string.digits

def make_cancel_code():
    """「実は使われていた」報告を取り消すための6文字のコード

    random は疑似乱数で、出力を観察すると続きを予測できる。他人の報告を勝手に
    取り消せないよう、暗号論的に安全な secrets を使う（36^6 ≒ 21億通り）。
    """
    return ''.join(secrets.choice(CANCEL_CODE_ALPHABET) for _ in range(6))

def _asset_version():
    """static/ の中身のハッシュ。デプロイで CSS/JS が変わったらブラウザのキャッシュを捨てさせる"""
    h = hashlib.sha256()
    static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static')
    for name in sorted(os.listdir(static_dir)):
        with open(os.path.join(static_dir, name), 'rb') as f:
            h.update(f.read())
    return h.hexdigest()[:10]

ASSET_VERSION = _asset_version()


def _service_version():
    """利用者に見せる版番号（vX.Y.Z の X.Y.Z。docs/OPERATIONS.md 4.11）。リポジトリ直下の VERSION を読む。
    紹介ページ・about・dashboard は静的なので同じ番号を直書きしていて、tests/test_version.py が一致を検査する"""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'VERSION'), encoding='utf-8') as f:
            v = f.read().strip()
    except OSError:
        return ''
    return v if re.fullmatch(r'\d+\.\d+\.\d+', v) else ''

SERVICE_VERSION = _service_version()


# 期間限定の見た目（季節の着せ替え。2026-10-30 運営）。日本時間の日付で自動で切り替わり、期間が過ぎたら元に戻る。
# (名前, (開始の月, 日), (終了の月, 日)) を毎年くり返す。中身は static/app.css の .theme-<名前> とテンプレートの飾り。
# 期間は東京ディズニーリゾートのスペシャルイベントをもとに運営が決めた（2026-10-30）。ハロウィーン 9/16〜11/10、
# クリスマス 11/11〜12/25（ディズニーは 2026年 ハロウィーン 9/16〜10/31、クリスマス 11/11〜12/25）。年に一度見直す。
# 利用者は画面のスイッチで着せ替えのオン・オフを選べる。選んだ状態は季節をまたいでまとめて覚える（端末に rr_theme。
# オンにした人は次の季節も着せ替え、オフにした人は通常のまま。2026-11-06 運営。static/app.js「季節の見た目の切り替え」）。
# 環境変数 SEASON_THEME で上書きできる（"off" で止める、"halloween" などで期間外でも出す。確認用・緊急停止用）
# お正月は 12/29〜1/15（2026-11-13 運営「正月は 12/29 からでいい」）。年をまたぐ期間なので、月日の比べ方は in_period を通す。
# 12/26〜12/28 は通常のまま。年内（12/29〜12/31）は「よいお年を！」、1/1 から「明けましておめでとう！」（newyear_words）
SEASON_THEMES = [("halloween", (9, 16), (11, 10)), ("christmas", (11, 11), (12, 25)), ("newyear", (12, 29), (1, 15))]
# いっしょに選べる季節の組。切り替え（通常｜🎃｜🎄｜🎍）に前の季節を残すのは、同じ組の中だけ
# （お正月の期間もハロウィーンとクリスマスを選べる。2026-12-31 運営。先の季節は出さないので、10月に 🎍 は出ない）
SEASON_GROUPS = [("halloween", "christmas", "newyear")]
# 見た目を作り終えた季節だけ画面に出す。作り終えていない季節の期間は、直前の季節の見た目をスイッチで選べるようにする
# （スイッチを消さない。2026-11-06 運営）。クリスマスは「雪の夜のイルミネーション」＋「夜空→もみの森」の色（2026-11-06 運営）
SEASON_READY = {"halloween", "christmas", "newyear"}
SEASON_LABELS = {"halloween": "ハロウィーン仕様", "christmas": "クリスマス仕様", "newyear": "お正月仕様"}
SEASON_EMOJI = {"halloween": "🎃", "christmas": "🎄", "newyear": "🎍"}
# 何も選んでいない人にも着せ替えを出す期間（既定でオン）。季節の期間のうちこれ以外は、スイッチで選んだ人だけ。
# ハロウィーンは 10/31 まで、クリスマスは 12/1〜12/25（11/11〜11/30 は選んだ人だけ）。2026-11-06 運営
SEASON_DEFAULT_ON = {"halloween": ((9, 16), (10, 31)), "christmas": ((12, 1), (12, 25)), "newyear": ((12, 29), (1, 15))}


# お正月仕様のロゴの横に出す、その年の干支（子丑寅卯辰巳午未申酉戌亥。2020年が子年）。年が変われば自動で替わる
ETO_EMOJI = ["🐭", "🐮", "🐯", "🐰", "🐲", "🐍", "🐴", "🐑", "🐵", "🐔", "🐶", "🐗"]


def eto_emoji(year):
    return ETO_EMOJI[(year - 2020) % 12]


def in_period(md, start, end):
    """月日 (月, 日) が期間に入っているか。年をまたぐ期間（12/29〜1/15）は、始まり以降か終わり以前"""
    return start <= md <= end if start <= end else (md >= start or md <= end)


def newyear_year(now):
    """お正月仕様が祝う年。12月のうちは次の年（干支も次の年のもの）"""
    return now.year + 1 if now.month == 12 else now.year


def newyear_words(now):
    """お正月仕様の帯と、切り替えたときの言葉。年内は年末のあいさつ、年が明けたら新年のあいさつ"""
    if now.month == 12:
        return {"greet": "よいお年を！", "line": "来年も、空きコマはここで。"}
    return {"greet": "明けましておめでとう！", "line": "今年も、空きコマはここで。"}


def season_theme(now=None):
    forced = os.environ.get("SEASON_THEME", "").strip()
    if forced:
        return None if forced == "off" else forced if forced in {n for n, _, _ in SEASON_THEMES} else None
    md = ((now or datetime.datetime.now(JST)).month, (now or datetime.datetime.now(JST)).day)
    return next((name for name, start, end in SEASON_THEMES if in_period(md, start, end)), None)


def season_group(season):
    """その季節と同じ組の季節（年の中での順）"""
    group = next((g for g in SEASON_GROUPS if season in g), (season,))
    return [n for n, _, _ in SEASON_THEMES if n in group]


def season_default_on(season, now=None):
    """その季節の見た目を、何も選んでいない人にも出すか。SEASON_THEME で強制したとき（確認用）は出す"""
    if os.environ.get("SEASON_THEME", "").strip():
        return True
    window = SEASON_DEFAULT_ON.get(season)
    if window is None:
        return True
    now = now or datetime.datetime.now(JST)
    return in_period((now.month, now.day), window[0], window[1])


def current_season(now=None):
    """画面に出す季節と、既定でオンにするか。見た目ができていない季節の期間は、
    直前のできている季節を「選んだ人だけ」で出す（スイッチを消さないため）"""
    now = now or datetime.datetime.now(JST)
    season = season_theme(now)
    if season in SEASON_READY:
        return season, season_default_on(season, now)
    if season and not os.environ.get("SEASON_THEME", "").strip():
        names = season_group(season)
        for prev in reversed(names[:names.index(season)]):
            if prev in SEASON_READY:
                return prev, False
    return None, False


def season_choices(now=None):
    """画面の切り替え（通常｜🎃｜🎄｜🎍）で選べる見た目。季節の期間に入っていれば、その冬にもう始まった
    （見た目のできている）季節を全部出す。10月はハロウィーンだけ、11/11 からはハロウィーンとクリスマス、
    12/29〜1/15 はお正月もいれて3つ（2026-12-31 運営）。先の季節は先取りしない。季節の期間の外は出さない（2026-11-07 運営）"""
    now = now or datetime.datetime.now(JST)
    season, _ = current_season(now)
    if season is None:
        return []
    if os.environ.get("SEASON_THEME", "").strip():
        return [season]                                  # 確認用に強制したときは、その季節だけ
    names = season_group(season)                         # 同じ組の中で、いまの季節までに始まったもの
    return [n for n in names[:names.index(season) + 1] if n in SEASON_READY]


# 終了の案内（2026-12-18、念のための用意。ふだんは出ない）。Render の環境変数 SERVICE_ENDED に何か入れると、
# 検索の画面3つ（/・/room・/room/<教室>）が「テスト運用は終了しました」の1枚に替わる。消せば元に戻る。
# /healthz・報告の API・static はそのまま（docs/OPERATIONS.md 4.13）
ENDED_PAGES = {"index", "room_search", "room_week"}


def service_ended():
    return bool(os.environ.get("SERVICE_ENDED", "").strip())


@app.before_request
def show_ended_page():
    if request.endpoint in ENDED_PAGES and service_ended():
        resp = app.make_response(render_template("ended.html", asset_version=ASSET_VERSION))
        resp.headers["Cache-Control"] = "no-store"
        return resp


@app.context_processor
def inject_service_version():
    # 足元の「© 2026–2027」の年は、年が変わったら自動でのびる（紹介ページなどの静的なページは、年のはじめに手で直す）
    year = datetime.datetime.now(JST).year
    return {"rr_version": SERVICE_VERSION, "rr_years": "2026" if year <= 2026 else f"2026–{year}"}


@app.context_processor
def inject_season_theme():
    season, on = current_season()
    return {"season": season, "season_label": SEASON_LABELS.get(season, ""), "season_on": bool(season) and on,
            "season_choices": season_choices(), "season_labels": SEASON_LABELS, "season_emoji": SEASON_EMOJI,
            "eto_emoji": eto_emoji(newyear_year(datetime.datetime.now(JST))),
            "newyear_words": newyear_words(datetime.datetime.now(JST))}


# ブラウザへの安全設定（2026-10 セキュリティ点検）。画面はインラインの script / onclick を使っているので、
# script-src までは絞らず、他サイトへの埋め込み（クリックジャッキング）・MIME の推測・不要な機能だけを止める
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Content-Security-Policy": "frame-ancestors 'none'; object-src 'none'; base-uri 'self'; form-action 'self'",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Strict-Transport-Security": "max-age=31536000",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


@app.after_request
def add_security_headers(resp):
    for k, v in SECURITY_HEADERS.items():
        resp.headers.setdefault(k, v)
    return resp


def report_target(data):
    """報告・取り消しの本文から (教室, 曜日, 時限) を取り出す。形がおかしければ None。
    リストや入れ子の値を送られても 500 にならないよう、型から確かめる"""
    if not isinstance(data, dict):
        return None
    room   = str(data.get('room', '')).strip()[:20]
    day    = data.get('day', '')
    period = data.get('period', 0)
    if not room or not isinstance(day, str) or day not in VALID_DAYS:
        return None
    if type(period) is not int or period not in VALID_PERIODS:
        return None
    return room, day, period


@app.errorhandler(413)
def too_large(_e):
    return jsonify({'ok': False, 'error': 'too_large'}), 413


@app.route('/api/report', methods=['POST'])
def api_report():
    target = report_target(request.get_json(silent=True))
    # 教室マスタに無い名前は受け付けない（存在しない教室名で DB を埋められないように）
    if target is None or target[0] not in known_room_names():
        return jsonify({'ok': False, 'error': 'invalid'}), 400
    room, day, period = target

    ip = client_ip()
    if is_rate_limited(ip):
        return jsonify({'ok': False, 'error': 'rate_limited'}), 429

    cleanup_reports()
    expires = period_end_dt(day, period).isoformat()
    cancel_code = make_cancel_code()
    reporter = reporter_id(ip)

    conn = sqlite3.connect(REPORTS_DB)
    already = conn.execute("SELECT COUNT(*) FROM reports WHERE day=? AND period=? AND reporter=?",
                           (day, period, reporter)).fetchone()[0]
    if already >= REPORT_MAX_ROOMS_PER_PERIOD:
        conn.close()
        return jsonify({'ok': False, 'error': 'too_many_reports'}), 429
    try:
        conn.execute(
            "INSERT INTO reports (room, day, period, cancel_code, expires_at, reporter) VALUES (?,?,?,?,?,?)",
            (room, day, period, cancel_code, expires, reporter)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        # 同じ人が同じコマの同じ教室をもう報告している。1人で「使用中の可能性」にさせない
        conn.close()
        return jsonify({'ok': False, 'error': 'already_reported'}), 409
    conn.close()
    count = get_report_counts(day, period).get(room, 0)

    return jsonify({'ok': True, 'cancel_code': cancel_code, 'count': count})


@app.route('/api/report/cancel', methods=['POST'])
def api_report_cancel():
    data = request.get_json(silent=True)
    target = report_target(data)
    cancel_code = str(data.get('cancel_code', '')).strip()[:10] if target else ''
    if target is None or not cancel_code:
        return jsonify({'ok': False}), 400
    room, day, period = target
    # キャンセルコードの総当たりを防ぐため、取り消しにもレート制限をかける
    if is_rate_limited(client_ip()):
        return jsonify({'ok': False, 'error': 'rate_limited'}), 429

    conn = sqlite3.connect(REPORTS_DB)
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM reports WHERE room=? AND day=? AND period=? AND cancel_code=?",
        (room, day, period, cancel_code)
    )
    deleted = cur.rowcount
    conn.commit(); conn.close()
    return jsonify({'ok': deleted > 0})


@app.route('/healthz')
def healthz():
    """運用の確認用。授業以外の使用の読み取りが生きているかを1語で返す（off / loading / ok / stale）。
    読み取りが止まると、検索は黙って時間割だけの表示に戻る。気づけるように、週のヘルスチェックがここを見る。
    中身・読み取り先・失敗の理由は出さない（2026-12-09）"""
    if school_bookings.enabled():
        # 起きたばかりのときは、ここで読み取りを始めさせる（検索と同じ入口）
        school_bookings.booked_rooms(datetime.datetime.now(JST).date(), PERIODS, known_room_keys())
    resp = jsonify({'ok': True, 'use_schedule': school_bookings.health()})
    resp.headers['Cache-Control'] = 'no-store'
    return resp


def upcoming_period(now):
    """いまの授業時限。休み時間なら次の時限。1限の前も1限を返す。最終時限の後は None。"""
    c_time = now.strftime("%H:%M")
    for p, (s, e) in PERIODS.items():
        if c_time <= e:
            return p
    return None

@app.route('/', methods=['GET', 'POST'])
def index():
    now = datetime.datetime.now(JST)
    DAY_NAMES = ["月", "火", "水", "木", "金", "土", "日"]
    day = DAY_NAMES[now.weekday()]

    # 開いた瞬間に「いま／このあと空いている教室」を出す。
    # 授業時間帯と休み時間はその日の時限。授業が終わった後と日曜は、次に授業がある日の1限を出す
    auto_period = upcoming_period(now)
    period = auto_period or 1
    auto_note = None
    if now.weekday() == 6:
        day, period, auto_note = "月", 1, "本日は授業がありません"
    elif auto_period is None:
        day = "月" if now.weekday() == 5 else DAY_NAMES[now.weekday() + 1]
        auto_note = "本日の授業は終了しました"

    base_period_note = auto_note      # 日曜・授業の後（自動表示が「次の授業日の1限」になっている）
    building = "all"
    empty_rooms = None
    biweekly_rooms = []
    error_message = None
    auto = request.method == 'GET'
    searched = auto
    if not auto:
        auto_note = None

    period_times = {p: f"{s}–{e}" for p, (s, e) in PERIODS.items()}

    # 年度・学期は選べる。未指定なら「いまの年度・いまの学期」を既定にする
    available_years = get_available_years()
    year = resolve_year(None, available_years)
    term = get_current_term_label()
    span = 1

    # 前に選んだ校舎と「続けて使う」を覚えておき、次に開いたとき（GET）もその条件で出す（2026-11-09 定着の改善 A3）。
    # URL の ?building=&span= でも渡せる（ホーム画面・ブックマーク用）。どちらも検査して、変な値は既定に戻す
    remembered = False
    pref_building, pref_span = parse_pref(request.cookies.get(PREF_COOKIE))
    # 時限の切り替え［いま｜次｜明日］と校舎のタブ（2026-11-11 B1・B4）。どれも GET のリンクで、?day=&period= を検査して受ける
    base_day, base_period = day, period
    if request.method == 'GET':
        q_day = request.args.get('day')
        try:
            q_period = int(request.args.get('period', ''))
        except ValueError:
            q_period = None
        if q_day in VALID_DAYS and q_period in VALID_PERIODS and (q_day, q_period) != (base_day, base_period):
            day, period, auto, auto_note = q_day, q_period, False, None
    if request.method == 'GET':
        q_building, q_span = request.args.get('building'), request.args.get('span')
        if q_building is not None or q_span is not None:
            building = q_building if q_building in VALID_BUILDINGS else 'all'
            span = resolve_span(q_span)
        elif pref_building:
            building, span = pref_building, pref_span
            remembered = building != 'all' or span > 1

    if request.method == 'POST':
        searched = True
        # 不正な値は既定値に戻す。以前は period が数字でないと 500 になっていた（2026-10 セキュリティ点検）
        form_day = request.form.get('day')
        day = form_day if form_day in VALID_DAYS else day
        try:
            form_period = int(request.form.get('period', ''))
        except ValueError:
            form_period = None
        period = form_period if form_period in VALID_PERIODS else period
        form_building = request.form.get('building')
        building = form_building if form_building in VALID_BUILDINGS else 'all'
        year = resolve_year(request.form.get('year'), available_years)
        term = resolve_term(request.form.get('term'))
        span = resolve_span(request.form.get('span'))

    try:
        if not os.path.exists(DB_NAME):
            raise FileNotFoundError(f"データベースファイル '{DB_NAME}' が見つかりません。")

        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()

        # 年度と学期は利用者が選ぶ。既定は「いまの年度・いまの学期」。
        # 以前は日付から決め打ちしていて、他の学期・年度を見る手段が無かった。
        # その日の全時限の占有をまとめて引く。「何限まで続けて空いているか」を出すため
        where, params = ["曜日=?", "履修期名=?"], [day, term]
        room_where, room_params = [], []
        if year is not None:
            where.append("年度=?"); params.append(year)
            room_where.append("年度=?"); room_params.append(year)
        cur.execute(f"SELECT 時限, 教室, 科目名 FROM schedules WHERE {' AND '.join(where)}", params)
        occupied_at = collections.defaultdict(set)
        subjects_here = collections.defaultdict(set)   # この時限に入っている授業名（隔週判定用）
        for p_, room_, subj in cur.fetchall():
            occupied_at[int(p_)].add(str(room_))
            if int(p_) == period:
                subjects_here[str(room_)].add(subj or "")
        occupied = occupied_at[period]

        building_name = {"tower": "タワースコラ", "main": "駿河台校舎"}.get(building)
        if building_name:
            room_where.append("building = ?"); room_params.append(building_name)
        q_all = "SELECT name, building FROM classrooms"
        if room_where:
            q_all += " WHERE " + " AND ".join(room_where)

        cur.execute(q_all, room_params)
        all_rooms = [r for r in cur.fetchall() if room_scope.is_shown(r[0], r[1])]     # 出す範囲の教室だけ（船橋・タワー7階以上・製図室は出さない）
        conn.close()

        # 教務課の教室使用予定（授業以外の予約）が入っている教室も、空きには出さない（仮。school_bookings.py）。
        # 予定は日付で来るので、いまの年度・学期を見ているときだけ、この曜日・時限が次に来る日の分を使う
        booked_here = set()
        if school_bookings.enabled() and is_current_view(year, term):
            booked = school_bookings.booked_rooms(period_end_dt(day, period).date(), PERIODS, known_room_keys())
            for p_, keys in booked.items():
                names = {str(r[0]) for r in all_rooms if normalize_room(str(r[0])) in keys}
                occupied_at[p_].update(names)
                if p_ == period:
                    booked_here = names

        empty_rooms = sorted(
            [{"name": r[0], "building": r[1],
              "free_until": free_until(str(r[0]), period, occupied_at)}
             for r in all_rooms if str(r[0]) not in occupied],
            key=lambda x: (x['building'] != 'タワースコラ', x['building'] != '駿河台校舎', room_order_key(x['name']))
        )
        # 「続けて使う」で絞る。span=2 なら、この時限と次の時限の両方が空いている教室だけ
        empty_rooms = [r for r in empty_rooms if r["free_until"] - period + 1 >= span]

        # 隔週の授業1つだけで埋まっている教室は、週によっては空いている。
        # 何週目に授業があるかは授業カレンダーが無いと分からないので、本体の結果には混ぜず別枠で出す。
        # 隔週の授業が2つ以上ある（A週・B週で交互に使う等）教室は毎週埋まりうるので出さない。
        biweekly_rooms = sorted(
            [{"name": r[0], "building": r[1]} for r in all_rooms
             if str(r[0]) not in booked_here
             and len(subjects_here.get(str(r[0]), ())) == 1
             and is_biweekly(next(iter(subjects_here[str(r[0])])))],
            key=lambda x: (x['building'] != 'タワースコラ', x['building'] != '駿河台校舎', x['name'])
        ) if span == 1 else []

    except Exception as e:
        logging.error(f"RoomRadar error: {e}")
        error_message = "検索中にエラーが発生しました。時間をおいて再試行してください。"
        empty_rooms = []
        biweekly_rooms = []

    # 使った目的のワンタップ調査（任意・匿名）。今日のいまの時限か次の時限を見ているときだけ聞く。
    # 来週の予定を眺めているときなど、実際に使うわけではない検索では聞かない（2026-10-25 運営）
    now_period = upcoming_period(now)
    ask_purpose = bool(searched and not error_message and empty_rooms and is_current_view(year, term)
                       and now_period is not None and day == DAY_NAMES[now.weekday()]
                       and period in (now_period, now_period + 1))

    # 「実は使われていた」の報告数を取得（検索済みの場合のみ）
    cleanup_reports()
    report_counts   = get_report_counts(day, period) if searched else {}

    # static/app.js が読む設定。テンプレート内の JS に Jinja を埋め込まないための受け渡し口
    rr_config = {
        'day': day, 'period': period,
        'searched': searched, 'auto': auto, 'error': bool(error_message),
        'count': len(empty_rooms or []),
        'year': year, 'term': term, 'building': building,
        'periods': {p: [s, e] for p, (s, e) in PERIODS.items()},
        'ask_purpose': ask_purpose,
        'remembered': remembered,
    }

    # 時限の切り替えと校舎のタブ。いまの年度・学期を見ているときだけ出す
    slot_chips, building_tabs = [], []
    if is_current_view(year, term) and not error_message:
        def slot_url(d, p, b=None):
            q = {} if (d, p) == (base_day, base_period) else {"day": d, "period": p}
            if b is not None:
                q.update(building=b, span=span)
            return url_for('index', **q)
        slots = [("次" if base_period_note else "いま", base_day, base_period)]
        if not base_period_note and base_period < MAX_PERIOD:
            slots.append(("次", base_day, base_period + 1))
        if not base_period_note:
            nd = "月" if now.weekday() >= 5 else DAY_NAMES[now.weekday() + 1]
            slots.append(("明日" if now.weekday() < 5 else "月曜", nd, 1))
        slot_chips = [{"tag": t, "label": f"{d}曜{p}限", "href": slot_url(d, p), "on": (d, p) == (day, period)} for t, d, p in slots]
        building_tabs = [{"label": lb, "href": slot_url(day, period, code), "on": building == code, "code": code}
                         for code, lb in (("all", "すべて"), ("tower", "タワースコラ"), ("main", "駿河台校舎"))]

    resp = make_response(render_template(
        'index.html',
        rr_config=rr_config, remembered=remembered, slot_chips=slot_chips, building_tabs=building_tabs,
        biweekly_rooms=biweekly_rooms,
        auto=auto, auto_note=auto_note,
        asset_version=ASSET_VERSION,
        empty_rooms=empty_rooms, ask_purpose=ask_purpose,
        selected_day=day, selected_period=period,
        selected_building=building,
        error_message=error_message,
        period_times=period_times,
        searched=searched,
        report_counts=report_counts,
        report_threshold=REPORT_THRESHOLD,
        current_term=get_current_term_label(),
        selected_year=year, selected_term=term, selected_span=span,
        max_period=MAX_PERIOD,
        available_years=available_years,
        available_terms=VALID_TERMS,
        # いま（実時間）と違う年度・学期を見ているときに注意を出すための材料
        is_current_view=is_current_view(year, term),
        current_year=get_current_year(),
    ))
    # 自分で選んだとき（検索・URL で指定）だけ覚える。年度・学期は覚えない（次に開くときは「いま」を出すため）
    if request.method == 'POST' or request.args.get('building') is not None or request.args.get('span') is not None:
        resp.set_cookie(PREF_COOKIE, f"{building}|{span}", max_age=PREF_MAX_AGE, httponly=True, samesite='Lax',
                        secure=request.headers.get('X-Forwarded-Proto', request.scheme) == 'https')
    return resp

WEEK_DAYS = ["月", "火", "水", "木", "金", "土"]
BUILDING_ORDER = ["タワースコラ", "駿河台校舎", "船橋校舎"]
BUILDING_CLASS = {"タワースコラ": "tower", "駿河台校舎": "surugadai", "船橋校舎": "funabashi"}
ROOM_QUERY_MAX = 40


def normalize_room(text):
    """教室名の表記ゆれを吸収する。全角/半角・大文字/小文字・空白の違いを無視する（「ｓ３０３」→「s303」）"""
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", text or "")).lower()


def room_sort_key(room):
    b = room["building"]
    return (BUILDING_ORDER.index(b) if b in BUILDING_ORDER else len(BUILDING_ORDER), room_order_key(room["name"]))


def list_rooms(year):
    """検索対象の教室（教室マスタ）を校舎順に。年度が無い古い DB なら全件。DB が読めなければ空"""
    try:
        conn = sqlite3.connect(f"file:{DB_NAME}?mode=ro", uri=True)
        try:
            if year is None:
                rows = conn.execute("SELECT DISTINCT name, building FROM classrooms").fetchall()
            else:
                rows = conn.execute("SELECT name, building FROM classrooms WHERE 年度=?", (year,)).fetchall()
        finally:
            conn.close()
    except sqlite3.Error as e:
        logging.error(f"RoomRadar list_rooms error: {e}")
        return []
    return sorted(({"name": str(n), "building": b} for n, b in rows if room_scope.is_shown(n, b)), key=room_sort_key)


@functools.lru_cache(maxsize=1)
def known_room_names():
    """報告を受け付ける教室名（全年度の教室マスタ）。時間割DBはデプロイ中に変わらないので1回だけ読む"""
    return frozenset(r["name"] for r in list_rooms(None))


@functools.lru_cache(maxsize=1)
def known_room_keys():
    """教務課の使用予定と照合する教室名の鍵（全年度の教室マスタと時間割の教室。表記ゆれは normalize_room で吸収）"""
    keys = {normalize_room(n) for n in known_room_names()}
    try:
        conn = sqlite3.connect(f"file:{DB_NAME}?mode=ro", uri=True)
        try:
            keys.update(normalize_room(str(r[0])) for r in conn.execute("SELECT DISTINCT 教室 FROM schedules"))
        finally:
            conn.close()
    except sqlite3.Error as e:
        logging.error(f"RoomRadar known_room_keys error: {e}")
    return frozenset(keys)


def find_rooms(query, rooms):
    """教室名で探す。表記ゆれを吸収して完全一致があればそれだけ、無ければ部分一致を全部返す"""
    q = normalize_room(query)
    if not q:
        return []
    exact = [r for r in rooms if normalize_room(r["name"]) == q]
    if exact:
        return exact
    return [r for r in rooms if q in normalize_room(r["name"])]


def effective_year():
    """「いま」として扱う年度。4月になっても新しい年度の時間割が入っていないあいだは、入っているいちばん新しい年度
    （2027-01-01。それまでは、その時期に開くと「年度と学期を戻してください」と出て、戻す先が無かった）"""
    return resolve_year(None, get_available_years()) or get_current_year()


def missing_year():
    """カレンダーの上のいまの年度の時間割が入っていないとき、その年度。入っていれば None"""
    years, current = get_available_years(), get_current_year()
    return current if years and current not in years else None


def is_current_view(year, term):
    """いま（実時間）の年度・学期を見ているか。年度は effective_year で比べる"""
    return year in (None, effective_year()) and term == get_current_term_label()


@app.context_processor
def inject_missing_year():
    return {"missing_year": missing_year()}


def group_by_building(rooms):
    groups = collections.OrderedDict()
    for r in sorted(rooms, key=room_sort_key):
        groups.setdefault(r["building"], []).append(r)
    return groups


def _render_room_search(query, rooms, year, term, matches=(), not_found=False):
    return render_template(
        'room_search.html', query=query, matches=group_by_building(matches), match_count=len(matches),
        not_found=not_found, all_rooms=group_by_building(rooms), room_list=rooms,
        year=year, term=term, available_years=get_available_years(), available_terms=VALID_TERMS,
        building_class=BUILDING_CLASS, asset_version=ASSET_VERSION,
    )


@app.route('/room')
def room_search():
    """教室名から、その教室の1週間を探す。1件に決まればそのまま1週間のページへ"""
    year = resolve_year(request.args.get('year'), get_available_years())
    term = resolve_term(request.args.get('term'))
    query = (request.args.get('q') or '').strip()[:ROOM_QUERY_MAX]
    rooms = list_rooms(year)
    matches = find_rooms(query, rooms)
    if len(matches) == 1:
        return redirect(url_for('room_week', name=matches[0]["name"], year=year, term=term))
    return _render_room_search(query, rooms, year, term, matches)


@app.route('/room/<path:name>')
def room_week(name):
    """教室ごとの1週間。どの曜日・時限が空いているかを一目で見る"""
    available_years = get_available_years()
    year = resolve_year(request.args.get('year'), available_years)
    term = resolve_term(request.args.get('term'))
    rooms = list_rooms(year)
    room = next((r for r in rooms if r["name"] == name), None)
    if room is None:
        # 表記ゆれ（全角/半角など）で1室に決まるなら、その教室へ転送する。
        # 2026-09 に DB の教室名を NFKC に揃えたので、それ以前のリンク（階段教室（大）等）もここで拾う
        same = [r for r in rooms if normalize_room(r["name"]) == normalize_room(name)]
        if len(same) == 1:
            return redirect(url_for('room_week', name=same[0]["name"], year=year, term=term))
        # 年度を切り替えたらその年度には無い教室だった、URL を手で打った、などは探す画面に回す。
        # URL の文字列をそのまま長々と画面に出さない（第三者が作ったリンクで好きな文を出させない）
        return _render_room_search(name[:ROOM_QUERY_MAX], rooms, year, term, not_found=True), 404

    where, params = ["教室=?", "履修期名=?"], [name, term]
    if year is not None:
        where.append("年度=?"); params.append(year)
    conn = sqlite3.connect(f"file:{DB_NAME}?mode=ro", uri=True)
    try:
        raw = collections.defaultdict(list)
        for d, p, subj in conn.execute(
                f"SELECT 曜日, 時限, 科目名 FROM schedules WHERE {' AND '.join(where)} ORDER BY id", params):
            raw[(d, int(p))].append(subj or "")
    finally:
        conn.close()

    # 表示用に授業名を整える（「↓連続２時限【前期隔週】」などの印は落とす）。
    # 隔週の授業だけで埋まっているコマは「隔週」と示す（検索結果の「週によっては空き」と同じ判定）
    grid = {}
    for key, subjects in raw.items():
        names = []
        for subj in subjects:
            name_ = re.split(r"[↓{【]", subj)[0].strip()
            if name_ and name_ not in names:
                names.append(name_)
        distinct = set(subjects)
        grid[key] = {
            "names": names or ["授業"],
            "biweekly": len(distinct) == 1 and is_biweekly(next(iter(distinct))),
        }

    # いまの年度・学期を見ているときだけ、今日の列といまの時限を示す
    now = datetime.datetime.now(JST)
    today = WEEK_DAYS[now.weekday()] if is_current_view(year, term) and now.weekday() < 6 else None
    c_time = now.strftime("%H:%M")
    now_period = next((p for p, (s, e) in PERIODS.items() if s <= c_time <= e), None) if today else None

    # 授業以外の使用（school_bookings.py）。分かるのは今日と明日のぶんだけなので、その2日の、まだ終わっていない
    # コマにだけ「使用あり」を出す。検索では空きから外れるのに、この表では「空き」に見える食い違いをなくす（2026-12-09）。
    # 出すのは「使用あり」の一言だけ（だれが・何に、は持っていない）
    used = set()
    show_used = school_bookings.enabled() and is_current_view(year, term)
    if show_used:
        key, by_date = normalize_room(name), {}
        for d in WEEK_DAYS:
            for p in PERIODS:
                if (d, p) in grid:
                    continue
                date = period_end_dt(d, p).date()
                if (date - now.date()).days > 1:
                    continue
                if date not in by_date:
                    by_date[date] = school_bookings.booked_rooms(date, PERIODS, known_room_keys())
                if key in by_date[date].get(p, ()):
                    used.add((d, p))

    free_count = sum(1 for d in WEEK_DAYS for p in PERIODS if (d, p) not in grid and (d, p) not in used)
    return render_template(
        'room.html', room=name, building=room["building"],
        building_cls=BUILDING_CLASS.get(room["building"], ""), grid=grid,
        days=WEEK_DAYS, periods=PERIODS, year=year, term=term,
        available_years=available_years, available_terms=VALID_TERMS, room_list=rooms,
        today=today, now_period=now_period, free_count=free_count, used=used, show_used=show_used,
        total_slots=len(WEEK_DAYS) * len(PERIODS), asset_version=ASSET_VERSION,
    )

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)
