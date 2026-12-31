"""
app.py（検索アプリ）の最小テスト。
時間割DB（schedule_final.db）は本物をコピーし、揮発DB（reports.db）は
一時ディレクトリに作る。app.py は cwd 直下の DB ファイルを使うため、import 前に chdir する。
実行: python -m unittest discover -s tests -v
"""
import collections
import html as html_lib
import datetime
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import time
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import room_scope  # noqa: E402  検索に出す教室の範囲

rr = None          # setUpModule で import する app モジュール
_tmp = None
_cwd = None


def setUpModule():
    global rr, _tmp, _cwd
    _tmp = tempfile.mkdtemp(prefix="rr-app-")
    shutil.copy(ROOT / "schedule_final.db", _tmp)
    _cwd = os.getcwd()
    os.chdir(_tmp)
    sys.path.insert(0, str(ROOT))
    import app as _app  # noqa: E402  import 時に揮発DBを cwd（一時dir）に作る
    rr = _app
    rr.app.config["TESTING"] = True


def tearDownModule():
    os.chdir(_cwd)
    shutil.rmtree(_tmp, ignore_errors=True)


def as_ip(ip):
    """Render のロードバランサが付け足す形で接続元 IP を名乗るヘッダ"""
    return {"X-Forwarded-For": ip}


