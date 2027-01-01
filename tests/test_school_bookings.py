"""
school_bookings.py（教務課の教室使用予定の取り込み・仮）のテスト。

- 環境変数が無ければ何もしない（いまの本番と同じ動き）
- 日付・時間帯・教室だけを残し、予約者名などほかの列は捨てる。ログ・status にも出さない
- 読めない応答（ログイン画面の HTML・空・見出し違い）では前回の内容を使い続け、古すぎれば使わない
- 読み取りは検索の応答の外で行い、上流が遅くても検索は待たされない
- 転送（リダイレクト）は追わず、鍵を転送先に送らない
- 予定のある教室は検索結果の「空き」に出ない
実行: python -m unittest discover -s tests -v
"""
import datetime
import http.server
import importlib
import logging
import os
import re
import shutil
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import school_bookings as sb  # noqa: E402

PERIODS = {1: ("09:00", "10:40"), 2: ("10:50", "12:30"), 3: ("13:20", "15:00"),
           4: ("15:10", "16:50"), 5: ("17:00", "18:40"), 6: ("18:50", "20:30")}
D = datetime.date(2026, 10, 26)

CSV = ("日付,開始,終了,教室,予約者,用途\n"
       "2026-10-26,10:50,12:30,S303,山田太郎,サークル\n"
       "2026/10/26,12:00,14:00,Ｓ３０４,佐藤花子,会議\n"
       "2026-10-27,18:50,20:30,1041,鈴木一郎,補講\n"
       "こわれた行,,,,,\n")


