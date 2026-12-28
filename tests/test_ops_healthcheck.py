"""
scripts/ops_healthcheck.py の単体テスト。外部 API は全てフェイクに差し替える。
実行: python -m unittest discover -s tests -v
"""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ops_healthcheck as hc  # noqa: E402
import post_scheduled as ps  # noqa: E402

NOW = datetime(2026, 9, 8, 0, 0, tzinfo=timezone.utc)


class FakeResponse:
    def __init__(self, status=200, text="", json_data=None, raise_exc=None):
        self.status_code = status
        self.text = text
        self._json = json_data
        self.ok = 200 <= status < 300
        self._raise = raise_exc

    def json(self):
        if self._json is None:
            raise ValueError("no json")
        return self._json


class FakeGitHub:
    """GitHub クラスと同じ get/post/patch を持つ記録用フェイク"""

    def __init__(self, runs=None, workflows=None, issues=None, refresh_runs=None):
        self.repo = "nu-roomradar/nust-room-search"
        self.runs = runs or []
        self.workflows = workflows or []
        self.issues = issues or []
        self.refresh_runs = refresh_runs or []      # ig-token-refresh.yml の成功した実行
        self.calls = []

    def get(self, path, **params):
        self.calls.append(("GET", path, params))
        if path.endswith("/actions/runs"):
            return {"workflow_runs": self.runs}
        if path.endswith(f"/actions/workflows/{hc.TOKEN_REFRESH_WORKFLOW}/runs"):
            return {"workflow_runs": self.refresh_runs}
        if path.endswith("/actions/workflows"):
            return {"workflows": self.workflows}
        if path.endswith("/issues"):
            return self.issues
        raise AssertionError(f"unexpected GET {path}")

    def post(self, path, payload):
        self.calls.append(("POST", path, payload))
        return {"number": 99}

    def patch(self, path, payload):
        self.calls.append(("PATCH", path, payload))
        return {}


def run(name, conclusion, created, url="https://github.com/x/y/actions/runs/1", status=None, path=None):
    return {"name": name, "conclusion": conclusion, "created_at": created, "html_url": url,
            "status": status or ("completed" if conclusion else "in_progress"),
            "path": path or f".github/workflows/{name}.yml"}


# テストでは「今あるワークフロー」を明示する（実リポジトリの中身に依存させない）
KNOWN = {".github/workflows/CI.yml", ".github/workflows/Instagramへ投稿.yml",
         ".github/workflows/運用ヘルスチェック.yml"}


class UrlCheckTests(unittest.TestCase):
    def test_ok_when_200_and_notice_present(self):
        res = hc.Result()
        with mock.patch("ops_healthcheck.requests.get", return_value=FakeResponse(200, "…テスト運用中の非公式…")):
            hc.check_url(res, "App", "https://example", "テスト運用中", sleep=lambda s: None)
        self.assertEqual(res.problems, [])
        self.assertTrue(any("App" in x for x in res.ok))

    def test_problem_when_notice_missing(self):
        res = hc.Result()
        with mock.patch("ops_healthcheck.requests.get", return_value=FakeResponse(200, "<html>正式版</html>")):
            hc.check_url(res, "App", "https://example", "テスト運用中", sleep=lambda s: None)
        self.assertEqual(len(res.problems), 1)
        self.assertIn("表記が本番ページに見当たりません", res.problems[0][0])

    def test_retries_then_reports_down(self):
        res = hc.Result()
        sleeps = []
        with mock.patch("ops_healthcheck.requests.get", return_value=FakeResponse(503, "")) as g:
            hc.check_url(res, "App", "https://example", "x", attempts=3, wait=7, sleep=sleeps.append)
        self.assertEqual(g.call_count, 3)
        self.assertEqual(sleeps, [7, 7])  # 最後の試行後は待たない
        self.assertIn("応答がありません（HTTP 503）", res.problems[0][0])

    def test_recovers_on_second_attempt(self):
        res = hc.Result()
        seq = [hc.requests.ConnectionError(), FakeResponse(200, "テスト運用中")]
        with mock.patch("ops_healthcheck.requests.get", side_effect=seq):
            hc.check_url(res, "App", "https://example", "テスト運用中", sleep=lambda s: None)
        self.assertEqual(res.problems, [])


