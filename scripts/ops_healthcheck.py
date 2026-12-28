#!/usr/bin/env python3
"""
運用ヘルスチェック — 「静かに壊れている」状態を検知して GitHub Issue で知らせる。

背景: Instagram の長期アクセストークンが 2026-08-13 に失効し、以降の自動実行が全て
失敗していたことに 9/3 まで（3週間）気づかなかった。人が見に行かなくても異常が
Issue として届くようにする。LLM は使わない（決定論的・無料・API キー不要）。

チェック項目:
  1. 検索アプリ（Render）が応答し、「試験運用中」表記が本番ページに残っているか
  2. LP（GitHub Pages）が応答し、同表記が残っているか
  3. 直近 N 日の GitHub Actions 実行に失敗がないか
  4. GitHub に自動無効化されたワークフローがないか（public リポジトリは60日間活動が無いと止まる）
  5. IG_ACCESS_TOKEN が有効か（設定されている場合のみ。失効なら再発行を促す）
  6. Instagram のトークンの延長（ig-token-refresh.yml）が、最後に成功してから何日たったか（40日を超えたら知らせる。2026-12-29）
  7. Instagram の予約投稿（data/instagram_queue.json）に、出なかった・出せなかったものが無いか（2026-12-29）
     知らせるだけで、出し直しはしない（出し直すと日時が変わるので、運営者の ALLOK が要る）

結果の扱い:
  問題あり → 固定タイトルの Issue を作成（既にあれば本文を更新。検知内容が変わった時だけコメントも付ける）
  問題なし → 開いている同名 Issue があれば「復旧を確認」とコメントして閉じる
  スクリプト自体は正常に動けば常に終了コード 0（サイトが落ちていても Action は緑。通知は Issue で行う）

使い方:
  python scripts/ops_healthcheck.py --dry-run           # 結果を表示するだけ（Issue に触らない）
  python scripts/ops_healthcheck.py --dry-run --skip-urls  # 外部URLを叩かない（ローカル動作確認用）
  python scripts/ops_healthcheck.py                     # 本番（Actions から毎日1回。2026-12-29 までは週1回）
環境変数: GITHUB_TOKEN, GITHUB_REPOSITORY（Actions が自動で渡す）, IG_ACCESS_TOKEN（任意）

注意: このワークフロー自身も60日ルールで止まりうる。止まると自分では検知できないので、
      リポジトリに何らかの活動（コミット）を保つこと。
"""
import argparse
import hashlib
import json
import os
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

import render_deploy

APP_URL = "https://nust-room-search.onrender.com"
LP_URL = "https://nu-roomradar.github.io/nust-room-search/"
REQUIRED_NOTICE = "試験運用中"  # CLAUDE.md ルール1。本番ページに残っているかを見る（2026-10-22 に学生課の文言へ）
RUN_LOOKBACK_DAYS = 14
RUN_PAGES_MAX = 10      # 実行の一覧を何ページ（×100件）まで見るか。日付で絞った一覧は GitHub 側も 1000 件まで
ISSUE_TITLE = "【運用ヘルスチェック】異常を検知しました"
FINGERPRINT_TAG = "healthcheck-fingerprint"
GITHUB_API = "https://api.github.com"
IG_HOSTS = ["https://graph.instagram.com", "https://graph.facebook.com"]
IG_API_VERSION = "v21.0"
USER_AGENT = "roomradar-ops-healthcheck"
FAILED_CONCLUSIONS = {"failure", "timed_out", "startup_failure"}
JST = render_deploy.JST

# Instagram の予約投稿の一覧（scripts/post_scheduled.py が読み書きする。状態の書き方はそちらに合わせる）
QUEUE_FILE = "data/instagram_queue.json"
QUEUE_LOOKBACK_DAYS = 14                # 予約時刻がこれより古い行は見ない（古い行でいつまでも知らせ続けないため）
QUEUE_OVERDUE = timedelta(hours=2)      # 予約時刻をこれだけ過ぎても pending／posting のままなら知らせる
QUEUE_STALE_HOURS = 6                   # scripts/post_scheduled.py の STALE と同じ数（知らせの文に出す。テストが突き合わせる）
QUEUE_HOWTO = "手順は docs/OPERATIONS.md の 3.「ヘルスチェックが知らせること」。"

