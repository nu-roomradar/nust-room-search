// 「空きコマの住人たち」 Instagram 用のオリジナルキャラ（2026-12-23 運営「写真みたいな感じで架空のキャラを作り込んで」）。
// 切り絵ふう。1人ずつ SVG を組み立てる関数で、表情（face）と向き（flip）を変えられる。足もとが y=0、上がマイナス。
// 人物はすべて架空。実在の教員・学生・職員には似せない。大学のロゴ・校章は入れない。
const C = { navy:'#1f2849', navy2:'#2f3b66', ink:'#1a2038', cream:'#f4ebd8', paper:'#fcf9f1', sand:'#e3d6b7', mint:'#86cba9', teal:'#3f8f86', deep:'#2c6b68',
  yellow:'#f2bd42', gold:'#d99a2b', coral:'#e3725a', red:'#c94b45', lilac:'#a99fd4', plum:'#6d5f9e', pink:'#f3b0a8', brown:'#a56a40', tan:'#cfa679', grey:'#a9afba', sky:'#a9cfe6', blue:'#5b8ec9' };
const SK = { a:['#fadcc4','#eeb99b'], b:['#f3c8a4','#dd9f78'], c:['#e2ad84','#c4835b'] };

// 紙の質感と、切り絵の影
const DEFS = `<defs>
<filter id="cut" x="-15%" y="-15%" width="130%" height="135%" color-interpolation-filters="sRGB">
  <feTurbulence type="fractalNoise" baseFrequency=".55" numOctaves="3" seed="7" result="n"/>
  <feDiffuseLighting in="n" surfaceScale=".42" diffuseConstant="1.06" lighting-color="#fff" result="lit"><feDistantLight azimuth="235" elevation="62"/></feDiffuseLighting>
  <feComposite in="SourceGraphic" in2="lit" operator="arithmetic" k1="1.06" k2=".02" k3="0" k4="0" result="tex"/>
  <feComposite in="tex" in2="SourceAlpha" operator="in" result="t1"/>
  <feOffset in="SourceAlpha" dx="1.3" dy="1.5" result="o1"/><feComposite in="SourceAlpha" in2="o1" operator="out" result="hi"/>
  <feFlood flood-color="#fff" flood-opacity=".38"/><feComposite in2="hi" operator="in" result="hi2"/>
  <feOffset in="SourceAlpha" dx="-1.4" dy="-1.6" result="o2"/><feComposite in="SourceAlpha" in2="o2" operator="out" result="lo"/>
  <feFlood flood-color="#1a2038" flood-opacity=".17"/><feComposite in2="lo" operator="in" result="lo2"/>
  <feGaussianBlur in="SourceAlpha" stdDeviation="2.4"/><feOffset dx="1.6" dy="3.2" result="sh"/>
  <feFlood flood-color="#141a33" flood-opacity=".34"/><feComposite in2="sh" operator="in" result="sh2"/>
  <feMerge><feMergeNode in="sh2"/><feMergeNode in="t1"/><feMergeNode in="hi2"/><feMergeNode in="lo2"/></feMerge>
</filter>
<filter id="cutL" filterUnits="userSpaceOnUse" x="-240" y="-480" width="480" height="520" color-interpolation-filters="sRGB">
  <feTurbulence type="fractalNoise" baseFrequency=".55" numOctaves="3" seed="7" result="n"/>
  <feDiffuseLighting in="n" surfaceScale=".42" diffuseConstant="1.06" lighting-color="#fff" result="lit"><feDistantLight azimuth="235" elevation="62"/></feDiffuseLighting>
  <feComposite in="SourceGraphic" in2="lit" operator="arithmetic" k1="1.06" k2=".02" k3="0" k4="0" result="tex"/>
  <feComposite in="tex" in2="SourceAlpha" operator="in" result="t1"/>
  <feOffset in="SourceAlpha" dx="1.3" dy="1.5" result="o1"/><feComposite in="SourceAlpha" in2="o1" operator="out" result="hi"/>
  <feFlood flood-color="#fff" flood-opacity=".38"/><feComposite in2="hi" operator="in" result="hi2"/>
  <feOffset in="SourceAlpha" dx="-1.4" dy="-1.6" result="o2"/><feComposite in="SourceAlpha" in2="o2" operator="out" result="lo"/>
  <feFlood flood-color="#1a2038" flood-opacity=".17"/><feComposite in2="lo" operator="in" result="lo2"/>
  <feGaussianBlur in="SourceAlpha" stdDeviation="2.4"/><feOffset dx="1.6" dy="3.2" result="sh"/>
  <feFlood flood-color="#141a33" flood-opacity=".34"/><feComposite in2="sh" operator="in" result="sh2"/>
  <feMerge><feMergeNode in="sh2"/><feMergeNode in="t1"/><feMergeNode in="hi2"/><feMergeNode in="lo2"/></feMerge>
</filter>
<filter id="cutW" filterUnits="userSpaceOnUse" x="-60" y="-60" width="1240" height="700" color-interpolation-filters="sRGB">
  <feTurbulence type="fractalNoise" baseFrequency=".55" numOctaves="3" seed="7" result="n"/>
  <feDiffuseLighting in="n" surfaceScale=".42" diffuseConstant="1.06" lighting-color="#fff" result="lit"><feDistantLight azimuth="235" elevation="62"/></feDiffuseLighting>
  <feComposite in="SourceGraphic" in2="lit" operator="arithmetic" k1="1.06" k2=".02" k3="0" k4="0" result="tex"/>
  <feComposite in="tex" in2="SourceAlpha" operator="in" result="t1"/>
  <feOffset in="SourceAlpha" dx="1.3" dy="1.5" result="o1"/><feComposite in="SourceAlpha" in2="o1" operator="out" result="hi"/>
  <feFlood flood-color="#fff" flood-opacity=".38"/><feComposite in2="hi" operator="in" result="hi2"/>
  <feOffset in="SourceAlpha" dx="-1.4" dy="-1.6" result="o2"/><feComposite in="SourceAlpha" in2="o2" operator="out" result="lo"/>
  <feFlood flood-color="#1a2038" flood-opacity=".17"/><feComposite in2="lo" operator="in" result="lo2"/>
  <feGaussianBlur in="SourceAlpha" stdDeviation="2.4"/><feOffset dx="1.6" dy="3.2" result="sh"/>
  <feFlood flood-color="#141a33" flood-opacity=".34"/><feComposite in2="sh" operator="in" result="sh2"/>
  <feMerge><feMergeNode in="sh2"/><feMergeNode in="t1"/><feMergeNode in="hi2"/><feMergeNode in="lo2"/></feMerge>
</filter></defs>`;

const g = (s, a = '') => `<g ${a}>${s}</g>`;
const cut = (s, a = '') => `<g filter="url(#${s.includes('stroke-linecap') ? 'cutL' : 'cut'})" ${a}>${s}</g>`;                       // 1枚の紙（影つき）
const cutW = s => `<g filter="url(#cutW)">${s}</g>`;                                      // 横に長いもの（モールなど）
const p = (d, f, a = '') => `<path d="${d}" fill="${f}" ${a}/>`;
const ln = (d, c, w = 3, a = '') => `<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" ${a}/>`;
const el = (x, y, rx, ry, f, a = '') => `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${f}" ${a}/>`;
const rc = (x, y, w, h, r, f, a = '') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${f}" ${a}/>`;