class UseScheduleCheckTests(unittest.TestCase):
    """授業以外の使用の読み取りが止まったら気づく（アプリの /healthz を見る。2026-12-09）"""

    def check(self, *responses):
        res = hc.Result()
        with mock.patch("ops_healthcheck.requests.get", side_effect=list(responses)) as g:
            hc.check_use_schedule(res, sleep=lambda s: None)
        return res, g

    def test_ok(self):
        res, g = self.check(FakeResponse(200, json_data={"ok": True, "use_schedule": "ok"}))
        self.assertEqual(res.problems, [])
        self.assertTrue(any("動いています" in x for x in res.ok))
        self.assertTrue(g.call_args.args[0].endswith("/healthz"))

    def test_stale_is_a_problem_and_says_nothing_about_the_source(self):
        res, _ = self.check(FakeResponse(200, json_data={"ok": True, "use_schedule": "stale"}))
        self.assertEqual(len(res.problems), 1)
        title, detail = res.problems[0]
        self.assertIn("止まっています", title)
        for word in ("予約", "http", "ID", "パスワード"):      # Issue は公開の場に出る
            self.assertNotIn(word, title + detail.replace("docs/OPERATIONS.md", ""))

    def test_off_is_only_a_note(self):
        res, _ = self.check(FakeResponse(200, json_data={"ok": True, "use_schedule": "off"}))
        self.assertEqual(res.problems, [])
        self.assertTrue(any("止めてあります" in x for x in res.notes))

    def test_loading_is_retried_then_ok(self):
        res, g = self.check(FakeResponse(200, json_data={"use_schedule": "loading"}),
                            FakeResponse(200, json_data={"use_schedule": "ok"}))
        self.assertEqual(g.call_count, 2)
        self.assertEqual(res.problems, [])

    def test_missing_endpoint_is_not_a_problem(self):
        # 反映の前（/healthz が無い）や、つながらないだけのときは異常にしない（応答なしは check_url が見ている）
        res, g = self.check(FakeResponse(404, "nf"), FakeResponse(404, "nf"), hc.requests.ConnectionError())
        self.assertEqual(g.call_count, 3)
        self.assertEqual(res.problems, [])
        self.assertTrue(any("確かめられませんでした" in x for x in res.notes))