# Instagram のトークンの延長。月2回（1日・15日）動くので、1回抜けても間は最長31日。2回続けて抜けると 40 日を超える。
# トークンは延長から約60日で切れるので、知らせてから20日ほど残る
TOKEN_REFRESH_WORKFLOW = "ig-token-refresh.yml"
TOKEN_REFRESH_MAX_DAYS = 40


@dataclass
class Result:
    ok: list = field(default_factory=list)        # 確認できたこと
    problems: list = field(default_factory=list)  # (見出し, 詳細) — 要対応
    notes: list = field(default_factory=list)     # 問題ではないが伝えたいこと

    def problem(self, title, detail=""):
        self.problems.append((title, detail))

    @property
    def fingerprint(self):
        """検知内容の同一性判定用。見出しの集合が同じなら同じ状態とみなす"""
        key = "\n".join(sorted(t for t, _ in self.problems))
        return hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]


# ---------------------------------------------------------------- GitHub API

class GitHub:
    def __init__(self, token, repo, session=None):
        self.repo = repo
        self.s = session or requests.Session()
        self.s.headers.update({
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": USER_AGENT,
        })

    def _req(self, method, path, **kw):
        r = self.s.request(method, f"{GITHUB_API}{path}", timeout=30, **kw)
        r.raise_for_status()
        return r.json() if r.content else None

    def get(self, path, **params):
        return self._req("GET", path, params=params)

    def post(self, path, payload):
        return self._req("POST", path, json=payload)

    def patch(self, path, payload):
        return self._req("PATCH", path, json=payload)


# ---------------------------------------------------------------- checks

def check_url(res, label, url, must_contain, attempts=3, wait=20, sleep=time.sleep):
    """200 かつ本文に must_contain を含めば OK。Render の無料プランはスリープ復帰に時間がかかるので再試行する"""
    last = None
    for i in range(attempts):
        try:
            r = requests.get(url, timeout=(10, 90), headers={"User-Agent": USER_AGENT})
            if r.status_code == 200:
                if must_contain in r.text:
                    res.ok.append(f"{label}: 200 OK、「{must_contain}」表記あり")
                else:
                    res.problem(f"{label}: 「{must_contain}」表記が本番ページに見当たりません",
                                f"{url} は 200 を返しましたが、必須表記（CLAUDE.md ルール1）が本文にありません。"
                                "直近のデプロイ内容を確認してください。")
                return
            last = f"HTTP {r.status_code}"
        except requests.RequestException as e:
            last = type(e).__name__
        if i < attempts - 1:
            sleep(wait)
    res.problem(f"{label}: 応答がありません（{last}）",
                f"{url} に {attempts} 回アクセスしましたが正常な応答が得られませんでした。"
                "Render のスリープ復帰が遅いだけの可能性もあるので、まず手動で開いて確認してください。")


def check_use_schedule(res, url=None, attempts=3, wait=20, sleep=time.sleep):
    """授業以外の使用の読み取りが生きているか（アプリの /healthz の1語を見る。2026-12-09）。
    止まると検索は黙って時間割だけの表示に戻るので、ここで気づく。この Issue は公開の場に出るので、
    読み取り先や中身のことは書かない"""
    url = url or f"{APP_URL}/healthz"
    last = None
    for i in range(attempts):
        try:
            r = requests.get(url, timeout=(10, 90), headers={"User-Agent": USER_AGENT})
            state = r.json().get("use_schedule") if r.status_code == 200 else None
            if state == "ok":
                res.ok.append("授業以外の使用の読み取り: 動いています")
                return
            if state == "off":
                res.notes.append("授業以外の使用の読み取り: 止めてあります（設定なし）。検索は時間割だけで動いています")
                return
            if state == "stale":
                res.problem("授業以外の使用の読み取りが止まっています",
                            "検索は時間割だけの表示に戻っています（空きに出る教室が、ふだんより多くなります）。"
                            "Render のログで `school_bookings` の行を見て、設定（環境変数）と読み取り先の状態を確かめてください。"
                            "手順は docs/OPERATIONS.md の 4.9。")
                return
            last = f"HTTP {r.status_code}" if r.status_code != 200 else f"状態 {state}"
        except (requests.RequestException, ValueError, AttributeError) as e:
            last = type(e).__name__
        if i < attempts - 1:
            sleep(wait)
    # まだ反映されていない（/healthz が無い）・起きたばかりで読み取り中、などは異常にしない
    res.notes.append(f"授業以外の使用の読み取り: 確かめられませんでした（{last}）")