def _fixed_now(month, day):
    """get_current_term_label などが見る「今」を固定する"""
    fixed = datetime.datetime(2026, month, day, 12, 0, tzinfo=datetime.timezone(datetime.timedelta(hours=9)))

    class FakeDT(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed
    return mock.patch.object(rr.datetime, "datetime", FakeDT)


class PureLogicTests(unittest.TestCase):
    def test_period_end_dt_has_right_time_weekday_and_tz(self):
        for idx, day in enumerate("月火水木金土"):
            dt = rr.period_end_dt(day, 3)
            self.assertEqual((dt.hour, dt.minute), (15, 0), day)     # 3限は 13:20–15:00
            self.assertEqual(dt.weekday(), idx, day)
            self.assertEqual(dt.utcoffset(), datetime.timedelta(hours=9))
            self.assertGreaterEqual(dt.date(), datetime.datetime.now(rr.JST).date())

    def test_current_term_switches_on_sep_20(self):
        """4/1〜9/20 が前期、それ以外は後期。境界の両側を押さえる"""
        for month, day, expected in [(4, 1, '前期'), (9, 20, '前期'),
                                     (9, 21, '後期'), (3, 31, '後期')]:
            with _fixed_now(month, day):
                self.assertEqual(rr.get_current_term_label(), expected, f"{month}/{day}")

    def test_rate_limit_blocks_after_limit_and_recovers_after_window(self):
        rr._rate_store.clear()
        for _ in range(rr.RATE_LIMIT):
            self.assertFalse(rr.is_rate_limited("ip-a"))
        self.assertTrue(rr.is_rate_limited("ip-a"))
        self.assertFalse(rr.is_rate_limited("ip-b"))               # 別IPは独立
        later = time.time() + rr.RATE_WINDOW + 1
        with mock.patch.object(rr.time, "time", return_value=later):
            self.assertFalse(rr.is_rate_limited("ip-a"))           # 窓が過ぎれば回復

    def test_cancel_code_format(self):
        for _ in range(50):
            code = rr.make_cancel_code()
            self.assertRegex(code, r"^[A-Z0-9]{6}$")

    def test_cancel_code_uses_a_secure_random_source(self):
        """random（疑似乱数）ではなく secrets を使っていること

        random のシードを固定しても、コードの並びが再現されないことで確かめる。
        """
        import random
        random.seed(1234); a = [rr.make_cancel_code() for _ in range(5)]
        random.seed(1234); b = [rr.make_cancel_code() for _ in range(5)]
        self.assertNotEqual(a, b, "random のシードでコードが再現できてしまう")
        self.assertNotIn("import random", Path(rr.__file__).read_text(encoding="utf-8"))

    def test_cancel_codes_do_not_repeat_in_practice(self):
        codes = {rr.make_cancel_code() for _ in range(2000)}
        self.assertGreater(len(codes), 1990)


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.c = rr.app.test_client()
        rr._rate_store.clear()
        conn = sqlite3.connect(rr.REPORTS_DB); conn.execute("DELETE FROM reports"); conn.commit(); conn.close()

    def test_reservation_feature_is_gone(self):
        """仮予約は 2026-10 に学生課との協議を受けて廃止した。API も画面も残っていないこと"""
        for path in ("/api/reserve", "/api/reserve/cancel"):
            self.assertEqual(self.c.post(path, json={"room": "131", "day": "月", "period": 2, "name": "x"}).status_code, 404, path)
        self.assertEqual(self.c.get("/api/reserve/list?day=月&period=2").status_code, 404)
        html = self.c.post("/", data={"day": "月", "period": "2", "building": "all"}).get_data(as_text=True)
        self.assertNotIn("仮予約", html)
        self.assertNotIn("予約中", html)
        self.assertNotIn("reserve-name", html)
        self.assertFalse(hasattr(rr, "RESERVE_DB"))

    def test_report_rate_limited_returns_429(self):
        with mock.patch.object(rr, "RATE_LIMIT", 2):
            codes = [self.c.post("/api/report", json={"room": room, "day": "月", "period": 2},
                                 headers=as_ip("203.0.113.9")).status_code
                     for room in ("131", "132", "133")]
        self.assertEqual(codes, [200, 200, 429])

    def test_report_counts_and_cancel(self):
        body = {"room": "131", "day": "月", "period": 2}
        # 報告は「人数」で数えるので、別々の人（接続元IP）から出す
        first = self.c.post("/api/report", json=body, headers=as_ip("10.0.0.1")).get_json()
        second = self.c.post("/api/report", json=body, headers=as_ip("10.0.0.2")).get_json()
        self.assertEqual((first["count"], second["count"]), (1, 2))
        self.assertEqual(rr.get_report_counts("月", 2), {"131": 2})
        self.assertEqual(rr.get_report_counts("火", 2), {})

        r = self.c.post("/api/report/cancel", json={**body, "cancel_code": first["cancel_code"]})
        self.assertTrue(r.get_json()["ok"])
        self.assertEqual(rr.get_report_counts("月", 2), {"131": 1})
        self.assertEqual(self.c.post("/api/report", json={"room": "", "day": "月", "period": 2}).status_code, 400)
        self.assertEqual(self.c.post("/api/report/cancel", json={"room": "131"}).status_code, 400)


class PageTests(unittest.TestCase):
    def setUp(self):
        self.c = rr.app.test_client()
        rr._rate_store.clear()
        conn = sqlite3.connect(rr.REPORTS_DB); conn.execute("DELETE FROM reports"); conn.commit(); conn.close()

    def test_index_get_shows_form_and_notice(self):
        r = self.c.get("/")
        self.assertEqual(r.status_code, 200)
        html = r.get_data(as_text=True)
        self.assertIn('id="search-form"', html)
        self.assertIn("試験運用中", html)          # CLAUDE.md ルール1
        self.assertIn("大学が公式に提供するサービスではありません", html)

    def test_search_post_lists_rooms_and_keeps_notice(self):
        r = self.c.post("/", data={"day": "月", "period": "2", "building": "all"})
        self.assertEqual(r.status_code, 200)
        html = r.get_data(as_text=True)
        self.assertIn("room-card", html)
        self.assertIn("試験運用中", html)
        rooms = [html_lib.unescape(r) for r in re.findall(r'data-room="([^"]+)"', html)]
        self.assertGreater(len(rooms), 10)         # 時間割DBから空き教室が引けている


    def test_hidden_rooms_never_appear(self):
        """船橋校舎・タワー・スコラ7階以上・製図室は、検索にも教室の一覧にも出さない（2026-12-06、学生課の依頼。room_scope.py）"""
        self.assertFalse(room_scope.is_shown("S701", "タワースコラ"))
        self.assertFalse(room_scope.is_shown("S1201", "タワースコラ"))
        self.assertFalse(room_scope.is_shown("まち製図室1～5", "タワースコラ"))
        self.assertFalse(room_scope.is_shown("1021", "船橋校舎"))
        self.assertTrue(room_scope.is_shown("S604", "タワースコラ"))
        self.assertTrue(room_scope.is_shown("131", "駿河台校舎"))
        for day in ("月", "土"):
            for period in ("1", "6"):
                html = self.c.post("/", data={"day": day, "period": period, "building": "all"}).get_data(as_text=True)
                self.assertNotIn("船橋", html)
                for room in (html_lib.unescape(x) for x in re.findall(r'data-room="([^"]+)"', html)):
                    self.assertNotIn("製図", room)
                    self.assertFalse(re.match(r"S(7|12|17)\d\d", room), room)
        # 校舎に船橋を指定しても、船橋は出ない（「すべて」の扱いになる）
        old = self.c.post("/", data={"day": "月", "period": "2", "building": "funabashi"}).get_data(as_text=True)
        self.assertNotIn("船橋", old)
        for path in ("/room", "/room/S701", "/room/S101"):
            page = self.c.get(path).get_data(as_text=True)
            self.assertNotIn("船橋", page, path)
            self.assertNotIn("S1201", page, path)
            self.assertNotIn("製図", page, path)

    def test_reported_room_is_greyed_out_after_threshold(self):
        html = self.c.post("/", data={"day": "月", "period": "2", "building": "all"}).get_data(as_text=True)
        room = [html_lib.unescape(r) for r in re.findall(r'data-room="([^"]+)"', html)][0]
        for i in range(rr.REPORT_THRESHOLD):
            self.c.post("/api/report", json={"room": room, "day": "月", "period": 2},
                        headers=as_ip(f"10.0.1.{i + 1}"))
        html = self.c.post("/", data={"day": "月", "period": "2", "building": "all"}).get_data(as_text=True)
        self.assertIn("使用中の可能性", html)
        self.assertRegex(html, r'class="room-card \w+ reported')


class TermFilterTests(unittest.TestCase):
    """検索が「今の学期」の時間割で絞り込まれること（4/1〜9/20 前期、それ以外 後期）"""

    def setUp(self):
        self.c = rr.app.test_client()
        rr._rate_store.clear()
        conn = sqlite3.connect(rr.REPORTS_DB); conn.execute("DELETE FROM reports"); conn.commit(); conn.close()
        # 後期には授業があるが前期には無い（曜日, 時限, 教室）を実データから1つ選ぶ
        db = sqlite3.connect(str(ROOT / "schedule_final.db"))
        self.day, self.period, self.room = db.execute("""
            SELECT s.曜日, s.時限, s.教室 FROM schedules s
            JOIN classrooms c ON c.name = s.教室
            WHERE s.履修期名 = '後期'
              AND s.曜日 IN ('月','火','水','木','金','土') AND s.時限 BETWEEN 1 AND 6
              AND NOT EXISTS (SELECT 1 FROM schedules t
                              WHERE t.曜日 = s.曜日 AND t.時限 = s.時限 AND t.教室 = s.教室
                                AND t.履修期名 = '前期')
            LIMIT 1""").fetchone()
        db.close()

    def rooms(self):
        html = self.c.post("/", data={"day": self.day, "period": str(self.period), "building": "all"}).get_data(as_text=True)
        return set([html_lib.unescape(r) for r in re.findall(r'data-room="([^"]+)"', html)]), html

    def test_room_is_free_in_first_term_but_occupied_in_second(self):
        with _fixed_now(5, 1):
            rooms, html = self.rooms()
            self.assertIn(self.room, rooms)
        with _fixed_now(10, 1):
            rooms, html = self.rooms()
            self.assertNotIn(self.room, rooms)


class AbuseResistanceTests(unittest.TestCase):
    """レート制限と「使用中」報告を、1人で操作できないこと"""

    def setUp(self):
        self.c = rr.app.test_client()
        rr._rate_store.clear()
        conn = sqlite3.connect(rr.REPORTS_DB); conn.execute("DELETE FROM reports"); conn.commit(); conn.close()

    def ip_for(self, xff, remote="127.0.0.1"):
        with rr.app.test_request_context("/", headers={"X-Forwarded-For": xff} if xff else {},
                                         environ_base={"REMOTE_ADDR": remote}):
            return rr.client_ip()

    def test_client_ip_uses_the_hop_added_by_the_proxy(self):
        # 末尾はロードバランサが付け足した値。先頭は利用者が自由に書ける
        self.assertEqual(self.ip_for("6.6.6.6, 203.0.113.9"), "203.0.113.9")
        self.assertEqual(self.ip_for("203.0.113.9"), "203.0.113.9")
        self.assertEqual(self.ip_for(None, remote="198.51.100.4"), "198.51.100.4")

    def test_client_ip_respects_configured_hops(self):
        with mock.patch.object(rr, "TRUSTED_PROXY_HOPS", 2):
            self.assertEqual(self.ip_for("6.6.6.6, 203.0.113.9, 10.0.0.1"), "203.0.113.9")
            # 想定より段数が少ない（プロキシを通っていない）ときは接続元そのもの
            self.assertEqual(self.ip_for("203.0.113.9", remote="198.51.100.4"), "198.51.100.4")

    def test_spoofed_header_does_not_bypass_rate_limit(self):
        """先頭を毎回変えても、末尾（本当の接続元）が同じなら制限される"""
        codes = []
        with mock.patch.object(rr, "RATE_LIMIT", 3):
            for i in range(5):
                r = self.c.post("/api/report", json={"room": ("131", "132", "133", "S303", "S101")[i], "day": "月", "period": 2},
                                headers={"X-Forwarded-For": f"6.6.6.{i}, 203.0.113.9"})
                codes.append(r.status_code)
        self.assertEqual(codes, [200, 200, 200, 429, 429])

    def test_one_person_cannot_report_twice(self):
        body = {"room": "131", "day": "月", "period": 2}
        first = self.c.post("/api/report", json=body, headers=as_ip("203.0.113.9"))
        again = self.c.post("/api/report", json=body, headers=as_ip("203.0.113.9"))
        self.assertEqual(first.status_code, 200)
        self.assertEqual(again.status_code, 409)
        self.assertEqual(again.get_json()["error"], "already_reported")
        self.assertEqual(rr.get_report_counts("月", 2), {"131": 1})

    def test_one_person_alone_cannot_grey_out_a_room(self):
        """しきい値は人数。1人がどれだけ押しても「使用中の可能性」にならない"""
        for _ in range(rr.REPORT_THRESHOLD + 2):
            self.c.post("/api/report", json={"room": "131", "day": "月", "period": 2},
                        headers=as_ip("203.0.113.9"))
        self.assertLess(rr.get_report_counts("月", 2).get("131", 0), rr.REPORT_THRESHOLD)

    def test_same_person_can_report_different_rooms(self):
        for room in ("131", "132"):
            r = self.c.post("/api/report", json={"room": room, "day": "月", "period": 2},
                            headers=as_ip("203.0.113.9"))
            self.assertEqual(r.status_code, 200, room)

    def test_raw_ip_is_not_stored(self):
        self.c.post("/api/report", json={"room": "131", "day": "月", "period": 2},
                    headers=as_ip("203.0.113.9"))
        conn = sqlite3.connect(rr.REPORTS_DB)
        try:
            dump = "\n".join(conn.iterdump())
        finally:
            conn.close()
        self.assertNotIn("203.0.113.9", dump)

    def test_old_reports_db_is_migrated(self):
        """reporter 列が無い頃の reports.db でも起動時に列が足され、古い行も数えられる"""
        path = os.path.join(tempfile.mkdtemp(prefix="rr-old-"), "reports.db")
        conn = sqlite3.connect(path)
        conn.execute("CREATE TABLE reports (id INTEGER PRIMARY KEY AUTOINCREMENT, room TEXT NOT NULL, "
                     "day TEXT NOT NULL, period INTEGER NOT NULL, cancel_code TEXT NOT NULL, expires_at TEXT NOT NULL)")
        far = (datetime.datetime.now(rr.JST) + datetime.timedelta(days=3)).isoformat()
        conn.executemany("INSERT INTO reports (room, day, period, cancel_code, expires_at) VALUES (?,?,?,?,?)",
                         [("131", "月", 2, "AAAAAA", far), ("131", "月", 2, "BBBBBB", far)])
        conn.commit(); conn.close()
        with mock.patch.object(rr, "REPORTS_DB", path):
            rr.init_reports_db()
            cols = {r[1] for r in sqlite3.connect(path).execute("PRAGMA table_info(reports)")}
            self.assertIn("reporter", cols)
            self.assertEqual(rr.get_report_counts("月", 2), {"131": 2})   # 古い行は1行1人

    def test_cancel_endpoints_are_rate_limited(self):
        """キャンセルコードの総当たりを防ぐ"""
        for path in ("/api/report/cancel",):
            rr._rate_store.clear()
            codes = []
            with mock.patch.object(rr, "RATE_LIMIT", 2):
                for i in range(4):
                    r = self.c.post(path, json={"room": "131", "day": "月", "period": 2,
                                                "cancel_code": f"ZZZZ{i:02d}"},
                                    headers=as_ip("203.0.113.9"))
                    codes.append(r.status_code)
            self.assertEqual(codes[-1], 429, path)


class MalformedInputTests(unittest.TestCase):
    """おかしな形・大きさの本文を送られても 500 にせず、メモリも使い切らせない（2026-10-22 点検）"""

    def setUp(self):
        self.c = rr.app.test_client()
        rr._rate_store.clear()
        conn = sqlite3.connect(rr.REPORTS_DB); conn.execute("DELETE FROM reports"); conn.commit(); conn.close()

    def test_oversized_body_is_rejected_with_413(self):
        big = '{"room": "131", "day": "月", "period": 2, "pad": "' + "x" * 100_000 + '"}'
        for path in ("/api/report", "/api/report/cancel"):
            r = self.c.post(path, data=big, content_type="application/json")
            self.assertEqual(r.status_code, 413, path)
            self.assertEqual(r.get_json(), {"ok": False, "error": "too_large"})

    def test_wrong_json_shapes_are_400_not_500(self):
        bodies = [[], ["131"], "131", 5, None,
                  {"room": "131", "day": ["月"], "period": 2},
                  {"room": "131", "day": "月", "period": [2]},
                  {"room": "131", "day": "月", "period": {"a": 1}},
                  {"room": "131", "day": "月", "period": True},
                  {"room": "131", "day": "月", "period": "2"}]
        for path in ("/api/report", "/api/report/cancel"):
            for body in bodies:
                payload = {**body, "cancel_code": "ABCDEF"} if isinstance(body, dict) and path.endswith("cancel") else body
                r = self.c.post(path, json=payload, headers=as_ip("203.0.113.50"))
                self.assertEqual(r.status_code, 400, (path, body))

    def test_normal_report_still_works(self):
        r = self.c.post("/api/report", json={"room": "131", "day": "月", "period": 2}, headers=as_ip("203.0.113.51"))
        self.assertEqual(r.status_code, 200)
        code = r.get_json()["cancel_code"]
        r = self.c.post("/api/report/cancel", json={"room": "131", "day": "月", "period": 2, "cancel_code": code},
                        headers=as_ip("203.0.113.51"))
        self.assertEqual(r.get_json(), {"ok": True})

    def test_rate_store_drops_stale_addresses(self):
        with mock.patch.object(rr, "RATE_STORE_MAX_KEYS", 5):
            old = rr.time.time() - rr.RATE_WINDOW - 1
            for i in range(10):
                rr._rate_store[f"198.51.100.{i}"] = [old]
            rr.is_rate_limited("203.0.113.52")
            self.assertEqual(list(rr._rate_store), ["203.0.113.52"])


class PurposeSurveyTests(unittest.TestCase):
    """使った目的のワンタップ調査は、今日のいまの時限か次の時限を見ているときだけ聞く（2026-10-25）"""

    def setUp(self):
        self.c = rr.app.test_client()

    def at(self, hour, minute=0):
        fixed = datetime.datetime(2026, 10, 26, hour, minute, tzinfo=rr.JST)   # 月曜（後期）

        class FakeDT(datetime.datetime):
            @classmethod
            def now(cls, tz=None):
                return fixed
        return mock.patch.object(rr.datetime, "datetime", FakeDT)

    def search(self, day, period, term="後期"):
        return self.c.post("/", data={"day": day, "period": str(period), "building": "all", "year": "2026",
                                      "term": term, "span": "1"}).get_data(as_text=True)

    def test_asked_for_the_current_and_next_period_today(self):
        with self.at(11, 0):                                   # 2限の最中
            self.assertIn('id="purpose-bar"', self.c.get("/").get_data(as_text=True))
            self.assertIn('id="purpose-bar"', self.search("月", 2))
            self.assertIn('id="purpose-bar"', self.search("月", 3))

    def test_not_asked_when_just_browsing(self):
        with self.at(11, 0):
            self.assertNotIn('id="purpose-bar"', self.search("月", 5))        # 先の時限
            self.assertNotIn('id="purpose-bar"', self.search("火", 2))        # ほかの曜日
            self.assertNotIn('id="purpose-bar"', self.search("月", 2, "前期"))  # ほかの学期
        with self.at(21, 0):                                   # 授業が終わった後（次の日の1限を出す）
            self.assertNotIn('id="purpose-bar"', self.c.get("/").get_data(as_text=True))

    def test_choices_follow_the_student_affairs_examples(self):
        with self.at(11, 0):
            html = self.c.get("/").get_data(as_text=True)
        for label in ("個人学習", "グループワーク", "打合せ", "休憩", "その他"):
            self.assertIn(label, html)
        self.assertIn("任意・匿名", html)
        bar = html[html.index('id="purpose-bar"'):html.index('id="purpose-thanks"') + 200]
        self.assertNotIn("予約", bar)                               # CLAUDE.md ルール3

    def test_script_sends_only_purpose_events_once_a_day(self):
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn("'purpose_' + chip.dataset.purpose", js)
        self.assertIn("'purpose_asked_'", js)
        block = js.split("使った目的のワンタップ調査")[1].split("教室モーダル")[0]
        self.assertNotIn("room", block.lower().replace("rr.", ""))   # 教室名は送らない


class ConsecutiveFreeTests(unittest.TestCase):
    """「何限まで続けて空いているか」と「続けて使う」絞り込み"""

    def setUp(self):
        self.c = rr.app.test_client()
        rr._rate_store.clear()
        conn = sqlite3.connect(rr.REPORTS_DB); conn.execute("DELETE FROM reports"); conn.commit(); conn.close()

    def rooms(self, html):
        return set([html_lib.unescape(r) for r in re.findall(r'data-room="([^"]+)"', html)])

    def search(self, **over):
        year = rr.get_available_years()[0]
        body = {"year": str(year), "term": "前期", "day": "水", "period": "2", "building": "all"}
        body.update(over)
        return self.c.post("/", data=body).get_data(as_text=True)

    def test_free_until(self):
        occ = {2: {"A"}, 4: {"B"}, 5: {"A"}}
        self.assertEqual(rr.free_until("A", 1, occ), 1)    # 2限で埋まる
        self.assertEqual(rr.free_until("B", 1, occ), 3)    # 4限で埋まる
        self.assertEqual(rr.free_until("C", 1, occ), rr.MAX_PERIOD)
        self.assertEqual(rr.free_until("A", 2, occ), 1)    # その時限自体が埋まっている
        self.assertEqual(rr.free_until("C", rr.MAX_PERIOD, occ), rr.MAX_PERIOD)

    def test_resolve_span(self):
        for raw, want in (("1", 1), ("2", 2), ("3", 3), ("4", 1), ("0", 1), ("x", 1), (None, 1)):
            self.assertEqual(rr.resolve_span(raw), want, raw)

    def test_form_offers_span(self):
        html = self.c.get("/").get_data(as_text=True)
        self.assertIn('name="span"', html)
        for v in ("1", "2", "3"):
            self.assertIn(f'<option value="{v}"', html)

    def test_span_filter_matches_the_database(self):
        year = rr.get_available_years()[0]
        conn = sqlite3.connect(f"file:{rr.DB_NAME}?mode=ro", uri=True)
        try:
            occ = {(p, r) for p, r in conn.execute(
                "SELECT 時限, 教室 FROM schedules WHERE 年度=? AND 履修期名='前期' AND 曜日='水'", (year,))}
            master = {r for r, bl in conn.execute("SELECT name, building FROM classrooms WHERE 年度=?", (year,))
                      if room_scope.is_shown(r, bl)}       # 検索に出す教室だけ（room_scope.py）
        finally:
            conn.close()
        for span in (1, 2, 3):
            want = {r for r in master if all((p, r) not in occ for p in range(2, 2 + span))}
            self.assertEqual(self.rooms(self.search(span=str(span))), want, f"span={span}")

    def test_longer_span_never_adds_rooms(self):
        a, b, c = (self.rooms(self.search(span=str(n))) for n in (1, 2, 3))
        self.assertTrue(c <= b <= a)

    def test_span_past_the_last_period_is_empty(self):
        self.assertEqual(self.rooms(self.search(period=str(rr.MAX_PERIOD), span="2")), set())

    def test_badge_shows_how_long_it_stays_free(self):
        html = self.search(span="2")
        badges = re.findall(r'room-span">〜(\d)限', html)
        self.assertTrue(badges)
        self.assertTrue(all(int(b) >= 3 for b in badges))   # 2限から2コマ以上 → 3限以降まで

    def test_heading_mentions_span(self):
        self.assertIn("2コマ続けて空き", self.search(span="2"))
        self.assertNotIn("コマ続けて", self.search(span="1"))


class YearAndTermSelectionTests(unittest.TestCase):
    """年度と学期をサイト上で選べること。以前は日付から決め打ちで、他を見る手段が無かった"""

    def setUp(self):
        self.c = rr.app.test_client()
        rr._rate_store.clear()
        conn = sqlite3.connect(rr.REPORT_DB if hasattr(rr, "REPORT_DB") else rr.REPORTS_DB)
        conn.execute("DELETE FROM reports"); conn.commit(); conn.close()
        self.years = rr.get_available_years()

    def search(self, **over):
        body = {"day": "月", "period": "2", "building": "all"}
        body.update(over)
        return self.c.post("/", data=body).get_data(as_text=True)

    def rooms(self, html):
        return set([html_lib.unescape(r) for r in re.findall(r'data-room="([^"]+)"', html)])

    def test_form_offers_year_and_term(self):
        html = self.c.get("/").get_data(as_text=True)
        self.assertIn('name="year"', html)
        self.assertIn('name="term"', html)
        for t in rr.VALID_TERMS:
            self.assertIn(f'value="{t}"', html)
        for y in self.years:
            self.assertIn(f'value="{y}"', html)

    def test_db_exposes_at_least_one_year(self):
        self.assertTrue(self.years, "DB に年度が入っていない（年度列の移行漏れ）")

    def test_term_changes_the_result(self):
        a = self.rooms(self.search(term="前期"))
        b = self.rooms(self.search(term="後期"))
        self.assertNotEqual(a, b, "前期と後期で空き教室が同じなのはおかしい")

    def test_selected_term_is_echoed_back(self):
        for term in rr.VALID_TERMS:
            html = self.search(term=term)
            self.assertRegex(html, rf'<option value="{term}" selected')
            self.assertIn("月曜2限", html)

    def test_invalid_values_fall_back_instead_of_failing(self):
        for bad in ({"term": "ぬるぽ"}, {"year": "9999"}, {"year": "abc"}, {"term": ""}):
            html = self.search(**bad)
            self.assertIn('id="result-meta"', html)          # 落ちずに結果が出る
            self.assertNotIn("エラーが発生", html)

    def test_notice_only_when_viewing_another_term(self):
        notice = "の時間割を表示しています"
        current = rr.get_current_term_label()
        other = [t for t in rr.VALID_TERMS if t != current][0]
        self.assertNotIn(notice, self.search(term=current))
        self.assertIn(notice, self.search(term=other))

    def test_default_term_follows_the_date(self):
        with _fixed_now(5, 1):
            self.assertIn('<option value="前期" selected', self.c.get("/").get_data(as_text=True))
        with _fixed_now(10, 1):
            self.assertIn('<option value="後期" selected', self.c.get("/").get_data(as_text=True))

    def test_current_year_follows_the_japanese_academic_year(self):
        with _fixed_now(4, 1):
            self.assertEqual(rr.get_current_year(), 2026)
        with _fixed_now(3, 31):
            self.assertEqual(rr.get_current_year(), 2025)   # 1〜3月は前年度

    def test_resolve_year_prefers_current_then_newest(self):
        self.assertEqual(rr.resolve_year(None, []), None)
        self.assertEqual(rr.resolve_year("2026", [2026, 2025]), 2026)
        self.assertEqual(rr.resolve_year("2025", [2026, 2025]), 2025)
        self.assertEqual(rr.resolve_year("9999", [2026, 2025]), rr.get_current_year()
                         if rr.get_current_year() in (2026, 2025) else 2026)
        self.assertEqual(rr.resolve_year(None, [2019, 2018]), 2019)   # 現年度が無ければ最新

    def test_only_the_selected_year_is_searched(self):
        """他の年度の授業・教室が混ざらないこと（混ざると空き判定が狂う）"""
        conn = sqlite3.connect(f"file:{rr.DB_NAME}?mode=ro", uri=True)
        try:
            year = self.years[0]
            occupied = {r[0] for r in conn.execute(
                "SELECT DISTINCT 教室 FROM schedules WHERE 年度=? AND 曜日='月' AND 時限=2 AND 履修期名='前期'",
                (year,))}
            master = {r[0] for r in conn.execute(
                "SELECT name, building FROM classrooms WHERE 年度=?", (year,)) if room_scope.is_shown(r[0], r[1])}
        finally:
            conn.close()
        shown = self.rooms(self.search(term="前期", year=str(year)))
        self.assertEqual(shown, master - occupied,
                         "画面の空き教室が「その年度の教室マスタ − その年度の占有」と一致しない")


class UpcomingPeriodTests(unittest.TestCase):
    """開いた瞬間に「いま／このあと」の時限で結果を出す"""
    JST_ = datetime.timezone(datetime.timedelta(hours=9))

    def at(self, h, m, day=16):  # 2026-09-16 は水曜
        return datetime.datetime(2026, 9, day, h, m, tzinfo=self.JST_)

    def test_in_class_and_break_and_after_hours(self):
        self.assertEqual(rr.upcoming_period(self.at(7, 0)), 1)
        self.assertEqual(rr.upcoming_period(self.at(9, 30)), 1)
        self.assertEqual(rr.upcoming_period(self.at(12, 50)), 3)   # 昼休みは3限
        self.assertEqual(rr.upcoming_period(self.at(20, 30)), rr.MAX_PERIOD)
        self.assertIsNone(rr.upcoming_period(self.at(21, 0)))

    def _get(self, when):
        class FakeDT(datetime.datetime):
            @classmethod
            def now(cls, tz=None):
                return when
        with mock.patch.object(rr.datetime, "datetime", FakeDT):
            return rr.app.test_client().get("/").get_data(as_text=True)

    def test_get_during_lunch_shows_period3_results(self):
        html = self._get(self.at(12, 50))
        self.assertIn('aria-current="true"><small>いま</small>', html)
        self.assertIn("水曜3限", html)
        self.assertIn('"auto": true', html)

    def test_get_after_hours_shows_next_class_day(self):
        html = self._get(self.at(22, 0))                     # 水曜の夜 → 木曜1限
        self.assertIn("本日の授業は終了しました", html)
        self.assertIn("木曜1限", html)
        self.assertNotIn("<small>いま</small>", html)
        self.assertIn("月曜1限", self._get(self.at(22, 0, day=19)))   # 土曜の夜 → 月曜
        html = self._get(self.at(12, 0, day=20))              # 日曜 → 月曜
        self.assertIn("本日は授業がありません", html)
        self.assertIn("月曜1限", html)


class RoomWeekTests(unittest.TestCase):
    def setUp(self):
        self.c = rr.app.test_client()

    def test_week_grid_matches_search(self):
        conn = sqlite3.connect(rr.DB_NAME)
        room, day, period = conn.execute(
            "SELECT 教室, 曜日, 時限 FROM schedules s WHERE 年度=2026 AND 履修期名='前期' AND 曜日 IN ('月','火','水','木','金','土') "
            "AND EXISTS (SELECT 1 FROM classrooms c WHERE c.name=s.教室 AND c.年度=2026 AND c.building='駿河台校舎' AND c.name IN ('131','141','151','831','841')) LIMIT 1").fetchone()
        busy = {(d, int(p)) for d, p in conn.execute(
            "SELECT 曜日, 時限 FROM schedules WHERE 年度=2026 AND 履修期名='前期' AND 教室=?", (room,))}
        conn.close()
        html = self.c.get(f"/room/{room}?year=2026&term=前期").get_data(as_text=True)
        self.assertIn("試験運用中", html)
        self.assertIn("大学が公式に提供するサービスではありません", html)
        cells = sum(1 for d in rr.WEEK_DAYS for p in rr.PERIODS if (d, p) not in busy)
        self.assertEqual(len(re.findall(r'<td class="free[ "]', html)), cells)   # 今日の列は class="free today"

    def test_unknown_room_is_404(self):
        self.assertEqual(self.c.get("/room/存在しない教室").status_code, 404)


class BiweeklyTests(unittest.TestCase):
    def test_is_biweekly(self):
        self.assertTrue(rr.is_biweekly("物理実験Ⅰ↓連続２時限【前期隔週】"))
        self.assertTrue(rr.is_biweekly("{A}{後隔}"))
        self.assertFalse(rr.is_biweekly("英語ⅢB"))

    def test_biweekly_rooms_are_separate_and_never_in_main_results(self):
        c = rr.app.test_client()
        conn = sqlite3.connect(rr.DB_NAME)
        found = 0
        for day in ["月", "火", "水", "木", "金"]:
            for period in range(1, 7):
                html = c.post("/", data={"year": "2026", "term": "前期", "day": day,
                                         "period": str(period), "building": "all"}).get_data(as_text=True)
                if 'class="biweekly"' not in html:
                    continue
                main, extra = html.split('class="biweekly"', 1)
                for room in re.findall(r'/room/([^?"]+)\?', extra):
                    room = urllib.parse.unquote(room)
                    found += 1
                    self.assertNotIn(f'data-room="{html_lib.escape(room)}"', main)
                    subs = {r[0] for r in conn.execute(
                        "SELECT 科目名 FROM schedules WHERE 年度=2026 AND 履修期名='前期' AND 曜日=? AND 時限=? AND 教室=?",
                        (day, period, room))}
                    self.assertEqual(len(subs), 1)
                    self.assertTrue(rr.is_biweekly(subs.pop()))
        conn.close()
        self.assertGreater(found, 0)


class RoomSearchTests(unittest.TestCase):
    """教室名から、その教室の1週間を探す"""
    def setUp(self):
        self.c = rr.app.test_client()

    def test_normalize_absorbs_width_case_and_spaces(self):
        self.assertEqual(rr.normalize_room("ｓ３０３"), "s303")
        self.assertEqual(rr.normalize_room(" S 303 "), "s303")
        self.assertEqual(rr.normalize_room("CSTﾎｰﾙ"), rr.normalize_room("CSTホール"))

    def test_exact_match_redirects_to_week_page(self):
        for q in ("S303", "s303", "ｓ３０３", " S303 "):
            r = self.c.get("/room", query_string={"q": q, "year": "2026", "term": "後期"})
            self.assertEqual(r.status_code, 302, q)
            self.assertIn("/room/S303?", r.headers["Location"])
            self.assertIn("year=2026", r.headers["Location"])

    def test_partial_match_lists_candidates(self):
        rooms = rr.list_rooms(2026)
        expect = [r["name"] for r in rooms if "30" in rr.normalize_room(r["name"])]
        self.assertGreater(len(expect), 1)
        html = self.c.get("/room", query_string={"q": "30", "year": "2026", "term": "後期"}).get_data(as_text=True)
        self.assertIn(f"<em>{len(expect)}</em>", html)
        for name in expect:
            self.assertIn(f">{name}</span>", html)

    def test_no_match_shows_message_and_all_rooms(self):
        html = self.c.get("/room", query_string={"q": "存在しない教室", "year": "2026"}).get_data(as_text=True)
        self.assertIn("見つかりませんでした", html)
        self.assertIn("すべての教室", html)
        self.assertEqual(html.count('class="room-card room-link'), len(rr.list_rooms(2026)))

    def test_empty_query_lists_every_room(self):
        html = self.c.get("/room?year=2025").get_data(as_text=True)
        self.assertEqual(html.count('class="room-card room-link'), len(rr.list_rooms(2025)))

    def test_pages_keep_the_notice(self):
        for url in ("/room?q=30", "/room/S303", "/room/存在しない"):
            html = self.c.get(url).get_data(as_text=True)
            self.assertIn("試験運用中", html, url)
            self.assertIn("大学が公式に提供するサービスではありません", html, url)

    def test_old_width_variant_urls_redirect(self):
        """DB の教室名を NFKC に揃える前のリンク（全角カッコ・半角カナ）も開ける"""
        for old, new in (("CSTﾎｰﾙ", "CSTホール"),):
            r = self.c.get("/room/" + old, query_string={"year": "2026", "term": "前期"})
            self.assertEqual(r.status_code, 302, old)
            self.assertIn("/room/" + new + "?", urllib.parse.unquote(r.headers["Location"]))

    def test_joint_rooms_are_listed_individually(self):
        """「1456/7/8」のような合同教室の略記は、1456・1457・1458 として別々の教室になる"""
        conn = sqlite3.connect(f"file:{rr.DB_NAME}?mode=ro", uri=True)
        try:
            names = {str(n) for (n,) in conn.execute("SELECT name FROM classrooms WHERE 年度=2026")}
        finally:
            conn.close()
        self.assertTrue({"1456", "1457", "1458", "S1704", "S1707", "S1713", "S1716"} <= names)
        self.assertFalse(any("/" in n for n in names))
        self.assertFalse({"階段教室（大）", "階段教室（小）", "CSTﾎｰﾙ"} & names)
        # 画面に出す一覧には、船橋（1456 など）とタワー・スコラ7階以上（S1704 など）は入らない（room_scope.py）
        shown = {r["name"] for r in rr.list_rooms(2026)}
        self.assertFalse({"1456", "1457", "1458", "S1704", "S1707", "S1713", "S1716"} & shown)
        self.assertTrue({"S101", "S604", "131", "CSTホール"} <= shown)

    def test_joint_room_class_marks_each_room_busy(self):
        """2026年度前期 月3限の「1456/7/8」の授業で、1456・1457・1458 のどれも月3限が埋まる。
        船橋校舎は 2026-12-06 から画面に出さないので、時間割DBの行で確かめる（短大の判定にも使う行）"""
        conn = sqlite3.connect(f"file:{rr.DB_NAME}?mode=ro", uri=True)
        try:
            busy = {str(r) for (r,) in conn.execute(
                "SELECT DISTINCT 教室 FROM schedules WHERE 年度=2026 AND 履修期名='前期' AND 曜日='月' AND 時限=3")}
        finally:
            conn.close()
        self.assertTrue({"1456", "1457", "1458"} <= busy)
        self.assertEqual(self.c.get("/room/1457?year=2026&term=前期").status_code, 404)   # 船橋の教室の1週間は開かない

    def test_search_page_links_to_room_search_without_changing_layout(self):
        html = self.c.get("/").get_data(as_text=True)
        self.assertIn('id="room-search-link"', html)
        self.assertIn("個別の教室を検索", html)
        self.assertIn('href="/room?', html)
        self.assertNotIn('<datalist id="room-list">', html)   # 検索画面そのものには入力欄を置かない

    def test_room_search_page_has_box_and_year_switch(self):
        html = self.c.get("/room?year=2026&term=後期").get_data(as_text=True)
        self.assertIn('<datalist id="room-list">', html)
        self.assertIn('<option value="S303">', html)
        self.assertIn('class="view-switch"', html)

    def test_unknown_room_url_does_not_echo_long_text(self):
        long_name = "大学公式の案内です" * 20
        r = self.c.get("/room/" + long_name)
        self.assertEqual(r.status_code, 404)
        self.assertNotIn(long_name[:41], r.get_data(as_text=True))

    def test_week_cells_carry_full_subject_names(self):
        html = self.c.get("/room/S303?year=2026&term=前期").get_data(as_text=True)
        self.assertIn('id="cell-detail"', html)
        self.assertEqual(html.count('data-slot="'), len(rr.WEEK_DAYS) * len(rr.PERIODS))

    def test_week_page_marks_biweekly_slots(self):
        conn = sqlite3.connect(rr.DB_NAME)
        rows = conn.execute("SELECT 教室, 曜日, 時限, 科目名 FROM schedules WHERE 年度=2026 AND 履修期名='前期'").fetchall()
        conn.close()
        masters = {r["name"] for r in rr.list_rooms(2026)}
        slots = collections.defaultdict(set)
        for room, d, p, subj in rows:
            slots[(room, d, int(p))].add(subj)
        target = next(k for k, v in slots.items()
                      if k[0] in masters and len(v) == 1 and rr.is_biweekly(next(iter(v))) and "/" not in k[0])
        expect = sum(1 for (room, d, p), v in slots.items()
                     if room == target[0] and len(v) == 1 and rr.is_biweekly(next(iter(v))) and d in rr.WEEK_DAYS)
        html = self.c.get(f"/room/{target[0]}?year=2026&term=前期").get_data(as_text=True)
        self.assertEqual(html.count('class="bw-tag"'), expect)

    def test_week_page_marks_today_and_now_only_for_current_term(self):
        when = datetime.datetime(2026, 10, 7, 13, 30, tzinfo=rr.JST)   # 水曜3限・後期
        class FakeDT(datetime.datetime):
            @classmethod
            def now(cls, tz=None):
                return when
        with mock.patch.object(rr.datetime, "datetime", FakeDT):
            now_html = self.c.get("/room/S303?year=2026&term=後期").get_data(as_text=True)
            past_html = self.c.get("/room/S303?year=2026&term=前期").get_data(as_text=True)
        self.assertIn("<small>今日</small>", now_html)
        self.assertEqual(now_html.count('class="now-tag"'), 1)
        self.assertNotIn("<small>今日</small>", past_html)
        self.assertNotIn('class="now-tag"', past_html)


class PeriodEndTests(unittest.TestCase):
    """仮予約・報告の期限（その時限の終わり）が、もう終わった時限でも過去にならない"""
    def _at(self, when):
        class FakeDT(datetime.datetime):
            @classmethod
            def now(cls, tz=None):
                return when
        return mock.patch.object(rr.datetime, "datetime", FakeDT)

    def test_period_already_over_today_rolls_to_next_week(self):
        now = datetime.datetime(2026, 9, 28, 13, 7, tzinfo=rr.JST)   # 月曜 13:07（2限は 12:30 に終了）
        with self._at(now):
            end = rr.period_end_dt("月", 2)
            self.assertGreater(end, now)
            self.assertEqual((end.month, end.day, end.hour, end.minute), (10, 5, 12, 30))
            self.assertEqual(rr.period_end_dt("月", 3).day, 28)       # 3限（15:00 まで）は今日のまま


class SecurityHardeningTests(unittest.TestCase):
    """2026-10 のセキュリティ点検で直した点"""

    def setUp(self):
        self.c = rr.app.test_client()
        rr._rate_store.clear()
        conn = sqlite3.connect(rr.REPORTS_DB); conn.execute("DELETE FROM reports"); conn.commit(); conn.close()

    def test_report_rejects_rooms_that_do_not_exist(self):
        for room in ("<b>x</b>", "ZZZ999", "131; DROP TABLE reports"):
            r = self.c.post("/api/report", json={"room": room, "day": "月", "period": 2}, headers=as_ip("203.0.113.9"))
            self.assertEqual(r.status_code, 400, room)
        self.assertEqual(rr.get_report_counts("月", 2), {})

    def test_one_person_can_report_only_a_few_rooms_per_period(self):
        """回線を2つ使うだけで全教室を「使用中の可能性」にできないよう、1人あたりの教室数に上限がある"""
        rooms = ["131", "132", "133", "S303", "S101"]
        codes = [self.c.post("/api/report", json={"room": r, "day": "月", "period": 2},
                             headers=as_ip("203.0.113.9")).status_code for r in rooms]
        n = rr.REPORT_MAX_ROOMS_PER_PERIOD
        self.assertEqual(codes, [200] * n + [429] * (len(rooms) - n))
        # 別の時限なら、また報告できる
        r = self.c.post("/api/report", json={"room": "S303", "day": "月", "period": 3}, headers=as_ip("203.0.113.9"))
        self.assertEqual(r.status_code, 200)

    def test_bad_search_input_falls_back_instead_of_500(self):
        for form in ({"day": "月", "period": "abc", "building": "all"}, {"day": "月", "building": "all"},
                     {"day": "X", "period": "3", "building": "zzz"}, {"day": "月", "period": "99"}):
            r = self.c.post("/", data=form)
            self.assertEqual(r.status_code, 200, form)
            html = r.get_data(as_text=True)
            self.assertIn("試験運用中", html)
            self.assertNotIn("X曜", html)

    def test_room_cards_do_not_embed_names_in_inline_js(self):
        html = self.c.post("/", data={"day": "月", "period": "2", "building": "all"}).get_data(as_text=True)
        self.assertNotIn("onclick=\"openModal(", html)
        self.assertIn('data-room="', html)

    def test_security_headers(self):
        for path in ("/", "/room?q=S303", "/room/S303"):
            h = self.c.get(path).headers
            self.assertEqual(h.get("X-Content-Type-Options"), "nosniff", path)
            self.assertEqual(h.get("X-Frame-Options"), "DENY", path)
            self.assertIn("frame-ancestors 'none'", h.get("Content-Security-Policy", ""), path)
            self.assertIn("strict-origin-when-cross-origin", h.get("Referrer-Policy", ""), path)
            self.assertIn("max-age=", h.get("Strict-Transport-Security", ""), path)


if __name__ == "__main__":
    unittest.main()


class SeasonThemeTests(unittest.TestCase):
    """期間限定の見た目（季節の着せ替え）が日付で切り替わり、期間外は元に戻るか（2026-10-30〜）"""

    def setUp(self):
        self.env = mock.patch.dict(os.environ, {"SEASON_THEME": ""})
        self.env.start()
        self.client = rr.app.test_client()

    def tearDown(self):
        self.env.stop()

    @staticmethod
    def at(m, d):
        return datetime.datetime(2026, m, d, 12, 0, tzinfo=rr.JST)

    def test_periods_follow_tokyo_disney_resort(self):
        """ハロウィーン 9/16〜11/10、クリスマス 11/11〜12/25（東京ディズニーリゾートをもとに運営が決めた）"""
        self.assertIsNone(rr.season_theme(self.at(9, 15)))
        self.assertEqual(rr.season_theme(self.at(9, 16)), "halloween")
        self.assertEqual(rr.season_theme(self.at(10, 31)), "halloween")
        self.assertEqual(rr.season_theme(self.at(11, 10)), "halloween")   # 運営の判断でディズニーより長く
        self.assertEqual(rr.season_theme(self.at(11, 11)), "christmas")
        self.assertEqual(rr.season_theme(self.at(12, 25)), "christmas")
        self.assertIsNone(rr.season_theme(self.at(12, 26)))

    def test_env_override(self):
        with mock.patch.dict(os.environ, {"SEASON_THEME": "off"}):
            self.assertIsNone(rr.season_theme(self.at(10, 31)))
        with mock.patch.dict(os.environ, {"SEASON_THEME": "halloween"}):
            self.assertEqual(rr.season_theme(self.at(5, 1)), "halloween")
        with mock.patch.dict(os.environ, {"SEASON_THEME": "<script>"}):
            self.assertIsNone(rr.season_theme(self.at(10, 31)))   # 知らない名前はクラスに入れない

    def test_pages_keep_the_notice_while_themed(self):
        with mock.patch.dict(os.environ, {"SEASON_THEME": "halloween"}):
            pages = [self.client.get(u).get_data(as_text=True) for u in ("/", "/room")]
        self.assertIn('class="theme-halloween"', pages[0])
        self.assertIn("Trick or Room?", pages[0])
        self.assertIn('id="theme-picker"', pages[0])                   # 見た目の切り替え（通常に戻せる）
        self.assertIn("rr_theme", pages[1])                            # どの画面でも、選んだ状態が効く
        for html in pages:
            self.assertIn("大学が公式に提供するサービスではありません", html)
        with mock.patch.dict(os.environ, {"SEASON_THEME": "off"}):
            html = self.client.get("/").get_data(as_text=True)
        self.assertNotIn("theme-halloween", html)
        self.assertNotIn("Trick or Room?", html)
        self.assertNotIn('id="theme-picker"', html)

    def test_unfinished_season_is_not_shown(self):
        """見た目を作っていない季節（クリスマス）は、期間に入っても画面を変えない"""
        with mock.patch.dict(os.environ, {"SEASON_THEME": "christmas"}), mock.patch.object(rr, "SEASON_READY", {"halloween"}):
            html = self.client.get("/").get_data(as_text=True)
        self.assertNotIn("theme-christmas", html)
        self.assertNotIn('id="theme-picker"', html)

    def test_christmas_look(self):
        """クリスマス：11/11〜11/30 は選んだ人だけ、12/1〜12/25 は既定で。表記はそのまま（2026-11-06 運営）"""
        self.assertEqual(rr.current_season(self.at(11, 20)), ("christmas", False))
        self.assertEqual(rr.current_season(self.at(12, 5)), ("christmas", True))
        with mock.patch.dict(os.environ, {"SEASON_THEME": "christmas"}):
            html = self.client.get("/").get_data(as_text=True)
        self.assertIn('class="theme-christmas"', html)
        self.assertIn("Room for you.", html)
        self.assertIn('class="x-lights"', html)
        self.assertIn('id="theme-picker"', html)
        self.assertIn("大学が公式に提供するサービスではありません", html)
        js = (Path(__file__).resolve().parents[1] / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn("Merry Christmas!", js)

    def test_switch_stays_until_next_season_is_ready(self):
        """クリスマスの見た目ができるまでは、11/11 以降もハロウィーンをスイッチで選べる（スイッチを消さない。2026-11-06 運営）"""
        with mock.patch.object(rr, "SEASON_READY", {"halloween"}):
            self.assertEqual(rr.current_season(self.at(11, 20)), ("halloween", False))
        self.assertEqual(rr.current_season(self.at(12, 26)), (None, False))   # 季節の期間の外は出さない
        with mock.patch.object(rr, "SEASON_READY", {"halloween", "christmas"}):
            self.assertEqual(rr.current_season(self.at(11, 20)), ("christmas", False))   # 11月は選んだ人だけ
            self.assertEqual(rr.current_season(self.at(12, 1)), ("christmas", True))     # 12/1 から既定で
            self.assertEqual(rr.current_season(self.at(12, 25)), ("christmas", True))

    def test_halloween_is_opt_in_after_october(self):
        """11/1〜11/10 は既定で通常の見た目。スイッチは残り、選んだ人だけハロウィーンにする（2026-11-06 運営）"""
        self.assertTrue(rr.season_default_on("halloween", self.at(10, 31)))
        self.assertFalse(rr.season_default_on("halloween", self.at(11, 1)))
        self.assertFalse(rr.season_default_on("halloween", self.at(11, 10)))
        self.assertFalse(rr.season_default_on("christmas", self.at(11, 20)))
        self.assertTrue(rr.season_default_on("christmas", self.at(12, 1)))
        with mock.patch.object(rr, "current_season", return_value=("halloween", False)), \
                mock.patch.object(rr, "season_choices", return_value=["halloween"]):
            pages = [self.client.get(u).get_data(as_text=True) for u in ("/", "/room")]
        self.assertNotIn('class="theme-halloween"', pages[0])
        self.assertIn('data-theme="off" aria-checked="true"', pages[0])     # 切り替えは残る（通常を選んだ状態）
        self.assertIn('data-theme="halloween" aria-checked="false"', pages[0])
        for html in pages:
            self.assertIn("rr_theme", html)                                # 選んだ人には描画前に付ける
            self.assertIn("大学が公式に提供するサービスではありません", html)

    def test_picker_offers_seasons_that_have_started(self):
        """通常｜🎃｜🎄 の切り替え：10月はハロウィーンだけ、11/11 からはクリスマスも。先の季節は先取りしない（2026-11-07 運営）"""
        self.assertEqual(rr.season_choices(self.at(10, 20)), ["halloween"])
        self.assertEqual(rr.season_choices(self.at(11, 20)), ["halloween", "christmas"])
        self.assertEqual(rr.season_choices(self.at(12, 26)), [])
        with mock.patch.object(rr, "current_season", return_value=("christmas", True)), \
                mock.patch.object(rr, "season_choices", return_value=["halloween", "christmas"]):
            html = self.client.get("/").get_data(as_text=True)
        self.assertIn('class="theme-christmas"', html)
        self.assertIn('data-theme="christmas" aria-checked="true"', html)
        self.assertIn('data-theme="halloween" aria-checked="false"', html)
        self.assertIn('class="season-deco s-halloween"', html)                 # 選び直せるよう、両方の飾りを持つ
        self.assertIn('class="season-deco s-christmas"', html)
        self.assertIn('["halloween", "christmas"]', html)                       # 描画前の反映で選べる見た目

    def test_newyear_period_and_choices(self):
        """お正月：12/29〜1/15（年をまたぐ）、期間中は既定で。切り替えは 通常｜🎃｜🎄｜🎍（2026-11-13・2026-12-31 運営）"""
        for m, d in ((12, 26), (12, 28), (1, 16), (9, 15)):
            self.assertIsNone(rr.season_theme(self.at(m, d)), (m, d))
        for m, d in ((12, 29), (12, 31), (1, 1), (1, 15)):
            self.assertEqual(rr.season_theme(self.at(m, d)), "newyear", (m, d))
            self.assertEqual(rr.current_season(self.at(m, d)), ("newyear", True), (m, d))
            self.assertEqual(rr.season_choices(self.at(m, d)), ["halloween", "christmas", "newyear"], (m, d))
        self.assertEqual(rr.season_theme(self.at(12, 25)), "christmas")          # クリスマスは 12/25 までのまま
        self.assertEqual(rr.season_choices(self.at(1, 16)), [])
        self.assertEqual(rr.season_choices(self.at(12, 27)), [])
        for m, d in ((9, 20), (10, 20), (11, 20), (12, 20)):                  # 秋・冬に 🎍 は出ない
            self.assertNotIn("newyear", rr.season_choices(self.at(m, d)))

    def test_newyear_picker_offers_all_three(self):
        """お正月の期間は、ハロウィーンとクリスマスの見た目も選べる（2026-12-31 運営）。既定はお正月のまま"""
        real = datetime.datetime

        class Jan5(real):
            @classmethod
            def now(cls, tz=None):
                return real(2027, 1, 5, 12, 0, tzinfo=rr.JST)
        with mock.patch.object(rr.datetime, "datetime", Jan5):
            pages = [self.client.get(u).get_data(as_text=True) for u in ("/", "/room")]
        html = pages[0]
        self.assertIn('class="theme-newyear"', html)
        self.assertIn('data-theme="newyear" aria-checked="true"', html)
        for t in ("halloween", "christmas"):
            self.assertIn('data-theme="%s" aria-checked="false"' % t, html)
            self.assertIn('class="season-deco s-%s"' % t, html)
            self.assertIn('class="season-ribbon s-%s"' % t, html)
        for html in pages:                                                     # 描画前の反映は、どの画面でも同じ3つから
            self.assertIn('["halloween", "christmas", "newyear"]', html)
            self.assertIn("大学が公式に提供するサービスではありません", html)

    def test_new_academic_year_without_its_timetable(self):
        """4月になっても新しい年度の時間割が入っていないあいだ：いちばん新しい年度を「いま」として出し、そのことを一行で知らせる。
        「年度と学期を戻してください」（戻す先が無い）は出さない（2027-01-01）"""
        real = datetime.datetime
        newest = rr.get_available_years()[0]

        def at(y, m, d):
            class Fixed(real):
                @classmethod
                def now(cls, tz=None):
                    return real(y, m, d, 13, 40, tzinfo=rr.JST)
            return mock.patch.object(rr.datetime, "datetime", Fixed)
        with at(newest + 1, 4, 7):                                           # 新しい年度の 4/7（水）3限
            self.assertEqual((rr.get_current_year(), rr.effective_year(), rr.missing_year()), (newest + 1, newest, newest + 1))
            self.assertTrue(rr.is_current_view(None, "前期"))
            self.assertTrue(rr.is_current_view(newest, "前期"))
            self.assertFalse(rr.is_current_view(newest, "後期"))
            html = self.client.get("/").get_data(as_text=True)
            week = self.client.get("/room/S303").get_data(as_text=True)
            old = self.client.post("/", data={"year": str(newest), "term": "後期", "day": "水", "period": "3",
                                              "building": "all", "span": "1"}).get_data(as_text=True)
        gap = "（%d年度の時間割は入っていません）" % (newest + 1)
        self.assertIn("<strong>%d年度 前期</strong>の時間割で表示しています%s" % (newest, gap), html)
        self.assertNotIn("年度と学期を戻してください", html)
        self.assertIn('class="slot-chips"', html)                             # いま・次・明日の切り替えは出たまま
        self.assertIn("<strong>%d年度 前期</strong>の時間割です%s" % (newest, gap), week)
        self.assertIn("年度と学期を戻してください", old)                       # 自分でほかの学期を選んだときは、これまでどおり
        self.assertNotIn("時間割で表示しています（", old)
        for page in (html, week):
            self.assertIn("大学が公式に提供するサービスではありません", page)
        with at(newest + 1, 1, 12):                                           # 1〜3月は前の年度のうち。何も出さない
            self.assertEqual((rr.effective_year(), rr.missing_year()), (newest, None))
            html = self.client.get("/").get_data(as_text=True)
        self.assertNotIn("時間割は入っていません", html)

    def test_period_across_the_year_end(self):
        self.assertTrue(rr.in_period((12, 30), (12, 29), (1, 15)))
        self.assertTrue(rr.in_period((1, 15), (12, 29), (1, 15)))
        self.assertFalse(rr.in_period((1, 16), (12, 29), (1, 15)))
        self.assertFalse(rr.in_period((12, 28), (12, 29), (1, 15)))
        self.assertTrue(rr.in_period((10, 1), (9, 16), (11, 10)))              # ふつうの期間はそのまま
        self.assertFalse(rr.in_period((11, 11), (9, 16), (11, 10)))

    def test_newyear_words_change_at_midnight_on_new_years_day(self):
        """年内は「よいお年を！」、年が明けたら「明けましておめでとう！」。干支は 12月のうちから次の年のもの"""
        dec, jan = self.at(12, 30), self.at(1, 1)
        self.assertEqual(rr.newyear_words(dec), {"greet": "よいお年を！", "line": "来年も、空きコマはここで。"})
        self.assertEqual(rr.newyear_words(jan), {"greet": "明けましておめでとう！", "line": "今年も、空きコマはここで。"})
        self.assertEqual((rr.newyear_year(dec), rr.newyear_year(jan)), (2027, 2026))
        self.assertEqual(rr.eto_emoji(rr.newyear_year(dec)), "🐑")
        real = datetime.datetime

        class Dec30(real):
            @classmethod
            def now(cls, tz=None):
                return real(2026, 12, 30, 12, 0, tzinfo=rr.JST)
        with mock.patch.object(rr.datetime, "datetime", Dec30):
            html = self.client.get("/").get_data(as_text=True)
        self.assertIn('class="theme-newyear"', html)
        self.assertIn("よいお年を！ <b>来年も、空きコマはここで。</b>", html)
    def test_eto_follows_the_year(self):
        """お正月仕様のロゴの横は、その年の干支（2026 午・2027 未・2028 申）。年が変われば自動で替わる"""
        self.assertEqual([rr.eto_emoji(y) for y in (2020, 2026, 2027, 2028, 2032)], ["🐭", "🐴", "🐑", "🐵", "🐭"])
        with mock.patch.dict(os.environ, {"SEASON_THEME": "newyear"}):
            html = self.client.get("/").get_data(as_text=True)
        year = rr.newyear_year(datetime.datetime.now(rr.JST))                 # 12月のうちは次の年
        self.assertIn('<span class="logo-season s-newyear" aria-hidden="true">%s</span>' % rr.eto_emoji(year), html)

    def test_seasons_fall_back_only_inside_their_group(self):
        """「前の季節を選べるように残す」のは、もう始まったものだけ。先の季節（10月のお正月など）は出さない"""
        self.assertEqual(rr.season_group("newyear"), ["halloween", "christmas", "newyear"])
        with mock.patch.object(rr, "SEASON_READY", {"newyear"}):
            self.assertEqual(rr.current_season(self.at(10, 20)), (None, False))
            self.assertEqual(rr.season_choices(self.at(10, 20)), [])
        with mock.patch.object(rr, "SEASON_READY", {"newyear", "halloween"}):
            self.assertEqual(rr.current_season(self.at(11, 20)), ("halloween", False))
            self.assertEqual(rr.season_choices(self.at(11, 20)), ["halloween"])

    def test_newyear_look(self):
        """お正月の画面：帯・飾り・切り替えがあり、必須の表記とドア越しの確認はそのまま"""
        with mock.patch.dict(os.environ, {"SEASON_THEME": "newyear"}):
            pages = [self.client.get(u).get_data(as_text=True) for u in ("/", "/room")]
        html = pages[0]
        self.assertIn('class="theme-newyear"', html)
        self.assertIn('class="season-deco s-newyear"', html)
        self.assertIn('class="season-ribbon s-newyear"', html)
        words = rr.newyear_words(datetime.datetime.now(rr.JST))               # 年内は「よいお年を！」
        self.assertIn("%s <b>%s</b>" % (words["greet"], words["line"]), html)
        self.assertIn('data-newyear="%s"' % words["greet"], html)
        self.assertIn("ドア越しにチラッと確認を", html)
        self.assertIn('data-theme="newyear" aria-checked="true"', html)
        self.assertNotIn('class="season-deco s-christmas"', html)             # ほかの季節の飾りは持たない
        for page in pages:
            self.assertIn("大学が公式に提供するサービスではありません", page)
        root = Path(__file__).resolve().parents[1] / "static"
        js = (root / "app.js").read_text(encoding="utf-8")
        self.assertIn("picker.dataset.newyear", js)                           # 切り替えの言葉は画面から受け取る（日本語。2026-11-13 運営）
        self.assertNotIn("Happy New Year", js)
        css = (root / "app.css").read_text(encoding="utf-8")
        self.assertIn(".theme-newyear .season-ribbon.s-newyear", css)        # 帯が出る（通常の帯と入れ替わる）
        self.assertIn(".theme-newyear .icon-normal { display: none; }", css)
        # スマホの狭い幅でも、季節の絵文字はロゴと同じ行（次の行に落とさない。2026-11-13 運営）
        self.assertIn('body[class*="theme-"] .logo { font-size: min(2rem, calc((100vw - 34px) / 11.6)); }', css)
        self.assertIn('class="ny-haku"', html)                                # 上半分の金の切箔

    def test_switch_script_saves_the_choice(self):
        js = (Path(__file__).resolve().parents[1] / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn("localStorage.setItem('rr_theme', pref)", js)        # 季節をまたいでまとめて覚える
        self.assertIn("t === current ? 'on' : t", js)                      # いまの季節＝季節に合わせる、前の季節＝固定
        self.assertIn("aria-checked", js)


class RetentionImprovementTests(unittest.TestCase):
    """2026-11-09 定着の改善：ホーム画面のアイコン（A2）・校舎を覚える（A3）・結果の出し直しと計測（A4・A5）"""

    def setUp(self):
        self.client = rr.app.test_client()

    def test_parse_pref(self):
        self.assertEqual(rr.parse_pref("tower|2"), ("tower", 2))
        self.assertEqual(rr.parse_pref("main|9"), ("main", 1))          # 変なコマ数は1
        self.assertEqual(rr.parse_pref("<x>|2"), (None, 1))             # 知らない校舎は覚えていない扱い
        self.assertEqual(rr.parse_pref(None), (None, 1))

    def test_search_is_remembered_and_used_on_next_open(self):
        r = self.client.post("/", data={"day": "水", "period": "3", "building": "tower", "span": "2"})
        self.assertIn("rr_pref=tower|2", r.headers.get("Set-Cookie", ""))
        html = self.client.get("/").get_data(as_text=True)
        self.assertIn('value="tower"     selected', html)
        self.assertIn("2コマ続けて空き", html); self.assertIn('class="t-tower on"', html)
        self.assertIn('"remembered": true', html)

    def test_url_parameters_override_and_are_checked(self):
        html = self.client.get("/?building=main&span=1").get_data(as_text=True)
        self.assertIn('value="main"      selected', html)
        self.assertNotIn("前回の条件", html)                             # URL で選んだときは案内を出さない
        html = self.client.get("/?building=<script>&span=x").get_data(as_text=True)
        self.assertNotIn("<script>&", html)
        self.assertIn('"building": "all"', html)

    def test_plain_open_without_cookie_shows_all(self):
        html = rr.app.test_client().get("/").get_data(as_text=True)
        self.assertIn('"building": "all"', html)
        self.assertNotIn("前回の条件", html)

    def test_home_screen_icon_and_manifest(self):
        for url in ("/", "/room"):
            html = self.client.get(url).get_data(as_text=True)
            self.assertIn('rel="manifest"', html)
            self.assertIn('rel="apple-touch-icon"', html)
        m = self.client.get("/static/manifest.json")
        self.assertEqual(m.status_code, 200)
        data = m.get_json(force=True)
        self.assertEqual(data["display"], "standalone")
        self.assertIn("大学が公式に提供するサービスではありません", data["description"])
        for icon in data["icons"]:
            self.assertEqual(self.client.get(icon["src"]).status_code, 200)

    def test_scripts_refresh_and_measure(self):
        js = (Path(__file__).resolve().parents[1] / "static" / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("location.reload()", js)                       # POST の画面で再送信の確認を出さない
        for name in ("results_view", "room_open", "stale_refresh", "visibilitychange"):
            self.assertIn(name, js)


class TrialImprovementTests(unittest.TestCase):
    """2026-11-11 テスト運用中の改善（B1〜B8）"""

    def setUp(self):
        self.client = rr.app.test_client()

    def test_rooms_are_ordered_by_floor(self):
        names = ["S1201", "S706建築スライド室", "S201", "まち製図室1～5", "S101", "1511電気実験室", "152"]
        self.assertEqual(sorted(names, key=rr.room_order_key),
                         ["S101", "152", "S201", "S706建築スライド室", "S1201", "1511電気実験室", "まち製図室1～5"])

    def test_slot_chips_tabs_and_notes(self):
        html = self.client.get("/").get_data(as_text=True)
        for needle in ('class="slot-chips"', 'class="bldg-tabs"', "時間割上の空きです", "時間割から空き教室をすぐ検索",
                       'id="form-fold"', 'id="a2hs"', 'id="alt-rooms"', "qr-app.png"):
            self.assertIn(needle, html)
        self.assertNotIn("リアルタイム", html)
        self.assertIn("大学が公式に提供するサービスではありません", html)

    def test_day_and_period_in_url_are_checked(self):
        html = self.client.get("/?day=木&period=3&building=tower").get_data(as_text=True)
        self.assertIn("木曜3限", html)
        html = self.client.get("/?day=<b>&period=99").get_data(as_text=True)
        self.assertNotIn("<b>&", html)
        self.assertEqual(self.client.get("/?day=木&period=x").status_code, 200)

    def test_empty_result_gives_a_hint_and_a_way_out(self):
        """0室のとき：理由を決めつけない一行と、校舎をしぼっているときだけ「すべての校舎で見る」（2026-12-29）"""
        hint = "休みの期間や行事の日は、教室が使えないことがあります。"

        def text(html):                                                       # タグを外した文（一行は折り返しのためにまとまりで区切ってある）
            return re.sub(r"<[^>]+>", "", html)
        with _fixed_now(12, 16):                                              # 2026-12-16 は水曜の12:00（いまは水曜2限）
            # 6限から3コマ続けては取れないので、時間割がどうであっても0室になる
            html = self.client.get("/?day=火&period=6&building=tower&span=3").get_data(as_text=True)
            self.assertIn("条件に合う空き教室はありませんでした。", html)
            self.assertIn(hint, text(html))
            m = re.search(r'<a class="empty-all" href="([^"]+)">すべての校舎で見る</a>', html)
            self.assertIsNotNone(m)
            href = html_lib.unescape(m.group(1))
            query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(href).query))
            self.assertEqual(query, {"day": "火", "period": "6", "building": "all", "span": "3"})   # 校舎だけ外す
            after = self.client.get(href).get_data(as_text=True)
            self.assertIn("火曜6限", after)
            self.assertIn(hint, text(after))
            self.assertNotIn('class="empty-all"', after)                       # すべての校舎を見ているときはリンクを出さない
            found = self.client.get("/?day=土&period=6&building=tower").get_data(as_text=True)
            self.assertNotIn(hint, text(found))                                # 教室が出ているときは出さない
            self.assertNotIn('class="empty-hint"', found)
            self.assertNotIn('class="empty-all"', found)
        for bad in ("予約", "確保", "閉まって"):                                # 理由を決めつけない・「予約」と書かない
            self.assertNotIn(bad, hint)


class EndedPageTest(unittest.TestCase):
    """終了の案内（SERVICE_ENDED）。ふだんは出ず、入れたときだけ検索の画面が1枚に替わる"""

    NOTICE = "大学が公式に提供するサービスではありません"

    def test_off_by_default(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SERVICE_ENDED", None)
            body = rr.app.test_client().get("/").get_data(as_text=True)
        self.assertNotIn("テスト運用は終了しました", body)

    def test_on_replaces_search_pages_and_keeps_notice(self):
        with mock.patch.dict(os.environ, {"SERVICE_ENDED": "1"}):
            c = rr.app.test_client()
            for path in ("/", "/room", "/room/141"):
                r = c.get(path)
                body = r.get_data(as_text=True)
                self.assertEqual(r.status_code, 200, path)
                self.assertIn("テスト運用は終了しました", body, path)
                self.assertIn(self.NOTICE, body, path)
                self.assertNotIn("予約", body, path)
            self.assertEqual(c.get("/healthz").status_code, 200)