class ActionsCheckTests(unittest.TestCase):
    def test_no_failures(self):
        gh = FakeGitHub(runs=[run("CI", "success", "2026-09-07T00:00:00Z")])
        res = hc.Result()
        hc.check_recent_runs(res, gh, now=NOW, known_paths=KNOWN)
        self.assertEqual(res.problems, [])
        self.assertEqual(gh.calls[0][2]["created"], ">=2026-08-25")

    def test_reads_every_page_so_rare_workflows_are_not_pushed_out(self):
        """実行が 100 件を超えても、古いページにある「月1回のワークフローの失敗」を見つける"""
        busy = [run("検索アプリを Render に反映", "success", f"2026-09-07T{h:02d}:{m:02d}:00Z")
                for h in range(24) for m in range(0, 60, 6)]                     # 新しい順に 240 件
        busy.sort(key=lambda r: r["created_at"], reverse=True)
        rare = run("Instagramトークンの自動更新", "failure", "2026-09-01T00:00:00Z", "https://gh/token")

        class PagedGitHub(FakeGitHub):
            def get(self, path, **params):
                if path.endswith("/actions/runs"):
                    self.calls.append(("GET", path, params))
                    n, size = params.get("page", 1), params["per_page"]
                    return {"workflow_runs": self.runs[(n - 1) * size:n * size]}
                return super().get(path, **params)

        gh = PagedGitHub(runs=busy + [rare])
        res = hc.Result()
        hc.check_recent_runs(res, gh, now=NOW, known_paths=None)
        self.assertEqual([c[2]["page"] for c in gh.calls], [1, 2, 3])
        self.assertEqual(len(res.problems), 1)
        self.assertIn("Instagramトークンの自動更新", res.problems[0][0])
        self.assertEqual(res.notes, [])

    def test_says_so_when_there_are_more_runs_than_it_can_read(self):
        class EndlessGitHub(FakeGitHub):
            def get(self, path, **params):
                self.calls.append(("GET", path, params))
                return {"workflow_runs": [run("CI", "success", "2026-09-07T00:00:00Z")] * params["per_page"]}

        gh = EndlessGitHub()
        res = hc.Result()
        hc.check_recent_runs(res, gh, now=NOW, known_paths=None)
        self.assertEqual(len(gh.calls), hc.RUN_PAGES_MAX)
        self.assertEqual(res.problems, [])
        self.assertTrue(any("確かめられていません" in n for n in res.notes))

    def test_deploy_failures_at_night_are_not_hidden_by_skipped_runs_in_class_hours(self):
        """反映の判定は授業中は何もせず成功で終わる。夜の失敗のあとにそれが並んでも、失敗を報告する"""
        p = ".github/workflows/render-deploy.yml"
        name = "検索アプリを Render に反映"
        runs = [run(name, "failure", "2026-09-06T13:40:00Z", "https://gh/night", path=p),   # 日曜 22:40 JST
                run(name, "failure", "2026-09-06T21:40:00Z", "https://gh/dawn", path=p),    # 月曜 6:40 JST
                run(name, "success", "2026-09-07T01:40:00Z", path=p),                       # 月曜 10:40 JST（授業中・見送り）
                run(name, "success", "2026-09-07T03:40:00Z", path=p)]                       # 月曜 12:40 JST（同上）
        res = hc.Result()
        hc.check_recent_runs(res, FakeGitHub(runs=runs), now=NOW, known_paths=None)
        self.assertEqual(len(res.problems), 1)
        self.assertIn("2 回連続", res.problems[0][0])
        self.assertIn("https://gh/dawn", res.problems[0][1])
        # 夜にうまく反映できていれば、問題なし
        runs.append(run(name, "success", "2026-09-07T11:40:00Z", path=p))                   # 月曜 20:40 JST
        res = hc.Result()
        hc.check_recent_runs(res, FakeGitHub(runs=runs), now=NOW, known_paths=None)
        self.assertEqual(res.problems, [])

    def test_groups_failures_by_workflow_and_picks_latest(self):
        gh = FakeGitHub(runs=[
            run("Instagramへ投稿", "failure", "2026-09-01T00:00:00Z", "https://gh/old"),
            run("Instagramへ投稿", "failure", "2026-09-06T00:00:00Z", "https://gh/new"),
            run("CI", "success", "2026-09-06T00:00:00Z"),
            run("CI", None, "2026-09-07T00:00:00Z"),  # 実行中は判定に使わない
        ])
        res = hc.Result()
        hc.check_recent_runs(res, gh, now=NOW, known_paths=KNOWN)
        self.assertEqual(len(res.problems), 1)
        title, detail = res.problems[0]
        self.assertIn("Instagramへ投稿", title)
        self.assertIn("2 回連続", title)
        self.assertIn("https://gh/new", detail)
        self.assertIn("IG_ACCESS_TOKEN", detail)  # Instagram 系にはトークン失効のヒント

    def test_fixed_workflow_stops_being_reported(self):
        """直したら次の実行が通った時点で報告をやめる（直近N日に失敗があっても蒸し返さない）"""
        gh = FakeGitHub(runs=[
            run("CI", "failure", "2026-09-01T00:00:00Z"),
            run("CI", "failure", "2026-09-02T00:00:00Z"),
            run("CI", "success", "2026-09-07T00:00:00Z"),   # 最新が成功 = もう壊れていない
        ])
        res = hc.Result()
        hc.check_recent_runs(res, gh, now=NOW, known_paths=KNOWN)
        self.assertEqual(res.problems, [])
        self.assertTrue(any("最新の実行が成功" in x for x in res.ok))

    def test_counts_only_the_current_failure_streak(self):
        """「連続何回」は直近の連続分だけ。間に成功があればそこで切れる"""
        gh = FakeGitHub(runs=[
            run("CI", "failure", "2026-09-01T00:00:00Z"),
            run("CI", "success", "2026-09-02T00:00:00Z"),
            run("CI", "failure", "2026-09-05T00:00:00Z"),
            run("CI", "failure", "2026-09-07T00:00:00Z"),
        ])
        res = hc.Result()
        hc.check_recent_runs(res, gh, now=NOW, known_paths=KNOWN)
        self.assertEqual(len(res.problems), 1)
        self.assertIn("2 回連続", res.problems[0][0])

    def test_in_progress_only_workflow_is_not_judged(self):
        gh = FakeGitHub(runs=[run("CI", None, "2026-09-07T00:00:00Z")])
        res = hc.Result()
        hc.check_recent_runs(res, gh, now=NOW, known_paths=KNOWN)
        self.assertEqual(res.problems, [])

    def test_removed_workflow_is_not_reported(self):
        """撤去したワークフローの古い失敗は報告しない（ファイルが無い＝二度と実行されない）"""
        gh = FakeGitHub(runs=[
            run("Instagramの投稿を集める", "failure", "2026-09-03T00:00:00Z",
                path=".github/workflows/instagram-fetch.yml"),
            run("CI", "success", "2026-09-07T00:00:00Z"),
        ])
        res = hc.Result()
        hc.check_recent_runs(res, gh, now=NOW, known_paths=KNOWN)
        self.assertEqual(res.problems, [])
        self.assertTrue(any("撤去済み" in n for n in res.notes))

    def test_without_known_paths_nothing_is_filtered(self):
        """判定材料が無いときは絞り込まない（安全側）"""
        gh = FakeGitHub(runs=[run("なにか", "failure", "2026-09-07T00:00:00Z",
                                  path=".github/workflows/gone.yml")])
        res = hc.Result()
        hc.check_recent_runs(res, gh, now=NOW, known_paths=None)
        self.assertEqual(len(res.problems), 1)

    def test_existing_workflow_paths_reads_the_repo(self):
        paths = hc.existing_workflow_paths()
        self.assertIsNotNone(paths)
        self.assertIn(".github/workflows/ci.yml", paths)
        self.assertIn(".github/workflows/ops-healthcheck.yml", paths)
        self.assertNotIn(".github/workflows/instagram-fetch.yml", paths)      # 撤去したもの
        self.assertIn(".github/workflows/instagram-insights.yml", paths)      # 2026-11-18 に作り直した

    def test_timed_out_counts_as_failure(self):
        gh = FakeGitHub(runs=[run("CI", "timed_out", "2026-09-07T00:00:00Z")])
        res = hc.Result()
        hc.check_recent_runs(res, gh, now=NOW, known_paths=KNOWN)
        self.assertEqual(len(res.problems), 1)

    def test_disabled_inactivity_is_problem_manual_is_note(self):
        gh = FakeGitHub(workflows=[
            {"name": "A", "state": "active"},
            {"name": "B", "state": "disabled_inactivity"},
            {"name": "C", "state": "disabled_manually"},
        ])
        res = hc.Result()
        hc.check_disabled_workflows(res, gh)
        self.assertEqual(len(res.problems), 1)
        self.assertIn("B", res.problems[0][0])
        self.assertTrue(any("C" in n for n in res.notes))