_UNSET = object()      # 「省略」と「None を明示」を区別するための番兵


def existing_workflow_paths(root=None):
    """リポジトリに今ある .github/workflows のパス集合

    撤去したワークフローの古い失敗を報告し続けないために使う。
    ファイルが無ければ二度と実行されないので、報告しても直しようがない。
    """
    root = Path(root) if root else Path(__file__).resolve().parents[1]
    d = root / ".github" / "workflows"
    if not d.is_dir():
        return None                      # 判定材料が無いときは絞り込まない
    return {f".github/workflows/{p.name}" for p in d.iterdir()
            if p.is_file() and p.suffix in (".yml", ".yaml")}


RENDER_DEPLOY_PATH = ".github/workflows/render-deploy.yml"


def _started_in_class_hours(run):
    stamp = run.get("run_started_at") or run.get("created_at") or ""
    try:
        when = datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return False
    return render_deploy.in_class_hours(when.astimezone(render_deploy.JST))


def check_recent_runs(res, gh, days=RUN_LOOKBACK_DAYS, now=None, known_paths=_UNSET):
    """known_paths: 省略ならリポジトリから読む。None を明示すると絞り込まない"""
    now = now or datetime.now(timezone.utc)
    if known_paths is _UNSET:
        known_paths = existing_workflow_paths()
    since = (now - timedelta(days=days)).strftime("%Y-%m-%d")
    # 1回に取れるのは 100 件まで。push のたびの CI・Pages・反映の判定に、2時間おきの反映の判定（2026-11〜）が
    # 加わって、14日で 100 件を大きく超える。最初の 100 件だけ見ていると、月1回・週1回しか動かない
    # ワークフロー（トークンの自動延長など）の実行が一覧から押し出され、失敗していても気づけない。
    all_runs = []
    for page in range(1, RUN_PAGES_MAX + 1):
        data = gh.get(f"/repos/{gh.repo}/actions/runs", per_page=100, page=page, created=f">={since}")
        batch = data.get("workflow_runs", [])
        all_runs += batch
        if len(batch) < 100:
            break
    else:
        res.notes.append(f"Actions の実行が直近{days}日で {RUN_PAGES_MAX * 100} 件を超えています。"
                         "古い分は確かめられていません")

    # ワークフローごとに新しい順へ。判定に使うのは「いちばん新しい完了した実行」だけ。
    # 「直近N日に1回でも失敗したか」で見ると、直した後も N 日間ずっと報告し続けてしまい、
    # Issue が「もう直っているのに赤いまま」になる（2026-09 に実際そうなった）。
    by_workflow = {}
    removed = set()
    for run in all_runs:
        path = run.get("path")
        if known_paths is not None and path and path not in known_paths:
            removed.add(run.get("name") or path)      # 撤去済み。直しようがないので報告しない
            continue
        by_workflow.setdefault(run.get("name") or path or "?", []).append(run)
    if removed:
        res.notes.append("撤去済みのワークフローの古い実行は判定から除きました: "
                         + "、".join(sorted(removed)))

    broken = False
    for name, runs in sorted(by_workflow.items()):
        runs.sort(key=lambda r: r.get("created_at", ""), reverse=True)
        done = [r for r in runs if r.get("status") == "completed" and r.get("conclusion")]
        if any(r.get("path") == RENDER_DEPLOY_PATH for r in runs):
            # 反映の判定は2時間おきに動き、授業中の実行は Deploy Hook を呼ばずに「成功」で終わる。
            # それを最新として見ると、夜の反映の失敗が次に見るときには隠れてしまうので、授業中に始まった実行は材料にしない
            done = [r for r in done if not _started_in_class_hours(r)]
        if not done:
            continue                                    # まだ実行中のものしかない
        latest = done[0]
        if latest.get("conclusion") not in FAILED_CONCLUSIONS:
            continue                                    # 最新が通っている = いま壊れていない
        broken = True
        streak = 0
        for r in done:                                  # 直近で何回続けて失敗しているか
            if r.get("conclusion") not in FAILED_CONCLUSIONS:
                break
            streak += 1
        hint = ""
        if "instagram" in name.lower():
            hint = ("\nInstagram 系の失敗は IG_ACCESS_TOKEN の失効（約60日）をまず疑ってください。"
                    "自動更新については docs/OPERATIONS.md 4.5。")
        res.problem(f"Actions「{name}」が失敗しています（{streak} 回連続）",
                    f"最新の失敗: {latest.get('created_at', '')[:10]} {latest.get('html_url', '')}{hint}")

    if not broken:
        res.ok.append(f"GitHub Actions: 直近{days}日のワークフローはすべて最新の実行が成功しています")