// 目・まゆ・口。x0,x1＝左右の目の位置、y＝目の高さ
function eyes(face, x0, x1, y, o = {}) {
  const k = o.k || 1, c = o.c || C.ink, b = o.brow === undefined ? C.ink : o.brow; let s = '';
  const dot = x => el(x, y, 5.6 * k, 8 * k, c) + el(x + 1.8 * k, y - 3 * k, 1.8 * k, 2.2 * k, '#fff');
  const br = (dx0, dy0, dx1, dy1) => b ? ln(`M${x0 - 9 * k},${y - 21 * k + dy0} Q${x0},${y - 25 * k + (dy0 + dy1) / 2} ${x0 + 9 * k},${y - 21 * k + dy1}`, b, 3.4 * k) + ln(`M${x1 - 9 * k},${y - 21 * k + dy1} Q${x1},${y - 25 * k + (dy0 + dy1) / 2} ${x1 + 9 * k},${y - 21 * k + dy0}`, b, 3.4 * k) : '';
  if (face === 'happy') s = ln(`M${x0 - 8 * k},${y + 3 * k} Q${x0},${y - 9 * k} ${x0 + 8 * k},${y + 3 * k}`, c, 4 * k) + ln(`M${x1 - 8 * k},${y + 3 * k} Q${x1},${y - 9 * k} ${x1 + 8 * k},${y + 3 * k}`, c, 4 * k) + br(0, -2, 0, -2);
  else if (face === 'wow') s = [x0, x1].map(x => el(x, y, 8.5 * k, 11 * k, '#fff') + el(x, y, 8.5 * k, 11 * k, 'none', `stroke="${c}" stroke-width="${2.6 * k}"`) + el(x, y + 1, 3.6 * k, 4.6 * k, c)).join('') + br(0, -8, 0, -8);
  else if (face === 'sad') s = dot(x0) + dot(x1) + br(0, 5, 0, -5);
  else if (face === 'sleepy') s = [x0, x1].map(x => p(`M${x - 8 * k},${y} Q${x},${y + 11 * k} ${x + 8 * k},${y} Z`, c) + ln(`M${x - 9 * k},${y} L${x + 9 * k},${y}`, c, 3.4 * k)).join('') + br(0, 1, 0, -1);
  else if (face === 'down') s = [x0, x1].map(x => ln(`M${x - 8 * k},${y - 1 * k} Q${x},${y + 8 * k} ${x + 8 * k},${y - 1 * k}`, c, 4 * k)).join('') + br(0, 0, 0, 0);
  else if (face === 'fierce') s = dot(x0) + dot(x1) + br(0, -5, 0, 5);
  else s = dot(x0) + dot(x1) + br(0, 0, 0, 0);
  return s;
}
function mouth(face, x, y, k = 1, c = C.ink) {
  if (face === 'happy') return p(`M${x - 13 * k},${y - 3 * k} Q${x},${y - 1 * k} ${x + 13 * k},${y - 3 * k} Q${x + 11 * k},${y + 14 * k} ${x},${y + 14 * k} Q${x - 11 * k},${y + 14 * k} ${x - 13 * k},${y - 3 * k} Z`, '#8e2f36') + p(`M${x - 8 * k},${y + 9 * k} Q${x},${y + 4 * k} ${x + 8 * k},${y + 9 * k} Q${x + 4 * k},${y + 14 * k} ${x},${y + 14 * k} Q${x - 4 * k},${y + 14 * k} ${x - 8 * k},${y + 9 * k} Z`, '#ef8d86');
  if (face === 'wow') return el(x, y + 5 * k, 6 * k, 8 * k, '#8e2f36');
  if (face === 'sad') return ln(`M${x - 9 * k},${y + 6 * k} Q${x},${y - 3 * k} ${x + 9 * k},${y + 6 * k}`, c, 3.4 * k);
  if (face === 'sleepy') return el(x, y + 3 * k, 4.4 * k, 3.4 * k, '#8e2f36');
  if (face === 'fierce') return p(`M${x - 14 * k},${y - 2 * k} L${x + 14 * k},${y - 4 * k} Q${x + 12 * k},${y + 11 * k} ${x},${y + 11 * k} Q${x - 12 * k},${y + 11 * k} ${x - 14 * k},${y - 2 * k} Z`, '#fff', `stroke="${c}" stroke-width="${2.8 * k}" stroke-linejoin="round"`) + ln(`M${x - 13 * k},${y + 4 * k} L${x + 13 * k},${y + 3 * k}`, c, 1.8 * k);
  return ln(`M${x - 9 * k},${y} Q${x},${y + 8 * k} ${x + 9 * k},${y - 1 * k}`, c, 3.4 * k);
}

// ── 人の骨組み ──
const FACE = 'M-57,-8 C-57,-50 -30,-66 4,-66 C40,-66 60,-42 60,-6 C62,4 61,16 57,26 C50,50 28,63 3,63 C-30,63 -55,38 -57,-8 Z';
let HAT = '';                                                                            // 季節の帽子など、頭の上に足す絵（中心は頭の中心）
let LAST = null, LAST_HEAD = '';                                                          // さいごに描いた頭（動画で、頭だけ・後ろ姿を作るのに使う）
function head(o) {                                                                       // 中心 (0,0)。右ななめを向く
  const [s, d] = SK[o.skin || 'a'], f = o.face || 'normal';
  LAST = o; return LAST_HEAD = g(cut(o.hairB || '') + cut(p(FACE, s)) + el(-1, 29, 11, 7, C.coral, 'opacity=".26"') + el(50, 27, 8, 6.5, C.coral, 'opacity=".26"')
    + eyes(f, 13, 44, 6, { brow: o.brow, k: o.ek || 1 }) + (o.lash && f !== 'happy' && f !== 'sleepy' && f !== 'down' ? ln('M6,1 L-1,-3 M51,1 L57,-3', C.ink, 3) : '') + (o.freckle ? [[-6, 22], [2, 18], [9, 23], [44, 21], [51, 18]].map(([x, y]) => el(x, y, 1.700, 1.700, d)).join('') : '') + ln('M31,15 Q37,20 30,23', d, 3) + (o.under || '') + mouth(f, o.mx || 29, 37)
    + cut(o.hairF || '') + (o.noEar ? '' : cut(el(-46, 13, 12, 15, s)) + ln('M-50,8 Q-41,9 -44,18', d, 2.6)) + (o.top || '') + HAT, 'class="head" transform="translate(' + (o.hx || 0) + ',' + (o.hy ?? -395) + ')' + (o.tilt ? ` rotate(${o.tilt})` : '') + '"');
}
const TORSO = 'M-40,-326 C-56,-322 -60,-302 -61,-276 L-60,-182 Q0,-172 60,-182 L61,-276 C60,-302 54,-322 40,-326 Q0,-336 -40,-326 Z';
const arm = (d, c, hx, hy, skin, w = 31, cuff) => g(cut(ln(d, c, w)) + (cuff ? cut(ln(cuff, C.paper, w + 1)) : ''), 'class="arm"') + '';
const hand = (x, y, skin, r = 14) => cut(el(x, y, r, r * .95, SK[skin || 'a'][0]) );
const legs = (c, sh, o = {}) => { const R = (x, a, t) => a ? g(t, `transform="rotate(${a} ${x} -196)"`) : t;       // o.a・o.b＝奥と手前の足の角度
  return R(24, o.a, cut(p('M2,-200 L46,-200 L42,-14 L8,-14 Z', c)) + cut(p('M4,-20 L42,-20 C52,-16 66,-12 66,-1 L4,-1 Z', sh)) + (o.sole ? rc(4, -5, 62, 5, 2, o.sole) : ''))
  + R(-20, o.b, cut(p('M-46,-200 L4,-200 L-4,-14 L-40,-14 Z', c)) + cut(p('M-44,-20 L-4,-20 C6,-16 20,-12 20,-1 L-44,-1 Z', sh)) + (o.sole ? rc(-44, -5, 64, 5, 2, o.sole) : '')); };
const neck = s => cut(p('M-16,-350 L18,-350 L20,-316 L-18,-316 Z', SK[s][1]));

const CAST = {};
const def = (id, m, draw) => CAST[id] = Object.assign({ id }, m, { draw });

// ── 1. 空野コマ（主役） ──
def('koma', { name: '空野コマ', yomi: 'そらの こま', role: '主役・2年生', line: '次の空きコマ、|どこ行こう。', h: 500,
  bio: '時間割に、なぜか毎日ぽっかり穴があく。頭のアンテナ（寝ぐせ）は、空いている教室が近いとピンと立つ。', quirk: '候補を3つ出して、けっきょく1つ目に行く。', use: '司会・あるある・説明' }, (o = {}) => {
  const s = 'a', f = o.face || 'normal';
  return legs(C.cream, C.navy, { sole: '#fff', a: o.la, b: o.lb })
   + cut(p('M-74,-306 C-92,-300 -96,-250 -92,-200 C-90,-186 -76,-184 -52,-188 L-50,-306 Z', C.yellow)) + cut(rc(-92, -236, 30, 40, 9, C.gold))
   + cut(ln('M46,-298 Q80,-262 66,-236', C.teal, 31)) + neck(s) + cut(p(TORSO, C.mint)) + cut(p('M-60,-198 Q0,-187 60,-198 L60,-182 Q0,-171 -60,-182 Z', C.teal))
   + cut(p('M-34,-236 L38,-236 L46,-196 Q0,-188 -40,-196 Z', '#76bd9a')) + cut(p('M-42,-332 C-46,-308 -20,-296 4,-296 C30,-296 48,-310 44,-332 C30,-318 -26,-318 -42,-332 Z', C.teal))
   + ln('M-12,-300 L-14,-262', C.paper, 4) + ln('M18,-300 L20,-268', C.paper, 4) + el(-14, -259, 3.4, 4.4, C.yellow) + el(20, -265, 3.4, 4.4, C.yellow)
   + ln('M-50,-322 Q-42,-262 -48,-200', C.gold, 9)
   + cut(rc(56, -290, 30, 52, 6, C.ink, 'transform="rotate(14 70 -264)"')) + rc(60, -285, 22, 40, 3, '#dff3ea', 'transform="rotate(14 70 -264)"') + ln('M66,-268 l5,5 l9,-11', C.teal, 4, 'transform="rotate(14 70 -264)"')
   + hand(66, -240, s) + g(cut(ln('M-48,-296 Q-74,-250 -58,-206', C.mint, 32)) + cut(ln('M-61,-216 L-57,-205', C.teal, 32)) + hand(-54, -188, s), `transform="rotate(${o.arm || 0} -48 -296)"`)
   + head({ skin: s, face: f, hy: -396,
     hairB: p('M-66,14 C-82,-46 -44,-88 6,-86 C56,-84 80,-46 68,2 L40,-30 L-40,40 C-54,36 -62,28 -66,14 Z', C.navy),
     hairF: p('M-62,4 C-74,-48 -40,-82 6,-82 C50,-82 76,-48 66,-8 C58,-14 54,-22 52,-32 C46,-20 32,-16 22,-32 C12,-16 -8,-14 -16,-28 C-20,-12 -30,-2 -36,2 C-38,10 -42,14 -46,16 C-54,16 -60,12 -62,4 Z', C.navy),
     top: g(cut(p('M-6,-78 C-14,-104 2,-126 26,-124 C10,-116 6,-100 12,-80 Z', C.navy)) + cut(p('M8,-78 C10,-98 26,-108 42,-102 C30,-98 24,-90 24,-76 Z', C.navy)), 'class="ant"')
       + (f === 'happy' || o.wave ? ln('M40,-132 q12,8 8,22', C.yellow, 4.5) + ln('M52,-146 q22,14 14,40', C.yellow, 4.5) : '') });
});