class InstagramTokenTests(unittest.TestCase):
    def test_skip_when_unset(self):
        res = hc.Result()
        hc.check_ig_token(res, "")
        self.assertEqual(res.problems, [])
        self.assertTrue(any("スキップ" in n for n in res.notes))

    def test_valid(self):
        res = hc.Result()
        with mock.patch("ops_healthcheck.requests.get", return_value=FakeResponse(200, json_data={"id": "1"})):
            hc.check_ig_token(res, "tok")
        self.assertEqual(res.problems, [])

    def test_expired_code_190(self):
        res = hc.Result()
        body = {"error": {"code": 190, "type": "OAuthException", "message": "Session has expired"}}
        with mock.patch("ops_healthcheck.requests.get", return_value=FakeResponse(400, json_data=body)):
            hc.check_ig_token(res, "tok")
        self.assertEqual(len(res.problems), 1)
        self.assertIn("失効", res.problems[0][0])
        # トークン文字列を出力に含めない
        self.assertNotIn("tok", res.problems[0][0] + res.problems[0][1])

    def test_falls_back_to_second_host(self):
        res = hc.Result()
        seq = [hc.requests.ConnectionError(), FakeResponse(200, json_data={"id": "1"})]
        with mock.patch("ops_healthcheck.requests.get", side_effect=seq):
            hc.check_ig_token(res, "tok")
        self.assertEqual(res.problems, [])


def refresh_run(started, event="schedule", **extra):
    """ig-token-refresh.yml の成功した実行（GitHub の API が返す形のうち、検査が読む所だけ）"""
    return dict({"name": "Instagramトークンの自動更新", "event": event, "status": "completed", "conclusion": "success",
                 "created_at": started, "run_started_at": started,
                 "path": ".github/workflows/ig-token-refresh.yml"}, **extra)


