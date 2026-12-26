"""リール38 の素材：運営者が 2026-10 に Gemini で作った実写ふうの映像（../cm-ai/src）から、使う所だけを 30コマ/秒の JPEG に切り出す。
  python3 extract.py     → clips/<名前>/0001.jpg …（.gitignore 済み）
c4 は右のノートPCのロゴを枠の外に出し、c3 はふたのロゴが映らない区間を使う（../cm-ai/extract_clips.py と同じ考え方）。色は金色を抜いて自然に寄せる。"""
import os, shutil, subprocess
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, "..", "cm-ai", "src"); OUT = os.path.join(HERE, "clips")
C = {"A": ("c1", 2.3, 4.0, None), "B": ("c0", 4.3, 3.5, None), "C": ("c2", 0.9, 4.0, None), "D": ("c4", 4.3, 3.6, "540:960:30:160"), "E": ("c3", 3.0, 3.6, "593:1054:63:112"), "F": ("c2", 4.8, 3.2, None)}
def go(k):
    s, ss, d, crop = C[k]; o = os.path.join(OUT, k); shutil.rmtree(o, ignore_errors=True); os.makedirs(o); ph = ord(k) * 1.3
    vf = ",".join(filter(None, [f"crop={crop}" if crop else None, "scale=1124:1998:flags=lanczos", f"crop=1080:1920:x='22+7*sin(2*PI*t*0.6+{ph})+2*sin(2*PI*t*1.9+{ph})':y='39+6*sin(2*PI*t*0.47+{ph})'",
        "colorbalance=rs=-.07:bs=.05:rm=-.06:bm=.05:rh=-.05:bh=.03", "eq=saturation=0.86:contrast=1.03", "unsharp=5:5:0.35:5:5:0", "noise=alls=6:allf=t+u", "fps=30"]))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-t", str(d), "-i", f"{SRC}/{s}.mp4", "-vf", vf, "-q:v", "3", f"{o}/%04d.jpg"], check=True); return k, len(os.listdir(o))
if __name__ == "__main__":
    with ThreadPoolExecutor(3) as ex: print(dict(ex.map(go, C)))