// ── 2. 階段のぼる ──
def('noboru', { name: '階段のぼる', yomi: 'かいだん のぼる', role: 'エレベーターを待たない男', line: 'エレベーター？|いや、もう着いた。', h: 510,
  bio: '1階のエレベーター前にできた長い列を見て、だまって階段へ向かう。だいたい先に着く。', quirk: '着いたあと、しばらく話せない。', use: 'エレベーターあるある・校舎ネタ' }, (o = {}) => {
  const s = 'c', f = o.face || 'fierce', R = '#d8614a';
  return (o.nostep ? '' : cut(p('M20,-34 L96,-34 L96,0 L20,0 Z', C.sand)) + rc(20, -34, 76, 7, 1, C.yellow))
   + cut(p('M-46,-200 L4,-200 L-4,-14 L-40,-14 Z', C.navy)) + cut(p('M-2,-202 L48,-202 C58,-170 74,-140 76,-118 L70,-46 L38,-46 L40,-108 L8,-150 Z', C.navy)) + ln('M-38,-192 L-33,-20', C.paper, 5) + ln('M50,-190 C60,-160 72,-136 71,-116 L66,-52', C.paper, 5)
   + cut(p('M34,-53 L70,-53 C80,-50 96,-46 96,-34 L34,-34 Z', C.paper)) + rc(34, -39, 62, 5, 2, R) + cut(p('M-44,-20 L-4,-20 C6,-16 20,-12 20,-1 L-44,-1 Z', C.paper)) + rc(-44, -5, 64, 5, 2, R)
   + cut(ln('M48,-298 L84,-262 L70,-312', '#bb4f3b', 31)) + neck(s) + cut(p(TORSO, R)) + cut(p('M-60,-196 Q0,-185 60,-196 L60,-182 Q0,-171 -60,-182 Z', C.navy)) + ln('M4,-322 L4,-190', C.paper, 5)
   + p('M-60,-268 L60,-268 L60,-254 L-60,-254 Z', C.paper, 'opacity=".95"')
   + cut(p('M-46,-334 C-40,-308 40,-306 48,-334 C56,-328 58,-312 50,-304 L44,-250 L24,-252 L28,-298 C10,-292 -14,-292 -28,-298 L-26,-246 L-46,-248 L-50,-304 C-58,-312 -56,-328 -46,-334 Z', C.paper)) + ln('M-44,-258 L-28,-256', C.blue, 4) + ln('M26,-262 L43,-260', C.blue, 4)
   + hand(68, -324, s, 16) + cut(ln('M-50,-296 L-86,-250 L-54,-222', R, 32)) + ln('M-62,-292 L-96,-250 L-60,-214', C.paper, 4, 'opacity=".9"') + hand(-46, -216, s, 16)
   + cut(el(-40, -196, 13, 13, C.yellow)) + el(-40, -196, 9, 9, '#fff') + ln('M-40,-196 L-40,-202 M-40,-196 L-36,-194', C.ink, 2.4) + rc(-43, -214, 6, 6, 1, C.gold)
   + head({ skin: s, face: f, hy: -398, brow: C.ink,
     hairB: p('M-64,6 C-76,-48 -40,-84 6,-82 C52,-80 74,-46 66,-6 L40,-30 L-46,30 Z', '#3a2b2a'),
     hairF: p('M-60,2 L-72,-22 L-62,-28 L-70,-52 L-52,-52 L-50,-76 L-30,-68 L-18,-92 L-2,-74 L18,-94 L26,-72 L48,-80 L48,-60 L68,-56 L60,-38 L66,-22 C40,-36 -20,-38 -44,-14 L-46,10 Z', '#3a2b2a')
       , top: cut(p('M-61,-26 C-30,-46 30,-48 63,-30 L62,-16 C30,-34 -28,-32 -59,-10 Z', C.paper)) + p('M-10,-41 L8,-43 L8,-29 L-9,-27 Z', R) + cut(p('M-58,-22 L-86,-34 L-80,-16 L-94,-6 L-60,-10 Z', C.paper))
       + el(56, -4, 4, 6, C.sky) });
});

// ── 3. 静谷しおり ──
def('shiori', { name: '静谷しおり', yomi: 'しずや しおり', role: '静けさのプロ', line: '……（ぺらっ）', h: 490,
  bio: 'いちばん静かな教室を知っている。聞かれれば教えるが、声が小さくて最後まで聞き取れない。', quirk: '本のしおりは、いつも前の本のしおり。', use: '自習・マナー（静かに使う）' }, (o = {}) => {
  const s = 'a', f = o.face || 'normal', H = '#33304f';
  return cut(p('M6,-120 L36,-120 L34,-14 L10,-14 Z', C.navy)) + cut(p('M-36,-120 L-6,-120 L-8,-14 L-34,-14 Z', C.navy)) + cut(p('M6,-20 L38,-20 C48,-16 58,-12 58,-1 L6,-1 Z', C.brown)) + cut(p('M-38,-20 L-6,-20 C4,-16 14,-12 14,-1 L-38,-1 Z', C.brown))
   + cut(p('M-46,-200 L46,-200 C54,-160 66,-120 70,-84 Q0,-70 -70,-84 C-66,-120 -54,-160 -46,-200 Z', C.plum)) + ln('M-22,-184 L-34,-82 M4,-184 L4,-78 M28,-184 L40,-82', '#5b4e89', 3)
   + cut(p('M-60,-390 C-84,-330 -84,-270 -70,-226 L62,-226 C72,-280 72,-340 58,-390 Z', H)) + cut(ln('M46,-296 Q76,-262 44,-238', '#9389c4', 30)) + neck(s) + cut(p('M-34,-328 L36,-328 L42,-186 L-40,-186 Z', C.paper)) + cut(p('M-22,-330 L4,-306 L-10,-296 Z M30,-330 L4,-306 L18,-296 Z', '#fff'))
   + cut(p('M-40,-327 C-56,-322 -60,-300 -61,-274 L-64,-176 L-22,-172 L-18,-330 Z', C.lilac)) + cut(p('M40,-327 C54,-322 60,-300 61,-274 L64,-176 L28,-172 L24,-330 Z', C.lilac)) + [-292, -262, -232].map(y => el(-28, y, 3.2, 3.2, C.paper)).join('')
   + cut(rc(-34, -262, 82, 17, 3, C.coral)) + rc(-30, -258, 76, 9, 1, C.paper) + cut(rc(-26, -279, 76, 17, 3, C.teal)) + rc(-22, -275, 70, 9, 1, C.paper) + cut(rc(-32, -244, 84, 19, 3, C.navy2)) + rc(-28, -239, 78, 9, 1, C.paper) + p('M16,-262 l9,0 l0,34 l-4.500,-6 l-4.500,6 Z', C.yellow)
   + hand(46, -234, s, 13) + cut(ln('M-50,-296 Q-76,-240 -34,-226', C.lilac, 31)) + hand(-20, -226, s, 13)
   + head({ skin: s, face: f, hy: -394, brow: H, tilt: 0, noEar: true, lash: true,
     hairB: p('M-66,60 C-86,-40 -48,-86 4,-86 C56,-86 80,-44 66,50 L44,20 L-46,66 Z', H),
     hairF: p('M-64,64 C-80,-46 -42,-82 6,-82 C54,-82 76,-44 66,8 C62,-6 58,-22 48,-38 C30,-24 0,-22 -26,-34 C-34,-14 -36,20 -40,58 C-46,66 -58,68 -64,64 Z', H),
     under: '', top: ln('M-3,8 A16,16 0 1 0 29,8 A16,16 0 1 0 -3,8', C.gold, 3.4) + ln('M30,8 A15,16 0 1 0 60,8 A15,16 0 1 0 30,8', C.gold, 3.4) + ln('M-3,5 L-38,0', C.gold, 3.4)
       + cut(p('M-42,-56 l12,-9 l20,40 l-13,0 l-6,11 Z', C.yellow)) });
});

