import math
"""リール3本の音（numpy で合成。既存の曲は使わない）。場面の時刻は各 HTML のタイムラインと同じ。
  python3 music.py r1   → r1.wav（TARGET_LUFS＝-22 LUFS にそろえる。2026-11-24 までは -14、11-25 に -17 → -20 → -22）
音程は倍音の足し算で作るので、ずれない（Karplus-Strong は使わない。make-video の手順書 6）。"""
import re, subprocess, sys, wave
import numpy as np

SR = 44100
TARGET_LUFS = -22.0                     # 音の大きさのめあて。2026-11-24 運営「若干音が大きい」で -14 → -17、11-25「まだ結構大きい」で -20、同日「もうちょいだけ下げて」で -22
rng = np.random.default_rng(7)          # 毎回同じ音になるよう、雑音の種を固定


def note(n):                             # 'A4' などを Hz に
    names = {'C': -9, 'D': -7, 'E': -5, 'F': -4, 'G': -2, 'A': 0, 'B': 2}
    m = re.match(r'([A-G])(#|b)?(\d)', n)
    k = names[m[1]] + (1 if m[2] == '#' else -1 if m[2] == 'b' else 0) + (int(m[3]) - 4) * 12
    return 440.0 * 2 ** (k / 12)


class Mix:
    def __init__(self, dur):
        self.n = int(dur * SR); self.L = np.zeros(self.n); self.R = np.zeros(self.n)

    def add(self, sig, t0, gain=1.0, pan=0.0):
        i = int(t0 * SR)
        if i >= self.n: return
        sig = sig[: self.n - i]
        self.L[i:i + len(sig)] += sig * gain * (1 - max(pan, 0))
        self.R[i:i + len(sig)] += sig * gain * (1 + min(pan, 0))


def env(n, a=0.004, d=0.4):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1) * np.exp(-t / d)


def pluck(f, dur=0.6, bright=1.0):
    t = np.arange(int(dur * SR)) / SR
    s = sum((0.6 ** k) * bright ** k * np.sin(2 * np.pi * f * (k + 1) * t) * np.exp(-t * (3 + 2.5 * k)) for k in range(6))
    return s * np.minimum(t / 0.003, 1)


def pad(fs, dur):
    t = np.arange(int(dur * SR)) / SR
    s = sum(np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) for f in fs) / len(fs)
    return s * np.minimum(t / 0.15, 1) * np.minimum((dur - t) / 0.3, 1).clip(0, 1)


def kick():
    t = np.arange(int(0.3 * SR)) / SR
    f = 45 + 80 * np.exp(-t / 0.04)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.12)


def noise(dur):
    return rng.standard_normal(int(dur * SR))


def onepole(x, a):                        # 簡単な低域通過（a が小さいほどこもる）
    y = np.zeros_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc += a * (v - acc); y[i] = acc
    return y


def hat():
    x = noise(0.05); x = x - onepole(x, 0.3)
    return x * np.exp(-np.arange(len(x)) / SR / 0.012)


def clap():
    x = noise(0.14); x = onepole(x, 0.5) - onepole(x, 0.08)
    e = np.exp(-np.arange(len(x)) / SR / 0.05)
    return x * e * 1.6


def thud():                               # 「授業中」のはんこ
    t = np.arange(int(0.35 * SR)) / SR
    body = np.sin(2 * np.pi * (60 + 90 * np.exp(-t / 0.03)) * t) * np.exp(-t / 0.09)
    click = onepole(noise(0.35), 0.4) * np.exp(-t / 0.012)
    return body * 1.1 + click * 0.5


def whoosh(dur=0.35):
    x = noise(dur); n = len(x); out = np.zeros(n); acc = 0.0
    for i in range(n):
        a = 0.02 + 0.25 * (i / n); acc += a * (x[i] - acc); out[i] = acc
    return out * np.sin(np.pi * np.arange(n) / n) * 1.4


def tick(f=1900):
    t = np.arange(int(0.05 * SR)) / SR
    return np.sin(2 * np.pi * f * t) * np.exp(-t / 0.008)


def bell(f=1318.5):
    t = np.arange(int(1.6 * SR)) / SR
    parts = [(1, 1), (2.76, .5), (5.4, .25), (8.9, .12)]
    return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * (1.6 + r)) for r, a in parts) * np.minimum(t / 0.002, 1)


def pop(f=880):
    t = np.arange(int(0.12 * SR)) / SR
    return np.sin(2 * np.pi * (f * (1 + 0.6 * np.exp(-t / 0.02))) * t) * np.exp(-t / 0.04)


CHORDS = {  # D の明るい進行（I–V–vi–IV）
    'D': ['D3', 'F#3', 'A3', 'D4'], 'A': ['A2', 'E3', 'A3', 'C#4'], 'Bm': ['B2', 'F#3', 'B3', 'D4'], 'G': ['G2', 'D3', 'G3', 'B3'],
}
PROG = ['D', 'A', 'Bm', 'G']


def groove(m, t0, t1, beat=0.5, drums=True, arp=True, start_bar=0):
    """t0〜t1 にリズムと和音の分散。1小節＝2拍（1秒）で和音が変わる"""
    k = 0; t = t0
    while t < t1 - 1e-6:
        ch = CHORDS[PROG[(start_bar + k // 2) % 4]]
        if drums:
            if k % 2 == 0: m.add(kick(), t, 0.9)
            else: m.add(clap(), t, 0.35, 0.1)
            m.add(hat(), t + beat / 2, 0.18, -0.3)
        if k % 2 == 0: m.add(pluck(note(ch[0]) / 2, 0.9, 0.6), t, 0.55)          # ベース
        if arp:
            for j, n in enumerate([ch[1], ch[2], ch[3], ch[2]]):
                m.add(pluck(note(n) * 2, 0.45), t + j * beat / 4, 0.16, (-0.4, 0.4)[j % 2])
        k += 1; t += beat


def master(m, name, fade_out):
    n = m.n; fo = int(fade_out * SR)
    g = np.ones(n)
    if fo: g[-fo:] = np.linspace(1, 0, fo)          # fade_out=0：くり返す曲（終わりを小さくしない）
    st = np.stack([m.L * g, m.R * g], 1)
    st /= max(1e-9, np.abs(st).max()) / 0.9
    raw = f"_{name}_raw.wav"; write(raw, st)
    def lufs_of(path):
        out = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
        return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", out)[-1])
    def limit(x):                         # 0.78 を超える分だけやわらかく抑える（最大 0.88。AAC にしてもはみ出さない）
        a = np.abs(x); over = a > 0.78
        y = x.copy(); y[over] = np.sign(x[over]) * (0.78 + 0.1 * np.tanh((a[over] - 0.78) / 0.1))
        return y
    first = lufs_of(raw); gain = 10 ** ((TARGET_LUFS - first) / 20)
    for _ in range(4):                    # はんこなどの大きな音を抑えると全体が下がるので、測り直して合わせる
        out_st = limit(st * gain); write(f"{name}.wav", out_st)
        got = lufs_of(f"{name}.wav")
        if abs(got - TARGET_LUFS) < 0.3: break
        gain *= 10 ** ((TARGET_LUFS - got) / 20)
    print(f"{name}.wav  元 {first:.1f} LUFS → {got:.1f} LUFS（倍率 {gain:.2f}）")


def write(path, st):
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())


def r1():
    """空きコマあるある（13.2秒）"""
    m = Mix(13.2)
    m.add(pluck(note('D4'), 1.2) + pluck(note('F#4'), 1.2) + pluck(note('A4'), 1.2), 0.08, 0.5)   # 「空きコマ90分、」
    m.add(kick(), 0.08, 0.8); m.add(pop(988), 0.62, 0.5); m.add(kick(), 0.62, 0.6)               # 「どこ行く？」
    groove(m, 1.9, 5.9, arp=False)                                                              # ドアを回る（リズムだけ）
    for i in range(3):
        m.add(whoosh(), 1.95 + i * 1.3, 0.35, 0.3)
        m.add(thud(), 2.5 + i * 1.3, 0.9)
    for i in range(5): m.add(tick(1500 if i % 2 else 1900), 6.0 + i * 0.25, 0.35)               # 休み時間が終わる（止める）
    m.add(pad([note('D4'), note('F#4'), note('A4')], 3.3), 7.3, 0.18)                          # アプリ（明るく）
    groove(m, 7.3, 12.6, start_bar=0)
    m.add(bell(note('A5')), 8.7, 0.35); m.add(bell(note('D6')), 8.85, 0.2)                      # 輪
    m.add(pluck(note('D3'), 2.2) + pluck(note('A3'), 2.2) + pluck(note('F#4'), 2.2), 10.6, 0.5)  # 終わりの札
    m.add(bell(note('D6')), 10.65, 0.25)
    master(m, "r1", fade_out=0.8)


def r2():
    """クイズ（14.4秒）"""
    m = Mix(14.4)
    m.add(pop(1046.5), 0.0, 0.6); m.add(kick(), 0.0, 0.7)                                      # QUIZ
    m.add(pluck(note('D4'), 1.4) + pluck(note('A4'), 1.4) + pluck(note('E5'), 1.4), 0.35, 0.45)  # 問い
    for i in range(3): m.add(whoosh(0.3), 2.0 + i * 0.18, 0.28, (-0.3, 0, 0.3)[i])                # 選択肢
    m.add(pad([note('A3'), note('E4'), note('A4')], 3.0), 2.6, 0.16)                              # 考える間（同じ和音で待つ）
    for t in (2.6, 3.6, 4.6):
        m.add(tick(2100), t, 0.6); m.add(kick(), t, 0.5)
    for k in range(6): m.add(hat(), 2.6 + k * 0.5 + 0.25, 0.12)
    m.add(bell(note('A5')), 5.65, 0.4); m.add(thud(), 5.7, 0.7)                                 # 正解
    m.add(pluck(note('D4'), 1.6) + pluck(note('F#4'), 1.6) + pluck(note('A4'), 1.6) + pluck(note('D5'), 1.6), 5.65, 0.45)
    for k in range(7): m.add(pop(700 + k * 90), 5.9 + k * 0.1, 0.18)                             # 数が増える
    groove(m, 6.6, 13.6, start_bar=0)
    m.add(bell(note('E6')), 9.6, 0.22)                                                        # 5限・6限
    m.add(pluck(note('D3'), 2.2) + pluck(note('A3'), 2.2) + pluck(note('F#4'), 2.2), 11.8, 0.5)  # 終わりの札
    m.add(bell(note('D6')), 11.85, 0.25)
    master(m, "r2", fade_out=0.8)


def r3():
    """ランキング（13.6秒）"""
    m = Mix(13.6)
    m.add(kick(), 0.1, 0.8); m.add(pluck(note('D4'), 1.4) + pluck(note('F#4'), 1.4) + pluck(note('B4'), 1.4), 0.1, 0.5)   # つかみ
    m.add(pop(988), 0.5, 0.35)
    groove(m, 1.9, 5.5, arp=False)                                                   # 5位〜2位（リズム）
    for k, t in enumerate((2.2, 3.0, 3.8, 4.6)):
        m.add(whoosh(0.28), t, 0.25, (-0.3, 0.3)[k % 2]); m.add(pop(660 + k * 110), t + 0.1, 0.3)
    for k in range(8): m.add(tick(1700 + k * 60), 5.5 + k * 0.05, 0.12 + k * 0.03)   # 1位の前のため（細かく速く）
    m.add(kick(), 5.9, 1.0); m.add(bell(note('A5')), 5.95, 0.4); m.add(bell(note('D6')), 6.1, 0.25)   # 1位
    m.add(pluck(note('D4'), 1.8) + pluck(note('F#4'), 1.8) + pluck(note('A4'), 1.8) + pluck(note('D5'), 1.8), 5.9, 0.5)
    groove(m, 6.4, 13.0, start_bar=0)
    for k in range(3): m.add(pop(880 + k * 120), 9.2 + k * 0.15, 0.3)                 # マナーの札
    m.add(pluck(note('D3'), 2.2) + pluck(note('A3'), 2.2) + pluck(note('F#4'), 2.2), 11.0, 0.5)   # 終わりの札
    m.add(bell(note('D6')), 11.05, 0.25)
    master(m, "r3", fade_out=0.8)


def mallet(f, dur=0.9):                  # 木琴のような音（基音＋高い倍音がすぐ消える）
    t = np.arange(int(dur * SR)) / SR
    s = (np.sin(2 * np.pi * f * t) * np.exp(-t * 5) + 0.35 * np.sin(2 * np.pi * f * 3.98 * t) * np.exp(-t * 18)
         + 0.12 * np.sin(2 * np.pi * f * 9.9 * t) * np.exp(-t * 40))
    return s * np.minimum(t / 0.002, 1)


def chalk(t0, t1, m, gain=0.32):         # チョークで書く音：短いこすれを、すき間をあけて並べる
    t = t0
    while t < t1:
        d = rng.uniform(0.045, 0.11); x = noise(d)
        x = onepole(x, 0.55) - onepole(x, 0.12)                     # 高めの帯域だけ
        e = np.sin(np.pi * np.arange(len(x)) / len(x)) ** 0.7
        m.add(x * e * rng.uniform(0.6, 1.0), t, gain, rng.uniform(-0.2, 0.2))
        t += d + rng.uniform(0.015, 0.05)


def tap():                               # チョークで点を打つ・黒板をたたく音
    t = np.arange(int(0.06 * SR)) / SR
    return (np.sin(2 * np.pi * 900 * t) * 0.5 + onepole(noise(0.06), 0.5)) * np.exp(-t / 0.01)


def r2d():
    """クイズ（黒板の版・14.4秒）。木琴と手拍子の明るい音（3本目の紺のスタジオとは別の雰囲気）"""
    S = 1.5                               # v6：答えを 1.5 秒長く見せる。黒板消しから後はすべて S 秒ずらす
    m = Mix(14.4 + S)
    F = {"F": ["F3", "A3", "C4", "F4"], "Dm": ["D3", "F3", "A3", "D4"], "Bb": ["Bb2", "D3", "F3", "Bb3"], "C": ["C3", "E3", "G3", "C4"]}
    prog = ["F", "Dm", "Bb", "C"]; beat = 0.6
    def bed(t0, t1, bar0=0, lively=True):
        k = 0; t = t0
        while t < t1 - 1e-6:
            ch = F[prog[(bar0 + k // 4) % 4]]
            m.add(mallet(note(ch[0]) / 2, 1.0), t, 0.30) if k % 4 == 0 else None
            for j, n in enumerate((ch[1], ch[3], ch[2], ch[3]) if lively else (ch[1], ch[2])):
                tt = t + j * beat / (4 if lively else 2)
                if tt < t1: m.add(mallet(note(n) * 2, 0.6), tt, 0.12, (-0.3, 0.3)[j % 2])
            if lively and k % 2 == 1: m.add(clap(), t, 0.16, 0.15)
            if lively: m.add(hat(), t + beat / 2, 0.08, -0.2)
            k += 1; t += beat
    # 1. 問題を書く
    chalk(0.02, 0.24, m, 0.38); chalk(0.2, 0.52, m); chalk(0.5, 0.92, m); chalk(0.95, 1.5, m); chalk(1.5, 1.78, m, 0.25)
    m.add(mallet(note("F5"), 1.2), 0.05, 0.35); m.add(mallet(note("A5"), 1.2), 0.25, 0.25)
    bed(1.8, 5.6, lively=False)
    # 2. 選択肢とカウントダウン
    for t in (2.0, 2.4, 2.8): chalk(t, t + 0.34, m)
    for t in (3.4, 4.2, 5.0): m.add(tap(), t, 0.7); chalk(t, t + 0.18, m, 0.3)
    # 3. 正解（赤い丸・正解！・数字）
    chalk(5.65, 6.05, m, 0.42); m.add(bell(note("C6")), 5.7, 0.35); m.add(bell(note("F6")), 5.85, 0.22)
    m.add(mallet(note("F4"), 1.4) + mallet(note("A4"), 1.4) + mallet(note("C5"), 1.4), 5.65, 0.35)
    chalk(6.05, 6.3, m); chalk(6.35, 6.88, m, 0.25); chalk(6.75, 7.2, m)
    bed(6.0, 7.3 + S, bar0=0)
    chalk(7.5, 7.8, m, 0.3); m.add(pop(988), 7.9, 0.35)                 # 「24室」の下線と、数字がはねる
    # 4. 黒板消し
    m.add(whoosh(0.36), 7.3 + S, 0.55, 0.3); m.add(whoosh(0.36), 7.66 + S, 0.55, -0.3)
    # 5. 表を書く
    chalk(8.1 + S, 8.42 + S, m); chalk(8.42 + S, 8.72 + S, m)
    for i in range(13): chalk(8.75 + S + i * 0.03, 8.75 + S + i * 0.03 + 0.12, m, 0.12)
    chalk(9.05 + S, 10.1 + S, m, 0.14)
    chalk(10.25 + S, 10.65 + S, m, 0.32); m.add(bell(note("A5")), 10.3 + S, 0.22)
    chalk(10.7 + S, 11.12 + S, m); chalk(11.0 + S, 11.35 + S, m, 0.18)
    bed(8.1 + S, 11.7 + S, bar0=1)
    # 6. 消して、紙を貼る
    m.add(whoosh(0.34), 11.7 + S, 0.5); chalk(12.05 + S, 12.4 + S, m); chalk(12.38 + S, 12.66 + S, m)
    m.add(tap(), 12.5 + S, 0.5); m.add(tap(), 12.56 + S, 0.4)
    m.add(mallet(note("F3"), 2.0) + mallet(note("C4"), 2.0) + mallet(note("A4"), 2.0) + mallet(note("F5"), 2.0), 12.1 + S, 0.4)
    bed(12.1 + S, 13.8 + S, bar0=0, lively=False)
    master(m, "r2d", fade_out=0.8)


def soft(f, dur=2.6, d=1.1):               # やわらかい鍵盤のような音（倍音を少なく、ゆっくり消える）
    t = np.arange(int(dur * SR)) / SR
    s = sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t / (d / k ** 0.6)) for k, a in ((1, 1.0), (2, 0.32), (3, 0.12), (4, 0.05)))
    return s * np.minimum(t / 0.012, 1)


def r4():
    """「開けたら、空いてる」（11.0秒）。静かな和音と、ゆっくりした分散。場面の切り替え（3.3・5.7・8.1秒）で和音が変わる"""
    m = Mix(11.0)
    CH = {"D": ["D3", "A3", "E4", "F#4"], "Bm": ["B2", "F#3", "D4", "A4"], "G": ["G2", "D3", "B3", "A4"], "Dend": ["D3", "A3", "F#4", "D5"]}
    plan = [(0.0, 3.3, "D"), (3.3, 5.7, "Bm"), (5.7, 8.1, "G"), (8.1, 11.0, "Dend")]
    for t0, t1, name in plan:
        ch = [note(n) for n in CH[name]]
        m.add(pad(ch[:3], t1 - t0 + 0.4), max(0, t0 - 0.2), 0.20)                # 下に薄く敷く和音
        m.add(soft(ch[0] / 2, 3.0, 1.6), t0, 0.34)                               # 低い音
        seq = [ch[1], ch[2], ch[3], ch[2]] if name != "Dend" else [ch[1], ch[2], ch[3]]
        for j, f in enumerate(seq):                                              # ゆっくりした分散（0.6秒おき）
            tt = t0 + 0.3 + j * 0.6
            if tt < t1 - 0.2 or name == "Dend": m.add(soft(f, 2.4), tt, 0.26, (-0.25, 0.25)[j % 2])
    for t, f, g in ((0.15, "A5", 0.10), (3.3, "F#5", 0.09), (5.7, "D5", 0.09), (8.1, "D6", 0.11)):
        m.add(bell(note(f)), t, g, 0.1)                                          # 切り替えの合図（小さく）
    master(m, "r4", fade_out=1.6)


def drone(f, dur, swell=True):              # 低くうなる音（予告動画の暗い出だし）。だんだん大きくなる
    t = np.arange(int(dur * SR)) / SR
    s = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.003 * t) + 0.25 * np.sin(2 * np.pi * f * 3.01 * t)
    g = (t / dur) ** 1.6 if swell else np.ones_like(t)
    return s * g * np.minimum((dur - t) / 0.05, 1).clip(0, 1)


def impact():                              # 切り替わる一瞬の「どん」（低い音＋きらっとした高い音）
    t = np.arange(int(2.2 * SR)) / SR
    low = np.sin(2 * np.pi * np.cumsum(38 + 70 * np.exp(-t / 0.08)) / SR) * np.exp(-t / 0.7)
    air = onepole(noise(2.2), 0.08) * np.exp(-t / 0.35) * 0.35
    return low + air


def r5():
    """クリスマスモードの本編（15.4秒）。2026-11-26 に作り直し（その前は、暗いうなり → 鈴の分散）。
    カミングスーン（r6）と同じ楽器（チェレスタ・鈴・弦・声・鐘・ハープ）と同じ出だしの旋律で、続きの動画だと分かるようにした（イ長調・3拍子・1拍 0.5 秒。オリジナル）。
    机のスマホに寄る（旋律と弦、鈴がだんだん、ハープのかけ上がり）→ 🎄 を押す「こつ」→ 切り替わる一瞬に「しゃらん」と鐘ときらきら →
    ずん・ちゃっ・ちゃっのワルツと鈴 → 問いかけ → 日付で温かい和音と声（A → D/A → A）。場面の時刻は r5.html と同じ"""
    m = Mix(15.4); B = 0.5
    J = jingles(13)
    def cel(n, t, g, pan=0.0): m.add(celesta(note(n)), t, g, pan); m.add(bell(note(n) * 2), t, g * 0.12, -pan)
    bar = lambda k: 0.55 + 3 * B * k                     # 小節の頭（3小節目の頭 3.55 秒が切り替わり）
    # 1. 机のスマホに寄る（0〜3.55秒）
    m.add(wind(2.6), 0.0, 0.1)
    for n, t in (("E5", bar(0)), ("A5", bar(0) + B), ("C#6", bar(0) + 2 * B), ("B5", bar(1)), ("A5", bar(1) + 1.5 * B), ("F#5", bar(1) + 2 * B)):
        cel(n, t, 0.3, 0.1)
    m.add(strings(("A2", "E3", "A3", "C#4"), 1.6, att=1.0, rel=0.4), bar(0), 0.13)
    m.add(strings(("F#2", "C#3", "F#3", "A3"), 1.55, att=0.5, rel=0.1), bar(1), 0.17)
    sleigh_run(m, J, bar(1), bar(2) - 0.05, B / 2, 0.04, 0.13)
    for i, n in enumerate(("A4", "B4", "C#5", "D5", "E5", "F#5", "G#5", "A5", "B5", "C#6")):   # ハープのかけ上がり
        m.add(pluck(note(n), 1.2, 0.8), 3.05 + 0.45 * i / 10, 0.09, -0.4 + 0.8 * i / 10)
    m.add(pop(1300), 3.33, 0.18)                                                       # 🎄 を押す「こつ」
    # 2. 切り替わる（3.55秒）：「しゃらん」・鐘・きらきら・弦と声
    S = bar(2)
    m.add(sleigh_crash(), S, 0.3, 0.1); m.add(toll(note("A2")), S, 0.3); m.add(timp(note("A1")), S, 0.3)
    for n in ("A6", "C#7", "E7"): m.add(bell(note(n)), S + 0.01, 0.06)
    m.add(strings(("A2", "E3", "A3", "C#4", "E4", "A4"), 1.5, att=0.03, rel=0.4, cutoff=3200), S, 0.22)
    m.add(choir(("A3", "C#4", "E4"), 1.5, att=0.3, rel=0.5), S, 0.1)
    # 3. ワルツ（3.55〜9.55秒）：A → D → Bm → E
    prog = (("A2", ("C#5", "E5", "A5"), ("A2", "E3", "A3", "C#4")), ("D3", ("D5", "F#5", "A5"), ("D3", "F#3", "A3", "D4")),
            ("B2", ("D5", "F#5", "B5"), ("B2", "F#3", "B3", "D4")), ("E3", ("D5", "G#5", "B5"), ("E3", "G#3", "B3", "D4")))
    for k, (bass, ch, pad_) in enumerate(prog):
        t = bar(2 + k)
        m.add(pluck(note(bass), 0.9, 0.5), t, 0.42)
        for jb in (1, 2):
            for n in ch: m.add(celesta(note(n)), t + jb * B, 0.05, (-0.3, 0.3)[jb - 1])
        if k: m.add(strings(pad_, 3 * B, att=0.2, rel=0.2), t, 0.15)
    for n, t, d in (("A5", bar(2), 0), ("C#6", bar(2) + B, 0), ("E6", bar(2) + 2 * B, 0), ("F#6", bar(3), 0), ("E6", bar(3) + B, 0), ("D6", bar(3) + 2 * B, 0),
                    ("C#6", bar(4), 0), ("B5", bar(4) + 1.5 * B, 0), ("A5", bar(4) + 2 * B, 0), ("B5", bar(5), 0), ("G#5", bar(5) + 2 * B, 0)):
        cel(n, t, 0.24)
    sleigh_run(m, J, S, bar(4), B / 2, 0.14, 0.15)
    sleigh_run(m, J, bar(4), bar(6) - 0.05, B / 2, 0.12, 0.08)                         # 問いかけの間は少し静かに
    # 4. 日付（9.55秒〜）：A → D/A → A。弦と声、チェレスタ、鈴をひと振りずつ
    E = bar(6)
    m.add(toll(note("A2")), E, 0.16)
    for names, t0, d, a, r in ((("A2", "E3", "A3", "C#4", "E4"), E, 1.6, 0.6, 0.4), (("A2", "D3", "F#3", "A3", "D4"), E + 1.5, 1.6, 0.4, 0.4), (("A2", "E3", "A3", "C#4", "E4"), E + 3.0, 2.85, 0.4, 1.8)):
        m.add(strings(names, d, att=a, rel=r), t0, 0.19)
        m.add(choir(names[2:], d, att=a + 0.3, rel=r), t0 + 0.05, 0.15)
    for n, t, gg in (("E6", E + 0.05, 0.22), ("C#6", E + 0.55, 0.2), ("A5", E + 1.05, 0.2), ("B5", E + 1.55, 0.2), ("A5", E + 2.05, 0.18), ("C#6", E + 3.0, 0.18), ("A5", E + 3.02, 0.12)):
        cel(n, t, gg)
    for t, gg in ((E, 0.11), (E + 1.5, 0.08), (E + 3.0, 0.07), (E + 4.3, 0.05)): shake_once(m, J, t, gg)
    master(m, "r5", fade_out=1.8)


def wind(dur):                             # 夜の風（こもった雑音が、ゆっくり強くなったり弱くなったり）
    t = np.arange(int(dur * SR)) / SR
    x = onepole(noise(dur), 0.02)
    return x * (0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * t) * np.sin(2 * np.pi * 0.11 * t + 1)) * np.minimum(t / 1.0, 1)


def sleigh_crash():                        # たくさんの鈴が一度に鳴る「しゃらん」
    m = np.zeros(int(2.0 * SR))
    for k in range(18):
        f = 2400 + 1600 * rng.random(); i = int(rng.random() * 0.12 * SR)
        b = bell(f)[: len(m) - i] * (0.5 + 0.5 * rng.random())
        m[i:i + len(b)] += b
    return m


def fft_filter(x, gain):                    # 周波数ごとに大きさを変える（gain は周波数 Hz の配列を受けて倍率を返す関数）
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X * gain(f), len(x))


