"""切り絵のリールの書き出し。4つに分けて同時に撮る（1080×1920・30コマ/秒）。ページは window.READY・window.DURATION・renderAt(t) を持つこと。
  python3 render.py フォルダ/ページ.html[?d=1] --sheet 0,0.6,1.3 出力.png
  python3 render.py フォルダ/ページ.html[?d=1] 出力.mp4 [音.wav]"""
import os, shutil, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..", "scripts")); FPS = 30
def shoot(a):
    page, job = a
    from _browser import find_chrome
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=find_chrome(), args=["--allow-file-access-from-files"]); pg = b.new_page(viewport={"width": 1080, "height": 1920}); err = []
        pg.on("pageerror", lambda e: err.append(str(e))); pg.goto("file://" + os.path.join(HERE, page)); pg.evaluate("window.READY.then(() => 1)"); d = pg.evaluate("window.DURATION")
        for t, path in job:
            pg.evaluate("t => renderAt(t)", t); pg.screenshot(path=path, type="jpeg", quality=97)
        b.close()
    return err, d
def run(page, jobs):
    n = 4; parts = [jobs[i * len(jobs) // n:(i + 1) * len(jobs) // n] for i in range(n)]
    with ProcessPoolExecutor(n) as ex:
        for e, _ in ex.map(shoot, [(page, q) for q in parts if q]):
            if e: print("JS エラー:", e[:2])
if __name__ == "__main__":
    page = sys.argv[1]; FR = tempfile.mkdtemp(prefix="fr", dir=os.environ.get("TMPDIR"))
    try:
        if sys.argv[2] == "--sheet":
            from PIL import Image
            ts = [float(x) for x in sys.argv[3].split(",")]; js = [(t, os.path.join(FR, f"s{i}.jpg")) for i, t in enumerate(ts)]; run(page, js)
            W, H, C = 324, 576, 8; R = -(-len(ts) // C); S = Image.new("RGB", (min(C, len(ts)) * (W + 8), R * (H + 8)), "white")
            for i, (_, f) in enumerate(js): S.paste(Image.open(f).resize((W, H), Image.LANCZOS), ((i % C) * (W + 8), (i // C) * (H + 8)))
            S.save(sys.argv[4])
        else:
            dur = shoot((page, []))[1]; N = round(dur * FPS); run(page, [(i / FPS, os.path.join(FR, f"f{i:04d}.jpg")) for i in range(N)]); assert len(os.listdir(FR)) == N
            au = len(sys.argv) > 3
            cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", os.path.join(FR, "f%04d.jpg")] + (["-i", sys.argv[3]] if au else [])
            cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-vf", "scale=out_range=tv:out_color_matrix=bt709", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-crf", "21", "-preset", "medium"] + (["-af", "alimiter=limit=0.89:level=false", "-c:a", "aac", "-b:a", "128k", "-ac", "2", "-t", str(dur)] if au else []) + ["-movflags", "+faststart", sys.argv[2]]
            subprocess.run(cmd, check=True); print("書き出し", sys.argv[2], N, "コマ")
    finally: shutil.rmtree(FR)