// ── 4. 白井ビーカ ──
def('beaker', { name: '白井ビーカ', yomi: 'しらい びーか', role: '白衣を脱ぎ忘れる人', line: 'あっ、また|白衣で来ちゃった。', h: 520,
  bio: '実験の待ち時間を空きコマと呼んでいる。電車でも学食でも白衣のまま。だれも驚かなくなった。', quirk: '髪は、2回目の爆発から元に戻っていない。', use: '実験・理系あるある' }, (o = {}) => {
  const s = 'b', f = o.face || 'happy', H = '#d9793f';
  return legs(C.navy2, C.coral, { sole: '#fff' }) + cut(ln('M46,-296 L88,-276 L80,-316', '#e9e6dc', 32)) + neck(s) + cut(p('M-34,-328 L36,-328 L42,-184 L-40,-184 Z', C.yellow)) + [-300, -276, -252, -228, -204].map(y => rc(-36, y, 76, 8, 0, C.gold, 'opacity=".75"')).join('')
   + cut(p('M-38,-328 C-58,-322 -62,-300 -63,-274 L-74,-108 L-14,-104 L-12,-260 L-24,-330 Z', C.paper)) + cut(p('M38,-328 C56,-322 62,-300 63,-274 L74,-108 L22,-104 L20,-260 L28,-330 Z', C.paper))
   + cut(p('M-26,-332 L-10,-262 L-34,-284 L-42,-318 Z', '#fff')) + cut(p('M30,-332 L18,-262 L42,-284 L46,-318 Z', '#fff')) + cut(rc(-60, -188, 34, 38, 5, '#f1eee3')) + rc(-54, -200, 5, 22, 2, C.coral) + rc(-45, -198, 5, 20, 2, C.blue) + rc(34, -262, 24, 16, 3, C.teal) + rc(38, -257, 16, 3, 1, '#fff')
   + p('M-52,-128 q8,-10 16,0 q-2,10 -9,9 q-8,1 -7,-9 Z', C.mint, 'opacity=".8"')
   // フラスコ
   + cut(p('M72,-404 L92,-404 L92,-376 L114,-334 C118,-324 112,-318 104,-318 L60,-318 C52,-318 46,-324 50,-334 L72,-376 Z', '#e8f4f1')) + p('M60,-350 L104,-350 L111,-334 C114,-326 110,-322 104,-322 L60,-322 C54,-322 50,-326 53,-334 Z', C.mint) + el(76, -338, 4, 4, '#dff5ea') + el(92, -332, 3, 3, '#dff5ea') + el(86, -344, 2.500, 2.500, '#dff5ea') + rc(69, -409, 26, 7, 3, C.sky)
   + cut(el(84, -426, 12, 10, '#d7efe4') + el(97, -440, 9, 8, '#d7efe4') + el(82, -448, 7, 6, '#d7efe4')) + hand(82, -322, s, 14)
   + cut(ln('M-52,-296 Q-88,-262 -58,-232', C.paper, 33)) + cut(ln('M-66,-239 L-58,-232', '#e9e6dc', 33)) + hand(-46, -224, s, 14)
   + head({ skin: s, face: f, hy: -396, brow: '#a7552a', freckle: true, lash: true, ek: 1.08,
     hairB: el(-58, -20, 34, 36, H) + el(-44, -62, 34, 32, H) + el(0, -84, 36, 30, H) + el(44, -66, 32, 30, H) + el(64, -30, 24, 30, H) + el(-66, 22, 28, 28, H) + rc(-50, -70, 100, 70, 20, H),
     hairF: p('M-58,6 C-70,-10 -66,-34 -52,-42 C-50,-62 -28,-72 -12,-64 C2,-78 30,-74 36,-60 C54,-60 66,-42 60,-26 C62,-16 58,-12 52,-18 C44,-10 32,-14 28,-24 C18,-12 2,-14 -4,-26 C-14,-14 -26,-14 -32,-20 C-34,-4 -44,8 -58,6 Z', H),
     top: cut(p('M-62,-50 C-30,-70 34,-72 66,-54 L64,-42 C30,-58 -28,-56 -60,-36 Z', C.navy)) + cut(rc(-10, -86, 36, 30, 12, '#cfe6ea') + rc(28, -84, 34, 29, 12, '#cfe6ea')) + rc(-10, -86, 36, 30, 12, 'none', `stroke="${C.navy}" stroke-width="5"`) + rc(28, -84, 34, 29, 12, 'none', `stroke="${C.navy}" stroke-width="5"`) + ln('M-2,-66 L10,-79 M38,-64 L49,-76', '#fff', 4) + el(56, 42, 0, 0, C.ink) });
});

// ── 5. 宇都うと ──
def('uto', { name: '宇都うと', yomi: 'うと うと', role: '仮眠の達人', line: 'あと5分……|（100分経過）', h: 470,
  bio: '名字も名前も「うと」。どんな椅子でも3秒で眠れる。枕は自前、毛布はマントとして着ている。', quirk: '寝言で、次の授業の教室番号を正しく言う。', use: '休憩・昼休み・寝坊あるある' }, (o = {}) => {
  const s = 'a', f = o.face || 'sleepy', H = '#6f5a4a';
  return cut(p('M-58,-318 C-104,-240 -108,-120 -98,-44 Q-80,-34 -62,-46 Q-42,-34 -20,-46 Q4,-34 26,-46 Q48,-34 66,-46 Q84,-36 96,-46 C104,-130 98,-240 56,-318 Z', '#8fb7d6')) + [[-78, -110], [-72, -190], [74, -120], [66, -200], [-84, -66], [80, -72]].map(([x, y]) => p(`M${x},${y - 9} l2.600,6 l6.400,.6 l-4.900,4.300 l1.500,6.300 l-5.600,-3.400 l-5.600,3.400 l1.500,-6.300 l-4.900,-4.300 l6.400,-.6 Z`, C.yellow)).join('')
   + cut(p('M4,-196 L44,-196 L38,-14 L10,-14 Z', '#c9c4dd')) + cut(p('M-44,-196 L4,-196 L-4,-14 L-38,-14 Z', '#c9c4dd')) + [-150, -110, -70, -36].map(y => rc(-41, y, 38, 7, 0, '#fff', 'opacity=".6"') + rc(9, y, 32, 7, 0, '#fff', 'opacity=".6"')).join('')
   + cut(p('M4,-22 C14,-32 40,-30 54,-20 C66,-14 68,-1 60,-1 L4,-1 Z', C.pink)) + cut(p('M-44,-22 C-34,-32 -8,-30 6,-20 C18,-14 20,-1 12,-1 L-44,-1 Z', C.pink)) + el(48, -16, 2.200, 2.800, C.ink) + el(58, -14, 2.200, 2.800, C.ink) + el(0, -16, 2.200, 2.800, C.ink) + el(10, -14, 2.200, 2.800, C.ink)
   + neck(s) + cut(p('M-40,-326 C-54,-322 -56,-300 -57,-276 L-56,-184 Q0,-174 56,-184 L57,-276 C56,-300 52,-322 40,-326 Q0,-336 -40,-326 Z', '#dcd8ea')) + ln('M4,-318 L4,-184', '#b9b3d3', 3) + [-296, -262, -228].map(y => el(-4, y, 4, 4, C.plum)).join('')
   // 枕
   + cut(p('M-4,-262 C20,-272 66,-272 88,-260 C98,-240 98,-206 88,-188 C64,-178 20,-178 -6,-188 C-14,-210 -14,-240 -4,-262 Z', '#fff')) + ln('M4,-252 C28,-260 60,-260 80,-251', C.sky, 3) + ln('M4,-198 C28,-190 60,-190 80,-199', C.sky, 3) + p('M42,-240 c-12,2 -20,12 -18,22 c3,10 16,13 25,6 c-10,1 -17,-4 -17,-13 c0,-7 4,-12 10,-15 Z', C.sky)
   + cut(ln('M-46,-296 Q-66,-236 -6,-222', '#dcd8ea', 30)) + hand(8, -221, s, 13) + cut(ln('M50,-298 Q78,-280 76,-262', '#dcd8ea', 29)) + hand(76, -250, s, 13)
   + cut(p('M-54,-326 C-30,-312 34,-312 56,-326 C60,-316 56,-306 48,-302 C20,-292 -20,-292 -46,-302 C-56,-306 -58,-318 -54,-326 Z', '#7da7c8')) + cut(p('M-8,-304 L4,-298 L16,-304 L14,-288 L4,-294 L-6,-288 Z', C.yellow))
   + head({ skin: s, face: f, hy: -388, brow: H, tilt: 7,
     hairB: p('M-66,24 C-86,-40 -48,-86 4,-86 C54,-86 82,-46 70,10 L44,-20 L-44,46 Z', H),
     hairF: p('M-62,18 C-80,-44 -42,-82 4,-82 C48,-82 78,-50 68,2 C60,-4 54,-16 50,-30 C40,-20 26,-20 16,-34 C4,-18 -14,-16 -26,-26 C-28,-10 -34,4 -40,14 C-46,24 -58,26 -62,18 Z', H),
     top: cut(p('M-64,-60 C-30,-84 40,-84 70,-56 L68,-48 C40,-70 -30,-70 -62,-50 Z', C.navy2)) + cut(p('M-26,-86 C-6,-94 44,-92 58,-80 C64,-64 58,-50 46,-48 C34,-46 28,-56 18,-57 C8,-56 2,-46 -12,-48 C-28,-50 -36,-70 -26,-86 Z', C.navy2)) + ln('M-14,-70 q9,8 18,0 M28,-68 q9,8 18,0', C.sky, 3.600)
       + `<g font-family="Round" font-weight="900" fill="${C.blue}"><text x="76" y="-56" font-size="26">z</text><text x="94" y="-82" font-size="34">z</text></g>` });
});