def check_disabled_workflows(res, gh):
    data = gh.get(f"/repos/{gh.repo}/actions/workflows", per_page=100)
    auto_disabled = []
    for wf in data.get("workflows", []):
        state = wf.get("state")
        name = wf.get("name") or wf.get("path")
        if state == "disabled_inactivity":
            auto_disabled.append(name)
        elif state == "disabled_manually":
            res.notes.append(f"ワークフロー「{name}」は手動で無効化されています（意図したものなら対応不要）")
    if auto_disabled:
        res.problem("GitHub にワークフローが自動無効化されています: " + "、".join(auto_disabled),
                    "public リポジトリは60日間コミット等の活動が無いと schedule 実行が止められます。"
                    "Actions タブで該当ワークフローを開き「Enable workflow」を押すと復帰します。")
    else:
        res.ok.append("GitHub Actions: 自動無効化されたワークフローはありません")


def check_ig_token(res, token):
    if not token:
        res.notes.append("IG_ACCESS_TOKEN が未設定のため、Instagram トークンの確認はスキップしました")
        return
    last = None
    for host in IG_HOSTS:
        try:
            r = requests.get(f"{host}/{IG_API_VERSION}/me",
                             params={"fields": "id", "access_token": token},
                             timeout=30, headers={"User-Agent": USER_AGENT})
        except requests.RequestException as e:
            last = type(e).__name__
            continue
        if r.ok:
            res.ok.append("Instagram: アクセストークンは有効です")
            return
        try:
            err = r.json().get("error", {}) or {}
        except ValueError:
            err = {}
        code, msg = err.get("code"), str(err.get("message", ""))
        # 190 = OAuthException（失効・無効）。メッセージは伏せず載せてよい（トークン自体は含まれない）
        if code == 190 or "expired" in msg.lower():
            res.problem("Instagram のアクセストークンが失効しています",
                        "長期トークンは約60日で失効します。Meta for Developers のアプリ設定"
                        "（Instagram → API設定）で再発行し、GitHub Secrets の IG_ACCESS_TOKEN を更新してください。"
                        "更新するまで投稿ワークフローは失敗します。")
            return
        last = f"HTTP {r.status_code} code={code} {msg}".strip()
    res.problem("Instagram API に到達できません", last or "不明なエラー")


