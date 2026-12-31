"""予約投稿（scripts/post_scheduled.py と data/instagram_queue.json）の検査"""
import datetime, json, os, sys, tempfile, unittest
from unittest import mock
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import post_scheduled as ps

JST = ps.JST


def q(*posts):
    return {"posts": [dict({"post_type": "reel", "video_url": "https://x/v.mp4", "image_url": "https://x/c.jpg",
                            "caption_file": "assets/instagram/cm/reel11-xmas-v10-caption.txt", "status": "pending"}, **p) for p in posts]}


class PickTests(unittest.TestCase):
    def test_picks_earliest_due_only(self):
        d = q({"id": "b", "at": "2026-12-01T15:40:00+09:00"}, {"id": "a", "at": "2026-12-01T15:30:00+09:00"}, {"id": "c", "at": "2026-12-02T15:40:00+09:00"})
        item, stale = ps.pick(d, datetime.datetime(2026, 12, 1, 15, 45, tzinfo=JST))
        self.assertEqual(item["id"], "a"); self.assertEqual(stale, [])

    def test_nothing_before_time(self):
        d = q({"id": "a", "at": "2026-12-01T15:40:00+09:00"})
        self.assertIsNone(ps.pick(d, datetime.datetime(2026, 12, 1, 15, 39, tzinfo=JST))[0])

    def test_old_items_become_stale_not_posted(self):
        d = q({"id": "a", "at": "2026-12-01T08:00:00+09:00"})
        item, stale = ps.pick(d, datetime.datetime(2026, 12, 1, 15, 0, tzinfo=JST))
        self.assertIsNone(item); self.assertEqual(d["posts"][0]["status"], "stale")

    def test_non_pending_are_ignored(self):
        for st in ("posting", "posted", "failed", "canceled", "stale"):
            d = q({"id": "a", "at": "2026-12-01T15:40:00+09:00", "status": st})
            self.assertIsNone(ps.pick(d, datetime.datetime(2026, 12, 1, 15, 45, tzinfo=JST))[0], st)


class RunTests(unittest.TestCase):
    def run_with(self, out, code=0):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "q.json"); ps.save(p, q({"id": "a", "at": "2026-12-01T15:40:00+09:00"}))
            with mock.patch.object(ps, "post", return_value=(code, out)), mock.patch.object(ps, "commit") as c:
                rc = ps.main(["--queue", p, "--now", "2026-12-01T15:42:00+09:00"])
            return rc, json.load(open(p, encoding="utf-8"))["posts"][0], c

    def test_marks_posting_before_and_posted_after(self):
        rc, item, c = self.run_with("投稿完了！ メディアID: 123")
        self.assertEqual((rc, item["status"], item["media_id"]), (0, "posted", "123"))
        self.assertIn("出しはじめる", c.call_args_list[0].args[1])          # 出す前に一度コミットしている

    def test_failure_is_recorded_and_not_retried(self):
        rc, item, _ = self.run_with("[ERROR] code=190", code=1)
        self.assertEqual((rc, item["status"]), (1, "failed"))


class QueueFileTests(unittest.TestCase):
    def test_queue_is_valid_and_points_to_existing_captions(self):
        data = ps.load(os.path.join(ROOT, "data", "instagram_queue.json"))
        for item in data["posts"]:
            datetime.datetime.fromisoformat(item["at"])
            self.assertIn(item["status"], {"pending", "posting", "posted", "failed", "stale", "canceled"})
            if item.get("caption_file"):
                path = os.path.join(ROOT, item["caption_file"])
                self.assertTrue(os.path.exists(path), path)
                text = open(path, encoding="utf-8").read()
                self.assertNotRegex(text, "予約|確保|船橋", item["id"])        # ルール3・周知物に船橋を出さない
                # 例外はこの1件だけ：2026-12-31 運営者「キャプションの注意書きも無し」「ALLOK」（注意書きは2〜6枚目の画像に入れてある）。増やすときは運営者の指示がいる
                if item["id"] != "year2026-carousel":
                    self.assertIn("大学が公式に提供するサービスではありません", text, item["id"])
            for k in ("image_url", "video_url"):
                if item.get(k):
                    self.assertTrue(item[k].startswith("https://"), item[k])


if __name__ == "__main__":
    unittest.main()