// ── 6. バンショ教授 ──
def('bansho', { name: 'バンショ教授', yomi: 'ばんしょ きょうじゅ', role: '黒板を愛しすぎた人', line: 'まだ、右下が|空いておるな。', h: 540,
  bio: '黒板の空きスペースを見ると書かずにいられない。相棒の巨大チョークは、特別な日にだけ使う。', quirk: '消すのも速い。学生が写し終わる3秒前に消す。', use: '授業あるある・豆知識' }, (o = {}) => {
  const s = 'b', f = o.face || 'normal', H = '#d5d6d6';
  return cut(p('M2,-210 L44,-210 L40,-14 L8,-14 Z', '#6b6f7f')) + cut(p('M-46,-210 L4,-210 L-4,-14 L-40,-14 Z', '#6b6f7f')) + cut(p('M4,-20 L42,-20 C52,-16 68,-12 68,-1 L4,-1 Z', '#5a3b2a')) + cut(p('M-44,-20 L-4,-20 C6,-16 22,-12 22,-1 L-44,-1 Z', '#5a3b2a'))
   + cut(ln('M46,-314 Q84,-286 88,-262', '#8a5a37', 33)) + g(neck(s), 'transform="translate(0,-18)"') + cut(p('M-34,-346 L36,-346 L40,-200 L-38,-200 Z', C.paper)) + cut(p('M-6,-334 L14,-334 L18,-322 L12,-316 L20,-232 L5,-216 L-8,-232 L-2,-316 L-10,-322 Z', C.teal)) + [-300, -280, -260, -240].map(y => ln(`M-6,${y} L16,${y - 8}`, C.yellow, 3)).join('')
   + cut(p('M-40,-344 C-58,-340 -64,-314 -65,-288 L-68,-178 Q-40,-168 -12,-172 L-4,-262 L-22,-346 Z', C.brown)) + cut(p('M40,-344 C56,-340 64,-314 65,-288 L68,-178 Q44,-168 14,-172 L10,-262 L28,-346 Z', C.brown)) + [[-54, -300], [-42, -280], [-56, -260], [-44, -238], [-58, -218], [-42, -200], [50, -300], [38, -280], [52, -258], [40, -236], [54, -214], [36, -196]].map(([x, y]) => ln(`M${x},${y} l7,7 m0,-7 l-7,7`, '#8a5532', 2)).join('')
   + cut(p('M-26,-348 L-6,-268 L-34,-292 L-44,-330 Z', '#8a5532')) + cut(p('M32,-348 L12,-268 L40,-292 L48,-330 Z', '#8a5532')) + el(-2, -230, 4, 4, C.gold) + cut(p('M34,-288 l24,-3 l0,13 l-24,3 Z', C.paper))
   // 巨大チョーク
   + cut(p('M78,-392 L104,-392 L108,-8 Q91,2 74,-8 Z', '#fff')) + p('M95,-390 L104,-390 L107,-8 Q100,-3 96,-3 Z', '#dcdfe2') + cut(p('M77,-212 L105,-212 L106,-150 L76,-150 Z', C.mint)) + ln('M82,-198 L100,-198 M82,-181 L100,-181 M82,-164 L100,-164', C.teal, 3)
   + hand(90, -248, s, 16) + cut(ln('M-54,-312 Q-94,-262 -52,-238', C.brown, 34)) + el(-74, -262, 9, 12, '#7a4a2b') + cut(rc(-52, -256, 40, 26, 5, C.navy)) + rc(-52, -238, 40, 9, 2, C.cream) + hand(-44, -232, s, 15)
   + [[-78, -330, 4], [-66, -346, 3], [-88, -312, 2.500], [66, -350, 3.500]].map(([x, y, r]) => el(x, y, r, r, '#fff')).join('')
   + head({ skin: s, face: f, hy: -414, brow: '', mx: 30,
     hairB: el(-56, -8, 26, 32, H) + el(-52, 20, 20, 22, H) + el(-40, -44, 24, 24, H),
     hairF: p('M-56,-2 C-74,-20 -62,-54 -44,-56 C-40,-46 -40,-20 -38,0 C-42,10 -50,10 -56,-2 Z', H) + p('M56,-14 C66,-26 64,-44 54,-46 C52,-36 54,-24 56,-14 Z', H),
     under: '', top: ln('M-1,7 A15,15 0 1 0 29,7 A15,15 0 1 0 -1,7 M31,7 A14,15 0 1 0 59,7 A14,15 0 1 0 31,7 M-1,4 L-36,2', C.navy, 3.600)
       + cut(p('M0,-19 C8,-28 24,-26 28,-17 C20,-19 10,-17 2,-13 Z', '#f1f1ee') + p('M34,-18 C40,-26 54,-26 60,-16 C52,-18 42,-17 36,-13 Z', '#f1f1ee'))
       + cut(p('M30,28 C20,22 4,26 -4,40 C8,42 22,42 30,35 C38,42 52,42 62,38 C56,24 40,22 30,28 Z', '#f1f1ee')) + ln('M-2,-56 C12,-62 30,-60 38,-54', SK.b[1], 2.600) + cut(p('M-6,-64 C-2,-82 14,-86 24,-80 C16,-78 10,-72 10,-64 Z', H)) });
});