class ParseTests(unittest.TestCase):
    def test_times_map_to_overlapping_periods(self):
        data, counts = sb.parse_text(CSV, PERIODS)
        self.assertEqual(data[D][2], {"s303", "s304"})       # 12:00-14:00 は2限と3限にかかる
        self.assertEqual(data[D][3], {"s304"})
        self.assertEqual(data[datetime.date(2026, 10, 27)][6], {"1041"})
        self.assertEqual(counts["bad"], 1)

    def test_personal_columns_are_dropped(self):
        data, _ = sb.parse_text(CSV, PERIODS)
        self.assertNotIn("山田", repr(data))
        self.assertNotIn("サークル", repr(data))

    def test_period_column_and_ranges(self):
        text = "日付,時限,教室\n2026-10-26,2,S303\n2026-10-26,２～３限,S305\n2026-10-26,9,S306\n"
        data, counts = sb.parse_text(text, PERIODS)
        self.assertEqual(data[D][2], {"s303", "s305"})
        self.assertEqual(data[D][3], {"s305"})
        self.assertEqual((counts["bad"], counts["ignored"]), (0, 1))   # 9限は授業が無いので無視

    def test_json_and_english_headers(self):
        text = '[{"Date": "2026-10-26", "start": "9:00", "end": "10:40", "room": "S303", "name": "x"}]'
        data, _ = sb.parse_text(text, PERIODS)
        self.assertEqual(data[D][1], {"s303"})

    def test_shift_jis_is_decoded(self):
        self.assertIn("教室", sb._decode(CSV.encode("cp932")))

    def test_time_just_outside_a_period_does_not_block_it(self):
        self.assertEqual(sb.periods_overlapping("10:40", "10:50", PERIODS), set())   # 休み時間だけ
        self.assertEqual(sb.periods_overlapping("08:00", "09:01", PERIODS), {1})

    def test_joint_room_abbreviation_is_split(self):
        # 時間割 DB（scripts/build_schedule_db.py の規則D）と同じ分け方
        self.assertEqual(sb.room_keys("1456/7/8"), ["1456", "1457", "1458"])
        self.assertEqual(sb.room_keys("Ｓ３０３／４"), ["s303", "s304"])
        self.assertEqual(sb.room_keys("521/2/3/4/5/7/8/9/10")[-1], "5210")
        self.assertEqual(sb.room_keys("1456/7/58"), ["1456", "1457", "14558"])
        self.assertEqual(sb.room_keys("S1704/07/13"), ["s1704", "s1707", "s1713"])
        self.assertEqual(sb.room_keys("101/102"), ["101", "102"])
        self.assertEqual(sb.room_keys("S303/S304"), ["s303", "s304"])
        self.assertEqual(sb.room_keys("805B/806B"), ["805b", "806b"])
        self.assertEqual(sb.room_keys("1111・521"), ["1111", "521"])
        self.assertEqual(sb.room_keys("テクノ・工作技術センター"), ["テクノ・工作技術センター"])
        self.assertEqual(sb.room_keys("階段教室(大)"), ["階段教室(大)"])

    def test_room_column_is_preferred_over_facility(self):
        data, _ = sb.parse_text("施設,日付,時限,教室\nタワー・スコラ,2026-10-26,2,S303\n", PERIODS)
        self.assertEqual(data[D][2], {"s303"})

    def test_all_day_words_and_midnight(self):
        text = ("日付,開始,終了,教室\n2026-10-26,終日,,S303\n2026-10-26,全日,,S304\n"
                "2026-10-26,－,,S305\n2026-10-26,18:00,0:00,S306\n")
        data, counts = sb.parse_text(text, PERIODS)
        for room in ("s303", "s304", "s305"):
            self.assertTrue(all(room in data[D][p] for p in PERIODS), room)
        self.assertEqual({p for p in PERIODS if "s306" in data[D].get(p, ())}, {5, 6})   # 0時まで
        self.assertEqual(counts["bad"], 0)

    def test_date_range_is_not_silently_cut_to_first_day(self):
        _, counts = sb.parse_text("日付,時限,教室\n2026/10/26～2026/10/30,2,S303\n2026-10-26,2,S304\n", PERIODS)
        self.assertEqual(counts["bad"], 1)

    def test_row_without_time_blocks_the_whole_day(self):
        data, _ = sb.parse_text("日付,教室,予約者\n2026-10-26,S303,x\n", PERIODS)
        self.assertEqual(set(data[D]), set(PERIODS))         # 終日（空きに出さない側）

    def test_blank_rows_and_out_of_hours_are_not_errors(self):
        text = "日付,開始,終了,教室\n2026-10-26,10:50,12:30,S303\n,,,\n2026-10-26,21:00,22:00,S303\n"
        data, counts = sb.parse_text(text, PERIODS)
        self.assertEqual(counts["bad"], 0)
        self.assertEqual(counts["ignored"], 2)

    def test_date_with_weekday_and_time_suffix(self):
        data, _ = sb.parse_text("日付,開始,終了,教室\n2026/10/26(月),10:50,24:00,S303\n", PERIODS)
        self.assertEqual(set(data[D]), {2, 3, 4, 5, 6})

    def test_unreadable_responses_are_errors_not_empty(self):
        for text in ("<!DOCTYPE html><html><body>ログイン</body></html>", "",
                     '{"items": [{"日付": "2026-10-26"}]}', "使用年月日,施設名\n2026-10-26,S303\n",
                     "教室予定一覧\n日付,教室\n2026-10-26,S303\n", "日付\t教室\n2026-10-26\tS303\n",
                     '[{"foo": 1}]', "日付,開始,終了,教室\nあ,い,う,え\n",
                     '["<html>login</html>"]', "[null]", "[{}]", '[{"error": ""}]',
                     '[["日付", "時限", "教室"], ["2026-10-26", "2", "S303"]]'):
            with self.assertRaises(ValueError, msg=text[:30]):
                sb.parse_text(text, PERIODS)

    def test_header_only_means_no_bookings(self):
        self.assertEqual(sb.parse_text("日付,開始,終了,教室\n", PERIODS)[0], {})
        self.assertEqual(sb.parse_text("[]", PERIODS)[0], {})