def _saws(fs, t, detunes, vib):
    s = np.zeros_like(t)
    for f in fs:
        for d in detunes:
            ph = np.cumsum(f * (1 + d) * (1 + vib * (1 + 40 * d))) / SR
            s += 2 * (ph % 1.0) - 1
    return s / (len(fs) * len(detunes))


def strings(names, dur, att=0.6, rel=0.8, cutoff=2200):   # 弦の和音（少しずつずらした のこぎり波を重ね、高い音を丸める）
    t = np.arange(int(dur * SR)) / SR
    s = _saws([note(n) for n in names], t, (-0.004, 0.0, 0.0045), 0.0022 * np.sin(2 * np.pi * 5.1 * t))
    s = fft_filter(s, lambda f: (f > 45) / np.sqrt(1 + (f / cutoff) ** 4))
    return s * np.minimum(t / att, 1) * np.minimum((dur - t) / rel, 1).clip(0, 1)


def choir(names, dur, att=1.0, rel=1.0):    # 聖歌隊のような「あー」（声の響きの山を3つ作る）
    t = np.arange(int(dur * SR)) / SR
    s = _saws([note(n) for n in names], t, (-0.003, 0.003), 0.004 * np.sin(2 * np.pi * 5.6 * t))
    fm = lambda f: (f > 60) * (0.06 + sum(a * np.exp(-((f - F) / w) ** 2) for F, a, w in ((730, 1.0, 140), (1090, 0.55, 160), (2440, 0.28, 240)))) / np.sqrt(1 + (f / 3600) ** 6)
    return fft_filter(s, fm) * 2.2 * np.minimum(t / att, 1) * np.minimum((dur - t) / rel, 1).clip(0, 1)


def celesta(f, dur=1.6):                    # チェレスタ（オルゴールのような、やわらかい金属の鍵盤）
    t = np.arange(int(dur * SR)) / SR
    s = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.9) + 0.25 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.35)
         + 0.16 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.16) + 0.1 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t / 0.05))
    return s * np.minimum(t / 0.0015, 1)


def toll(f, dur=5.0):                       # 教会の鐘（低いうなりと、ずれた倍音が長く残る）
    t = np.arange(int(dur * SR)) / SR
    parts = ((0.5, 0.3, 2.4), (1.0, 1.0, 2.4), (1.19, 0.42, 1.7), (1.5, 0.32, 1.3), (2.0, 0.45, 1.1), (2.51, 0.22, 0.7), (3.0, 0.18, 0.55), (4.07, 0.1, 0.35))
    s = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d) for r, a, d in parts)
    s *= 1 + 0.12 * np.sin(2 * np.pi * 1.3 * t)
    return s * np.minimum(t / 0.002, 1)


def timp(f):                                # ティンパニのような低い「どーん」
    t = np.arange(int(1.2 * SR)) / SR
    body = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.08 * np.exp(-t / 0.05))) / SR) * np.exp(-t / 0.55)
    return body + 0.3 * onepole(noise(1.2), 0.08) * np.exp(-t / 0.03)


def jingles(seed=11):                        # 鈴ひと鳴りの音を10とおり（高い小さな鈴を7つ＋「しゃっ」という雑音）。種を固定して毎回同じ音に
    jr = np.random.default_rng(seed)
    def one(dur=0.35):
        t = np.arange(int(dur * SR)) / SR; out = np.zeros_like(t)
        for _ in range(7):
            f = 2600 + 4400 * jr.random(); o = int(jr.random() * 0.022 * SR); d = 0.05 + 0.12 * jr.random(); tt = t[: len(t) - o]
            out[o:] += (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * f * 2.31 * tt)) * np.exp(-tt / d) * (0.5 + 0.5 * jr.random())
        nz = fft_filter(jr.standard_normal(len(t)), lambda fr: (fr > 4500) * 1.0)
        return (out / 7 + 0.35 * nz * np.exp(-t / 0.018))
    return [2.6 * one() for _ in range(10)]   # 鈴がほかの楽器に埋もれないよう大きめに


def sleigh_run(m, J, t0, t1, step, g0, g1, accent=2):   # 鈴を一定の間隔で鳴らし続ける（g0 → g1 へ大きさを変える）
    k, t = 0, t0
    while t < t1 - 1e-6:
        g = g0 + (g1 - g0) * (t - t0) / max(1e-6, t1 - t0)
        m.add(J[k % 10], t, g * (1.0 if k % accent == 0 else 0.6), (-0.25, 0.25)[k % 2]); k += 1; t += step


def shake_once(m, J, t0, g):                  # 鈴をひと振り
    for k in range(7): m.add(J[k % 10], t0 + k * 0.06, g * np.sin(np.pi * (k + 0.5) / 7), (-0.3, 0.3)[k % 2])