// ── 7. カギヤさん ──
def('kagiya', { name: 'カギヤさん', yomi: 'かぎやさん', role: '戸じまりの番人', line: 'そろそろ、|閉めますよ〜。', h: 480,
  bio: '腰の鍵束の音で、だれよりも早く来たことが分かる。最後の1人が出るまで、ドアの前でにこにこ待つ。', quirk: '鍵の番号は全部おぼえている。家の鍵だけ、よく失くす。', use: '退出・忘れ物・マナー' }, (o = {}) => {
  const s = 'b', f = o.face || 'happy', H = '#8f8a92';
  return legs('#3b4a78', C.ink) + cut(ln('M48,-292 Q84,-280 92,-304', '#33416c', 33)) + neck(s) + cut(p('M-44,-326 C-64,-320 -70,-298 -71,-272 L-68,-178 Q0,-166 68,-178 L71,-272 C70,-298 62,-320 44,-326 Q0,-336 -44,-326 Z', '#42538a')) + ln('M4,-318 L4,-190', C.navy, 3) + [-292, -262, -232].map(y => el(4, y, 4, 4, C.yellow)).join('')
   + cut(rc(-52, -290, 38, 34, 4, '#394979')) + cut(rc(22, -290, 38, 34, 4, '#394979')) + rc(27, -298, 28, 11, 2, C.paper) + rc(31, -294, 20, 3, 1, C.coral) + cut(p('M-34,-332 L4,-310 L-20,-292 L-46,-316 Z', '#4e60a0')) + cut(p('M42,-332 L4,-310 L30,-292 L50,-316 Z', '#4e60a0'))
   + cut(p('M-69,-200 Q0,-188 69,-200 L68,-178 Q0,-166 -68,-178 Z', '#5a3b2a')) + rc(-8, -196, 24, 18, 3, C.gold) + rc(-3, -192, 14, 10, 1, '#5a3b2a')
   // 鍵束
   + ln('M-46,-178 m-22,18 a22,22 0 1 0 44,0 a22,22 0 1 0 -44,0', C.gold, 6) + [[-70, -146, 24], [-56, -134, 8], [-40, -134, -10], [-26, -148, -28]].map(([x, y, a], i) => cut(g(el(0, 6, 8, 8, i % 2 ? C.yellow : '#dfe3ea') + rc(-3, 12, 6, 34, 2, i % 2 ? C.yellow : '#dfe3ea') + rc(0, 32, 10, 5, 1, i % 2 ? C.yellow : '#dfe3ea') + rc(0, 40, 8, 5, 1, i % 2 ? C.yellow : '#dfe3ea') + el(0, 6, 3, 3, '#42538a'), `transform="translate(${x},${y}) rotate(${a})"`))).join('')
   + hand(94, -322, s, 16) + ln('M86,-334 L82,-346 M94,-337 L94,-350 M102,-334 L106,-345', SK.b[0], 8) + cut(ln('M-54,-294 Q-92,-250 -76,-204', '#42538a', 34)) + hand(-70, -188, s, 15)
   + head({ skin: s, face: f, hy: -390, brow: H,
     hairB: p('M-64,34 C-82,-30 -50,-80 6,-80 C54,-80 78,-40 66,8 L44,-20 L-44,44 Z', H) + el(-58, 30, 20, 20, H),
     hairF: p('M-60,24 C-72,-20 -58,-44 -40,-48 C-30,-40 40,-44 62,-34 C68,-20 64,-8 60,2 C56,-10 52,-20 44,-24 C20,-18 -10,-18 -30,-24 C-32,-6 -36,8 -42,20 C-48,28 -56,28 -60,24 Z', H),
     under: ln('M56,-1 l7,-4 M57,5 l8,0', SK.b[1], 2), top: cut(p('M-62,-36 C-64,-84 -34,-98 6,-98 C46,-98 68,-80 64,-36 C30,-50 -30,-50 -62,-36 Z', '#42538a')) + cut(p('M-62,-44 C-30,-58 32,-58 64,-44 L64,-34 C32,-48 -30,-48 -62,-34 Z', C.navy)) + cut(p('M10,-46 C40,-48 78,-38 86,-24 C64,-32 36,-34 12,-32 Z', C.ink)) + el(10, -72, 9, 9, C.gold) + el(10, -75, 3, 3, C.ink) + rc(8.500, -74, 3, 8, 1, C.ink) });
});

// ── 8. 早部ベン ──
def('ben', { name: '早部ベン', yomi: 'はやべ べん', role: '昼休みを先取りする男', line: '2限？|もう昼休みです。', h: 480,
  bio: '4限までの長い1日を、おにぎりの数で数えている。学食の日替わりは1か月先まで頭に入っている。', quirk: '分けてくれる。ただし、梅だけは分けない。', use: '学食・昼休み・差し入れ' }, (o = {}) => {
  const s = 'a', f = o.face || 'happy', H = '#2e2a38';
  return cut(p('M4,-190 L56,-190 L48,-14 L10,-14 Z', C.tan)) + cut(p('M-58,-190 L4,-190 L-6,-14 L-46,-14 Z', C.tan)) + cut(p('M4,-20 L50,-20 C60,-16 72,-12 72,-1 L4,-1 Z', C.deep)) + cut(p('M-50,-20 L-6,-20 C6,-16 20,-12 20,-1 L-50,-1 Z', C.deep)) + rc(4, -5, 68, 5, 2, '#fff') + rc(-50, -5, 70, 5, 2, '#fff')
   + cut(ln('M56,-288 Q104,-276 82,-318', C.gold, 35)) + neck(s) + cut(p('M-46,-326 C-74,-316 -84,-284 -86,-248 C-88,-206 -80,-180 -66,-172 Q0,-158 66,-172 C82,-180 90,-206 88,-248 C86,-284 76,-316 46,-326 Q0,-336 -46,-326 Z', C.yellow)) + cut(p('M-32,-334 L4,-306 L-18,-290 L-42,-318 Z', '#fff')) + cut(p('M40,-334 L4,-306 L28,-290 L48,-318 Z', '#fff')) + ln('M4,-300 L4,-268', C.gold, 3) + el(4, -286, 3, 3, C.gold)
   + cut(p('M20,-262 h44 v30 c0,12 -44,12 -44,0 Z', C.gold)) + p('M42,-256 l12,20 h-24 Z', '#fff', 'stroke="#fff" stroke-width="5" stroke-linejoin="round"') + rc(37, -244, 10, 10, 1, C.ink)
   // おにぎり
   + cut(p('M86,-384 C92,-392 100,-392 106,-384 L130,-344 C134,-334 128,-326 118,-326 L74,-326 C64,-326 58,-334 62,-344 Z', '#fff')) + cut(rc(84, -348, 24, 24, 2, C.ink)) + p('M108,-386 a13,13 0 0 0 16,22 L108,-388 Z', SK.a[0], 'opacity="0"') + el(96, -362, 4, 3.500, C.coral) + hand(82, -328, s, 15)
   // 弁当の包み
   + cut(ln('M-66,-290 Q-108,-240 -82,-196', C.yellow, 36)) + cut(p('M-122,-176 h76 v44 q0,8 -8,8 h-60 q-8,0 -8,-8 Z', C.coral)) + p('M-122,-160 h76 v10 h-76 Z', '#fff', 'opacity=".85"') + cut(p('M-84,-176 C-104,-200 -116,-192 -110,-180 Z M-84,-176 C-64,-200 -52,-192 -58,-180 Z', C.coral)) + cut(el(-84, -177, 9, 8, C.red)) + hand(-78, -190, s, 15)
   + g(head({ skin: s, face: f, hy: 0, brow: H, ek: .92,
     hairB: p('M-66,6 C-76,-46 -42,-80 6,-80 C54,-80 76,-46 68,-4 L40,-30 L-46,28 Z', H),
     hairF: p('M-62,2 C-72,-46 -38,-78 6,-78 C50,-78 74,-46 66,-12 C60,-20 58,-28 56,-38 C34,-30 -10,-32 -34,-42 C-38,-24 -38,-4 -44,10 C-52,14 -60,10 -62,2 Z', H),
     top: el(45, 38, 3.400, 2.800, '#fff', `stroke="${C.grey}" stroke-width=".8"`) + el(50, 32, 2.800, 2.400, '#fff', `stroke="${C.grey}" stroke-width=".8"`) }), 'transform="translate(0,-392) scale(1.1,1.02)"');
});

// ── 9. レダ（フクロウ） ──
def('reda', { name: 'レダ', yomi: 'れだ', role: 'レーダーのフクロウ', line: 'ホー……|ひとつ、空いてる。', h: 270, fly: 0,
  bio: '校舎を見わたすフクロウ。目がレーダーになっていて、ぐるりと回すと空いている教室が分かる。', quirk: '夜行性のはずなのに、1限から起きている。', use: '案内役・豆知識・締めのひとこと' }, (o = {}) => {
  const f = o.face || 'normal'; const ring = x => el(x, -168, 40, 40, '#e9f6ef') + [31, 21].map((r, i) => el(x, -168, r, r, 'none', `stroke="${i ? C.teal : C.mint}" stroke-width="5"`)).join('') + (f === 'happy' ? ln(`M${x - 13},-163 Q${x},-182 ${x + 13},-163`, C.ink, 6) : f === 'sleepy' ? ln(`M${x - 13},-168 L${x + 13},-168`, C.ink, 6) : el(x, -168, f === 'wow' ? 6 : 12, f === 'wow' ? 6 : 12, C.ink) + el(x + 4, -173, 3.600, 3.600, '#fff'));
  return cut(p('M-34,-18 l-10,16 h12 l4,-8 l4,8 h12 l-6,-18 Z M18,-18 l-10,16 h12 l4,-8 l4,8 h12 l-6,-18 Z', C.yellow)) + cut(p('M60,-120 C104,-104 108,-52 82,-22 C66,-40 56,-80 60,-120 Z', C.deep)) + cut(p('M0,-226 C70,-226 92,-160 88,-96 C84,-40 50,-12 0,-12 C-50,-12 -84,-40 -88,-96 C-92,-160 -70,-226 0,-226 Z', C.teal))
   + cut(p('M0,-122 C36,-122 54,-92 50,-62 C46,-34 26,-20 0,-20 C-26,-20 -46,-34 -50,-62 C-54,-92 -36,-122 0,-122 Z', C.cream)) + [[-22, -92], [0, -92], [22, -92], [-32, -72], [-11, -72], [11, -72], [32, -72], [-22, -52], [0, -52], [22, -52]].map(([x, y]) => ln(`M${x - 7},${y} q7,10 14,0`, C.mint, 4)).join('')
   + cut(p('M-60,-120 C-104,-104 -108,-52 -82,-22 C-66,-40 -56,-80 -60,-120 Z', C.deep)) + ln('M-86,-84 q8,8 16,2 M-88,-62 q8,8 18,2', C.mint, 4)
   + cut(p('M-74,-192 L-88,-252 L-34,-222 Z', C.teal) + p('M74,-192 L84,-240 L34,-222 Z', C.teal)) + cut(ring(-38)) + cut(ring(38)) + cut(p('M-11,-152 Q0,-162 11,-152 L0,-130 Z', C.yellow))
   // アンテナ
   + ln('M-66,-236 L-74,-266', C.navy, 5) + cut(p('M-100,-282 C-98,-258 -70,-246 -52,-262 Z', C.paper)) + ln('M-77,-270 L-88,-290', C.navy, 4) + el(-89, -292, 6, 6, C.coral) + (o.wave === false ? '' : ln('M-108,-300 q-8,-14 4,-24 M-122,-300 q-14,-26 10,-42', C.yellow, 5));
});