def _parse_stamp(text):
    """GitHub の時刻（2026-12-01T15:12:59Z）を、タイムゾーンつきで読む。読めなければ None"""
    try:
        return datetime.strptime(text or "", "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def check_token_refresh_age(res, gh, now=None, max_days=TOKEN_REFRESH_MAX_DAYS):
    """トークンの延長が、最後に成功してから何日たったか（2026-12-29）。

    check_ig_token は「いま使えるか」しか見ない。延長が赤くならずに止まっている（定時実行が届かない・
    ワークフローが止められている）と、切れる日まで気づけないので、成功した実行の日付を読む。
    GitHub の API を読めないときは異常にせず、読めなかったと補足に残す（落とさない）。
    dry_run の手動実行（Secret を書き換えない）も「成功」として返ってくる。API では区別できないので、
    手動のときはそう書き添える"""
    now = now or datetime.now(timezone.utc)
    label = "Instagram のトークンの延長"
    try:
        data = gh.get(f"/repos/{gh.repo}/actions/workflows/{TOKEN_REFRESH_WORKFLOW}/runs",
                      per_page=20, status="success")
        runs = list(data.get("workflow_runs") or [])
    except (requests.RequestException, ValueError, AttributeError, TypeError) as e:
        status = getattr(getattr(e, "response", None), "status_code", None)
        why = type(e).__name__ + (f" HTTP {status}" if status else "")
        res.notes.append(f"{label}: 成功した実行の記録を読めませんでした（{why}）。"
                         "最後の成功から何日たったかは、今回は確かめられていません")
        return

    # updated_at は後から書き換わることがある（古い実行のログが消えるときなど）ので、始まった時刻で見る
    done = [(when, r) for r in runs if isinstance(r, dict)
            for when in [_parse_stamp(r.get("run_started_at")) or _parse_stamp(r.get("created_at"))] if when]
    how = ("Actions の「Instagramトークンの自動更新」を開き、止められていないか・最新の実行のログを見てから、"
           "Run workflow で手動実行してください（dry_run は付けない。dry_run は Secret を書き換えません）。"
           "手順は docs/OPERATIONS.md 4.5。")
    if not done:
        res.problem(f"{label}が成功した記録がありません",
                    f"{TOKEN_REFRESH_WORKFLOW} の成功した実行が、GitHub の記録に1件もありません。"
                    f"トークンは延長から約60日で切れ、切れると自動では直せません。\n{how}")
        return

    when, latest = max(done, key=lambda x: x[0])
    days = (now - when).total_seconds() / 86400
    kind = {"schedule": "定時の実行", "workflow_dispatch": "手動の実行。dry_run だった場合、Secret は書き換わっていません"
            }.get(latest.get("event"), str(latest.get("event") or "種類は不明"))
    stamp = f"{when.astimezone(JST):%Y-%m-%d %H:%M}（{kind}）"
    if days > max_days:
        res.problem(f"{label}が、{max_days}日より長く成功していません",
                    f"最後に成功したのは {stamp}で、{int(days)} 日あまり前です。"
                    "トークンは延長から約60日で切れ、切れると自動では直せません（Meta for Developers で作り直し）。\n"
                    f"{how}")
    else:
        res.ok.append(f"{label}: 最後の成功は {int(days)} 日前（{stamp}）。{max_days}日を超えたら知らせます")


def _queue_at(text):
    """予約時刻を、タイムゾーンつきで読む。一覧の決まりは +09:00 つきの ISO。付いていなければ日本時間として読む"""
    at = datetime.fromisoformat(text)
    return at if at.tzinfo else at.replace(tzinfo=JST)


def _code(text, limit=200):
    """一覧に残っている記録（note）を Issue に写すときの形。バッククォートで囲み、@ での呼び出しなどにならないようにする"""
    text = " ".join(str(text or "").split()).replace("`", "'")[:limit]
    return f"`{text}`" if text else "（記録なし）"


def _queue_since(item, at, status):
    """時刻を過ぎたかを数えはじめる時刻。pending は予約時刻から。posting は出しはじめた時刻（started_at）から
    （定時実行が数時間遅れて拾い、いま出している最中の行を「止まった」と知らせないため。2026-12-29 点検の指摘）"""
    if status == "posting":
        try:
            return max(at, _queue_at(item["started_at"]))
        except (KeyError, TypeError, ValueError):
            pass
    return at


def check_instagram_queue(res, path=None, now=None, lookback_days=QUEUE_LOOKBACK_DAYS, overdue=QUEUE_OVERDUE):
    """予約投稿の一覧に、出なかった・出せなかったものが無いか（2026-12-29）。

    予約投稿の実行は、出すものが無ければ成功で終わる。そのため failed は次の成功した実行で、
    stale（時刻から長くたったので出さなかった）は最初から、Actions の失敗の検査（check_recent_runs）では見えない。
    見るのは、この検査が動いている checkout の中のファイル（定時実行なら main）。
    知らせるだけで、出し直しはしない。出し直すと日時が変わるので、運営者の ALLOK が要る"""
    now = now or datetime.now(timezone.utc)
    path = Path(path) if path else Path(__file__).resolve().parents[1] / QUEUE_FILE
    label = "Instagram の予約投稿"
    try:
        posts = json.loads(path.read_text(encoding="utf-8"))["posts"]
        if not isinstance(posts, list):
            raise TypeError("posts が一覧の形ではない")
    except (OSError, ValueError, KeyError, TypeError) as e:
        res.notes.append(f"{label}: 一覧（{QUEUE_FILE}）を読めませんでした（{type(e).__name__}）。"
                         "出なかった投稿があるかは、今回は確かめられていません")
        return

    oldest = now - timedelta(days=lookback_days)
    found, waiting, unreadable = 0, 0, []
    for item in posts:
        pid = str(item.get("id") or "?") if isinstance(item, dict) else "?"
        try:
            at = _queue_at(item["at"])
        except (KeyError, TypeError, ValueError):
            unreadable.append(pid)
            continue
        if at < oldest:
            continue                                    # 古い行。もう知らせない
        status = item.get("status")
        name = f"{label}「{pid}」（{at.astimezone(JST):%m/%d %H:%M}）"
        redo = ("この検査は知らせるだけで、出し直しません。出し直すと日時が変わるので、新しい日時を入れた一式に運営者の ALLOK が要ります。"
                f"出さないと決めたら、その行の status を canceled にすると、この知らせは消えます。{QUEUE_HOWTO}")
        # 見出しには、日によって変わる数（何時間たったか等）を入れない。見出しが変わるたびに Issue にコメントが付くため
        if status == "failed":
            found += 1
            res.problem(f"{name}が失敗しています",
                        f"一覧の状態が failed です。自動ではやり直しません。記録: {_code(item.get('note'))}\n"
                        "Actions の「Instagram の予約投稿」のログで理由を見てください"
                        "（code=190 ならトークンの失効。docs/OPERATIONS.md 4.5）。\n" + redo)
        elif status == "stale":
            found += 1
            res.problem(f"{name}は、出ないまま止まっています",
                        "予約時刻に出せないまま時間がたったので、出さずに止めてあります（状態は stale）。"
                        f"記録: {_code(item.get('note'))}\n" + redo)
        elif status in ("pending", "posting") and now - _queue_since(item, at, status) >= overdue:
            found += 1
            hours = int((now - at).total_seconds() // 3600)
            if status == "pending":
                detail = (f"予約時刻から約 {hours} 時間たちましたが、状態は pending のままです。"
                          "予約投稿の実行が、まだ届いていない見込みです（定時実行は GitHub の都合で数時間おきになることがあります）。\n"
                          f"予約時刻から{QUEUE_STALE_HOURS}時間以内なら、一覧の kick を書き換えて main に入れるとすぐ動いて出ます。"
                          f"{QUEUE_STALE_HOURS}時間を過ぎると、次の実行で出さずに止まります（stale）。\n" + redo)
            else:
                detail = (f"予約時刻から約 {hours} 時間たちましたが、状態は posting のままです。"
                          "出している途中で実行が止まった見込みです。二重に出さないため、自動ではやり直しません。\n"
                          "Instagram のアプリで、この投稿が出ているかを確かめてください。"
                          "出ていれば status を posted に、出ていなければ canceled にするか、ALLOK を取り直して入れ直します。"
                          + QUEUE_HOWTO)
            res.problem(f"{name}が、時刻を過ぎても出ていません", detail)
        elif status == "pending":
            waiting += 1

    if unreadable:
        res.notes.append(f"{label}: 予約時刻を読めない行があります（{'、'.join(unreadable)}）。その行は確かめられていません")
    if not found:
        res.ok.append(f"{label}: 予約時刻が直近{lookback_days}日のものに、出なかった・出せなかった投稿はありません"
                      f"（これから出す予約 {waiting} 件）")


# ---------------------------------------------------------------- report / issue

def render_report(res, now, run_url=None):
    head = f"最終チェック: {now:%Y-%m-%d %H:%M} UTC"
    if run_url:
        head += f"（[実行ログ]({run_url})）"
    lines = [head, ""]
    if res.problems:
        lines += ["## 要対応", ""]
        for title, detail in res.problems:
            lines.append(f"- **{title}**")
            lines += [f"  {l}" for l in detail.splitlines() if l.strip()]
    else:
        lines += ["## 異常なし", ""]
    if res.ok:
        lines += ["", "## 確認済み", ""] + [f"- {x}" for x in res.ok]
    if res.notes:
        lines += ["", "## 補足", ""] + [f"- {x}" for x in res.notes]
    lines += ["", "---",
              "_この Issue は `.github/workflows/ops-healthcheck.yml`（`scripts/ops_healthcheck.py`）が"
              "自動で作成・更新し、復旧を検知すると自動で閉じます。_"]
    return "\n".join(lines)


def find_open_issue(gh):
    for it in gh.get(f"/repos/{gh.repo}/issues", state="open", per_page=100):
        if "pull_request" in it:
            continue
        if it.get("title") == ISSUE_TITLE:
            return it
    return None


def sync_issue(gh, res, body, dry_run=False, out=print):
    marker = f"<!-- {FINGERPRINT_TAG}: {res.fingerprint} -->"
    full = f"{body}\n{marker}"
    issue = find_open_issue(gh)
    num = issue["number"] if issue else None

    if res.problems:
        if issue is None:
            if dry_run:
                out(f"[dry-run] Issue「{ISSUE_TITLE}」を新規作成します")
                return "create"
            gh.post(f"/repos/{gh.repo}/issues", {"title": ISSUE_TITLE, "body": full})
            return "create"
        changed = marker not in (issue.get("body") or "")
        if dry_run:
            out(f"[dry-run] Issue #{num} を更新します（検知内容の変化: {'あり' if changed else 'なし'}）")
            return "update"
        gh.patch(f"/repos/{gh.repo}/issues/{num}", {"body": full})
        if changed:
            summary = "\n".join(f"- {t}" for t, _ in res.problems)
            gh.post(f"/repos/{gh.repo}/issues/{num}/comments",
                    {"body": f"検知内容が変わったため本文を更新しました。現在の要対応:\n\n{summary}"})
        return "update"

    if issue is not None:
        if dry_run:
            out(f"[dry-run] Issue #{num} を「復旧」として閉じます")
            return "close"
        gh.post(f"/repos/{gh.repo}/issues/{num}/comments",
                {"body": f"復旧を確認しました。自動で閉じます。\n\n{body}"})
        gh.patch(f"/repos/{gh.repo}/issues/{num}", {"state": "closed", "state_reason": "completed"})
        return "close"
    return "none"


# ---------------------------------------------------------------- main

def run_checks(gh, ig_token, skip_urls=False, now=None):
    res = Result()
    if not skip_urls:
        check_url(res, "検索アプリ（Render）", APP_URL, REQUIRED_NOTICE)
        check_url(res, "LP（GitHub Pages）", LP_URL, REQUIRED_NOTICE)
        check_use_schedule(res)
    check_recent_runs(res, gh, now=now)
    check_disabled_workflows(res, gh)
    check_ig_token(res, ig_token)
    check_token_refresh_age(res, gh, now=now)
    check_instagram_queue(res, now=now)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description="RoomRadar 運用ヘルスチェック")
    ap.add_argument("--dry-run", action="store_true", help="結果を表示するだけで Issue に触らない")
    ap.add_argument("--skip-urls", action="store_true", help="外部URLのチェックを省略する（ローカル確認用）")
    args = ap.parse_args(argv)

    token = os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not token or not repo:
        print("[ERROR] GITHUB_TOKEN と GITHUB_REPOSITORY が必要です", file=sys.stderr)
        return 2

    now = datetime.now(timezone.utc)
    gh = GitHub(token, repo)
    res = run_checks(gh, os.environ.get("IG_ACCESS_TOKEN"), skip_urls=args.skip_urls, now=now)

    run_url = None
    if os.environ.get("GITHUB_RUN_ID"):
        server = os.environ.get("GITHUB_SERVER_URL", "https://github.com")
        run_url = f"{server}/{repo}/actions/runs/{os.environ['GITHUB_RUN_ID']}"

    body = render_report(res, now, run_url)
    print(body)
    print()
    action = sync_issue(gh, res, body, dry_run=args.dry_run)
    print(f"[INFO] 要対応 {len(res.problems)} 件 / Issue 操作: {action}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