def r6():
    """カミングスーン（16.5秒）。2026-11-24 運営「音楽をもっとクリスマスに」で作り直し（その前は、風と低いうなりの暗い音）。
    鈴・チェレスタ・弦・聖歌隊ふうの声・教会の鐘・ハープの音で、イ長調・3拍子のオリジナルの旋律（既存の曲ではない）。
    星（チェレスタの旋律と弦、鈴がだんだん）→ 扉で鐘と「しゃらん」→ ずん・ちゃっ・ちゃっのワルツ → 箱が飛び出す前の高まり → 飛び出してきらきら →
    暗転で止めて低い鐘 → 日付で温かい和音と声（A → D/A → A で終わる）。場面の時刻は r6.html と同じ"""
    m = Mix(16.5); B = 0.55
    J = jingles(11)
    def sleigh(t0, t1, step, g0, g1, accent=2): sleigh_run(m, J, t0, t1, step, g0, g1, accent)
    def shake(t0, g): shake_once(m, J, t0, g)
    def cel(n, t, g, pan=0.0): m.add(celesta(note(n)), t, g, pan); m.add(bell(note(n) * 2), t, g * 0.12, -pan)

    # 1. 星（0〜5.5秒）：3拍子の旋律。A → F#m → D・E
    m.add(wind(3.5), 0.0, 0.16)
    for n, t in (("E5", 0.55), ("A5", 1.1), ("C#6", 1.65), ("B5", 2.2), ("A5", 3.025), ("F#5", 3.3), ("A5", 3.85), ("D6", 4.4), ("C#6", 4.95), ("B5", 5.225)):
        cel(n, t, 0.3, 0.1)
    m.add(strings(("A2", "E3", "A3", "C#4"), 1.75, att=1.3, rel=0.4), 0.55, 0.14)
    m.add(strings(("F#2", "C#3", "F#3", "A3"), 1.75, att=0.5, rel=0.4), 2.2, 0.18)
    m.add(strings(("D3", "F#3", "A3", "D4"), 1.15, att=0.3, rel=0.3), 3.85, 0.2)
    m.add(strings(("E3", "G#3", "B3", "E4"), 0.62, att=0.1, rel=0.08), 4.95, 0.24)
    sleigh(2.2, 5.45, B / 2, 0.04, 0.15)
    for i, n in enumerate(("A4", "B4", "C#5", "D5", "E5", "F#5", "G#5", "A5", "B5", "C#6", "D6", "E6")):   # ハープのかけ上がり
        m.add(pluck(note(n), 1.2, 0.8), 4.95 + 0.5 * i / 12, 0.1, -0.4 + 0.8 * i / 12)
    # 2. 扉（5.5〜8.4秒）：鐘・ティンパニ・「しゃらん」・弦 → ワルツ
    m.add(toll(note("A2")), 5.5, 0.36); m.add(timp(note("A1")), 5.5, 0.42); m.add(sleigh_crash(), 5.5, 0.3, 0.1)
    m.add(strings(("A2", "E3", "A3", "C#4", "E4", "A4"), 1.7, att=0.02, rel=1.1, cutoff=3200), 5.5, 0.26)
    for bar, (bass, ch) in enumerate((("A2", ("C#5", "E5", "A5")), ("D3", ("D5", "F#5", "A5")))):
        t = 5.5 + bar * 3 * B
        m.add(pluck(note(bass), 0.9, 0.5), t, 0.45)
        for j in (1, 2):
            for n in ch: m.add(celesta(note(n)), t + j * B, 0.06, (-0.3, 0.3)[j - 1])
    for n, t in (("C#6", 5.5), ("E6", 6.6), ("F#6", 7.15), ("E6", 7.7), ("D6", 8.25)): cel(n, t, 0.24)
    sleigh(5.5, 8.4, B / 2, 0.13, 0.17)
    m.add(toll(note("E3")), 7.1, 0.12, -0.3)                                           # 遠くでもう一度
    # 3. 雪の上（8.4〜10.6秒）：高まり → 箱が飛び出してきらきら
    m.add(impact(), 8.4, 0.28)
    m.add(strings(("E3", "G#3", "B3", "D4", "E4"), 0.78, att=0.6, rel=0.04), 8.4, 0.24)
    sleigh(8.4, 9.15, B / 4, 0.07, 0.2)
    for i, n in enumerate(("E5", "G#5", "B5", "D6", "E6", "G#6")): cel(n, 8.5 + i * 0.11, 0.15)
    m.add(pop(520), 9.15, 0.4); m.add(sleigh_crash(), 9.15, 0.28, -0.1)
    for n in ("A6", "C#7", "E7"): m.add(bell(note(n)), 9.16, 0.05)
    m.add(strings(("A2", "E3", "A3", "C#4", "E4"), 1.45, att=0.03, rel=0.3), 9.15, 0.22)
    for n, t in (("E6", 9.45), ("C#6", 9.725), ("B5", 10.0), ("A5", 10.275)): cel(n, t, 0.2)
    sleigh(9.15, 10.55, B / 2, 0.13, 0.11)
    # 暗転：ここまでの音を止め、低い鐘だけ残す
    k0, k1 = int(10.56 * SR), int(10.6 * SR); g = np.ones(m.n); g[k0:k1] = np.linspace(1, 0, k1 - k0); g[k1:] = 0
    m.L *= g; m.R *= g
    m.add(impact(), 10.58, 0.4); m.add(toll(note("A2")), 10.58, 0.22)
    # 4. 日付（11.0〜16.5秒）：A → D/A → A。弦と声、チェレスタ、鈴をひと振りずつ
    for names, t0, d, a, r in ((("A2", "E3", "A3", "C#4", "E4"), 11.0, 2.4, 0.9, 0.6), (("A2", "D3", "F#3", "A3", "D4"), 13.2, 1.3, 0.4, 0.5), (("A2", "E3", "A3", "C#4", "E4"), 14.3, 2.2, 0.5, 1.6)):
        m.add(strings(names, d, att=a, rel=r), t0, 0.2)
        m.add(choir(names[2:], d, att=a + 0.3, rel=r), t0 + 0.05, 0.16)
    for n, t, gg in (("E6", 11.05, 0.24), ("C#6", 11.6, 0.22), ("A5", 12.15, 0.22), ("B5", 12.7, 0.22), ("A5", 13.25, 0.2), ("C#6", 14.3, 0.2), ("A5", 14.32, 0.14)):
        cel(n, t, gg)
    for t, gg in ((11.0, 0.12), (12.1, 0.09), (13.2, 0.08), (14.3, 0.07), (15.4, 0.05)): shake(t, gg)
    master(m, "r6", fade_out=2.0)


def r7():
    """クリスマスモードの本編 v4〜v6（22.1秒。画面の時間は v5 で 4 → 6 小節、v6 で 7 小節（最初の画面を3小節）に延ばした。2026-11-26 運営「もう一回構成から考えて」→ 箱を開ける構成）。楽器と出だしの旋律は r5・r6 と同じ（イ長調・3拍子・1拍 0.5 秒。オリジナル）。
    箱がかたかた揺れる → きらきらが高まる → 3.55秒で光があふれて「しゃらん」と鐘 → ワルツ7小節（アプリの画面）→ 静かめの2小節（問いかけ）→ 17.05秒から日付の和音と声。場面の時刻は r7.html と同じ"""
    m = Mix(22.1); B = 0.5
    J = jingles(13)
    def cel(n, t, g, pan=0.0): m.add(celesta(note(n)), t, g, pan); m.add(bell(note(n) * 2), t, g * 0.12, -pan)
    bar = lambda k: 0.55 + 3 * B * k
    # 1. 箱（0〜3.55秒）
    m.add(wind(2.6), 0.0, 0.1)
    for n, t in (("E5", bar(0)), ("A5", bar(0) + B), ("C#6", bar(0) + 2 * B), ("B5", bar(1)), ("A5", bar(1) + 1.5 * B), ("F#5", bar(1) + 2 * B)):
        cel(n, t, 0.28, 0.1)
    m.add(strings(("A2", "E3", "A3", "C#4"), 1.6, att=1.0, rel=0.4), bar(0), 0.13)
    m.add(strings(("F#2", "C#3", "F#3", "A3"), 1.55, att=0.5, rel=0.1), bar(1), 0.17)
    for t, g in ((0.6, 0.16), (0.74, 0.12), (0.87, 0.18), (1.0, 0.13), (1.2, 0.2)): m.add(thud(), t, g, 0.1)          # 箱がかたかた
    sleigh_run(m, J, bar(1), bar(2) - 0.05, B / 2, 0.04, 0.14)
    for i in range(14): m.add(bell(note(("A5", "C#6", "E6", "A6", "C#7", "E7")[i % 6])), 2.3 + 1.15 * (i / 14) ** 0.8, 0.02 + 0.03 * i / 14, (-0.4, 0.4)[i % 2])   # きらきらが高まる
    for i, n in enumerate(("A4", "B4", "C#5", "D5", "E5", "F#5", "G#5", "A5", "B5", "C#6")):
        m.add(pluck(note(n), 1.2, 0.8), 3.05 + 0.45 * i / 10, 0.09, -0.4 + 0.8 * i / 10)
    # 2. 光があふれる（3.55秒）
    S = bar(2)
    m.add(sleigh_crash(), S, 0.32, 0.1); m.add(toll(note("A2")), S, 0.3); m.add(timp(note("A1")), S, 0.32); m.add(whoosh(0.7), S - 0.35, 0.25)
    for n in ("A6", "C#7", "E7"): m.add(bell(note(n)), S + 0.01, 0.06)
    m.add(strings(("A2", "E3", "A3", "C#4", "E4", "A4"), 1.5, att=0.03, rel=0.4, cutoff=3200), S, 0.22)
    m.add(choir(("A3", "C#4", "E4"), 1.5, att=0.3, rel=0.5), S, 0.11)
    # 3. ワルツ8小節（3.55〜15.55秒）：A → D → F#m → E → A → D ｜ F#m → E
    prog = (("A2", ("C#5", "E5", "A5"), ("A2", "E3", "A3", "C#4")), ("D3", ("D5", "F#5", "A5"), ("D3", "F#3", "A3", "D4")),
            ("A2", ("C#5", "E5", "A5"), ("A2", "E3", "A3", "C#4")),
            ("F#2", ("C#5", "F#5", "A5"), ("F#2", "C#3", "F#3", "A3")), ("E3", ("D5", "G#5", "B5"), ("E3", "G#3", "B3", "D4")),
            ("A2", ("C#5", "E5", "A5"), ("A2", "E3", "A3", "C#4")), ("D3", ("D5", "F#5", "A5"), ("D3", "F#3", "A3", "D4")),
            ("F#2", ("C#5", "F#5", "A5"), ("F#2", "C#3", "F#3", "A3")), ("E3", ("E5", "G#5", "B5"), ("E3", "G#3", "B3", "E4")))
    for k, (bass, ch, pad_) in enumerate(prog):
        t = bar(2 + k); q = 0.7 if k >= 7 else 1.0
        m.add(pluck(note(bass), 0.9, 0.5), t, 0.42 * q)
        for jb in (1, 2):
            for n in ch: m.add(celesta(note(n)), t + jb * B, 0.05 * q, (-0.3, 0.3)[jb - 1])
        if k: m.add(strings(pad_, 3 * B, att=0.2, rel=0.2), t, 0.15)
    mel = (("A5", 2, 0), ("C#6", 2, 1), ("E6", 2, 2), ("F#6", 3, 0), ("E6", 3, 1), ("D6", 3, 2), ("C#6", 4, 0), ("B5", 4, 1.5), ("A5", 4, 2),
           ("B5", 5, 0), ("G#5", 5, 1), ("B5", 5, 2), ("A5", 6, 0), ("F#5", 6, 1.5), ("A5", 6, 2), ("G#5", 7, 0), ("B5", 7, 1), ("D6", 7, 2),
           ("A5", 8, 0), ("C#6", 8, 1.5), ("B5", 8, 2), ("G#5", 9, 0), ("B5", 9, 1), ("D6", 9, 2))
    mel = tuple((n, k + (k >= 4), b) for n, k, b in mel) + (("E6", 4, 0), ("C#6", 4, 1), ("A5", 4, 2))   # v6：3小節目に1小節足した
    for n, k, b in mel: cel(n, bar(k) + b * B, 0.24 if k < 9 else 0.19)
    sleigh_run(m, J, S, bar(9), B / 2, 0.14, 0.15)
    sleigh_run(m, J, bar(9), bar(11) - 0.05, B / 2, 0.1, 0.07)
    # 4. 日付（17.05秒〜）：A → D/A → A
    E = bar(11)
    m.add(toll(note("A2")), E, 0.16)
    for names, t0, d, a, r in ((("A2", "E3", "A3", "C#4", "E4"), E, 1.6, 0.6, 0.4), (("A2", "D3", "F#3", "A3", "D4"), E + 1.5, 1.6, 0.4, 0.4), (("A2", "E3", "A3", "C#4", "E4"), E + 3.0, 2.05, 0.4, 1.6)):
        m.add(strings(names, d, att=a, rel=r), t0, 0.19)
        m.add(choir(names[2:], d, att=a + 0.3, rel=r), t0 + 0.05, 0.15)
    for n, t, gg in (("E6", E + 0.05, 0.22), ("C#6", E + 0.55, 0.2), ("A5", E + 1.05, 0.2), ("B5", E + 1.55, 0.2), ("A5", E + 2.05, 0.18), ("C#6", E + 3.0, 0.18), ("A5", E + 3.02, 0.12)):
        cel(n, t, gg)
    for t, gg in ((E, 0.11), (E + 1.5, 0.08), (E + 3.0, 0.07)): shake_once(m, J, t, gg)
    master(m, "r7", fade_out=1.8)


def r8():
    """クイズ「5限の駿河台、空き教室は何割？」（16.0秒）。軽いリズムと和音の分散（D の明るい進行）。問いは静かに → 3択でリズム → 考える間は時計の音 → 正解で「ぽん」と鈴 → 実画面 → 終わりの和音"""
    m = Mix(16.0)
    groove(m, 0.0, 2.5, drums=False, arp=True)
    for i in range(4): m.add(pop(660 + 110 * i), 0.1 + i * 0.5, 0.22)                 # 単語が出るたびに
    groove(m, 2.5, 3.5, drums=True, arp=True, start_bar=2)
    for i in range(5): m.add(tick(), 3.8 + i * 0.44, 0.3 + 0.05 * i)                   # 考える時間
    m.add(pad([note("A3"), note("C#4"), note("E4")], 2.3), 3.7, 0.12)
    m.add(pop(880), 6.05, 0.45); m.add(bell(note("A5")), 6.05, 0.18); m.add(bell(note("D6")), 6.2, 0.14)
    groove(m, 6.0, 12.5, drums=True, arp=True)
    m.add(whoosh(0.5), 9.1, 0.25)
    for n, d in (("D3", 0), ("A3", 0.05), ("D4", 0.1), ("F#4", 0.15), ("A4", 0.2)): m.add(soft(note(n), 3.0, 1.8), 12.8 + d, 0.22)
    m.add(bell(note("D6")), 12.85, 0.1)
    master(m, "r8", fade_out=1.4)


def r9():
    """「もし空きコマのたびに、教室を探して歩いたら？」（v2：23.0秒）。題 → 5秒の数え下ろし（1秒ごとに「こつ」、最後に上がる音）→
    時計の音がだんだん速くなる → 場面の切り替わりごとに低い「どん」→ 4年で止まる → 静かな和音。D＝数え下ろしの長さ（r9.html の CD）"""
    D = 5.0; m = Mix(18.0 + D)
    m.add(drone(note("D2"), 13.2 + D, swell=True), 0.0, 0.3)
    for i in range(5):                                                  # 5・4・3・2・1
        m.add(tick(1500), 2.3 + i * 0.95, 0.5); m.add(pop(440 + 60 * i), 2.3 + i * 0.95, 0.22)
    m.add(whoosh(0.6), 2.15 + D - 0.5, 0.3)
    t, gap = 2.4 + D, 0.34
    while t < 13.1 + D:                                                 # 時計：だんだん速く
        k = (t - D) / 13
        m.add(tick(1700 if int(t * 10) % 2 else 2100), t, 0.2 + 0.25 * k, (-0.3, 0.3)[int(t * 7) % 2]); gap = max(0.09, gap * 0.962); t += gap               # v4：v2 と v3 の間
    for at, g in ((2.4, 0.35), (5.0, 0.4), (7.6, 0.45), (10.6, 0.55)): m.add(impact(), at + D, g); m.add(whoosh(0.5), at + D - 0.35, 0.2)
    for at, n in ((2.6, "D5"), (5.2, "F5"), (7.9, "A5"), (11.0, "D6")): m.add(bell(note(n)), at + D, 0.14)
    m.add(impact(), 13.2 + D, 0.8)                                      # 一時停止
    for n, d in (("D3", 0), ("A3", 0.06), ("D4", 0.12), ("F#4", 0.18)): m.add(soft(note(n), 3.2, 2.0), 14.6 + D + d, 0.2)
    for n, d in (("D3", 0), ("A3", 0.05), ("D4", 0.1), ("F#4", 0.15), ("A4", 0.2)): m.add(soft(note(n), 2.2, 1.6), 16.3 + D + d, 0.2)
    master(m, "r9", fade_out=1.2)