// ── 10. トントン（ドア） ──
def('tonton', { name: 'トントン', yomi: 'とんとん', role: '教室のドア', line: '開ける前に、|まどからチラッ。', h: 330,
  bio: '中のようすを、いちばんよく知っている。ノックされると照れて、すこしだけ開いてしまう。', quirk: 'ドアノブを触られると、くしゃみが出る。', use: '「使う前にドア越しに確認」の案内' }, (o = {}) => {
  const f = o.face || 'normal';
  return cut(ln('M-26,-40 L-26,-10', C.navy, 15) + p('M-40,-14 h28 q12,2 12,13 h-40 Z', C.coral)) + cut(ln('M26,-40 L26,-10', C.navy, 15) + p('M12,-14 h28 q12,2 12,13 h-40 Z', C.coral)) + cut(ln('M66,-150 Q100,-130 98,-92', C.brown, 15)) + cut(el(98, -84, 13, 12, C.paper))
   + cut(rc(-76, -318, 152, 288, 8, '#5a6172')) + cut(rc(-66, -308, 132, 270, 4, '#c98a55')) + rc(-58, -140, 116, 92, 4, '#bb7c48') + ln('M-50,-130 h100 v74 h-100 Z', '#d9a06c', 3) + ln('M-62,-300 v254 M60,-300 v254', '#b5763f', 2)
   + cut(rc(-46, -280, 92, 104, 10, C.navy)) + rc(-39, -273, 78, 90, 6, '#dcebf2') + p('M-39,-215 L8,-273 L26,-273 L-39,-193 Z', '#fff', 'opacity=".6"') + eyes(f, -17, 19, -224, { k: 1.25, brow: C.ink })
   + el(-34, -164, 11, 6.500, C.coral, 'opacity=".45"') + el(34, -164, 11, 6.500, C.coral, 'opacity=".45"') + mouth(f, 0, -152, 1.3) + cut(rc(44, -170, 14, 40, 6, '#e2e5ea')) + cut(el(48, -150, 13, 12, C.gold)) + el(44, -154, 4, 3, '#fff', 'opacity=".7"')
   + cut(rc(-30, -304, 60, 17, 3, C.paper)) + rc(-22, -299, 26, 6, 1, C.navy2) + rc(8, -299, 14, 6, 1, C.mint) + cut(ln('M-66,-150 Q-112,-150 -102,-196', C.brown, 15)) + cut(el(-101, -204, 14, 13, C.paper)) + ln('M-124,-226 l-9,-9 M-108,-232 l-2,-12 M-128,-208 l-12,-1', C.yellow, 5);
});

// ── 11. チョーク三きょうだい ──
def('chalks', { name: 'チョーク三きょうだい', yomi: 'シロ・キイ・モモ', role: '黒板のすみに住む', line: '折れても、|めげない！', h: 190,
  bio: '長男のシロ、しっかり者のキイ、末っ子のモモ。授業のたびに背がちぢむが、本人たちは成長だと思っている。', quirk: '3人いっしょだと、かならず相合傘を描く。', use: 'カウント・ランキング・3択クイズ' }, (o = {}) => {
  const f = o.face || 'happy'; const one = (x, h, c, d, r, fc, i) => g(cut(ln('M-9,-16 L-9,-4 M9,-16 L9,-4', C.navy, 6)) + cut(p(`M-22,-${h} Q0,-${h + 9} 22,-${h} L24,-14 Q0,-6 -24,-14 Z`, c)) + p(`M10,-${h + 2} Q18,-${h + 2} 22,-${h} L24,-14 Q17,-10 11,-10 Z`, d, 'opacity=".7"') + cut(rc(-24, -44, 48, 28, 3, r)) + ln('M-16,-30 h32', '#fff', 3, 'opacity=".8"') + eyes(fc, -8, 11, -h + 36, { k: .82, brow: '' }) + el(-15, -h + 50, 5, 3.500, C.coral, 'opacity=".4"') + el(18, -h + 50, 5, 3.500, C.coral, 'opacity=".4"') + mouth(fc, 2, -h + 53, .72)
     + (i === 0 ? cut(ln('M-24,-74 Q-40,-90 -34,-108', c, 8)) + cut(ln('M24,-74 Q36,-66 40,-56', c, 8)) : i === 1 ? ln('M24,-66 Q36,-60 28,-50', c, 8) + ln('M-24,-66 Q-36,-60 -28,-50', c, 8) : cut(ln('M22,-60 Q38,-72 38,-88', c, 8)) + cut(ln('M-22,-58 Q-34,-50 -36,-42', c, 8))), `transform="translate(${x},0)"`);
  return one(-58, 176, '#fdfdfa', '#d9dce0', C.navy2, f, 0) + one(4, 142, '#ffd867', '#e0ac35', C.teal, o.face || 'normal', 1) + one(60, 108, '#f7b7b4', '#de8f8f', C.plum, o.face || 'wow', 2)
   + ln('M-104,-10 q10,-8 20,0 M78,-6 q10,-7 20,0', '#fff', 5);
});