class SourceTests(unittest.TestCase):
    def setUp(self):
        sb._after_fork_in_child()
        sb._reset_for_tests()
        self.sync = mock.patch.object(sb, "SYNC", True)
        self.sync.start()
        self.tmp = tempfile.mkdtemp(prefix="sb-")
        self.path = os.path.join(self.tmp, "bookings.csv")
        Path(self.path).write_text(CSV, encoding="utf-8")

    def tearDown(self):
        self.sync.stop()
        sb._reset_for_tests()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_disabled_without_env(self):
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(sb, "_read_source") as read:
            self.assertFalse(sb.enabled())
            self.assertEqual(sb.booked_rooms(D, PERIODS), {})
            read.assert_not_called()

    def test_reads_file_and_keeps_old_data_on_failure(self):
        with mock.patch.dict(os.environ, {sb.FILE_ENV: self.path}, clear=True):
            self.assertEqual(sb.booked_rooms(D, PERIODS)[2], {"s303", "s304"})
            os.remove(self.path)                             # 読み取り先が壊れても
            sb.refresh(PERIODS, force=True)
            self.assertEqual(sb.status()["error"], "FileNotFoundError")
            self.assertEqual(sb.booked_rooms(D, PERIODS)[2], {"s303", "s304"})   # 前回の内容を使う

    def test_login_page_does_not_wipe_previous_data(self):
        with mock.patch.dict(os.environ, {sb.FILE_ENV: self.path}, clear=True):
            sb.refresh(PERIODS, force=True)
            Path(self.path).write_text("<html><body>ログインしてください</body></html>", encoding="utf-8")
            sb.refresh(PERIODS, force=True)
            self.assertEqual(sb.status()["error"], "ValueError")
            self.assertEqual(sb.booked_rooms(D, PERIODS)[2], {"s303", "s304"})
            Path(self.path).write_text("日付,開始,終了,教室\n", encoding="utf-8")   # 正しく「予定なし」
            sb.refresh(PERIODS, force=True)
            self.assertIsNone(sb.status()["error"])
            self.assertEqual(sb.booked_rooms(D, PERIODS), {})

    def test_stale_data_is_not_used(self):
        with mock.patch.dict(os.environ, {sb.FILE_ENV: self.path}, clear=True):
            sb.refresh(PERIODS, force=True)
            sb._state["loaded_at"] -= sb.MAX_STALE + 1
            sb._state["checked_at"] = sb.time.time()         # 読み直しはまだ
            self.assertEqual(sb.booked_rooms(D, PERIODS), {})

    def test_only_https_urls(self):
        with mock.patch.dict(os.environ, {sb.URL_ENV: "http://example.invalid/x.csv"}, clear=True):
            sb.refresh(PERIODS, force=True)
            self.assertEqual(sb.status()["error"], "ValueError")
            self.assertEqual(sb.booked_rooms(D, PERIODS), {})

    def test_status_and_logs_do_not_expose_contents(self):
        secret_url = "https://example.invalid/bookings.csv?key=SECRET123"
        with mock.patch.dict(os.environ, {sb.FILE_ENV: self.path}, clear=True):
            with self.assertLogs(level="WARNING") as logs:
                sb.refresh(PERIODS, known_keys={"s303"}, force=True)
            st = sb.status()
        self.assertEqual(set(st), {"enabled", "loaded_at", "error", "days", "bad_rows", "unmatched"})
        self.assertEqual(st["days"], 2)
        self.assertEqual(st["unmatched"], 2)                 # s304・1041 は時間割の教室と照合できない
        for word in ("s303", "s304", "山田", "サークル"):
            self.assertNotIn(word, repr(st).lower())
            self.assertNotIn(word, "\n".join(logs.output).lower())
        with mock.patch.dict(os.environ, {sb.URL_ENV: secret_url, sb.TOKEN_ENV: "TOKEN456"}, clear=True), \
             mock.patch.object(sb._OPENER, "open", side_effect=urllib.error.URLError(f"failed {secret_url}")):
            with self.assertLogs(level="WARNING") as logs:
                sb.refresh(PERIODS, force=True)
        self.assertNotIn("SECRET123", "\n".join(logs.output))
        self.assertNotIn("TOKEN456", "\n".join(logs.output))
        # HTTP の番号だけはログに残す（鍵の問題か、相手が休みかを見分けるため。2027-01-01）。場所・鍵は出さない
        gone = urllib.error.HTTPError(secret_url, 503, f"down {secret_url}", None, None)
        with mock.patch.dict(os.environ, {sb.URL_ENV: secret_url, sb.TOKEN_ENV: "TOKEN456"}, clear=True), \
             mock.patch.object(sb._OPENER, "open", side_effect=gone):
            with self.assertLogs(level="WARNING") as logs:
                sb.refresh(PERIODS, force=True)
        out = "\n".join(logs.output)
        self.assertIn("読み取りに失敗（HTTPError 503）", out)
        self.assertNotIn("SECRET123", out)
        self.assertNotIn("TOKEN456", out)
        self.assertEqual(sb.status()["error"], "HTTPError")     # 外から見える状態は、種類だけのまま

    def test_bad_interval_does_not_break_startup(self):
        for raw, want in (("5m", 300), ("0", 60), ("999999", sb.MAX_STALE // 2), ("", 300)):
            with mock.patch.dict(os.environ, {sb.INTERVAL_ENV: raw}):
                self.assertEqual(sb._interval_from_env(), want, raw)
        with mock.patch.dict(os.environ, {sb.INTERVAL_ENV: "5m"}):
            importlib.reload(sb)                             # import でアプリが落ちない
        importlib.reload(sb)

    def test_token_is_not_forwarded_on_redirect(self):
        req = sb._build_request("https://example.invalid/x.csv", "TOKEN456")
        self.assertIn("Authorization", req.unredirected_hdrs)
        self.assertNotIn("Authorization", req.headers)

    def test_redirects_are_not_followed(self):
        hits = []

        class Target(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                hits.append(self.headers.get("Authorization"))
                self.send_response(200); self.end_headers(); self.wfile.write(b"x")

            def log_message(self, *a):
                pass

        target = http.server.HTTPServer(("127.0.0.1", 0), Target)

        class Redirect(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(302)
                self.send_header("Location", f"http://127.0.0.1:{target.server_port}/")
                self.end_headers()

            def log_message(self, *a):
                pass

        redirect = http.server.HTTPServer(("127.0.0.1", 0), Redirect)
        for srv in (target, redirect):
            threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with mock.patch.dict(os.environ, {"NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}):
                opener = sb.urllib.request.build_opener(sb.urllib.request.ProxyHandler({}), sb._NoRedirect)
                with self.assertRaises(urllib.error.HTTPError):
                    opener.open(sb._build_request(f"http://127.0.0.1:{redirect.server_port}/", "TOKEN456"), timeout=5)
            self.assertEqual(hits, [])                       # 転送先には行かない（鍵も送らない）
        finally:
            for srv in (target, redirect):
                srv.shutdown()
                srv.server_close()

    def test_slow_source_is_cut_off_at_the_deadline(self):
        # 本物のソケットで、本文を少しずつ返す相手。read() だと 64KiB たまるまで戻らず締め切りが効かなかった
        class Drip(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Length", "100")
                self.end_headers()
                for _ in range(100):
                    try:
                        self.wfile.write(b"x"); self.wfile.flush()
                    except OSError:
                        return
                    time.sleep(0.1)

            def log_message(self, *a):
                pass

        srv = http.server.HTTPServer(("127.0.0.1", 0), Drip)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            opener = sb.urllib.request.build_opener(sb.urllib.request.ProxyHandler({}), sb._NoRedirect)
            resp = opener.open(f"http://127.0.0.1:{srv.server_port}/", timeout=5)
            t0 = time.monotonic()
            with self.assertRaises(TimeoutError):
                sb._read_all(resp, time.monotonic() + 0.5)
            self.assertLess(time.monotonic() - t0, 2.0)
            resp.close()
        finally:
            srv.shutdown()
            srv.server_close()

    def test_refresh_reports_when_it_did_not_read(self):
        with mock.patch.dict(os.environ, {sb.FILE_ENV: self.path}, clear=True):
            self.assertIs(sb.refresh(PERIODS, force=True), True)
            self.assertIsNone(sb.refresh(PERIODS))           # まだ読み直しの時期ではない

    def test_retry_interval_starts_short_and_doubles(self):
        with mock.patch.object(sb, "REFRESH_SECONDS", 300):
            self.assertEqual([sb.next_delay(False, n) for n in range(1, 8)], [60, 120, 240, 480, 960, 1800, 1800])
            self.assertEqual(sb.next_delay(True, 0), 300)
        with mock.patch.object(sb, "REFRESH_SECONDS", 3600):
            self.assertEqual(sb.next_delay(False, 10), 3600)  # 通常の間隔より長くは延ばさない…が短くもならない

    def test_child_after_fork_gets_fresh_locks(self):
        sb._fetch_lock.acquire()                          # 親が読み取り中に fork した、という状況
        try:
            sb._after_fork_in_child()
            self.assertTrue(sb._fetch_lock.acquire(blocking=False))
            sb._fetch_lock.release()
            self.assertIsNone(sb._worker["pid"])
        finally:
            pass


class BackgroundTests(unittest.TestCase):
    """読み取りは検索の応答の外で行う"""

    def setUp(self):
        sb._after_fork_in_child()      # 前のテストの読み取りスレッドを止め、ロックを新しくする
        sb._reset_for_tests()

    def tearDown(self):
        sb._after_fork_in_child()
        sb._reset_for_tests()

    def test_search_waits_only_right_after_startup(self):
        def stuck():
            time.sleep(3)
            raise TimeoutError
        with mock.patch.dict(os.environ, {sb.FILE_ENV: "/unused.csv"}), \
             mock.patch.object(sb, "_read_source", side_effect=stuck), \
             mock.patch.object(sb, "FIRST_LOAD_WAIT", 0.3):
            t0 = time.monotonic()
            sb.booked_rooms(D, PERIODS)                       # 起動直後だけ、少し待つ
            self.assertLess(time.monotonic() - t0, 1.0)
            time.sleep(0.35)
            t1 = time.monotonic()
            for _ in range(5):
                self.assertEqual(sb.booked_rooms(D, PERIODS), {})
            self.assertLess(time.monotonic() - t1, 0.1)      # 読み取りが詰まっていても、その後は待たない

    def test_slow_source_does_not_block_search(self):
        def slow():
            time.sleep(2)
            return "日付,開始,終了,教室\n2026-10-26,10:50,12:30,S303\n"
        with mock.patch.dict(os.environ, {sb.FILE_ENV: "/unused.csv"}), \
             mock.patch.object(sb, "_read_source", side_effect=slow), \
             mock.patch.object(sb, "FIRST_LOAD_WAIT", 0.2):
            t0 = time.monotonic()
            self.assertEqual(sb.booked_rooms(D, PERIODS), {})   # まだ読めていない → 待たずに時間割だけ
            self.assertLess(time.monotonic() - t0, 1.0)
            self.assertTrue(sb._worker["ready"].wait(5))         # 裏で読み終わる
            self.assertEqual(sb.booked_rooms(D, PERIODS)[2], {"s303"})


class SearchIntegrationTests(unittest.TestCase):
    """予定のある教室は、検索結果の「空き」に出ない"""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="sb-app-")
        shutil.copy(ROOT / "schedule_final.db", cls.tmp)
        cls.cwd = os.getcwd()
        os.chdir(cls.tmp)
        import app as rr
        cls.rr = rr
        rr.app.config["TESTING"] = True
        rr.init_reports_db()          # 報告の DB は相対パス。ほかのテストが先に app を import していても、ここに作る

    @classmethod
    def tearDownClass(cls):
        os.chdir(cls.cwd)
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        sb._after_fork_in_child()
        sb._reset_for_tests()
        self.sync = mock.patch.object(sb, "SYNC", True)
        self.sync.start()
        self.c = self.rr.app.test_client()
        fixed = datetime.datetime(2026, 10, 26, 8, 0, tzinfo=self.rr.JST)   # 月曜の朝（後期）

        class FakeDT(datetime.datetime):
            @classmethod
            def now(cls, tz=None):
                return fixed
        self.clock = mock.patch.object(self.rr.datetime, "datetime", FakeDT)
        self.clock.start()

    def tearDown(self):
        self.clock.stop()
        self.sync.stop()
        sb._reset_for_tests()

    def search(self, term="後期"):
        html = self.c.post("/", data={"day": "月", "period": "2", "building": "all", "year": "2026",
                                      "term": term, "span": "1"}).get_data(as_text=True)
        return re.findall(r'data-room="([^"]+)"', html), html

    def test_booked_room_is_hidden_and_others_stay(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(sb.FILE_ENV, None)
            os.environ.pop(sb.URL_ENV, None)
            before, _ = self.search()
        self.assertGreater(len(before), 2)
        target, other = before[0], before[1]
        path = os.path.join(self.tmp, "b.csv")
        Path(path).write_text(f"日付,開始,終了,教室,予約者\n2026-10-26,10:50,12:30,{target},山田\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {sb.FILE_ENV: path}):
            sb._reset_for_tests()
            after, html = self.search()
        self.assertNotIn(target, after)
        self.assertIn(other, after)
        self.assertNotIn("山田", html)

    def test_other_term_view_ignores_bookings(self):
        # 予定は日付で来るので、いまの年度・学期以外を見ているときは使わない
        with mock.patch.dict(os.environ, {sb.FILE_ENV: "/nonexistent.csv"}), \
             mock.patch.object(sb, "booked_rooms", return_value={}) as booked:
            self.search(term="前期")
            booked.assert_not_called()
            self.search(term="後期")
            booked.assert_called_once()
            self.assertEqual(booked.call_args.args[0], datetime.date(2026, 10, 26))   # 月曜2限は当日の分

    def week(self, room):
        return self.c.get(f"/room/{room}?year=2026&term=後期").get_data(as_text=True)

    def test_week_view_marks_use_for_today_and_tomorrow_only(self):
        """検索では空きから外れるのに、1週間の表では「空き」に見える食い違いをなくす（2026-12-09）"""
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(sb.FILE_ENV, None)
            os.environ.pop(sb.URL_ENV, None)
            free, _ = self.search()
            target = free[0]
            plain = self.week(target)
        self.assertNotIn("使用あり", plain)                 # 読み取りが無いときは、凡例にも出さない
        self.assertIn('data-slot="月2限" data-detail="時間割上は空き"', plain)
        path = os.path.join(self.tmp, "w.csv")
        Path(path).write_text("日付,開始,終了,教室,予約者\n"
                              f"2026-10-26,10:50,12:30,{target},山田\n"      # 今日（月）の2限
                              f"2026-10-27,10:50,12:30,{target},山田\n"      # 明日（火）の2限
                              f"2026-10-29,10:50,12:30,{target},山田\n",     # 3日後（木）は出さない
                              encoding="utf-8")
        with mock.patch.dict(os.environ, {sb.FILE_ENV: path}):
            sb._reset_for_tests()
            html = self.week(target)
        used = re.findall(r'<td class="busy used[^"]*"[^>]*data-slot="([^"]+)"', html, re.S)
        self.assertEqual(used, ["月2限", "火2限"])
        self.assertIn("使用あり（授業以外。今日と明日だけ）", html)
        self.assertNotIn("山田", html)
        before = int(re.search(r"<em>(\d+)</em>", plain).group(1))
        self.assertEqual(int(re.search(r"<em>(\d+)</em>", html).group(1)), before - 2)   # 「○コマ空き」からも引く

    def test_week_view_of_another_term_shows_no_use(self):
        path = os.path.join(self.tmp, "w2.csv")
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(sb.FILE_ENV, None)
            os.environ.pop(sb.URL_ENV, None)
            target = self.search()[0][0]
        Path(path).write_text(f"日付,開始,終了,教室,予約者\n2026-10-26,10:50,12:30,{target},山田\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {sb.FILE_ENV: path}):
            sb._reset_for_tests()
            html = self.c.get(f"/room/{target}?year=2026&term=前期").get_data(as_text=True)
        self.assertNotIn("使用あり", html)

    def test_healthz_says_one_word_and_nothing_else(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(sb.FILE_ENV, None)
            os.environ.pop(sb.URL_ENV, None)
            r = self.c.get("/healthz")
            self.assertEqual(r.get_json(), {"ok": True, "use_schedule": "off"})
            self.assertEqual(r.headers["Cache-Control"], "no-store")
        path = os.path.join(self.tmp, "h.csv")
        Path(path).write_text("日付,開始,終了,教室,予約者\n2026-10-26,10:50,12:30,S101,山田\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {sb.FILE_ENV: path}):
            sb._reset_for_tests()
            self.assertEqual(self.c.get("/healthz").get_json(), {"ok": True, "use_schedule": "ok"})
        with mock.patch.dict(os.environ, {sb.FILE_ENV: os.path.join(self.tmp, "none.csv")}):
            sb._reset_for_tests()
            body = self.c.get("/healthz").get_data(as_text=True)
        self.assertNotIn("none.csv", body)                   # 読み取り先・失敗の理由は出さない
        self.assertNotIn("Error", body)


class HealthTests(unittest.TestCase):
    """health()：読み取りが止まって時間割だけの表示に戻ったことに、外から気づけるようにする"""

    def setUp(self):
        sb._after_fork_in_child()
        sb._reset_for_tests()

    def tearDown(self):
        sb._reset_for_tests()

    def test_off_when_not_configured(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(sb.FILE_ENV, None)
            os.environ.pop(sb.URL_ENV, None)
            self.assertEqual(sb.health(), "off")

    def test_loading_ok_and_stale(self):
        with mock.patch.dict(os.environ, {sb.FILE_ENV: "/x.csv"}):
            self.assertEqual(sb.health(), "loading")                     # まだ読み取りが始まっていない
            sb._state["loaded_at"] = time.time() - 60
            self.assertEqual(sb.health(), "ok")
            sb._state["loaded_at"] = time.time() - sb.max_stale() - 1    # 最後に読めてから時間がたちすぎた
            self.assertEqual(sb.health(), "stale")
            sb._state["loaded_at"] = None                                # 最初の読み取りに失敗して終わった
            sb._worker.update(pid=os.getpid())
            sb._worker["ready"].set()
            self.assertEqual(sb.health(), "stale")


if __name__ == "__main__":
    unittest.main()


def _site_row(room, cells):
    """教室の使用予定のサイトの1行（作りものの名前・内容。本物の中身はテストに入れない）"""
    out = ['<div class="schedule-row scheduleContents"><div class="schedule-cell location sticky_row" >'
           f'<h5 class="innerBox" >{room}</h5><div class="hoverView minwidth" ><a href="/x/1/2026-12-07" >'
           f'<h5 class="innerBox" >{room}</h5><p class="btn_link" > 施設毎情報へ</p></a></div></div>']
    for kind, times in cells:
        if kind == "free":
            out.append('<div class="schedule-cell active available" style="width: calc(10 * var(--minute-width))">'
                       '<h5 class="innerBox">空き</h5><div class="hoverView"><h5>空き</h5></div></div>')
        else:
            t = f'<p class="innerBox">{times}</p>' if times else ""
            out.append(f'<div class="schedule-cell active {kind}" style="width: calc(100 * var(--minute-width))">'
                       f'<h5 class="innerBox">なにかの使用</h5>{t}<div class="hoverView"><a href="#">'
                       f'<h5>なにかの使用</h5><p class="name" >だれか</p><p>{times}</p></a></div></div>')
    return "".join(out) + "</div>"


class SiteReadingTests(unittest.TestCase):
    """教室の使用予定のサイトから読む形（2026-12-06〜）"""
    DAY = datetime.date(2026, 12, 7)

    def test_room_name_drops_equipment_and_capacity(self):
        self.assertEqual(sb.site_room_name("１３１_W(180/120)"), "131")
        self.assertEqual(sb.site_room_name("CSTホール(204/128)"), "CSTホール")
        self.assertEqual(sb.site_room_name("S204_W(240/150)"), "S204")

    def test_day_table_becomes_rows_without_names_or_contents(self):
        html = ('<div class="schedule-row headerH01"><div class="schedule-cell sticky_cross">場所</div></div>'
                + _site_row("１３１_W(180/120)", [("cp01-1", "09:00am - 10:40am"), ("free", None), ("cp03", "13:20pm - 16:50pm")])
                + _site_row("S303(128/80)", [("free", None)])
                + _site_row("S101(270/180)", [("cp04", "")]))
        rows, rooms = sb.parse_site_day(html, self.DAY)
        self.assertEqual(rooms, 3)
        self.assertEqual(rows, [
            {"日付": "2026-12-07", "教室": "131", "開始": "09:00", "終了": "10:40"},
            {"日付": "2026-12-07", "教室": "131", "開始": "13:20", "終了": "16:50"},
            {"日付": "2026-12-07", "教室": "S101", "開始": "終日", "終了": "終日"}])   # 時刻が読めない枠は終日
        self.assertNotIn("だれか", repr(rows))
        self.assertNotIn("なにかの使用", repr(rows))
        data, counts = sb.parse_rows(rows, PERIODS)
        self.assertEqual(data[self.DAY][1], {"131", "s101"})
        self.assertEqual(data[self.DAY][3], {"131", "s101"})
        self.assertEqual(data[self.DAY][4], {"131", "s101"})
        self.assertEqual(data[self.DAY][2], {"s101"})
        self.assertEqual(counts["bad"], 0)

    def test_login_page_is_not_taken_as_an_empty_day(self):
        rows, rooms = sb.parse_site_day("<html><form class='form_login'></form></html>", self.DAY)
        self.assertEqual((rows, rooms), ([], 0))
        self.assertLess(rooms, sb.SITE_MIN_ROOMS)       # _read_site はこれを失敗として扱い、前回の内容を使い続ける

    def test_reads_only_at_six_fixed_times_a_day(self):
        self.assertEqual(len(sb.SITE_READ_TIMES), 6)
        at = lambda h, m: datetime.datetime(2026, 12, 7, h, m, tzinfo=sb.JST)
        self.assertEqual(sb.seconds_until_next_site_read(at(8, 0)), 40 * 60)
        self.assertEqual(sb.seconds_until_next_site_read(at(8, 40)), 110 * 60)          # ちょうどの時刻なら次の回まで
        self.assertEqual(sb.seconds_until_next_site_read(at(18, 30)), (14 * 60 + 10) * 60)   # 夜は翌朝 8:40 まで読まない
        env = {sb.URL_ENV: "https://example.invalid/x", sb.SITE_ID_ENV: "a", sb.SITE_PASSWORD_ENV: "b"}
        # 実行した時刻で結果が変わらないよう、「次の時刻まで」を1時間に固定して確かめる
        with mock.patch.dict(os.environ, env), mock.patch.object(sb, "seconds_until_next_site_read", return_value=3600.0):
            self.assertTrue(sb.site_mode())
            self.assertGreater(sb.next_delay(True, 0), 60)                       # 読めたら次の時刻まで
            self.assertEqual(sb.next_delay(False, 1), sb.RETRY_SECONDS)          # 失敗は少し待ってやり直す
            self.assertGreater(sb.next_delay(False, sb.SITE_MAX_RETRIES + 1), sb.RETRY_SECONDS * 4)   # やり直しが尽きたら次の時刻まで待つ
            self.assertGreaterEqual(sb.next_delay(False, sb.SITE_MAX_RETRIES + 1), 1)
            self.assertEqual(sb.max_stale(), sb.SITE_MAX_STALE)
            # 相手が休みで断られ続けているあいだ：最初の時刻だけやり直し（4回）、次の時刻からは1回ずつ。読めたら元に戻る（2027-01-01）
            f = b = 0
            delays = []
            for ok in [False] * 4 + [False, False] + [True] + [False, False]:
                f, b, d = sb._after_read(ok, f, b)
                delays.append(d)
            self.assertEqual(delays, [60, 120, 240, 3600.0,        # 1つ目の時刻：3回やり直して、あきらめる
                                      3600.0, 3600.0,             # 2つ目・3つ目の時刻：やり直さない
                                      3600.0,                     # 読めた
                                      60, 120])                   # そのあとの失敗は、またやり直す
            self.assertEqual((f, b), (2, 0))
        with mock.patch.dict(os.environ, {sb.URL_ENV: "https://example.invalid/x"}):
            os.environ.pop(sb.SITE_ID_ENV, None)
            self.assertFalse(sb.site_mode())                                     # ID が無ければ、これまでの形のまま