def door_open():                             # ドアを開ける音：取っ手の「かちゃ」と、低い「すっ」
    n = int(SR * 0.5); t = np.arange(n) / SR
    click = np.zeros(n); k = int(SR * 0.03)
    click[:k] = onepole(noise(0.03), 0.5)[:k] * np.exp(-np.arange(k) / (SR * 0.006))
    k2 = int(SR * 0.07); click[k2:k2 + k] += 0.7 * onepole(noise(0.03), 0.35)[:k] * np.exp(-np.arange(k) / (SR * 0.008))
    sw = onepole(noise(0.5), 0.03)[:n] * np.sin(np.pi * np.clip((t - 0.08) / 0.42, 0, 1)) ** 2
    return click * 0.9 + sw * 0.8


def r10():
    """「空いてるはずの教室が使われてたこと、ある？」（19.6秒）。問いは単語ごとに「ぽん」→ ドアを開ける音 → 「どん」（はんこ）→
    ボタンを押す音 → 軽いリズムで前と後 → もう一度ドアを開ける音 → 静かな和音 → 終わり。r8 と同じ D の明るい進行"""
    m = Mix(19.6)
    groove(m, 0.0, 2.2, drums=False, arp=True)
    for i in range(6): m.add(pop(620 + 70 * i), 0.08 + i * 0.27, 0.22)                  # 単語が出るたびに
    m.add(door_open(), 2.25, 0.7); m.add(thud(), 3.05, 0.7)                             # 開ける → 「使用中」
    m.add(whoosh(0.4), 4.3, 0.2)
    m.add(pad([note("D3"), note("A3"), note("F#4")], 2.8), 4.5, 0.11)
    m.add(tick(1500), 5.6, 0.45); m.add(bell(note("A5")), 5.66, 0.16); m.add(bell(note("D6")), 6.15, 0.12)
    groove(m, 7.5, 11.3, drums=True, arp=True)
    for i in range(5): m.add(pop(520 - 30 * i), 9.15 + i * 0.1, 0.2)                    # 教室が「使用中」に変わる
    m.add(pad([note("D3"), note("A3")], 2.4), 11.5, 0.09)                               # 閉まったドアへ寄る間（静かに）
    m.add(door_open(), 13.25, 0.6)                                                      # もう一度、開ける
    for n, d in (("G2", 0), ("D3", 0.07), ("G3", 0.14), ("B3", 0.21), ("E4", 0.28)): m.add(soft(note(n), 3.0, 2.0), 14.3 + d, 0.19)   # 開いたところ：G（終わりの D とは別の和音。2026-12-07 運営「最後、同じ音が2回くり返している」）
    m.add(bell(note("B5")), 14.6, 0.08)
    m.add(pop(880), 16.7, 0.3)
    for n in ("D3", "A3", "F#4", "A4", "D5"): m.add(soft(note(n), 2.2, 1.6), 17.9, 0.17)                # 終わり：D をいっぺんに鳴らして落ち着く（下からなぞらない）
    m.add(bell(note("F#6")), 17.95, 0.09); m.add(bell(note("D6")), 18.3, 0.07)
    master(m, "r10", fade_out=1.2)


def r11():
    """「空き教室が出るまで、0.005秒。その中身をスローで」（16.4秒）。
    v2（2026-12-10 運営「BGM」）：効果音が中心で曲に聞こえなかったので、通しの BGM を付けた。
    120 拍/分。静かな出だし（和音と分散）→ 画面の中へ入る所からキックとベース → STEP 2 から手拍子・ハイハット・主旋律 →
    スマホに並ぶ直前に盛り上げ → 「どん」で止めて和音だけ → 終わりの札は別の鳴らし方の和音。効果音は小さめに重ねる"""
    m = Mix(16.4); B = 0.5; T0 = 0.3
    bars = lambda t: PROG[int(round((t - T0) / 1.0)) % 4]
    # 和音の土台（弦）：出だしから「どん」の前まで
    t = T0
    while t < 12.3 - 1e-6:
        ch = CHORDS[bars(t)]; g = 0.30 if t < 2.3 else 0.15 if t < 5.3 else 0.16
        m.add(strings([ch[0], ch[2], ch[3]], 1.15, att=0.12, rel=0.25, cutoff=1800), t, g)
        t += 1.0
    # 分散和音（ずっと）とベース
    t = T0; k = 0
    while t < 12.3 - 1e-6:
        ch = CHORDS[bars(t - (k % 2) * B)]
        for j, n in enumerate([ch[1], ch[2], ch[3], ch[2]]):
            m.add(pluck(note(n) * 2, 0.4), t + j * B / 4, 0.34 if t < 2.3 else 0.14, (-0.45, 0.45)[j % 2])
        if t >= 2.3:
            m.add(pluck(note(ch[0]) / 2, 0.5, 0.55), t, 0.6)
            m.add(pluck(note(ch[0]), 0.3, 0.5), t + B / 2, 0.3)
        k += 1; t += B
    # ドラム：2.3 からキック、5.3 から手拍子とハイハット
    t = 2.3; k = 0
    while t < 12.3 - 1e-6:
        m.add(kick(), t, 0.85)
        m.add(hat(), t + B / 2, 0.16, -0.3)
        if t >= 5.3:
            if k % 2 == 1: m.add(clap(), t, 0.36, 0.1)
            m.add(hat(), t + B / 4, 0.08, 0.3); m.add(hat(), t + 3 * B / 4, 0.08, 0.3)
        k += 1; t += B
    # 主旋律（木琴のような音）：5.3 から。2秒のフレーズを、2回目は少し上へ
    PH = [[("F#5", 0), ("A5", 0.5), ("D6", 0.75), ("A5", 1.25), ("E5", 1.0 + 0.5), ("A5", 1.75)],
          [("F#5", 0), ("B5", 0.5), ("D6", 0.75), ("B5", 1.25), ("G5", 1.5), ("B5", 1.75)]]
    for bar_i, t in enumerate([5.3, 7.3, 9.3]):
        for n, d in PH[bar_i % 2]:
            m.add(mallet(note(n), 0.7), t + d, 0.22, 0.15)
    for n, d in (("A5", 0), ("B5", 0.25), ("D6", 0.5), ("E6", 0.75)): m.add(mallet(note(n), 0.6), 11.3 + d, 0.24, 0.15)   # 上がって「どん」へ
    for i in range(8): m.add(clap(), 11.3 + i * 0.125, 0.10 + 0.035 * i)                     # 盛り上げ
    m.add(whoosh(1.0), 11.3, 0.28)
    # 効果音（小さめ）
    m.add(pop(660), 0.2, 0.22); m.add(tick(1500), 1.5, 0.32); m.add(whoosh(0.6), 1.95, 0.34)
    for i in range(18): m.add(tick(3000), 4.0 + i * 0.052, 0.04)                             # 命令文を打つ
    for i in range(22): m.add(tick(1250 - 12 * i), 6.3 + i * 0.072, 0.13, (-0.6, 0.6)[i % 2])     # 赤にひっくり返る
    for i in range(3): m.add(pop(520 - 40 * i), 9.15 + i * 0.32, 0.22)                       # 使用あり
    # 「どん」→ 和音だけ → 終わりの札
    m.add(impact(), 12.27, 0.5)
    m.add(strings(["G2", "D3", "B3", "E4"], 1.5, att=0.05, rel=0.6, cutoff=2400), 12.3, 0.2)
    for n in ("B4", "E5", "A5"): m.add(soft(note(n), 1.6, 1.2), 12.3, 0.13)
    for n, d in (("D3", 0), ("A3", 0.07), ("F#4", 0.14), ("D5", 0.21)): m.add(soft(note(n), 2.4, 1.7), 13.8 + d, 0.2)
    m.add(strings(["D3", "A3", "F#4"], 2.4, att=0.3, rel=1.4, cutoff=1600), 13.8, 0.12)
    m.add(bell(note("F#6")), 14.05, 0.07); m.add(bell(note("D6")), 14.5, 0.05)
    master(m, "r11", fade_out=1.3)


def r12():
    """「開けても、開けても」（9.0秒。切れ目なくくり返す）。120 拍/分で、1つのドアが3秒＝6拍。
    v2（2026-12-11 運営「bgmもループするようにして」）：曲を止めずに9秒ずっと鳴らし、終わりからはみ出た余韻を頭に重ねる（くり返しても途切れない）。
    全員が振り向いた所は、太鼓と刻みを抜いて低い音と和音だけにする（気まずい間）。「ぽく、ぽく」はそのまま"""
    L = 9.0; m = Mix(L + 3.0); B = 0.5
    for seg in range(3):
        t0 = seg * 3.0; ch = CHORDS[PROG[(0, 1, 3)[seg]]]                            # 3つ目の和音から最初へ戻るとつながる
        for i in range(6):
            b = i * B; quiet = 2 <= i <= 4                                            # 1.0〜2.5秒が気まずい間
            m.add(pluck(note(ch[0]) / 2, 0.45, 0.55), t0 + b, 0.3 if quiet else 0.55)
            if quiet:
                if i == 2:
                    for n in ch[1:]: m.add(soft(note(n), 1.7, 0.9), t0 + b, 0.1)
                continue
            m.add(kick(), t0 + b, 0.8); m.add(hat(), t0 + b + B / 2, 0.16, -0.3)
            for j, n in enumerate([ch[1], ch[2], ch[3], ch[2]]): m.add(pluck(note(n) * 2, 0.35), t0 + b + j * B / 4, 0.15, (-0.4, 0.4)[j % 2])
        m.add(door_open(), t0 + 0.34, 0.6)                                          # 開ける
        m.add(mallet(note(("E5", "D5", "C#5")[seg]), 0.5), t0 + 0.98, 0.3)          # 間に入る直前の1音（だんだん下がる）
        m.add(tick(700), t0 + 1.5, 0.3); m.add(tick(520), t0 + (1.86 if seg < 2 else 1.75), 0.22)     # 気まずい間の「ぽく、ぽく」
        if seg == 2: m.add(tick(520), t0 + 2.0, 0.16)
        m.add(thud(), t0 + 2.32, 0.4)                                               # 閉める
        m.add(clap(), t0 + 2.75, 0.2, 0.1)
    n = int(L * SR)                                                                  # 9秒からはみ出た余韻を、頭に重ねる
    for ch_ in ("L", "R"):
        x = getattr(m, ch_); x[: len(x) - n] += x[n:]; setattr(m, ch_, x[:n])
    m.n = n
    master(m, "r12", fade_out=0)