// ── 12. 昇降さま（エレベーター） ──
def('shoko', { name: '昇降さま', yomi: 'しょうこうさま', role: 'いつも満員のエレベーター', line: '満員です。|（本日3回目）', h: 370,
  bio: '自分のペースを決してくずさない。急いでいる人ほど、目の前で閉まる。シルクハットは最上階まで行った証。', quirk: '階段のぼるを、ひそかにライバルだと思っている。', use: '待ち時間・校舎あるある' }, (o = {}) => {
  const f = o.face || 'fierce'; const lamp = (x, up, on) => p(up ? `M${x},-262 l15,24 h-30 Z` : `M${x},-238 l15,-24 h-30 Z`, on ? C.yellow : '#5b6684', `stroke="${on ? C.yellow : '#5b6684'}" stroke-width="5" stroke-linejoin="round"`);
  return cut(rc(-58, -20, 40, 20, 6, C.ink)) + cut(rc(18, -20, 40, 20, 6, C.ink)) + cut(ln('M84,-140 Q112,-120 104,-86', C.grey, 14)) + cut(el(103, -78, 13, 12, '#fff')) + cut(rc(-92, -290, 184, 276, 12, '#8d95a5')) + cut(rc(-82, -280, 164, 58, 8, C.navy))
   + (f === 'happy' ? ln('M-52,-244 Q-34,-266 -16,-244 M16,-244 Q34,-266 52,-244', C.yellow, 7) : f === 'wow' ? el(-34, -251, 14, 14, C.yellow) + el(34, -251, 14, 14, C.yellow) + el(-34, -251, 5, 5, C.navy) + el(34, -251, 5, 5, C.navy) : f === 'sad' ? lamp(-34, 0, 1) + lamp(34, 0, 1) : f === 'sleepy' ? ln('M-50,-250 h32 M18,-250 h32', '#c99a35', 7) : lamp(-34, 1, 1) + lamp(34, 1, 1))
   + cut(rc(-72, -212, 144, 186, 4, C.ink)) + rc(-66, -206, 132, 174, 2, '#4a3f38')
   // 中はぎゅうぎゅう
   + `<clipPath id="elv"><rect x="-66" y="-206" width="132" height="174"/></clipPath><g clip-path="url(#elv)">` + [[-22, -118, C.mint, SK.a[0], C.navy], [18, -128, C.coral, SK.b[0], '#6f5a4a'], [-4, -84, C.lilac, SK.a[0], '#33304f']].map(([x, y, c, k, h]) => el(x, y + 44, 24, 34, c) + el(x, y, 18, 18, k) + p(`M${x - 19},${y + 2} a19,19 0 0 1 38,0 q-10,-11 -19,-9 q-10,-2 -19,9 Z`, h) + el(x - 6, y + 3, 2, 3, C.ink) + el(x + 6, y + 3, 2, 3, C.ink)).join('') + '</g>'
   + cut(rc(-72, -212, 38, 186, 2, '#c8ced8')) + cut(rc(34, -212, 38, 186, 2, '#c8ced8')) + ln('M-64,-200 v160 M64,-200 v160', '#b2b9c6', 3) + rc(-39, -170, 4, 90, 2, '#8d95a5') + rc(35, -170, 4, 90, 2, '#8d95a5')
   + cut(p('M-30,-215 C-12,-228 -4,-218 0,-215 C4,-218 12,-228 30,-215 C40,-208 48,-214 50,-222 C52,-204 34,-196 18,-200 C8,-202 2,-206 0,-207 C-2,-206 -8,-202 -18,-200 C-34,-196 -52,-204 -50,-222 C-48,-214 -40,-208 -30,-215 Z', C.ink))
   + cut(ln('M-84,-140 Q-116,-140 -110,-104', C.grey, 14)) + cut(el(-109, -96, 13, 12, '#fff')) + ln('M-109,-92 L-116,-2', C.brown, 7) + el(-109, -100, 8, 7, C.gold)
   + cut(p('M-48,-298 L-44,-362 Q0,-372 44,-362 L48,-298 Z', C.navy)) + cut(p('M-47,-316 L47,-316 L48,-300 L-48,-300 Z', C.coral)) + cut(p('M-74,-296 Q0,-314 74,-296 Q72,-284 60,-284 L-60,-284 Q-72,-284 -74,-296 Z', C.navy));
});

// ── 13. ツクガメ ──
def('tsukugame', { name: 'ツクガメ', yomi: 'つくがめ', w: 370, role: '甲羅が机のカメ', line: 'どうぞ、|空いてますよ。', h: 200,
  bio: '背中の机は、いつでもだれでも使ってよい。人がのると、起こさないように1ミリずつ歩く。', quirk: '席をゆずられると、どこに座ればいいか分からない。', use: '席・自習・ゆずりあい' }, (o = {}) => {
  const f = o.face || 'normal', G = '#8dbb78', D = '#6d9c5c';
  return cut(p('M-114,-46 C-134,-44 -142,-34 -146,-26 C-130,-24 -116,-26 -106,-32 Z', D)) + [[-66, D], [44, D]].map(([x, c]) => cut(p(`M${x},-52 h34 l3,42 q0,9 -9,9 h-26 q-8,0 -7,-9 Z`, c))).join('')
   + cut(p('M78,-66 C100,-70 104,-96 106,-112 C110,-140 134,-150 154,-142 C178,-132 180,-98 160,-86 C146,-78 136,-76 130,-60 C122,-36 96,-34 78,-40 Z', G))
   + cut(p('M-116,-50 C-116,-96 -70,-124 -10,-124 C54,-124 98,-96 98,-50 C98,-34 -116,-34 -116,-50 Z', C.deep)) + ln('M-62,-46 L-44,-86 L-8,-86 L10,-46 M-8,-86 L24,-86 L46,-46 M-44,-86 L-58,-108 M24,-86 L38,-110 M-10,-86 L-10,-122', C.mint, 5) + cut(p('M-120,-50 Q-10,-34 102,-50 L98,-34 Q-10,-20 -114,-34 Z', C.sand))
   + [[-92, D], [18, D]].map(([x, c]) => cut(p(`M${x},-44 h36 l3,34 q0,9 -9,9 h-28 q-8,0 -7,-9 Z`, G)) + ln(`M${x + 8},-4 v-4 M${x + 18},-4 v-4 M${x + 28},-4 v-4`, D, 3)).join('')
   // 机
   + ln('M-86,-160 L-86,-104 M66,-160 L66,-104', '#69748a', 9) + cut(rc(-108, -174, 196, 17, 5, '#e6c793')) + rc(-108, -162, 196, 5, 2, '#c99f63') + cut(rc(-92, -188, 52, 14, 3, C.coral)) + rc(-88, -184, 46, 6, 1, C.paper) + cut(p('M-20,-200 h28 l-3,26 h-22 Z', '#fff')) + ln('M8,-194 q12,2 8,12 q-3,5 -12,4', '#fff', 5) + ln('M-12,-208 q-5,-7 0,-13 M0,-208 q-5,-7 0,-13', '#fff', 4) + cut(p('M30,-174 L36,-196 H70 L64,-174 Z', C.paper)) + ln('M42,-188 h20 M40,-181 h20', C.grey, 3)
   + eyes(f, 142, 164, -118, { k: .95, brow: '' }) + el(134, -104, 7, 5, C.coral, 'opacity=".4"') + mouth(f, 156, -100, .8) + p('M112,-138 q8,-12 20,-12 l-6,12 Z', D);
});

// ── 14. ゴゲンちゃん（5限のおばけ） ──
def('gogen', { name: 'ゴゲンちゃん', yomi: 'ごげんちゃん', role: '5限のおばけ', line: 'この時間、|しずかで好き。', h: 270,
  bio: '人がへる夕方の教室にふわりと現れる。こわがらせる気はまったくなく、むしろ人が来ると喜ぶ。', quirk: '写真に写ろうとして、いつも半分だけ見切れる。', use: '夕方の空き教室・見つけてクイズ' }, (o = {}) => {
  const f = o.face || 'happy';
  return el(0, -4, 58, 8, C.ink, 'opacity=".16"') + g(cut(p('M0,-262 C58,-262 82,-216 82,-160 L88,-52 C82,-34 70,-34 62,-48 C54,-30 38,-30 30,-46 C22,-28 4,-28 -4,-44 C-12,-28 -30,-28 -38,-46 C-46,-32 -62,-32 -68,-48 C-76,-36 -88,-38 -90,-54 L-82,-160 C-82,-216 -58,-262 0,-262 Z', '#fbfbf8'))
   + p('M50,-240 C74,-220 80,-190 80,-160 L87,-52 C82,-38 72,-36 64,-46 C70,-110 66,-190 50,-240 Z', '#d9def0', 'opacity=".75"') + eyes(f, -22, 26, -178, { k: 1.35, brow: '' }) + el(-42, -154, 13, 8, C.pink, 'opacity=".75"') + el(46, -154, 13, 8, C.pink, 'opacity=".75"') + mouth(f, 2, -150, 1.2)
   + cut(p('M-78,-138 C-104,-142 -118,-128 -116,-112 C-106,-100 -88,-102 -74,-110 Z', '#fbfbf8')) + cut(p('M80,-134 C100,-150 118,-146 122,-130 C116,-114 98,-106 82,-106 Z', '#fbfbf8'))
   + cut(p('M0,-112 L-28,-126 L-28,-94 Z M4,-112 L32,-126 L32,-94 Z', C.plum)) + cut(el(2, -111, 8, 8, C.lilac)) + cut(rc(88, -152, 14, 40, 3, C.coral, 'transform="rotate(24 95 -132)"') + el(97, -131, 13, 13, C.yellow)) + el(97, -131, 9, 9, '#fff') + ln('M97,-131 L97,-137 M97,-131 L102,-129', C.ink, 2.600)
   + cut(p('M-34,-258 C-30,-288 6,-296 26,-276 L36,-252 C14,-264 -14,-266 -34,-258 Z', C.plum)) + cut(p('M-40,-250 C-16,-264 18,-262 42,-246 L38,-238 C16,-250 -14,-252 -38,-242 Z', C.navy2)) + cut(el(28, -284, 8, 8, C.yellow)), 'class="float"');
});

const ORDER = ['koma', 'noboru', 'shiori', 'beaker', 'uto', 'bansho', 'kagiya', 'ben', 'reda', 'tonton', 'chalks', 'shoko', 'tsukugame', 'gogen'];
// 1人ぶんの SVG（単独で使う用）
function charSVG(id, o = {}) { const w = o.w || CAST[id].w || 340, h = o.h || 580; return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${-w / 2} ${-h + 14} ${w} ${h}" ${o.attr || ''}>${DEFS}${CAST[id].draw(o)}</svg>`; }
