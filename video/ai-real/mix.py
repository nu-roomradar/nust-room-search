"""リール38 の音（15.0秒）。低い弦と短いピアノ風の音だけの、静かな曲（自作）。4.25〜6.0秒は曲を引いて、映像に付いていた笑い声（AI がつくった音）を聞かせる。
  python3 mix.py   → mix.wav（-22 LUFS。.gitignore 済みの wav）"""
import os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, os.path.join(HERE, "..", "reels-1118"))
from music import *
def clip(n, ss, d):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ss), "-t", str(d), "-i", f"../cm-ai/src/{n}.mp4", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(r, np.float32).astype(float); f = int(.04 * SR); x = x.copy(); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f); return x / max(1e-6, np.abs(x).max())
m = Mix(15.0)
for n, ss, t, d, g in (("c1", 2.3, 0, 1.75, .10), ("c0", 4.3, 1.75, 1.25, .16), ("c2", 1.15, 3.0, 1.25, .16), ("c4", 4.3, 4.25, 1.95, .85)): m.add(clip(n, ss, d), t, g)
for t, ch in ((0, ("A2", "E3", "C4", "E4")), (1.75, ("F2", "C3", "A3", "E4")), (3.0, ("D2", "A2", "F3", "C4"))):                      # 切りかわりごとに和音
    for n in ch: m.add(soft(note(n), 1.9, 1.0), t, .13)
    m.add(kick(), t, .7); m.add(tick(1200), t, .1)
m.add(kick(), 4.25, .7)
for n in ("A1", "A2", "E3", "B3", "C4"): m.add(soft(note(n), 2.4, 1.4), 6.0, .17)                                                   # ぜんぶ、AI
m.add(thud(), 6.0, .55); m.add(strings(("A2", "E3", "C4"), 2.0, att=.3, rel=.7, cutoff=1200), 6.0, .13)
for k in range(22): m.add(tick(2300 + 160 * (k % 4)), 8.1 + k * .056, .06, (-.2, .2)[k % 2])                                         # 文章を打つ
m.add(mallet(note("E5"), .4), 9.48, .2)                                                                                              # 送信
x = noise(.85); y = onepole(x, .25); m.add(y * np.linspace(1, 0, len(y)) ** 1.5 * np.minimum(np.arange(len(y)) / (.05 * SR), 1), 9.75, .3)   # ノイズ → 映像
for k, n in enumerate(("A3", "C4", "E4", "G4", "B4", "C5")): m.add(pluck(note(n), .9, .7), 9.85 + k * .12, .16, -.3 + .12 * k)
for n in ("F2", "C3", "A3", "C4", "G4"): m.add(soft(note(n), 1.8, 1.2), 10.55, .13)
for n in ("C2", "G2", "E3", "B3", "D4", "G4"): m.add(soft(note(n), 2.2, 1.4), 11.75, .15)                                            # すごいぞ
m.add(kick(), 11.75, .8); m.add(bell(note("G5")), 11.8, .07)
for n in ("F2", "C3", "A3", "E4"): m.add(soft(note(n), 1.6, 1.1), 13.25, .14)
for n in ("C3", "G3", "C4", "E4"): m.add(soft(note(n), 1.6, 1.2), 14.05, .13)
m.add(strings(("C3", "G3", "E4"), 3.4, att=.8, rel=.9, cutoff=1500), 11.6, .12)
if __name__ == "__main__":
    e = clip("c4", 4.3, 1.95); w = SR // 5; print("笑い声の大きさ(0.2秒ごと)", [round(float(np.sqrt(np.mean(e[i:i + w] ** 2))), 2) for i in range(0, len(e) - w, w)])
    master(m, "mix", fade_out=.7)