class TokenRefreshAgeTests(unittest.TestCase):
    """トークンの延長が、最後に成功してから何日たったか（2026-12-29）。
    延長が赤くならずに止まっている（定時実行が届かない・止められている）とき、切れる前に気づくため"""

    def check(self, runs, now):
        gh = FakeGitHub(refresh_runs=runs)
        res = hc.Result()
        hc.check_token_refresh_age(res, gh, now=now)
        return res, gh

    def test_recent_success_is_ok_and_reads_the_successful_runs_of_the_workflow(self):
        res, gh = self.check([refresh_run("2026-12-01T15:12:59Z")], datetime(2026, 12, 29, 12, 23, tzinfo=timezone.utc))
        self.assertEqual(res.problems, [])
        self.assertTrue(any("27 日前" in x and "2026-12-02 00:12" in x for x in res.ok), res.ok)   # 日付は日本時間で出す
        method, path, params = gh.calls[0]
        self.assertEqual((method, path), ("GET", "/repos/nu-roomradar/nust-room-search/actions/workflows/ig-token-refresh.yml/runs"))
        self.assertEqual(params["status"], "success")

    def test_more_than_40_days_is_a_problem(self):
        res, _ = self.check([refresh_run("2026-12-01T15:12:59Z")], datetime(2027, 1, 11, 12, 23, tzinfo=timezone.utc))
        self.assertEqual(len(res.problems), 1)
        title, detail = res.problems[0]
        self.assertIn("40日より長く成功していません", title)
        self.assertIn("40 日あまり前", detail)
        self.assertIn("docs/OPERATIONS.md 4.5", detail)
        self.assertIn("dry_run は付けない", detail)

    def test_exactly_40_days_is_not_yet_a_problem(self):
        res, _ = self.check([refresh_run("2026-12-01T12:00:00Z")], datetime(2027, 1, 10, 12, 0, tzinfo=timezone.utc))
        self.assertEqual(res.problems, [])
        res, _ = self.check([refresh_run("2026-12-01T12:00:00Z")], datetime(2027, 1, 10, 12, 1, tzinfo=timezone.utc))
        self.assertEqual(len(res.problems), 1)

    def test_uses_the_newest_success_whatever_the_order(self):
        runs = [refresh_run("2026-10-01T05:05:48Z"), refresh_run("2026-12-15T02:00:00Z"), refresh_run("2026-11-01T05:18:04Z")]
        res, _ = self.check(runs, datetime(2027, 1, 11, 12, 23, tzinfo=timezone.utc))
        self.assertEqual(res.problems, [])

    def test_start_time_is_used_not_the_time_the_record_was_last_touched(self):
        """updated_at は後から書き換わる（2026-09-13 の実行が 12-23 付けになっていた）。それを成功の日付にしない"""
        old = refresh_run("2026-09-13T13:52:34Z", updated_at="2026-12-23T20:09:58Z")
        res, _ = self.check([old], datetime(2026, 12, 29, 12, 23, tzinfo=timezone.utc))
        self.assertEqual(len(res.problems), 1)

    def test_manual_run_counts_but_says_it_may_have_been_a_dry_run(self):
        res, _ = self.check([refresh_run("2026-12-20T00:00:00Z", event="workflow_dispatch")],
                            datetime(2026, 12, 29, 12, 23, tzinfo=timezone.utc))
        self.assertEqual(res.problems, [])
        self.assertTrue(any("手動の実行" in x and "dry_run" in x for x in res.ok), res.ok)

    def test_no_successful_run_at_all_is_a_problem(self):
        res, _ = self.check([], NOW)
        self.assertEqual(len(res.problems), 1)
        self.assertIn("成功した記録がありません", res.problems[0][0])

    def test_api_failure_is_a_note_not_a_crash_and_not_a_problem(self):
        forbidden = hc.requests.HTTPError("403 Client Error", response=FakeResponse(403))
        for exc, word in ((forbidden, "HTTP 403"), (hc.requests.ConnectionError(), "ConnectionError"),
                          (ValueError("not json"), "ValueError")):
            gh = FakeGitHub()
            gh.get = mock.Mock(side_effect=exc)
            res = hc.Result()
            hc.check_token_refresh_age(res, gh, now=NOW)
            self.assertEqual(res.problems, [], word)
            self.assertEqual(res.ok, [], word)                       # 読めていないのに「成功」と書かない
            self.assertTrue(any("読めませんでした" in n and word in n for n in res.notes), res.notes)

    def test_title_does_not_change_from_day_to_day(self):
        """見出しが変わるたびに Issue にコメント（メール）が付く。日数は本文だけに入れる"""
        a, _ = self.check([refresh_run("2026-12-01T15:12:59Z")], datetime(2027, 1, 11, 12, 23, tzinfo=timezone.utc))
        b, _ = self.check([refresh_run("2026-12-01T15:12:59Z")], datetime(2027, 1, 20, 12, 23, tzinfo=timezone.utc))
        self.assertEqual(a.fingerprint, b.fingerprint)
        self.assertNotEqual(a.problems[0][1], b.problems[0][1])

    def test_limit_fits_the_twice_a_month_schedule_and_the_60_day_life(self):
        """1回抜けただけ（間は最長31日＋遅れ）では知らせず、知らせてから切れる（約60日）まで2週間以上残る"""
        self.assertGreater(hc.TOKEN_REFRESH_MAX_DAYS, 32)
        self.assertLessEqual(hc.TOKEN_REFRESH_MAX_DAYS, 60 - 14)


def post(pid, at, status="pending", **extra):
    return dict({"id": pid, "at": at, "post_type": "reel", "video_url": "https://x/v.mp4", "image_url": "https://x/c.jpg",
                 "caption_file": "assets/instagram/cm/reel11-xmas-v10-caption.txt", "status": status}, **extra)


