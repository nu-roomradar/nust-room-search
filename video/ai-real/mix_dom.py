"""リール38 v3（ドミノ）の音（12.0秒。自作）。鉄の玉が転がる音 → 札が当たる音（大きい札ほど低く大きい。当たるコマは events.json の計算結果）→ 最後の札が倒れる「どん」→ 静かな和音。
  python3 mix_dom.py → dom.wav（-22 LUFS）"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, os.path.join(HERE, "..", "reels-1118"))
from music import *
E = json.load(open("events.json")); F = 1 / 24; m = Mix(12.0)
def hit(f, d):                          # 木の札の「こつん」：基音＋不協和な倍音＋はじめの短い雑音
    t = np.arange(int(d * 3 * SR)) / SR; s = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / (d / r ** .7)) for r, a in ((1, 1), (2.76, .5), (5.4, .22)))
    n = onepole(noise(d * 3), .5)[:len(t)] * np.exp(-t / .006); return s + n * .8
n = int(E["st"][0] * F * SR); x = onepole(noise(n / SR), .06); m.add(x * np.linspace(.3, 1, n) * (1 + .4 * np.sin(np.arange(n) / SR * 2 * np.pi * 14)), 0, .5, -.3)      # 転がる
for i, f in enumerate(E["st"]): m.add(hit(1500 * .74 ** i, .035 * 1.22 ** i), f * F, .12 + .035 * i, -.3 + .06 * i)
e = E["end"] * F; m.add(thud(), e, 1.0); m.add(kick(), e, 1.1); m.add(onepole(noise(.7), .05) * np.exp(-np.arange(int(.7 * SR)) / SR / .18), e, 1.2)      # 最後の札
for t, ch in ((1.1, ("A2", "E3", "A3")), (3.0, ("F2", "C3", "A3")), (4.8, ("C3", "G3", "C4")), (6.4, ("G2", "D3", "B3")), (7.9, ("A2", "E3", "C4")), (9.0, ("E2", "B2", "G#3"))):
    for k in ch: m.add(soft(note(k), 2.0, 1.3), t, .12)
m.add(strings(("A2", "E3", "A3"), e - 5.0, att=3.5, rel=.15, cutoff=1400), 5.0, .13)
for k in ("A2", "E3", "A3", "C#4", "E4", "A4"): m.add(soft(note(k), 1.6, 1.3), e + .02, .14)
m.add(bell(note("A5")), e + .3, .05)
if __name__ == "__main__": master(m, "dom", fade_out=.6)