def r13():
    """「この教室に、1人だけ」（v3・22.0秒）。カメラが止まらず流れるのに合わせて、曲も止めない。
    問い（軽い刻み）→ 3・2・1 の「こち、こち、こち」→ 答えで「ぽん」と明るい音 → 寝ている子をゆっくり見る所は太鼓を抜いて子守歌のような音 → 黒板へ寄る「しゅっ」
    → 第2問（1問目と同じく 3・2・1）→ 答え → 見つめ合う所は太鼓を抜いて「とく、とく」→ 目の中へ入る低い音 → アプリの画面が広がる所で明るく上がる → 終わりの札の和音"""
    D = 1.75; D2 = D + 2.5; D3 = D2 + 1.5; END = 13.6 + D3
    m = Mix(END + 2.65); B = 0.5; t = 0.2; k = 0
    while t < 13.3 + D3 - 1e-6:
        ch = CHORDS[PROG[(k // 2) % 4]]; sleep = 5.6 <= t < 6.2 + D; stare = 9.9 + D2 <= t < 10.2 + D3; dive = 10.2 + D3 <= t < 10.95 + D3
        if not dive:
            m.add(pluck(note(ch[0]) / 2, 0.5, 0.55), t, 0.32 if sleep or stare else 0.5)
            if stare: m.add(tick(300), t + 0.02, 0.3); m.add(tick(240), t + 0.2, 0.2)                     # とく、とく
            elif not sleep:
                for j, n in enumerate([ch[1], ch[3], ch[2], ch[3]]): m.add(pluck(note(n) * 2, 0.35), t + j * B / 4, 0.13, (-0.4, 0.4)[j % 2])
            elif k % 2 == 0: m.add(soft(note(ch[2]) * 2, 1.2, 0.7), t, 0.12); m.add(soft(note(ch[1]) * 2, 1.2, 0.7), t + B, 0.1)
            if t >= 4.4 and not sleep and not stare: m.add(hat(), t + B / 2, 0.14, -0.3)
            if 4.4 <= t < 5.6 or 8.9 + D2 <= t < 9.9 + D2 or t >= 10.95 + D3: m.add(kick(), t, 0.7)
            if t >= 10.95 + D3 and k % 2: m.add(clap(), t, 0.16, 0.1)
        k += 1; t += B
    for c0 in (2.2, 10.5):
        for i in range(3): m.add(tick(1100 - 120 * i), c0 + 0.73 * i, 0.4); m.add(tick(1600), c0 + 0.73 * i + 0.36, 0.14)      # 3・2・1（2回）
    m.add(whoosh(0.9), 4.45, 0.3)                                                    # 寝ている子へ回りこむ
    m.add(pop(880), 5.55, 0.4); m.add(bell(note("A5")), 5.6, 0.14); m.add(bell(note("D6")), 5.78, 0.1)    # ここ！
    m.add(whoosh(0.7), 6.3 + D, 0.36)                                                # 黒板へ
    m.add(thud(), 6.9 + D, 0.25)
    m.add(whoosh(0.9), 6.95 + D, 0.22)                                               # 引く
    for n, d in (("F#5", 0), ("A5", 0.18), ("B5", 0.36)): m.add(mallet(note(n), 0.6), 7.3 + D + d, 0.22)
    m.add(whoosh(0.8), 8.85 + D2, 0.28)                                              # こっちを見ている子へ
    m.add(pop(660), 9.95 + D2, 0.4); m.add(mallet(note("D5"), 0.8), 10.0 + D2, 0.25); m.add(mallet(note("C#5"), 0.8), 10.25 + D2, 0.22)   # ……見てた。
    m.add(drone(note("D2"), 0.7, swell=True), 10.3 + D3, 0.45); m.add(whoosh(0.6), 10.7 + D3, 0.3)      # 目の中へ → アプリの画面が広がる
    m.add(impact(), 10.98 + D3, 0.4)
    for i, n in enumerate(("D5", "F#5", "A5", "D6")): m.add(bell(note(n)), 11.0 + D3 + i * 0.09, 0.12)
    m.add(pop(990), 11.5 + D3, 0.3)                                                  # 「見てたのは、空き教室。」
    for n in ("D3", "A3", "F#4", "A4", "D5"): m.add(soft(note(n), 2.3, 1.6), END + 0.05, 0.17)
    m.add(bell(note("F#6")), END + 0.3, 0.08); m.add(bell(note("D6")), END + 0.75, 0.06)
    master(m, "r13", fade_out=1.2)


def r14():
    """「1つの輪から」（9.0秒。切れ目なくくり返す）。静かで上品に：やわらかい和音が1.5秒ごとに変わり、形が変わる所にだけ音を置く。
    輪の「ぽーん」→ ボタンになる「しゅっ」→ 押す「こつ」→ 札が並ぶ上がる音 → 画面に集まる「しゅっ・とん」→ ロゴで鐘。終わりの余韻を頭に重ねる（r12 と同じやり方）"""
    L = 9.0; m = Mix(L + 3.5); B = 0.5
    prog = ["D", "A", "Bm", "G", "D", "A"]
    for k, cn in enumerate(prog):
        t0 = k * 1.5; ch = CHORDS[cn]
        for n in ch: m.add(soft(note(n), 2.4, 1.3), t0, 0.11)
        m.add(soft(note(ch[0]) / 2, 2.2, 1.2), t0, 0.16)
        for j in range(3):
            t = t0 + j * B
            if 2.7 <= t < 6.5:
                m.add(kick(), t, 0.5); m.add(hat(), t + B / 2, 0.1, -0.3)
            for q, n in enumerate([ch[1], ch[3], ch[2], ch[3]]): m.add(pluck(note(n) * 2, 0.35), t + q * B / 4, 0.085 if t < 2.7 or t >= 6.5 else 0.12, (-0.4, 0.4)[q % 2])
    m.add(bell(note("A5")), 0.1, 0.1); m.add(bell(note("D6")), 0.46, 0.07)                       # 輪と波紋
    m.add(whoosh(0.7), 1.3, 0.22)                                                              # 輪 → ボタン
    m.add(tick(900), 2.6, 0.35); m.add(pop(880), 2.72, 0.32)                                   # 押す → はじける
    for i, n in enumerate(("D5", "F#5", "A5", "B5", "D6", "F#6", "A6", "B6", "D7")): m.add(mallet(note(n), 0.5), 2.76 + i * 0.045, 0.12, (-0.5 + i / 8))   # 札が並ぶ
    m.add(whoosh(0.8), 4.9, 0.24); m.add(thud(), 5.72, 0.22)                                   # 画面に集まる
    m.add(whoosh(0.6), 6.5, 0.2)                                                               # 画面 → 輪
    m.add(impact(), 7.2, 0.3)
    for i, n in enumerate(("D5", "A5", "D6", "F#6")): m.add(bell(note(n)), 7.22 + i * 0.1, 0.11)  # ロゴ
    m.add(whoosh(0.5), 8.35, 0.14)
    n = int(L * SR)
    for ch_ in ("L", "R"):
        x = getattr(m, ch_); x[: len(x) - n] += x[n:]; setattr(m, ch_, x[:n])
    m.n = n
    master(m, "r14", fade_out=0)


def r15():
    """「ロゴ、いろんな所へ」（v2・18.0秒）。明るく軽く。出だしは和音だけで静かに → ロゴが飛ぶ所で「しゅっ」、着く所で「ぽん」と1音ずつ上がっていく
    → スマホでアプリが開く所は「こつ・ぱっ」→ 3人の上で和音がひらく → 終わりの札"""
    m = Mix(18.0); B = 0.5; t = 0.0; k = 0
    for n in ("D3", "A3", "F#4", "A4"): m.add(soft(note(n), 2.6, 1.4), 0.05, 0.15)                 # 出だし：ロゴだけ
    m.add(bell(note("D6")), 0.2, 0.08); m.add(bell(note("A5")), 0.7, 0.06)
    t = 1.5
    while t < 15.0 - 1e-6:
        ch = CHORDS[PROG[(k // 2) % 4]]
        m.add(pluck(note(ch[0]) / 2, 0.5, 0.55), t, 0.45)
        for j, n in enumerate([ch[1], ch[3], ch[2], ch[3]]): m.add(pluck(note(n) * 2, 0.35), t + j * B / 4, 0.12, (-0.4, 0.4)[j % 2])
        if t >= 2.5: m.add(kick(), t, 0.6); m.add(hat(), t + B / 2, 0.13, -0.3)
        if t >= 9.0 and k % 2: m.add(clap(), t, 0.16, 0.1)
        k += 1; t += B
    for t0 in (1.67, 3.58, 6.25, 8.17, 10.08, 12.08): m.add(whoosh(0.85), t0, 0.25)                # 飛ぶ
    for i, (t0, n) in enumerate(((2.58, "D5"), (4.58, "E5"), (7.25, "F#5"), (9.08, "A5"), (11.08, "B5"), (13.25, "D6"))):   # 着く（だんだん上がる）
        m.add(pop(620 + 80 * i), t0, 0.34); m.add(mallet(note(n), 0.7), t0 + 0.03, 0.25); m.add(bell(note(n) * 2), t0 + 0.05, 0.06)
    m.add(tick(900), 5.1, 0.3); m.add(pop(990), 5.2, 0.3)                                         # アプリが開く
    for i, n in enumerate(("A5", "D6", "F#6")): m.add(bell(note(n)), 5.24 + i * 0.07, 0.08)
    for i, n in enumerate(("D5", "F#5", "A5", "D6")): m.add(bell(note(n)), 13.3 + i * 0.08, 0.1)   # 3人の上でひらく
    m.add(whoosh(0.6), 14.6, 0.3); m.add(impact(), 15.25, 0.4)                                    # 手前へ → 札
    for n in ("D3", "A3", "F#4", "A4", "D5"): m.add(soft(note(n), 2.5, 1.6), 15.4, 0.17)
    m.add(bell(note("F#6")), 15.7, 0.08); m.add(bell(note("D6")), 16.15, 0.06)
    master(m, "r15", fade_out=1.2)


def r16():
    """「アプリの CM」（18.0秒）。r15 と同じ明るい音。ロゴが飛ぶ／着く所とアプリが開く所を新しい流れに合わせ、画面に寄っている間（5〜9秒）は拍を足して前へ進む感じに"""
    m = Mix(18.0); B = 0.5; t = 0.0; k = 0
    for n in ("D3", "A3", "F#4", "A4"): m.add(soft(note(n), 2.6, 1.4), 0.05, 0.15)
    m.add(bell(note("D6")), 0.2, 0.08); m.add(bell(note("A5")), 0.7, 0.06)
    t = 1.5
    while t < 15.0 - 1e-6:
        ch = CHORDS[PROG[(k // 2) % 4]]
        m.add(pluck(note(ch[0]) / 2, 0.5, 0.55), t, 0.45)
        for j, n in enumerate([ch[1], ch[3], ch[2], ch[3]]): m.add(pluck(note(n) * 2, 0.35), t + j * B / 4, 0.12, (-0.4, 0.4)[j % 2])
        if t >= 2.5: m.add(kick(), t, 0.6); m.add(hat(), t + B / 2, 0.13, -0.3)
        if t >= 5.0 and k % 2: m.add(clap(), t, 0.16, 0.1)
        k += 1; t += B
    for t0 in (1.85, 9.35, 11.35): m.add(whoosh(0.85), t0, 0.25)                                    # 飛ぶ
    for i, (t0, n) in enumerate(((3.0, "D5"), (10.33, "A5"), (12.5, "D6"))):                        # 着く
        m.add(pop(620 + 120 * i), t0, 0.34); m.add(mallet(note(n), 0.7), t0 + 0.03, 0.25); m.add(bell(note(n) * 2), t0 + 0.05, 0.06)
    m.add(tick(900), 3.9, 0.3); m.add(pop(990), 4.0, 0.3)                                          # アプリが開く
    for i, n in enumerate(("A5", "D6", "F#6")): m.add(bell(note(n)), 4.04 + i * 0.07, 0.08)
    m.add(whoosh(0.5), 4.3, 0.18)                                                                  # 画面へ寄る
    for i, n in enumerate(("F#5", "A5", "D6")): m.add(bell(note(n)), 7.1 + i * 0.09, 0.07)          # 「ひと目でわかる」
    m.add(pop(880), 8.85, 0.25)                                                                    # 画面からロゴが出る
    for i, n in enumerate(("D5", "F#5", "A5", "D6")): m.add(bell(note(n)), 12.55 + i * 0.08, 0.1)   # 3人の上でひらく
    m.add(whoosh(0.6), 14.6, 0.3); m.add(impact(), 15.25, 0.4)
    for n in ("D3", "A3", "F#4", "A4", "D5"): m.add(soft(note(n), 2.5, 1.6), 15.4, 0.17)
    m.add(bell(note("F#6")), 15.7, 0.08); m.add(bell(note("D6")), 16.15, 0.06)
    master(m, "r16", fade_out=1.2)


def r19():
    """「バトン」（18.0秒。切れ目なくくり返す）。120 拍/分で、1人が6秒＝12拍。和音は3拍ごとに D→A→Bm→G。
    廊下（はじめの 2.67秒）は太鼓と刻みで歩く感じ、すれ違いで はねる所に高い2音、ドアが閉まる音。
    教室（のこり）は太鼓を抜いて、やわらかい和音と少しの刻みだけ（ひと息）。終わりからはみ出た余韻は頭に重ねる"""
    L = 18.0; m = Mix(L + 3.0); B = 0.5
    for seg in range(3):
        t0 = seg * 6.0
        for i in range(12):
            b = t0 + i * B; ch = CHORDS[PROG[i // 3]]; hall = i < 5
            m.add(pluck(note(ch[0]) / 2, 0.45, 0.55), b, 0.5 if hall else 0.3)
            if hall:
                m.add(kick(), b, 0.7); m.add(hat(), b + B / 2, 0.15, -0.3)
                for j, n in enumerate([ch[1], ch[2], ch[3], ch[2]]): m.add(pluck(note(n) * 2, 0.35), b + j * B / 4, 0.14, (-0.4, 0.4)[j % 2])
            else:
                if i % 3 == 0 or i == 5:
                    for n in ch[1:]: m.add(soft(note(n), 1.6, 0.9), b, 0.09)
                m.add(pluck(note(ch[(i % 3) + 1]) * 2, 0.5), b + B / 2, 0.12, (-0.3, 0.3)[i % 2])
        hi = (("A5", "D6"), ("B5", "E6"), ("C#6", "F#6"))[seg]                        # はねる所（1人ごとに少し上がる）
        m.add(mallet(note(hi[0]), 0.5), t0 + 0.72, 0.3); m.add(mallet(note(hi[1]), 0.6), t0 + 0.98, 0.32)
        m.add(thud(), t0 + 2.2, 0.32); m.add(clap(), t0 + 5.75, 0.16, 0.1)            # ドアが閉まる／次の子へ
    n = int(L * SR)
    for ch_ in ("L", "R"):
        x = getattr(m, ch_); x[: len(x) - n] += x[n:]; setattr(m, ch_, x[:n])
    m.n = n
    master(m, "r19", fade_out=0)


def r20():
    """「時間割だけじゃ、分からない。」（18.5秒）。2026-12-15 に作り直した2つ目の曲（運営者「音楽だけ新しいのに」）。
    はねるリズムの、ぬき足さし足のコメディ調（ハ長調、120 拍/分、8分音符は 2:1 ではねる）。
    廊下（0〜2.5）は木琴のメロディと はじく低音・指ぱっちん → あれ…（3〜5）は弦がふるえて半音ずつ上がる →
    じろり（5.7）でティンパニと低い弦 → びっくり（7.15）で木琴がかけ下りる →
    実画面（8.5〜12.5）はチェレスタのメロディ、枠（9.8）に鈴 → となりへ（12.5〜15）は廊下のメロディを高く →
    ひと息（15.3〜）は弦のあたたかい和音とチェレスタ"""
    m = Mix(18.5); B = 0.5; S = B * 2 / 3                                         # S＝はねた裏拍の位置
    def bass(n, t, g=0.5): m.add(pluck(note(n), 0.5, 0.5), t, g)
    def xyl(n, t, g=0.26, pan=0.15): m.add(mallet(note(n), 0.5), t, g, pan)
    def snap(t): m.add(clap(), t, 0.1, -0.25)
    def tiptoe(t0, tune, line, up=0):
        k = 2 ** (up / 12)
        for i, n in enumerate(line):                                               # 低音：1拍ごと
            m.add(pluck(note(n) * k, 0.5, 0.5), t0 + i * B, 0.5)
            if i % 2 == 1: snap(t0 + i * B)
            m.add(hat(), t0 + i * B + S, 0.1, 0.3)
        for n, beat, sw in tune:                                                   # メロディ：(音, 拍, 裏拍か)
            m.add(mallet(note(n) * k, 0.5), t0 + beat * B + (S if sw else 0), 0.26, 0.15)
    LINE = ["C2", "E2", "G2", "A2", "C3"]
    TUNE = [("E5", 0, 0), ("G5", 0, 1), ("E5", 1, 0), ("C5", 1, 1), ("D5", 2, 0), ("E5", 2, 1), ("G5", 3, 0), ("C6", 4, 0)]
    tiptoe(0.0, TUNE, LINE); m.add(thud(), 2.3, 0.3)                               # 廊下 → ドア
    for k, ch in enumerate((("D3", "A3", "D4"), ("Eb3", "Bb3", "Eb4"), ("E3", "B3", "E4"), ("F3", "C4", "F4"))):   # あれ…
        s_ = strings(ch, 0.62, att=0.08, rel=0.12, cutoff=1800)
        t_ = np.arange(len(s_)) / SR
        m.add(s_ * (0.6 + 0.4 * np.sin(2 * np.pi * 11 * t_)), 3.0 + k * 0.6, 0.15)
    xyl("A4", 3.3, 0.16, -0.2); xyl("G#4", 4.5, 0.14, -0.2)
    for k in range(3): m.add(pluck(note("C#2"), 0.4, 0.6), 5.1 + k * 0.2, 0.3 + 0.08 * k)               # じろり
    m.add(timp(note("D2")), 5.7, 0.5); m.add(strings(("D2", "A2", "D3", "G#3"), 1.5, att=0.03, rel=0.6, cutoff=900), 5.7, 0.2)
    m.add(timp(note("D2")), 6.5, 0.22)
    xyl("G5", 7.1, 0.3); xyl("C6", 7.22, 0.32)                                     # びっくり
    for k, n in enumerate(("B5", "A5", "G5", "F5", "E5", "D5", "C5", "G4")): xyl(n, 7.5 + k * 0.09, 0.2, (-0.4, 0.4)[k % 2])
    m.add(pluck(note("C2"), 0.6, 0.6), 8.25, 0.45)
    CH = [("C3", "G3", "E4"), ("A2", "E3", "C4"), ("F2", "C3", "A3"), ("G2", "D3", "B3")]               # 実画面
    for i, ch in enumerate(CH):
        t = 8.5 + i * 2 * B
        m.add(strings(ch, 1.05, att=0.15, rel=0.3, cutoff=1600), t, 0.1); bass(ch[0].replace("3", "2") if ch[0][1] == "3" else ch[0], t, 0.34)
        m.add(hat(), t + B + S, 0.07, 0.3)
    for n, t in (("E5", 8.5), ("G5", 9.0), ("C6", 9.5), ("A5", 10.0), ("C6", 10.5 + S), ("A5", 11.0), ("G5", 11.5), ("D5", 12.0)):
        m.add(celesta(note(n), 1.2), t, 0.13, -0.15)
    m.add(bell(note("E6")), 9.8, 0.09); m.add(bell(note("G6")), 9.95, 0.07)
    tiptoe(12.5, TUNE, LINE, up=2); m.add(thud(), 15.0, 0.26)                      # となりへ（全音上）
    m.add(strings(("C3", "G3", "E4", "G4", "C5"), 3.2, att=0.5, rel=1.4, cutoff=2000), 15.3, 0.15)     # ひと息
    for k, n in enumerate(("G4", "C5", "E5", "G5")): m.add(celesta(note(n)), 15.6 + k * 0.22, 0.12, (-0.3, 0.3)[k % 2])
    m.add(celesta(note("C6"), 2.0), 17.0, 0.14); m.add(bell(note("C7")), 17.0, 0.04)
    master(m, "r20", fade_out=1.2)


def r21():
    """「ちいさな校舎ツアー」（13.0秒）。オルゴールのような3拍子（ハ長調、1拍 0.4秒）。
    窓が灯る所（r21_tour.py の LIT のコマ ÷ 24）に、上がっていく鈴。最後に子が「ひょこっ」と出る所（10.1秒）に木琴2音"""
    m = Mix(13.0); B = 0.4
    CH = [("C3", "E4", "G4"), ("A2", "E4", "A4"), ("F2", "F4", "A4"), ("G2", "D4", "G4")]
    TUNE = ["E5", "G5", "C6", "B5", "G5", "E5", "A5", "C6", "F5", "D5", "G5", "B5"]
    i = 0; t = 0.0
    while t < 12.2:
        ch = CH[(i // 3) % 4]
        if i % 3 == 0: m.add(pluck(note(ch[0]), 0.7, 0.5), t, 0.4)
        else: m.add(celesta(note(ch[1]), 0.8), t, 0.07, -0.3); m.add(celesta(note(ch[2]), 0.8), t, 0.07, 0.3)
        m.add(celesta(note(TUNE[i % 12]), 1.0), t, 0.17, (-0.15, 0.15)[i % 2]); i += 1; t += B
    for k, f in enumerate((56, 80, 96, 102, 120, 138, 150, 176, 186, 198, 206)):          # 窓が灯る
        n = ("C6", "D6", "E6", "G6", "A6", "C7", "D7", "E6", "G6", "A6", "C7")[k]
        m.add(bell(note(n)), f / 24, 0.085, (-0.3, 0.3)[k % 2])
    m.add(mallet(note("G5"), 0.4), 10.1, 0.28); m.add(mallet(note("C6"), 0.5), 10.24, 0.3)   # ひょこっ
    m.add(strings(("C3", "G3", "E4", "G4"), 2.6, att=0.4, rel=1.2, cutoff=2000), 10.4, 0.12)
    master(m, "r21", fade_out=1.0)


def r22():
    """「またね」（19.0秒。2026-12-16 に、真っ暗な終わりの画面のあとに「おまけ」で窓が灯る形へ変更）。ありがとうの場面はあたたかい弦とオルゴール、先生の「じろり」は低い太鼓、「にこっ」で木琴。
    あかりが消える所（10.6・11.0・11.4秒）に小さな音が下がっていく。終わりの画面（12.9〜15秒）は終わった感じの和音、そのあと1秒ほど無音。
    おまけの場面で窓がひとつ灯る所（16.2 ちらちら・16.6 ぽっ）に鈴。最後は終わりきらない和音（ソの和音）で止めて、つづきがありそうな余韻にする"""
    m = Mix(19.0); B = 0.5
    CH = [("C3", "G3", "E4", "G4"), ("A2", "E3", "C4", "E4"), ("F2", "C3", "A3", "F4"), ("G2", "D3", "B3", "G4")]
    for i in range(8):                                                             # 0〜4：ありがとう
        t = i * B; ch = CH[(i // 2) % 4]
        if i % 2 == 0: m.add(strings(ch, 1.1, att=0.15, rel=0.3, cutoff=1800), t, 0.13); m.add(pluck(note(ch[0]), 0.6, 0.5), t, 0.36)
        m.add(celesta(note(("E5", "G5", "C6", "A5", "A5", "C6", "B5", "G5")[i]), 1.0), t, 0.16, (-0.2, 0.2)[i % 2])
        m.add(celesta(note(ch[3]) * 2, 0.6), t + B / 2, 0.07)
    m.add(timp(note("D2")), 4.1, 0.45); m.add(strings(("D2", "A2", "G#3"), 1.3, att=0.03, rel=0.5, cutoff=900), 4.1, 0.16)    # じろり
    m.add(mallet(note("E5"), 0.4), 5.6, 0.28); m.add(mallet(note("G5"), 0.4), 5.74, 0.28); m.add(mallet(note("C6"), 0.6), 5.88, 0.3)  # にこっ
    for i in range(6):                                                             # 6〜10：おじぎ
        t = 6.2 + i * 2 * B * 0.66; ch = CH[i % 4]
        m.add(strings(ch, 1.4, att=0.25, rel=0.5, cutoff=1900), t, 0.14); m.add(celesta(note(ch[3]) * 2, 1.2), t + 0.33, 0.12, (-0.2, 0.2)[i % 2])
    for k, (t, n) in enumerate(((10.58, "G5"), (11.0, "E5"), (11.42, "C5"))):       # あかりが消える
        m.add(tick(), t, 0.12); m.add(celesta(note(n), 1.4), t, 0.13)
    for n in ("C3", "G3", "E4", "G4", "C5"): m.add(soft(note(n), 2.6, 1.3), 12.85, 0.13)             # 終わりの画面：終わった感じの和音（ド）
    m.add(celesta(note("E5"), 1.6), 13.3, 0.12); m.add(celesta(note("C5"), 2.0), 13.8, 0.12)
    # 15.0〜16.1 はほぼ無音（終わったと思わせる）。おまけの場面：窓がひとつ灯る
    for t in (16.18, 16.35): m.add(bell(note("G6")), t, 0.04)                                       # ちらちら
    m.add(bell(note("G6")), 16.56, 0.1); m.add(celesta(note("G5"), 2.2), 16.56, 0.16)                # ぽっ
    m.add(strings(("G2", "D3", "B3", "D4", "G4"), 2.5, att=0.9, rel=0.6, cutoff=2000), 16.5, 0.11)   # 終わりきらない和音
    master(m, "r22", fade_out=1.3)


def r23():
    """「空き教室の出しかた」（13.0秒）。つまびく音と木琴の、かるい4拍子（ト長調、1拍 0.375秒）。
    ブロックが置かれる所（r23_how.py：6＋3×n コマ）に小さな「こと」、わくが止まる所（5.6秒）に木琴、旗が立つ所（6.7・7.5秒）に鈴、
    小さな子が降りる所（8.2秒）と、最後に子が顔を出す所（10.1秒）に木琴2音（r21 と同じ音型にしない：こちらは下から上へ3度）"""
    m = Mix(13.0); B = 0.375
    CH = [("G2", "B3", "D4"), ("E2", "B3", "E4"), ("C3", "C4", "E4"), ("D3", "A3", "D4")]
    TUNE = ["B4", "D5", "G5", "D5", "E5", "G5", "B5", "G5", "E5", "G5", "C6", "G5", "A5", "F#5", "D5", "F#5"]
    i = 0; t = 0.0
    while t < 12.3:
        ch = CH[(i // 4) % 4]
        if i % 4 == 0: m.add(pluck(note(ch[0]), 0.8, 0.5), t, 0.38)
        if i % 2 == 1: m.add(pluck(note(ch[1]), 0.4, 0.8), t, 0.1, -0.3); m.add(pluck(note(ch[2]), 0.4, 0.8), t, 0.1, 0.3)
        if t < 9.6 or i % 2 == 0: m.add(mallet(note(TUNE[i % 16]), 0.5), t, 0.15, (-0.15, 0.15)[i % 2])
        i += 1; t += B
    for n in range(18): m.add(tick(1500 + 90 * (n % 5)), (6 + n * 3 + 7) / 24, 0.07, (-0.3, 0.3)[n % 2])     # ブロックが「こと」
    m.add(mallet(note("D6"), 0.6), 5.62, 0.24)                                                            # わくが止まる
    m.add(bell(note("G6")), 6.7, 0.09, -0.2); m.add(bell(note("B6")), 7.5, 0.09, 0.2)                       # 旗
    m.add(mallet(note("G5"), 0.4), 8.2, 0.2)
    m.add(mallet(note("B5"), 0.4), 10.1, 0.26); m.add(mallet(note("D6"), 0.5), 10.24, 0.28)                # ひょこっ
    m.add(strings(("G2", "D3", "B3", "G4"), 2.4, att=0.4, rel=1.1, cutoff=2000), 10.5, 0.11)
    master(m, "r23", fade_out=1.0)


def r24():
    """「あけましておめでとうございます」（12.0秒）。お正月らしい、ゆっくりした五音（レ・ミ・ソ・ラ・シ）のつまびき。既存の曲のふしは使わない。
    夜明け前は低い弦だけ → 日がのぼる所（2〜6秒）で弦がふくらむ → おじぎ（8.6秒）に鈴をひとつ → 最後はレの和音で静かに終わる"""
    m = Mix(12.0)
    m.add(strings(("D2", "A2"), 3.2, att=1.2, rel=1.0, cutoff=900), 0.0, 0.14)
    m.add(strings(("D2", "A2", "D3", "A3", "E4"), 4.6, att=1.8, rel=1.4, cutoff=2100), 1.8, 0.15)
    T = [(0.5, "A4"), (1.3, "D5"), (2.2, "E5"), (2.6, "G5"), (3.0, "A5"), (3.9, "B5"), (4.3, "A5"), (4.7, "G5"), (5.5, "E5"), (6.3, "D5"), (6.7, "E5"), (7.1, "G5"), (7.9, "A5")]
    for k, (t, n) in enumerate(T):
        m.add(pluck(note(n), 1.5, 0.9), t, 0.26, (-0.2, 0.2)[k % 2]); m.add(pluck(note(n) / 2, 1.2, 0.6), t + 0.02, 0.1)
    for t, n in ((2.2, "D3"), (3.9, "G2"), (5.5, "A2"), (7.1, "D3")): m.add(pluck(note(n), 1.6, 0.5), t, 0.3)
    m.add(bell(note("D6")), 8.62, 0.1); m.add(strings(("G2", "D3", "B3", "E4"), 2.0, att=0.5, rel=0.8, cutoff=1800), 8.4, 0.12)
    for k, (t, n) in enumerate(((9.3, "B5"), (9.7, "A5"), (10.1, "E5"))): m.add(pluck(note(n), 1.4, 0.9), t, 0.22, (-0.2, 0.2)[k % 2])
    for n in ("D3", "A3", "D4", "F#4", "A4"): m.add(soft(note(n), 2.2, 1.2), 10.7, 0.11)
    m.add(pluck(note("D5"), 1.8, 0.9), 10.75, 0.24)
    master(m, "r24", fade_out=1.2)


def r26():
    """「まちがい探し」（14.0秒）。考える時間（1.2〜10.0秒）は時計のような「こち、こち」と低いつまびき、残り2秒で少し急ぐ。
    こたえ（10.5秒から 0.55秒おき）は木琴が1つずつ上がり、最後に和音"""
    m = Mix(14.0)
    m.add(mallet(note("E5"), 0.4), 0.15, 0.2); m.add(mallet(note("A5"), 0.5), 0.33, 0.22)
    t = 1.2; i = 0
    while t < 10.0:
        m.add(tick(1700 if i % 2 == 0 else 1300), t, 0.09, (-0.25, 0.25)[i % 2])
        if i % 4 == 0: m.add(pluck(note(("A2", "F2", "C3", "E2")[(i // 4) % 4]), 0.9, 0.5), t, 0.3)
        if i % 4 == 2: m.add(pluck(note(("E4", "C4", "G4", "B3")[(i // 4) % 4]), 0.5, 0.8), t, 0.1, 0.2)
        i += 1; t += 0.5 if t < 8.0 else 0.25
    m.add(bell(note("A5")), 10.2, 0.1)
    for k, n in enumerate(("C5", "E5", "G5", "B5", "D6")): m.add(mallet(note(n), 0.5), 10.5 + k * 0.55, 0.24, (-0.2, 0.2)[k % 2])
    m.add(strings(("C3", "G3", "E4", "B4"), 2.2, att=0.4, rel=1.0, cutoff=2200), 12.9, 0.12); m.add(bell(note("E6")), 13.0, 0.08)
    master(m, "r26", fade_out=0.8)


def r27():
    """「ちいさな駿河台の冬」（11.0秒）。雪の日の、ゆっくりした3拍子（ニ長調）。鈴は雪のつぶ。
    雪だるまができる所（7.0秒）に木琴が2つ上がり、ころぶ所（8.6秒）は下がる3音と低い「どん」、最後は弦でやさしく終わる"""
    m = Mix(11.0); B = 0.5
    CH = [("D3", "F#4", "A4"), ("B2", "F#4", "B4"), ("G2", "G4", "B4"), ("A2", "E4", "A4")]
    TUNE = ["F#5", "A5", "D6", "B5", "A5", "F#5", "G5", "B5", "D6", "C#6", "A5", "E5"]
    i = 0; t = 0.3
    while t < 6.8:
        ch = CH[(i // 3) % 4]
        if i % 3 == 0: m.add(pluck(note(ch[0]), 1.2, 0.5), t, 0.3)
        else: m.add(soft(note(ch[1]), 0.8, 0.6), t, 0.07, -0.25); m.add(soft(note(ch[2]), 0.8, 0.6), t, 0.07, 0.25)
        m.add(bell(note(TUNE[i % 12])), t, 0.07, (-0.3, 0.3)[i % 2]); i += 1; t += B
    m.add(strings(("D3", "A3", "F#4"), 6.4, att=1.5, rel=1.2, cutoff=1700), 0.2, 0.1)
    m.add(mallet(note("A5"), 0.4), 7.0, 0.24); m.add(mallet(note("D6"), 0.6), 7.16, 0.26)                 # できた！
    for k, n in enumerate(("B5", "G5", "E5")): m.add(mallet(note(n), 0.3), 8.55 + k * 0.1, 0.2)          # つるっ
    m.add(pluck(note("D2"), 0.6, 0.3), 8.95, 0.42)                                                       # どん
    m.add(strings(("G2", "D3", "B3", "D4"), 1.6, att=0.3, rel=0.7, cutoff=1800), 9.3, 0.1)
    for n in ("D3", "A3", "D4", "F#4"): m.add(soft(note(n), 1.8, 1.0), 10.0, 0.1)
    m.add(bell(note("D6")), 10.2, 0.09)
    master(m, "r27", fade_out=0.8)


def r25():
    """「机の上のピタゴラ装置」v2（10.6秒）。曲というより、しかけの音。音の場所は物理の計算の結果（blender/r25_events.json）に合わせる：
    ビー玉が当たる 36コマ、消しゴムが倒れはじめる 37・41・45・（子 47）・54・61・73 コマ、シーソー 85、玉がいちばん高い所 98、屋上 182。
    消しゴムが次に当たるたびに木琴が1音ずつ上がり（子の所だけ半音ずれる）、玉がタワーを回る間は鈴が上がり続け、受けとる所で和音、旗に鈴"""
    m = Mix(10.6); F = 1 / 24
    for k in range(14): m.add(tick(1200 + 70 * k), 0.15 + 1.3 * (k / 14) ** 0.6, 0.05 + 0.003 * k, (-0.3, 0.3)[k % 2])   # 転がる（だんだん速く）
    m.add(mallet(note("G4"), 0.3), 36 * F, 0.24)                                                                         # こつん
    for i, (f, n) in enumerate(zip((41, 45, 47, 54, 61, 73, 85), ("C5", "D5", "D#5", "F#5", "G5", "A5", "B5"))):
        m.add(mallet(note(n), 0.4), f * F, 0.22, -0.3 + 0.1 * i); m.add(tick(900), f * F, 0.06)
    m.add(pluck(note("C3"), 0.8, 0.5), 1.55, 0.2); m.add(pluck(note("G2"), 0.8, 0.5), 2.5, 0.2)
    m.add(pluck(note("C2"), 0.7, 0.3), 87 * F, 0.42); m.add(mallet(note("C6"), 0.5), 90 * F, 0.26)                         # シーソー → とぶ
    N = 22; t0 = 98 * F
    for k in range(N):                                                                                                 # タワーのまわりを2周
        f = note("C5") * 2 ** ((k * 2 % 24) / 24 + k / N); m.add(bell(f), t0 + 0.1 + 3.2 * k / N, 0.05, 0.6 * math.sin(k * 0.57))
    m.add(strings(("C3", "G3", "E4"), 3.6, att=1.6, rel=0.5, cutoff=1500), t0, 0.1)
    t1 = 182 * F
    for n in ("C4", "E4", "G4", "C5", "E5"): m.add(soft(note(n), 2.4, 1.2), t1, 0.11)                                   # 受けとった
    m.add(mallet(note("G5"), 0.5), t1, 0.26); m.add(mallet(note("C6"), 0.7), t1 + 0.15, 0.28)
    m.add(bell(note("E6")), t1 + 0.45, 0.1, -0.2); m.add(bell(note("G6")), t1 + 0.85, 0.1, 0.2)                          # 旗
    m.add(strings(("C3", "G3", "E4", "G4"), 1.8, att=0.4, rel=0.9, cutoff=2000), t1 + 1.0, 0.1)
    master(m, "r25", fade_out=1.0)


def r26():
    """「まちがい探し」（14.0秒）。考える時間（1.2〜10.0秒）は時計のような「こち、こち」と低いつまびき、残り2秒で少し急ぐ。
    こたえ（10.5秒から 0.55秒おき）は木琴が1つずつ上がり、最後に和音"""
    m = Mix(14.0)
    m.add(mallet(note("E5"), 0.4), 0.15, 0.2); m.add(mallet(note("A5"), 0.5), 0.33, 0.22)
    t = 1.2; i = 0
    while t < 10.0:
        m.add(tick(1700 if i % 2 == 0 else 1300), t, 0.09, (-0.25, 0.25)[i % 2])
        if i % 4 == 0: m.add(pluck(note(("A2", "F2", "C3", "E2")[(i // 4) % 4]), 0.9, 0.5), t, 0.3)
        if i % 4 == 2: m.add(pluck(note(("E4", "C4", "G4", "B3")[(i // 4) % 4]), 0.5, 0.8), t, 0.1, 0.2)
        i += 1; t += 0.5 if t < 8.0 else 0.25
    m.add(bell(note("A5")), 10.2, 0.1)
    for k, n in enumerate(("C5", "E5", "G5", "B5", "D6")): m.add(mallet(note(n), 0.5), 10.5 + k * 0.55, 0.24, (-0.2, 0.2)[k % 2])
    m.add(strings(("C3", "G3", "E4", "B4"), 2.2, att=0.4, rel=1.0, cutoff=2200), 12.9, 0.12); m.add(bell(note("E6")), 13.0, 0.08)
    master(m, "r26", fade_out=0.8)


def r27():
    """「ちいさな駿河台の冬」（11.0秒）。雪の日の、ゆっくりした3拍子（ニ長調）。鈴は雪のつぶ。
    雪だるまができる所（7.0秒）に木琴が2つ上がり、ころぶ所（8.6秒）は下がる3音と低い「どん」、最後は弦でやさしく終わる"""
    m = Mix(11.0); B = 0.5
    CH = [("D3", "F#4", "A4"), ("B2", "F#4", "B4"), ("G2", "G4", "B4"), ("A2", "E4", "A4")]
    TUNE = ["F#5", "A5", "D6", "B5", "A5", "F#5", "G5", "B5", "D6", "C#6", "A5", "E5"]
    i = 0; t = 0.3
    while t < 6.8:
        ch = CH[(i // 3) % 4]
        if i % 3 == 0: m.add(pluck(note(ch[0]), 1.2, 0.5), t, 0.3)
        else: m.add(soft(note(ch[1]), 0.8, 0.6), t, 0.07, -0.25); m.add(soft(note(ch[2]), 0.8, 0.6), t, 0.07, 0.25)
        m.add(bell(note(TUNE[i % 12])), t, 0.07, (-0.3, 0.3)[i % 2]); i += 1; t += B
    m.add(strings(("D3", "A3", "F#4"), 6.4, att=1.5, rel=1.2, cutoff=1700), 0.2, 0.1)
    m.add(mallet(note("A5"), 0.4), 7.0, 0.24); m.add(mallet(note("D6"), 0.6), 7.16, 0.26)                 # できた！
    for k, n in enumerate(("B5", "G5", "E5")): m.add(mallet(note(n), 0.3), 8.55 + k * 0.1, 0.2)          # つるっ
    m.add(pluck(note("D2"), 0.6, 0.3), 8.95, 0.42)                                                       # どん
    m.add(strings(("G2", "D3", "B3", "D4"), 1.6, att=0.3, rel=0.7, cutoff=1800), 9.3, 0.1)
    for n in ("D3", "A3", "D4", "F#4"): m.add(soft(note(n), 1.8, 1.0), 10.0, 0.1)
    m.add(bell(note("D6")), 10.2, 0.09)
    master(m, "r27", fade_out=0.8)


def r25():
    """「机の上のピタゴラ装置」（12.5秒）。曲というより、しかけの音。ビー玉が転がる間は小さな刻み、消しゴムが倒れるたびに木琴が1音ずつ上がる
    （r25_pita.py：62＋10×n コマで倒れはじめ、約12コマ後に当たる）。列にまぎれた子（4つ目）は半音ずれた音。
    シーソー（5.6秒）で低い音、玉がタワーを回る間（5.75〜9.25秒）は鈴が上がり続け、受けとる所（9.25秒）で和音、旗（9.6秒）に鈴"""
    m = Mix(12.5)
    for k in range(16): m.add(tick(1200 + 60 * k), 0.2 + 2.0 * (k / 16) ** 0.6, 0.05 + 0.003 * k, (-0.3, 0.3)[k % 2])   # 転がる（だんだん速く）
    m.add(mallet(note("G4"), 0.3), 2.58, 0.24)                                                                          # こつん
    SC = ["C5", "D5", "E5", "F#5", "G5", "A5", "B5"]
    for i, n in enumerate(SC):
        t = (62 + 10 * i + 11) / 24; m.add(mallet(note(n), 0.4), t, 0.22, -0.3 + 0.1 * i); m.add(tick(900), t, 0.06)
    m.add(pluck(note("C3"), 0.8, 0.5), 3.0, 0.2); m.add(pluck(note("G2"), 0.8, 0.5), 4.3, 0.2)
    m.add(pluck(note("C2"), 0.7, 0.3), 5.62, 0.42); m.add(mallet(note("C6"), 0.5), 5.76, 0.26)                          # シーソー → とぶ
    N = 22
    for k in range(N):                                                                                                 # タワーのまわりを2周
        f = note("C5") * 2 ** ((k * 2 % 24) / 24 + k / N); m.add(bell(f), 5.9 + 3.2 * k / N, 0.05, 0.6 * math.sin(k * 0.57))
    m.add(strings(("C3", "G3", "E4"), 3.6, att=1.6, rel=0.5, cutoff=1500), 5.8, 0.1)
    for n in ("C4", "E4", "G4", "C5", "E5"): m.add(soft(note(n), 2.4, 1.2), 9.25, 0.11)                                 # 受けとった
    m.add(mallet(note("G5"), 0.5), 9.25, 0.26); m.add(mallet(note("C6"), 0.7), 9.4, 0.28)
    m.add(bell(note("E6")), 9.7, 0.1, -0.2); m.add(bell(note("G6")), 10.1, 0.1, 0.2)                                    # 旗
    m.add(strings(("C3", "G3", "E4", "G4"), 2.0, att=0.4, rel=1.0, cutoff=2000), 10.3, 0.1)
    master(m, "r25", fade_out=1.0)


def r31():
    """「空きコマ、あるある。」空きコマの住人たち版（12.0秒。切れ目なくくり返す）。120拍/分、1つのドアが3秒＝6拍。リール17（r12）と同じく、
    振り向かれた所は伴奏を抜く。ドアごとに音を変える：①全員が振り向く「じゃん」 ②しずか（時計と、ページの音だけ） ③「ぴんぽーん」 ④明るく上がって、鍵の音、下がる4音。
    終わりからはみ出た余韻は頭に重ねる"""
    L = 12.0; m = Mix(L + 3.0); B = 0.5
    CH = [("D3", "F#4", "A4", "D5"), ("B2", "F#4", "B4", "D5"), ("G2", "G4", "B4", "D5"), ("A2", "E4", "A4", "C#5")]
    WALK = [("A5", "F#5", "D5", "F#5"), ("F#5", "D5", "B4", "D5"), ("G5", "B5", "D6", "B5"), ("A5", "G5", "E5", "C#5")]
    for seg in range(4):
        t0 = seg * 3.0; ch = CH[seg]
        for i in (0, 1, 5):                                                           # ドアの前と、次へ歩く所だけ伴奏
            b = t0 + i * B
            m.add(pluck(note(ch[0]), 0.5, 0.5), b, 0.5); m.add(kick(), b, 0.5)
            for n in ch[1:3]: m.add(pluck(note(n), 0.28, 0.8), b + B / 2, 0.12, 0.2)
            m.add(hat(), b + B / 2, 0.12, -0.3)
        for k, n in enumerate(WALK[seg]): m.add(mallet(note(n), 0.4), t0 + 2.36 + k * 0.155, 0.2, (-0.2, 0.2)[k % 2]); m.add(tick(620 if k % 2 else 760), t0 + 2.4 + k * 0.155, 0.12)      # すたすた
        m.add(door_open(), t0 + 0.34, 0.5); m.add(thud(), t0 + 2.12, 0.42)
    # ① 全員が振り向く
    for n in ("D3", "G#3", "D4", "F4"): m.add(pluck(note(n), 0.9, 0.8), 1.02, 0.2)
    m.add(tick(700), 1.5, 0.28); m.add(tick(520), 1.86, 0.22)
    # ② しずか
    for k in range(3): m.add(tick(1500 if k % 2 == 0 else 1200), 3.75 + k * 0.4, 0.07)
    pg = noise(0.22); pg = pg - onepole(pg, 0.25); m.add(pg * np.sin(np.pi * np.arange(len(pg)) / len(pg)) ** 2, 4.62, 0.1, 0.2)      # ぺらっ
    # ③ エレベーター
    m.add(bell(note("E6")), 7.0, 0.16); m.add(bell(note("C6")), 7.28, 0.16)
    for n in ("G2", "D3", "B3"): m.add(soft(note(n), 1.2, 0.6), 7.0, 0.13)
    # ④ 空いてた！ → 鍵 → とほほ
    for k, n in enumerate(("A4", "C#5", "E5", "A5", "C#6")): m.add(mallet(note(n), 0.5), 9.8 + k * 0.075, 0.24, -0.2 + 0.1 * k)
    m.add(bell(note("E6")), 10.18, 0.09)
    for k in range(6): m.add(bell(note(("B7", "G#7", "C#8")[k % 3])), 10.36 + k * 0.07, 0.022, 0.4)
    for k, n in enumerate(("E4", "D#4", "D4", "C#4")): m.add(mallet(note(n), 0.35), 10.62 + k * 0.17, 0.24)
    n = int(L * SR)
    for c in ("L", "R"):
        x = getattr(m, c); x[: len(x) - n] += x[n:]; setattr(m, c, x[:n])
    m.n = n
    master(m, "r31", fade_out=0)


def sleigh(m, t, g=0.05):                 # 鈴の束「しゃん」
    x = noise(0.12); x = x - onepole(x, 0.45); m.add(x * np.exp(-np.arange(len(x)) / SR / 0.03), t, g, 0.25)
    for f in (4186, 4699, 5588): m.add(bell(f)[: int(0.25 * SR)] * np.exp(-np.arange(int(0.25 * SR)) / SR / 0.06), t, g * 0.18, 0.25)


def r32():
    """「イブに、開けちゃった。」（10.0秒。12/24）。しのび足のつまびき → 「開けないで！」で木琴 → 開くと、にぎやかな準備の音 → 見つかって止まる →
    あわてて逃げる速い刻み → しずか（ツクガメだけ「ぽく…ぽく…」）→ ばたん → 「言ったのに」は下がる3音 → 「つづきは、あした。」は終わらない和音と鈴"""
    m = Mix(10.0)
    for k, n in enumerate(("D3", "F3", "A3", "D4")): m.add(pluck(note(n), 0.35, 0.8), 0.05 + k * 0.175, 0.3, (-0.2, 0.2)[k % 2])          # しのび足
    m.add(mallet(note("A5"), 0.3), 0.68, 0.26); m.add(mallet(note("A5"), 0.3), 0.83, 0.26)                                                # 開けないで！
    m.add(pluck(note("G3"), 0.3, 0.8), 1.35, 0.24); m.add(pluck(note("A3"), 0.3, 0.8), 1.6, 0.24); m.add(pluck(note("C#4"), 0.3, 0.8), 1.82, 0.26)
    m.add(door_open(), 2.02, 0.5)
    for k in range(6):                                                                                                                    # 準備中
        t = 2.25 + k * 0.125; m.add(mallet(note(("D5", "F#5", "A5", "B5", "A5", "F#5")[k]), 0.3), t, 0.18, (-0.3, 0.3)[k % 2]); m.add(tick((820, 1040)[k % 2]), t, 0.12)
        if k % 2 == 0: m.add(pluck(note(("D3", "A2", "D3")[k // 2]), 0.3, 0.6), t, 0.3); sleigh(m, t, 0.05)
    for n in ("D3", "G#3", "D4", "F4"): m.add(pluck(note(n), 0.9, 0.8), 3.06, 0.22)                                                       # ……あ。
    for k in range(5): m.add(pop(1100 + 130 * k), 3.12 + k * 0.045, 0.1, -0.4 + 0.2 * k)                                                 # 「！」がならぶ
    m.add(tick(700), 3.55, 0.25); m.add(tick(520), 3.85, 0.2)
    m.add(mallet(note("E5"), 0.4), 4.12, 0.2); m.add(mallet(note("C#5"), 0.4), 4.3, 0.2)                                                  # 見なかったことに
    for k in range(12): m.add(pluck(note(("A4", "B4", "C#5", "D5", "E5", "F#5", "G5", "A5", "B5", "C#6", "D6", "E6")[k]), 0.2, 0.9), 4.72 + k * 0.062, 0.17 - 0.006 * k, (-0.5, 0.5)[k % 2])
    for k in range(3): m.add(tick(480), 5.62 + k * 0.28, 0.2)                                                                             # ツクガメ
    m.add(thud(), 6.47, 0.45)
    for k, n in enumerate(("F#4", "E4", "C#4")): m.add(mallet(note(n), 0.45), 7.1 + k * 0.24, 0.24)                                       # 言ったのに
    m.add(whoosh(0.3), 8.32, 0.12)
    for n in ("G2", "D3", "A3", "B3", "E4"): m.add(soft(note(n), 2.0, 1.1), 8.55, 0.12)                                                   # つづきは、あした。
    for k, n in enumerate(("D5", "E5", "A5", "B5")): m.add(bell(note(n)), 8.6 + k * 0.16, 0.08, -0.2 + 0.13 * k)
    sleigh(m, 8.6, 0.07); sleigh(m, 9.1, 0.05)
    master(m, "r32", fade_out=0.5)


def r33():
    """「きょうは、開けていい日。」（11.0秒。12/25）。はずむ出だし → 開いて「メリークリスマス！」で和音と鈴 → 明るい4拍子（自作のふし。既存の曲は使わない）→
    昇降さまの「ぴんぽーん」→ カギヤさんの鍵 → 「ぱしゃ」→ 写真で、やさしく終わる"""
    m = Mix(11.0); B = 0.5
    for k, n in enumerate(("A4", "D5", "F#5", "A5")): m.add(mallet(note(n), 0.35), 0.08 + k * 0.125, 0.22)
    m.add(pluck(note("D3"), 0.5, 0.6), 0.08, 0.35); m.add(pluck(note("A2"), 0.5, 0.6), 0.6, 0.3); m.add(door_open(), 1.12, 0.5)
    for k in range(4): m.add(tick(900 + 120 * k), 1.45 + k * 0.125, 0.12)
    for n in ("D3", "A3", "D4", "F#4", "A4", "D5"): m.add(pluck(note(n), 1.4, 0.9), 2.02, 0.2)
    m.add(clap(), 2.02, 0.3); m.add(bell(note("D6")), 2.04, 0.13); m.add(bell(note("A6")), 2.16, 0.07)
    CH = [("D3", "F#4", "A4"), ("G2", "G4", "B4"), ("A2", "E4", "A4"), ("D3", "F#4", "A4"), ("B2", "F#4", "B4"), ("G2", "G4", "B4")]
    TUNE = ["F#5", "A5", "B5", "A5", "G5", "B5", "D6", "B5", "A5", "E5", "G5", "E5", "F#5", "D5", "F#5", "A5", "B5", "F#5", "D6", "B5", "G5", "B5", "A5", "G5"]
    for i in range(24):                                                                                                                   # 2.0〜8.0秒
        t = 2.0 + i * 0.25; ch = CH[i // 4]
        if i % 4 == 0: m.add(pluck(note(ch[0]), 0.7, 0.5), t, 0.36); m.add(kick(), t, 0.4)
        if i % 4 == 2: m.add(pluck(note(ch[0]) * 1.5, 0.4, 0.5), t, 0.2)
        if i % 2 == 1: m.add(pluck(note(ch[1]), 0.25, 0.8), t, 0.09, -0.3); m.add(pluck(note(ch[2]), 0.25, 0.8), t, 0.09, 0.3)
        if i > 1: m.add(mallet(note(TUNE[i]), 0.35), t, 0.17, (-0.15, 0.15)[i % 2])
        sleigh(m, t, 0.05 if i % 2 == 0 else 0.03)
    m.add(bell(note("E6")), 3.92, 0.12); m.add(bell(note("C#6")), 4.17, 0.12)
    for k in range(5): m.add(bell(note(("B7", "G#7", "C#8")[k % 3])), 5.82 + k * 0.07, 0.02, 0.4)
    m.add(mallet(note("A5"), 0.3), 7.12, 0.22); m.add(mallet(note("D6"), 0.4), 7.4, 0.24)                                                    # はい、チーズ！
    x = noise(0.09); m.add((x - onepole(x, 0.35)) * np.exp(-np.arange(len(x)) / SR / 0.02), 8.0, 0.35); m.add(tick(1500), 8.06, 0.2)          # ぱしゃ
    for n in ("G2", "D3", "B3", "D4", "F#4"): m.add(soft(note(n), 1.6, 0.9), 8.25, 0.1)
    for n in ("D3", "A3", "D4", "F#4"): m.add(soft(note(n), 2.0, 1.2), 9.3, 0.11)
    for k, n in enumerate(("B5", "A5", "F#5", "A5", "D6")): m.add(bell(note(n)), 8.3 + k * 0.25, 0.07, -0.2 + 0.1 * k)
    sleigh(m, 9.3, 0.06)
    master(m, "r33", fade_out=0.8)


def r34():
    """「階段 vs エレベーター」（10.0秒）。よーいどん → かけ上がる速い刻み（半音ずつ上がる）→ エレベーターが止まるたび「ぴんぽーん」（1.2秒おき）→
    6.9秒でゴールの和音 → ばたん → エレベーターの「ぴんぽーん」→ 下がる3音"""
    m = Mix(10.0)
    m.add(mallet(note("A4"), 0.3), 0.2, 0.22); m.add(mallet(note("A4"), 0.3), 0.55, 0.22); m.add(mallet(note("E5"), 0.5), 0.9, 0.26)
    i = 0; t = 1.2
    while t < 6.85:
        k = i // 8; f = note("D3") * 2 ** (k / 12)
        if i % 4 == 0: m.add(pluck(f, 0.3, 0.6), t, 0.34); m.add(kick(), t, 0.45)
        m.add(pluck(f * (2, 3, 2.5, 3)[i % 4], 0.14, 0.9), t, 0.12, (-0.3, 0.3)[i % 2]); m.add(tick(700 + 40 * k), t, 0.08)
        i += 1; t += 0.118
    for n in range(5): tt = 1.2 + n * 1.2 + 0.5; m.add(bell(note("E6")), tt, 0.11, 0.4); m.add(bell(note("C6")), tt + 0.22, 0.11, 0.4)
    for n in ("A3", "E4", "A4", "C#5", "E5"): m.add(pluck(note(n), 1.0, 0.9), 6.9, 0.2)
    m.add(thud(), 7.5, 0.4); m.add(bell(note("E6")), 7.7, 0.12, 0.4); m.add(bell(note("C6")), 7.92, 0.12, 0.4)
    for k, n in enumerate(("E4", "D4", "B3")): m.add(mallet(note(n), 0.45), 8.5 + k * 0.24, 0.24)
    for n in ("A2", "E3", "A3"): m.add(soft(note(n), 1.2, 0.8), 9.0, 0.11)
    master(m, "r34", fade_out=0.6)


def r35():
    """「あと5分……。」（9.0秒）。ねむいオルゴールのような3拍子。時計が進む間（1.0〜7.4秒）は「こち、こち」がだんだん速くなる。
    カギヤさんの鍵（7.0秒）→ さいごは終わらない和音"""
    m = Mix(9.0)
    TUNE = ["F#5", "A5", "D6", "B5", "A5", "F#5", "E5", "G5", "B5", "A5", "F#5", "D5", "E5", "F#5", "A5", "G5", "E5", "D5"]
    for i, n in enumerate(TUNE):
        t = 0.2 + i * 0.44; m.add(bell(note(n)), t, 0.1, (-0.3, 0.3)[i % 2])
        if i % 3 == 0: m.add(soft(note(("D3", "B2", "G2", "A2", "D3", "G2")[i // 3]), 1.4, 0.9), t, 0.16)
    t = 1.0; d = 0.42
    while t < 7.4: m.add(tick(1500), t, 0.06, 0.3); t += d; d = max(0.07, d * 0.93)
    for k in range(6): m.add(bell(note(("B7", "G#7", "C#8")[k % 3])), 7.0 + k * 0.07, 0.022, 0.4)
    for n in ("G2", "D3", "A3", "B3"): m.add(soft(note(n), 1.6, 1.0), 8.05, 0.12)
    master(m, "r35", fade_out=0.7)


def r36():
    """「板書が、はやすぎる。」（9.5秒）。書いている間はチョークの「こつこつ」と、せわしない木琴 → 「まだ右下が」で止まる → また書く →
    6.5秒で消す「しゅーっ」→ 7.5秒から下がる音"""
    m = Mix(9.5)
    def write(a, b, base):
        i = 0; t = a
        while t < b:
            m.add(tick(1800 + 200 * (i % 3)), t, 0.1, 0.2); 
            if i % 2 == 0: m.add(mallet(note(base[(i // 2) % len(base)]), 0.25), t, 0.16, (-0.2, 0.2)[(i // 2) % 2])
            if i % 8 == 0: m.add(pluck(note("C3"), 0.4, 0.5), t, 0.3)
            i += 1; t += 0.08
    write(0.6, 1.55, ["C5", "E5", "G5", "E5"]); write(1.7, 2.6, ["D5", "F5", "A5", "F5"]); write(2.8, 3.95, ["E5", "G5", "C6", "G5", "B5", "G5"])
    m.add(mallet(note("G4"), 0.5), 4.05, 0.2); m.add(mallet(note("E4"), 0.5), 4.4, 0.2)
    write(4.9, 5.75, ["F5", "A5", "C6", "A5"])
    for n in ("C4", "E4", "G4", "C5"): m.add(pluck(note(n), 0.7, 0.9), 5.8, 0.16)
    m.add(whoosh(0.75), 6.5, 0.3)
    for k, n in enumerate(("G4", "F4", "D4", "B3")): m.add(mallet(note(n), 0.45), 7.55 + k * 0.22, 0.24)
    for n in ("C3", "G3", "C4", "E4"): m.add(soft(note(n), 1.4, 0.9), 8.5, 0.11)
    master(m, "r36", fade_out=0.6)


def r37():
    """「ゴゲンちゃんは、どこ？」（10.0秒）。ふわふわした和音の上で、3・2・1 の「こち」（1.6・2.2・2.8秒と 5.8・6.5・7.2秒）→
    見つけた所（3.4秒・7.9秒）で木琴が上がる"""
    m = Mix(10.0)
    for t, ch in ((0.2, ("A2", "E3", "C4", "E4")), (2.4, ("F2", "C3", "A3", "E4")), (4.7, ("A2", "E3", "C4", "E4")), (7.0, ("F2", "C3", "A3", "E4"))): m.add(strings(ch, 2.4, att=0.6, rel=0.8, cutoff=1500), t, 0.1)
    for k, n in enumerate(("E5", "A5", "C6", "B5", "E5")): m.add(bell(note(n)), 0.3 + k * 0.24, 0.06, (-0.3, 0.3)[k % 2])
    for a in (1.6, 2.2, 2.8, 5.8, 6.5, 7.2): m.add(tick(1300), a, 0.22); m.add(pluck(note("A3"), 0.3, 0.6), a, 0.2)
    for t0, top in ((3.4, "A5"), (7.9, "C6")):
        for k, n in enumerate(("A4", "C5", "E5", top)): m.add(mallet(note(n), 0.5), t0 + k * 0.07, 0.24)
        m.add(pop(900), t0, 0.2); m.add(bell(note("E6")), t0 + 0.3, 0.08)
    for n in ("A2", "E3", "A3", "C#4", "E4"): m.add(soft(note(n), 1.6, 1.0), 8.6, 0.11)
    master(m, "r37", fade_out=0.7)


def r38():
    """「AIの進化が、すごいぞ。」（9.5秒）。黒板に書く「こつこつ」と明るい木琴（0.5〜4.4秒）→ 右上がりの線で音も上がる（4.5〜5.1秒）→ 「すごい」の和音 →
    6.5秒で教授のひとこと（低い音で止まる）→ 下がる3音でおしまい"""
    m = Mix(9.5)
    def write(a, b, base):
        i = 0; t = a
        while t < b:
            m.add(tick(1800 + 200 * (i % 3)), t, 0.09, 0.2)
            if i % 2 == 0: m.add(mallet(note(base[(i // 2) % len(base)]), 0.25), t, 0.15, (-0.2, 0.2)[(i // 2) % 2])
            if i % 8 == 0: m.add(pluck(note("D3"), 0.4, 0.5), t, 0.3)
            i += 1; t += 0.09
    write(0.5, 1.5, ["D5", "F#5", "A5", "F#5"]); write(2.0, 4.4, ["E5", "G5", "B5", "G5", "A5", "C#6", "E6", "C#6"])
    for k, n in enumerate(("D5", "E5", "F#5", "A5", "B5", "D6")): m.add(mallet(note(n), 0.3), 4.5 + k * 0.1, 0.2)
    for n in ("D3", "A3", "D4", "F#4", "A4"): m.add(pluck(note(n), 1.0, 0.9), 5.2, 0.2)
    m.add(bell(note("D6")), 5.25, 0.1)
    m.add(pluck(note("G2"), 0.8, 0.4), 6.5, 0.36); m.add(mallet(note("B3"), 0.5), 6.55, 0.2)
    for k, n in enumerate(("F#4", "E4", "D4")): m.add(mallet(note(n), 0.45), 7.4 + k * 0.22, 0.24)
    for n in ("D3", "A3", "D4", "F#4"): m.add(soft(note(n), 1.4, 0.9), 8.3, 0.11)
    master(m, "r38", fade_out=0.6)


def r39():
    """「今年一年、ありがとう。」防犯カメラ風（12.0秒）。ずっと小さく時計の「かち、かち」。1.5〜5秒 そろりそろり（低い弦をはじく音）→ 5.0〜7.4秒 黒板に書く「こつこつ」
    → 7.6秒 カメラに気づく「！」→ 8.45秒 おじぎ（やわらかい和音）→ 9.8秒 0:00 の鐘と、ばたばた逃げる音 → 11秒 しずかな和音でおしまい"""
    m = Mix(12.0)
    for k in range(24): m.add(tick(900 if k % 2 == 0 else 700), k * 0.5 + 0.05, 0.09)
    m.add(strings(("D2", "A2"), 5.0, att=1.2, rel=.8, cutoff=500), 0.0, 0.07)
    walk = ["D3", "F3", "A3", "F3", "E3", "G3", "A3", "D3"]
    for k in range(12): m.add(pluck(note(walk[k % 8]), 0.35, 0.3), 1.5 + k * 0.29, 0.26, (-0.3, 0.3)[k % 2])
    for k in range(8):
        for j in range(3): m.add(tick(1900 + 150 * j), 5.0 + k * 0.3 + j * 0.08, 0.16)
        m.add(mallet(note(("D5", "F5", "A5", "F5", "G5", "A5", "D6", "A5")[k]), 0.25), 5.0 + k * 0.3, 0.1)
    m.add(bell(note("A6")), 7.6, 0.12); m.add(mallet(note("E6"), 0.2), 7.62, 0.2)
    for n in ("D3", "A3", "D4", "F#4", "A4"): m.add(soft(note(n), 1.4, 1.0), 8.45, 0.15)
    for n in ("D4", "A4", "D5"): m.add(bell(note(n)), 9.8, 0.16)
    m.add(kick(), 9.8, 0.5)
    for k in range(10): m.add(pluck(note(("A4", "G4", "F#4", "E4", "D4", "E4", "F#4", "A4", "B4", "D5")[k]), 0.15, 0.2), 9.86 + k * 0.085, 0.2, (-0.5, 0.5)[k % 2]); m.add(tick(500), 9.86 + k * 0.085, 0.14)
    for n in ("D3", "A3", "F#4", "A4", "D5"): m.add(soft(note(n), 1.5, 1.2), 10.95, 0.12)
    master(m, "r39", fade_out=0.6)


def r40():
    """年賀 v3（12.0秒。雲海の上のちいさな駿河台）。箏のような五音のつまびき（自作。既存の曲のふしは使わない）。
    0〜2.2 低い弦がふくらむ → 2.35 初日の出の和音と鈴 → 2.6〜4.2 上がっていくつまびき → 4.25・4.55・4.8・5.05・5.3・5.75 ぽこっと出る音（だんだん高く）
    → 7.3 おじぎ → 8.4〜 明るいつまびき → 10.4 しめの和音"""
    m = Mix(12.0)
    m.add(strings(("D2", "A2", "D3"), 2.9, att=1.9, rel=.7, cutoff=1300), 0.0, 0.15)
    for k, n in enumerate(("A4", "B4", "D5", "E5")): m.add(pluck(note(n), 1.2, 0.8), 0.35 + k * 0.42, 0.16, (-0.25, 0.25)[k % 2])
    m.add(kick(), 2.35, 0.3)
    for n in ("D3", "A3", "D4", "F#4", "A4", "D5"): m.add(pluck(note(n), 1.9, 1.3), 2.35, 0.13)
    for k, n in enumerate(("D6", "A6", "F#6")): m.add(bell(note(n)), 2.38 + k * 0.13, 0.08, (-0.3, 0, 0.3)[k])
    m.add(strings(("D3", "A3", "D4", "F#4"), 5.2, att=.5, rel=1.4, cutoff=2300), 2.35, 0.13)
    for k, n in enumerate(("D5", "E5", "F#5", "A5", "B5", "A5", "D6")): m.add(pluck(note(n), 1.0, 0.7), 2.75 + k * 0.2, 0.2, (-0.3, 0.3)[k % 2])
    for t, n in ((4.25, "D5"), (4.55, "E5"), (4.80, "F#5"), (5.05, "A5"), (5.30, "B5"), (5.75, "D6")):
        m.add(mallet(note(n), 0.35), t + 0.05, 0.24); m.add(mallet(note(n) / 2, 0.2), t + 0.02, 0.16); m.add(tick(1500), t, 0.12)
    for t, n in ((4.2, "G2"), (5.3, "A2"), (6.2, "D3")): m.add(pluck(note(n), 1.2, 0.5), t, 0.3)
    for k, n in enumerate(("A5", "F#5", "E5")): m.add(pluck(note(n), 1.0, 0.7), 6.2 + k * 0.28, 0.18)
    for n in ("G2", "D3", "G3", "B3", "D4"): m.add(soft(note(n), 1.8, 1.2), 7.3, 0.15)
    m.add(bell(note("B5")), 7.35, 0.09); m.add(bell(note("G6")), 7.75, 0.05)
    seq = ["D5", "F#5", "A5", "D6", "B5", "A5", "F#5", "A5"]
    for k in range(8): m.add(pluck(note(seq[k]), 0.9, 0.7), 8.5 + k * 0.235, 0.21, (-0.3, 0.3)[k % 2])
    for t, n in ((8.5, "D3"), (9.44, "G2")): m.add(pluck(note(n), 1.2, 0.5), t, 0.3)
    m.add(kick(), 10.4, 0.28)
    for n in ("D2", "A2", "D3", "F#3", "A3", "D4", "F#4", "A4"): m.add(soft(note(n), 1.6, 1.3), 10.4, 0.12)
    for k, n in enumerate(("D6", "F#6", "A6", "D6")): m.add(bell(note(n)), 10.42 + k * 0.16, 0.055, (-0.4, 0.4)[k % 2])
    master(m, "r40", fade_out=0.9)


if __name__ == "__main__":
    {"r1": r1, "r2": r2, "r3": r3, "r2d": r2d, "r4": r4, "r5": r5, "r6": r6, "r7": r7, "r8": r8, "r9": r9, "r10": r10, "r11": r11, "r12": r12, "r13": r13, "r14": r14, "r15": r15, "r16": r16, "r19": r19, "r20": r20, "r21": r21, "r22": r22, "r23": r23, "r24": r24, "r25": r25, "r26": r26, "r27": r27, "r31": r31, "r32": r32, "r33": r33, "r34": r34, "r35": r35, "r36": r36, "r37": r37, "r38": r38, "r39": r39, "r40": r40}[sys.argv[1]]()