class InstagramQueueTests(unittest.TestCase):
    """予約投稿の一覧に、出なかった・出せなかったものが無いか（2026-12-29）。
    stale は成功扱い、failed は次の成功した実行で隠れるので、Actions の失敗の検査では見えない"""

    NOW = datetime(2026, 12, 29, 12, 23, tzinfo=timezone.utc)        # 12/29 21:23 JST

    def check(self, posts, now=None, raw=None):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "queue.json"
            path.write_text(raw if raw is not None else json.dumps({"posts": posts, "kick": "x"}, ensure_ascii=False),
                            encoding="utf-8")
            res = hc.Result()
            hc.check_instagram_queue(res, path=path, now=now or self.NOW)
        return res

    def test_all_fine(self):
        res = self.check([post("a", "2026-12-25T18:00:00+09:00", "posted", media_id="1"),
                          post("b", "2026-12-26T18:00:00+09:00", "canceled"),
                          post("c", "2026-12-29T20:00:00+09:00"),              # 1時間23分前。まだ待つ
                          post("d", "2027-01-05T18:00:00+09:00")])            # これから
        self.assertEqual(res.problems, [])
        self.assertEqual(res.notes, [])
        self.assertTrue(any("出なかった・出せなかった投稿はありません" in x and "2 件" in x for x in res.ok), res.ok)

    def test_failed_is_reported(self):
        res = self.check([post("reel-x", "2026-12-27T18:00:00+09:00", "failed", note="[ERROR] 投稿 -> 400: code=190 @someone `x`")])
        self.assertEqual(len(res.problems), 1)
        title, detail = res.problems[0]
        self.assertIn("「reel-x」（12/27 18:00）が失敗しています", title)
        self.assertIn("`[ERROR] 投稿 -> 400: code=190 @someone 'x'`", detail)   # 記録はコードの形で写す（@ で人を呼ばない）
        self.assertIn("ALLOK", detail)
        self.assertEqual(res.ok, [])

    def test_stale_is_reported_and_says_it_will_not_be_posted_again(self):
        res = self.check([post("reel-y", "2026-12-28T18:00:00+09:00", "stale", note="6時間以上たっていたので出さなかった")])
        self.assertEqual(len(res.problems), 1)
        title, detail = res.problems[0]
        self.assertIn("「reel-y」（12/28 18:00）は、出ないまま止まっています", title)
        self.assertIn("知らせるだけで、出し直しません", detail)
        self.assertIn("ALLOK", detail)
        self.assertIn("canceled", detail)

    def test_pending_two_hours_past_its_time_is_reported(self):
        at = "2026-12-29T18:00:00+09:00"
        before = self.check([post("p", at)], now=datetime(2026, 12, 29, 10, 59, tzinfo=timezone.utc))    # 19:59 JST
        self.assertEqual(before.problems, [])
        after = self.check([post("p", at)], now=datetime(2026, 12, 29, 11, 0, tzinfo=timezone.utc))      # 20:00 JST
        self.assertEqual(len(after.problems), 1)
        title, detail = after.problems[0]
        self.assertIn("「p」（12/29 18:00）が、時刻を過ぎても出ていません", title)
        self.assertIn("pending", detail)
        self.assertIn("kick", detail)

    def test_posting_stuck_past_its_time_is_reported(self):
        res = self.check([post("s", "2026-12-29T18:00:00+09:00", "posting", started_at="2026-12-29T18:03+09:00")])
        self.assertEqual(len(res.problems), 1)
        title, detail = res.problems[0]
        self.assertIn("時刻を過ぎても出ていません", title)
        self.assertIn("posting", detail)
        self.assertIn("二重に出さない", detail)

    def test_posting_that_started_late_is_not_reported_while_it_runs(self):
        """定時実行が3時間遅れて拾い、いま出している最中（出しはじめて2分）の行は知らせない。出しはじめから2時間で知らせる"""
        late = [post("s", "2026-12-29T18:00:00+09:00", "posting", started_at="2026-12-29T21:21+09:00")]
        self.assertEqual(self.check(late).problems, [])                              # 見るのは 12/29 21:23 JST
        stuck = [post("s", "2026-12-29T15:00:00+09:00", "posting", started_at="2026-12-29T19:00+09:00")]
        self.assertEqual(len(self.check(stuck).problems), 1)
        broken = [post("s", "2026-12-29T18:00:00+09:00", "posting", started_at="こわれた値")]
        self.assertEqual(len(self.check(broken).problems), 1)                        # 読めなければ予約時刻から数える

    def test_rows_older_than_14_days_are_left_alone(self):
        old = [post("f", "2026-12-15T18:00:00+09:00", "failed"), post("s", "2026-12-14T18:00:00+09:00", "stale"),
               post("p", "2026-12-01T18:00:00+09:00"), post("q", "2026-12-01T18:00:00+09:00", "posting")]
        res = self.check(old)                                   # 12/29 21:23 JST から見て 14日より前
        self.assertEqual(res.problems, [])
        self.assertTrue(res.ok)
        edge = self.check([post("f", "2026-12-15T21:23:00+09:00", "failed")])       # ちょうど14日前は、まだ見る
        self.assertEqual(len(edge.problems), 1)

    def test_times_are_compared_with_their_time_zones(self):
        """同じ瞬間を別の書き方（UTC・タイムゾーンなし＝日本時間として読む）で書いても、結果は同じ"""
        now = datetime(2026, 12, 29, 11, 30, tzinfo=timezone.utc)                    # 20:30 JST
        for at in ("2026-12-29T18:00:00+09:00", "2026-12-29T09:00:00+00:00", "2026-12-29T18:00:00"):
            res = self.check([post("p", at)], now=now)
            self.assertEqual(len(res.problems), 1, at)
            self.assertIn("（12/29 18:00）", res.problems[0][0], at)
        res = self.check([post("p", "2026-12-29T18:00:00+00:00")], now=now)          # UTC の 18:00 は、まだ来ていない
        self.assertEqual(res.problems, [])

    def test_titles_do_not_change_from_day_to_day(self):
        """見出しが変わるたびに Issue にコメント（メール）が付く。何時間たったかは本文だけに入れる"""
        posts = [post("f", "2026-12-27T18:00:00+09:00", "failed"), post("p", "2026-12-28T18:00:00+09:00")]
        a = self.check(posts)
        b = self.check(posts, now=self.NOW + timedelta(days=1))
        self.assertEqual(len(a.problems), 2)
        self.assertEqual(a.fingerprint, b.fingerprint)

    def test_unreadable_file_is_a_note_not_a_crash(self):
        res = hc.Result()
        hc.check_instagram_queue(res, path=Path(tempfile.gettempdir()) / "no-such-queue-file.json", now=self.NOW)
        self.assertEqual((res.problems, res.ok), ([], []))
        self.assertTrue(any("読めませんでした" in n for n in res.notes))
        for raw in ("{ こわれた", "[]", '{"posts": "x"}', '{"kick": "x"}'):
            res = self.check([], raw=raw)
            self.assertEqual((res.problems, res.ok), ([], []), raw)
            self.assertTrue(any("読めませんでした" in n for n in res.notes), raw)

    def test_unreadable_row_is_noted_and_the_rest_is_still_checked(self):
        res = self.check([post("bad", "あした"), {"id": "noat", "status": "failed"}, "x",
                          post("f", "2026-12-27T18:00:00+09:00", "failed")])
        self.assertEqual(len(res.problems), 1)
        self.assertTrue(any("bad" in n and "noat" in n for n in res.notes), res.notes)

    def test_follows_what_post_scheduled_writes(self):
        """状態の書き方は scripts/post_scheduled.py に合わせる。あちらが書いた一覧を、そのまま読んで拾えること"""
        self.assertEqual(ps.STALE, timedelta(hours=hc.QUEUE_STALE_HOURS))
        # 時刻から6時間以上たった pending を、post_scheduled が「出さない」にしたもの
        q = {"posts": [post("late", "2026-12-28T18:00:00+09:00")]}
        item, stale = ps.pick(q, datetime(2026, 12, 29, 1, 0, tzinfo=ps.JST))
        self.assertIsNone(item)
        res = self.check(q["posts"])
        self.assertEqual(len(res.problems), 1)
        self.assertIn("出ないまま止まっています", res.problems[0][0])
        self.assertIn("6時間以上たっていた", res.problems[0][1])                     # post_scheduled が残した記録
        # 投稿に失敗したもの
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "q.json"
            ps.save(str(path), {"posts": [post("ng", "2026-12-29T18:00:00+09:00")]})
            with mock.patch.object(ps, "post", return_value=(1, "[ERROR] code=190")), mock.patch.object(ps, "commit"):
                self.assertEqual(ps.main(["--queue", str(path), "--now", "2026-12-29T18:03:00+09:00"]), 1)
            res = hc.Result()
            hc.check_instagram_queue(res, path=path, now=self.NOW)
        self.assertEqual(len(res.problems), 1)
        self.assertIn("失敗しています", res.problems[0][0])
        self.assertIn("code=190", res.problems[0][1])

    def test_every_row_of_the_real_queue_can_be_read(self):
        """本物の一覧の行を、全部読めること（失敗した投稿があっても CI を赤くしないよう、読めたかどうかだけ見る）"""
        res = hc.Result()
        hc.check_instagram_queue(res, now=self.NOW)
        self.assertEqual([n for n in res.notes if "読め" in n], [])


