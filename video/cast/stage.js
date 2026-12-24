// 切り絵のキャラを動かす共通の道具（リール31 の仕組みを取り出したもの）。1080×1920 の canvas #c に描く。
const X = document.getElementById('c').getContext('2d'), IM = {}, MT = {}; X.imageSmoothingQuality = 'high';
const load = sets => Promise.all(sets.flatMap(([meta, dir]) => Object.keys(meta).map(n => new Promise((r, j) => { MT[n] = meta[n]; const i = new Image(); i.onload = () => { IM[n] = i; r(); }; i.onerror = () => j(new Error('なし ' + n)); i.src = `${dir}/${n}.png`; }))));
const cl = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), lp = (a, b, k) => a + (b - a) * k, pr = (t, a, b) => cl((t - a) / (b - a));
const io = k => k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2, out = k => 1 - Math.pow(1 - k, 3), back = k => 1 + 2.7 * Math.pow(k - 1, 3) + 1.7 * Math.pow(k - 1, 2), sine = k => .5 - .5 * Math.cos(k * Math.PI);
const hash = n => { const v = Math.sin(n * 127.1) * 43758.5; return v - Math.floor(v); };
// 部品を置く。原点（足もとなど）が (x,y)。o: r=角度, sx/sy=つぶし, flip, a=透明度
function put(n, x, y, k = 1, o = {}) { const m = MT[n]; if (!m) throw new Error('部品がない ' + n); if (o.a === 0) return; X.save(); if (o.a !== undefined) X.globalAlpha *= o.a; X.translate(x, y); if (o.r) X.rotate(o.r * Math.PI / 180); X.scale(k * (o.sx ?? 1) * (o.flip ? -1 : 1), k * (o.sy ?? 1)); X.drawImage(IM[n], -m[0], -m[1], m[2], m[3]); X.restore(); }
const shade = (x, y, rx, ry, a) => { X.save(); X.globalAlpha *= a; X.fillStyle = '#141a33'; X.beginPath(); X.ellipse(x, y, rx, ry, 0, 0, 7); X.fill(); X.restore(); };
const pop = (n, x, y, u, a, b, r = 0, k = 1) => { if (u < a || u > b) return; const q = pr(u, a, a + .2), s = q < 1 ? back(q) : 1; put(n, x, y, k * Math.max(.01, s), { r: r + (1 - q) * 6, a: 1 - pr(u, b - .1, b) }); };
// 廊下とドア。cx＝カメラの横の位置、zk＝寄り（0〜1）、th＝ドアの開き（ラジアン）、shk＝ゆれ、leaf＝ドアの絵、inside＝中を描く関数、deco＝ドアのまわりの飾り
const ZM = 2.72, DW = 900;
function corridor({ cx, zk, th, shk = 0, tile = 3, leaf, inside, deco, push = 0 }) {
  const z = lp(1, ZM, zk), cy = lp(960, 990, zk), sx = x => (x - cx) * z + 540 + shk, sy = y => (y - cy) * z + 960;
  X.setTransform(1, 0, 0, 1, 0, 0); X.fillStyle = '#efe8d8'; X.fillRect(0, 0, 1080, 1920);
  for (let k = Math.floor((cx - 540 / z) / DW); k <= Math.floor((cx + 540 / z) / DW); k++) {
    const me = k === 0; X.save(); X.translate(sx(k * DW), sy(0)); X.scale(z, z); X.drawImage(IM['wall' + (((k + tile) % 4) + 4) % 4], 0, 0, 900.8, 1920); if (!me) put('leaf', 250, 580); else if (th < .001) put(leaf, 250, 580); if (me && deco && th < .001) deco(); X.restore();
    if (me && th >= .001) {
      const L = sx(250), R = sx(650), T = sy(580), B = sy(1400), rs = lp(.446, 1, zk);
      X.save(); X.beginPath(); X.rect(L, T, R - L, B - T); X.clip(); X.save(); X.translate((L + R) / 2, (T + B) / 2); X.scale(rs * (1 + push), rs * (1 + push)); X.translate(-540, -960 + 520 * push); inside(); X.restore();
      const dk = X.createLinearGradient(L, 0, L + 60 * z, 0); dk.addColorStop(0, `rgba(20,26,51,${.35 * (1 - zk)})`); dk.addColorStop(1, 'rgba(20,26,51,0)'); X.fillStyle = dk; X.fillRect(L, T, R - L, B - T);
      const im = IM[leaf], N = 44, kx = im.width / 440, W4 = (R - L) / 400, mid = (T + B) / 2;
      for (let q = 0; q < N; q++) { const a = q / N * 400, b = (q + 1) / N * 400, P = d => 1 / (1 + d * Math.sin(th) / 1100), xa = a * Math.cos(th) * P(a), xb = b * Math.cos(th) * P(b); if (xb <= xa) continue; const hh = (B - T) * P(a); X.drawImage(im, (20 + a) * kx, 20 * kx, (b - a) * kx, 820 * kx, L + xa * W4, mid - hh / 2, (xb - xa) * W4 + 1, hh); }
      X.fillStyle = `rgba(20,26,51,${.28 * Math.sin(Math.min(th, 1.57))})`; if (Math.cos(th) > 0) X.fillRect(L, T, 400 * Math.cos(th) / (1 + 400 * Math.sin(th) / 1100) * W4, B - T);
      X.restore(); if (deco) { X.save(); X.translate(sx(0), sy(0)); X.scale(z, z); deco(); X.restore(); }
    }
  }
}
