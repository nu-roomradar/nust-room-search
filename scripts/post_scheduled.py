"""予約しておいた Instagram の投稿を、時刻が来たら出す（.github/workflows/instagram-scheduled.yml から 10 分ごとに呼ぶ）。
2026-11-29 運営「OK を出しておけば、予約の時間にチャットを開かなくても勝手に投稿されるようにしたい」。

予約の一覧は data/instagram_queue.json。運営者が動画・表紙・キャプション・日時の一式にまとめて「ALLOK」を出したものだけを、
作業のときに Claude が書き足して main に入れる（一覧に入っていること＝ALLOK 済み、という決まり。docs は instagram-post の手順書 手順F）。

  python scripts/post_scheduled.py [--queue data/instagram_queue.json] [--now 2026-12-01T15:41:00+09:00] [--dry-run]

・時刻（at）を過ぎた "pending" のうち、いちばん早い1件だけを出す（1回の実行で1件）。
・出す前に "posting" と書いてコミット・push する（途中で止まっても、次の実行で二重に出さないため）。
・時刻から 6 時間以上たったものは出さず "stale" にする（何かで止まっていた投稿が、夜中や翌日に急に出ないように）。
・投稿そのものは scripts/post_to_instagram.py に任せる（#日大生プロジェクト を自動で付ける仕組みをそのまま使う）。
・結果は "posted"（メディアID つき）か "failed"（理由つき）。failed は自動でやり直さない。"""
import argparse, datetime, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JST = datetime.timezone(datetime.timedelta(hours=9))
STALE = datetime.timedelta(hours=6)
REQUIRED = {"id", "at", "post_type", "image_url", "status"}


def load(path):
    with open(path, encoding="utf-8") as f:
        q = json.load(f)
    for item in q["posts"]:
        missing = REQUIRED - item.keys()
        if missing:
            raise ValueError(f"{item.get('id')}: 足りない項目 {sorted(missing)}")
        if item["post_type"] == "reel" and not item.get("video_url"):
            raise ValueError(f"{item['id']}: リールなのに video_url が無い")
        if item["post_type"] != "story" and not item.get("caption_file"):
            raise ValueError(f"{item['id']}: caption_file が無い")
    return q


def save(path, q):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(q, f, ensure_ascii=False, indent=2)
        f.write("\n")


def pick(q, now):
    """出すもの（1件か None）と、古くなって "stale" にしたものの一覧を返す"""
    stale, due = [], []
    for item in q["posts"]:
        if item["status"] != "pending":
            continue
        at = datetime.datetime.fromisoformat(item["at"])
        if at > now:
            continue
        if now - at > STALE:
            item["status"] = "stale"; item["note"] = f"{now.isoformat(timespec='minutes')} の時点で時刻から6時間以上たっていたので出さなかった"
            stale.append(item)
        else:
            due.append((at, item))
    due.sort(key=lambda x: x[0])
    return (due[0][1] if due else None), stale


def commit(path, msg, dry):
    if dry:
        print(f"[dry-run] commit: {msg}"); return
    subprocess.run(["git", "add", path], check=True, cwd=ROOT)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode == 0:
        return
    subprocess.run(["git", "commit", "-m", msg], check=True, cwd=ROOT)
    for _ in range(3):                                   # ほかの自動のコミットとぶつかったら取り込んでから
        if subprocess.run(["git", "push"], cwd=ROOT).returncode == 0:
            return
        subprocess.run(["git", "pull", "--rebase"], check=True, cwd=ROOT)
    raise RuntimeError("git push に失敗した")


def post(item, dry):
    cmd = [sys.executable, os.path.join(ROOT, "scripts", "post_to_instagram.py")]
    if item["post_type"] == "story":
        cmd += ["--image-url", item["image_url"], "--story"]
    else:
        with open(os.path.join(ROOT, item["caption_file"]), encoding="utf-8") as f:
            caption = f.read().strip()
        if item["post_type"] == "reel":
            cmd += ["--video-url", item["video_url"], "--image-url", item["image_url"], "--caption", caption]
        elif item["post_type"] == "carousel":
            cmd += ["--carousel-urls", item["image_url"], "--caption", caption]
        else:
            cmd += ["--image-url", item["image_url"], "--caption", caption]
    if dry:
        print("[dry-run]", item["id"], cmd[2:4]); return 0, "投稿完了！ メディアID: DRYRUN"
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    out = r.stdout + r.stderr
    print(out)
    return r.returncode, out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--queue", default=os.path.join(ROOT, "data", "instagram_queue.json"))
    ap.add_argument("--now"); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    now = datetime.datetime.fromisoformat(a.now) if a.now else datetime.datetime.now(JST)
    q = load(a.queue)
    item, stale = pick(q, now)
    if stale:
        save(a.queue, q); commit(a.queue, "Instagram の予約：時刻から6時間以上たったものを出さずに止めた", a.dry_run)
        for s in stale: print(f"[WARN] {s['id']} は古くなったので出さない（stale）")
    if not item:
        print(f"[INFO] {now.isoformat(timespec='minutes')} の時点で、出す予約はない"); return 0
    item["status"] = "posting"; item["started_at"] = now.isoformat(timespec="minutes")
    save(a.queue, q); commit(a.queue, f"Instagram の予約：{item['id']} を出しはじめる", a.dry_run)
    code, out = post(item, a.dry_run)
    m = re.search(r"投稿完了！ メディアID: (\S+)", out)
    if code == 0 and m:
        item["status"] = "posted"; item["media_id"] = m.group(1)
        item["posted_at"] = datetime.datetime.now(JST).isoformat(timespec="minutes")
    else:
        item["status"] = "failed"; item["note"] = (out.strip().splitlines() or ["(出力なし)"])[-1][:300]
    save(a.queue, q); commit(a.queue, f"Instagram の予約：{item['id']} は {item['status']}", a.dry_run)
    return 0 if item["status"] == "posted" else 1


if __name__ == "__main__":
    sys.exit(main())