class RunChecksTests(unittest.TestCase):
    def test_new_checks_are_part_of_the_daily_run(self):
        gh = FakeGitHub(runs=[run("CI", "success", "2026-09-07T00:00:00Z")],
                        refresh_runs=[refresh_run("2026-09-01T00:13:00Z")])
        with mock.patch.object(hc, "check_instagram_queue") as queue:
            res = hc.run_checks(gh, "", skip_urls=True, now=NOW)
        queue.assert_called_once_with(res, now=NOW)
        self.assertEqual(res.problems, [])
        self.assertTrue(any("トークンの延長" in x for x in res.ok), res.ok)

    def test_token_refresh_api_failure_does_not_stop_the_other_checks(self):
        class Broken(FakeGitHub):
            def get(self, path, **params):
                if path.endswith(f"/{hc.TOKEN_REFRESH_WORKFLOW}/runs"):
                    raise hc.requests.ConnectionError()
                return super().get(path, **params)

        with mock.patch.object(hc, "check_instagram_queue"):
            res = hc.run_checks(Broken(workflows=[{"name": "B", "state": "disabled_inactivity"}]), "", skip_urls=True, now=NOW)
        self.assertEqual(len(res.problems), 1)                      # ほかの検査の結果は残る
        self.assertTrue(any("読めませんでした" in n for n in res.notes))


