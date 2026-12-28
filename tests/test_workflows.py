"""
GitHub Actions のサプライチェーン対策が崩れていないか（2026-10-22 点検）。

- Action は乗っ取られたタグの付け替えに備えて、コミット SHA で固定する
- Secrets や書き込み権限を持つワークフローの pip は、版とハッシュで固定したファイルから入れる
- push しないジョブは、checkout のトークンをディスクに残さない

見張りの定時（2026-12-29）も、ここで確かめる。
実行: python -m unittest discover -s tests -v
"""
import re
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = sorted((ROOT / ".github/workflows").glob("*.yml"))
LOCKS = ROOT / ".github/requirements"


def steps(doc):
    for job in doc["jobs"].values():
        yield from job.get("steps", [])


class WorkflowSupplyChainTests(unittest.TestCase):
    def test_actions_are_pinned_to_a_commit_sha(self):
        for wf in WORKFLOWS:
            for step in steps(yaml.safe_load(wf.read_text(encoding="utf-8"))):
                if "uses" in step:
                    self.assertRegex(step["uses"], r"^[\w.-]+/[\w.-]+@[0-9a-f]{40}$", f"{wf.name}: {step['uses']}")

    def test_sensitive_workflows_install_only_hash_locked_packages(self):
        for wf in WORKFLOWS:
            text = wf.read_text(encoding="utf-8")
            if "secrets." not in text and "contents: write" not in text:
                continue                    # ci.yml など、Secrets も書き込み権限も無いもの
            for step in steps(yaml.safe_load(text)):
                for line in str(step.get("run", "")).splitlines():
                    if not re.search(r"\bpip install\b", line):
                        continue
                    m = re.search(r"--require-hashes --only-binary :all: -r (\.github/requirements/[\w-]+\.txt)$", line.strip())
                    self.assertIsNotNone(m, f"{wf.name}: {line.strip()}")
                    self.assertTrue((ROOT / m.group(1)).exists(), m.group(1))

    def test_every_lock_entry_has_a_version_and_hashes(self):
        for lock in LOCKS.glob("*.txt"):
            self.assertTrue(lock.with_suffix(".in").exists(), lock.name)
            entries = re.findall(r"^([A-Za-z0-9_.-]+)==(\S+) \\\n((?:    --hash=sha256:[0-9a-f]{64}(?: \\)?\n)+)",
                                 lock.read_text(encoding="utf-8"), flags=re.M)
            self.assertTrue(entries, lock.name)
            names = {n.lower().replace("_", "-") for n, _, _ in entries}
            for want in lock.with_suffix(".in").read_text(encoding="utf-8").split():
                self.assertIn(want.lower(), names, f"{lock.name} に {want} が無い")

    def test_jobs_that_do_not_push_drop_the_checkout_token(self):
        for wf in WORKFLOWS:
            text = wf.read_text(encoding="utf-8")
            if "git push" in text:
                continue
            for step in steps(yaml.safe_load(text)):
                if str(step.get("uses", "")).startswith("actions/checkout@"):
                    self.assertIs(step.get("with", {}).get("persist-credentials"), False, wf.name)


class WatchScheduleTests(unittest.TestCase):
    """止まっても気づけるようにするための定時（2026-12-29）。
    ヘルスチェックは毎日1回、トークンの延長は毎月1日と15日。ちょうどの時刻（:00・:30）は混むので外す"""

    def cron(self, name):
        doc = yaml.safe_load((ROOT / ".github/workflows" / name).read_text(encoding="utf-8"))
        (entry,) = doc[True]["schedule"]                 # PyYAML は on: を True と読む。定時は1つだけ
        return entry["cron"].split()

    def test_healthcheck_runs_once_every_day(self):
        minute, hour, dom, month, dow = self.cron("ops-healthcheck.yml")
        self.assertEqual((dom, month, dow), ("*", "*", "*"))
        self.assertTrue(hour.isdigit() and minute.isdigit(), (minute, hour))     # 1日1回
        self.assertNotIn(int(minute), (0, 30))

    def test_healthcheck_is_set_after_the_evening_posts_become_overdue(self):
        """18:00 の予約投稿が2時間たっても出ていないことを、その日の回で見られる時刻にしてある"""
        sys.path.insert(0, str(ROOT / "scripts"))
        import ops_healthcheck as hc
        minute, hour, *_ = self.cron("ops-healthcheck.yml")
        jst_minutes = ((int(hour) + 9) % 24) * 60 + int(minute)
        self.assertGreaterEqual(jst_minutes, 18 * 60 + hc.QUEUE_OVERDUE.total_seconds() / 60)

    def test_token_refresh_runs_on_the_1st_and_the_15th(self):
        minute, hour, dom, month, dow = self.cron("ig-token-refresh.yml")
        self.assertEqual((dom, month, dow), ("1,15", "*", "*"))
        self.assertTrue(hour.isdigit() and minute.isdigit(), (minute, hour))
        self.assertNotIn(int(minute), (0, 30))

    def test_healthcheck_can_read_what_it_checks(self):
        """予約投稿の一覧は checkout から、延長の記録は Actions の API から読む。Issue を書く権限も要る"""
        doc = yaml.safe_load((ROOT / ".github/workflows/ops-healthcheck.yml").read_text(encoding="utf-8"))
        self.assertEqual(doc["permissions"], {"contents": "read", "actions": "read", "issues": "write"})
        self.assertTrue(any(str(s.get("uses", "")).startswith("actions/checkout@") for s in steps(doc)))


if __name__ == "__main__":
    unittest.main()