class IssueSyncTests(unittest.TestCase):
    def _res(self, problems):
        res = hc.Result()
        for p in problems:
            res.problem(p, "detail")
        return res

    def test_creates_issue_when_problems_and_none_open(self):
        gh = FakeGitHub(issues=[])
        res = self._res(["X"])
        action = hc.sync_issue(gh, res, "body", out=lambda *_: None)
        self.assertEqual(action, "create")
        post = [c for c in gh.calls if c[0] == "POST"][0]
        self.assertEqual(post[2]["title"], hc.ISSUE_TITLE)
        self.assertIn(hc.FINGERPRINT_TAG, post[2]["body"])

    def test_updates_without_comment_when_unchanged(self):
        res = self._res(["X"])
        existing = {"number": 5, "title": hc.ISSUE_TITLE,
                    "body": f"old\n<!-- {hc.FINGERPRINT_TAG}: {res.fingerprint} -->"}
        gh = FakeGitHub(issues=[existing])
        action = hc.sync_issue(gh, res, "body", out=lambda *_: None)
        self.assertEqual(action, "update")
        self.assertTrue(any(c[0] == "PATCH" for c in gh.calls))
        self.assertFalse(any(c[0] == "POST" for c in gh.calls))  # コメントは付けない

    def test_updates_with_comment_when_changed(self):
        existing = {"number": 5, "title": hc.ISSUE_TITLE, "body": f"old\n<!-- {hc.FINGERPRINT_TAG}: 000 -->"}
        gh = FakeGitHub(issues=[existing])
        action = hc.sync_issue(gh, self._res(["X", "Y"]), "body", out=lambda *_: None)
        self.assertEqual(action, "update")
        comment = [c for c in gh.calls if c[0] == "POST" and c[1].endswith("/comments")]
        self.assertEqual(len(comment), 1)
        self.assertIn("- X", comment[0][2]["body"])

    def test_closes_when_recovered(self):
        existing = {"number": 5, "title": hc.ISSUE_TITLE, "body": "x"}
        gh = FakeGitHub(issues=[existing])
        action = hc.sync_issue(gh, self._res([]), "body", out=lambda *_: None)
        self.assertEqual(action, "close")
        patch = [c for c in gh.calls if c[0] == "PATCH"][0]
        self.assertEqual(patch[2]["state"], "closed")

    def test_ignores_pull_requests_and_other_titles(self):
        gh = FakeGitHub(issues=[
            {"number": 1, "title": hc.ISSUE_TITLE, "pull_request": {}},
            {"number": 2, "title": "別の Issue"},
        ])
        self.assertIsNone(hc.find_open_issue(gh))

    def test_dry_run_touches_nothing(self):
        gh = FakeGitHub(issues=[])
        hc.sync_issue(gh, self._res(["X"]), "body", dry_run=True, out=lambda *_: None)
        self.assertFalse(any(c[0] in ("POST", "PATCH") for c in gh.calls))

    def test_noop_when_healthy_and_no_issue(self):
        gh = FakeGitHub(issues=[])
        self.assertEqual(hc.sync_issue(gh, self._res([]), "body", out=lambda *_: None), "none")


class ReportTests(unittest.TestCase):
    def test_render_lists_problems_ok_notes(self):
        res = hc.Result()
        res.problem("見出し", "1行目\n2行目")
        res.ok.append("確認A")
        res.notes.append("補足B")
        text = hc.render_report(res, NOW, "https://run")
        self.assertIn("## 要対応", text)
        self.assertIn("- **見出し**", text)
        self.assertIn("  2行目", text)
        self.assertIn("- 確認A", text)
        self.assertIn("- 補足B", text)
        self.assertIn("[実行ログ](https://run)", text)

    def test_fingerprint_ignores_order_and_detail(self):
        a, b = hc.Result(), hc.Result()
        a.problem("X", "d1"); a.problem("Y", "d2")
        b.problem("Y", "other"); b.problem("X", "other")
        self.assertEqual(a.fingerprint, b.fingerprint)


if __name__ == "__main__":
    unittest.main()
