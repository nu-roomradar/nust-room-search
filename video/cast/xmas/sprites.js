// クリスマスの2日つづき（リール32・33）の部品。基本の部品は ../reel31/sprites.js
const RD = '#c9453f', WH = '#fdfbf5', GR = '#3f7d5c';
// サンタ帽。人の頭の中心が (0,0)
const SANTA = cut(p('M-60,-34 C-58,-92 -14,-124 38,-118 C74,-113 98,-90 100,-56 C84,-76 66,-80 54,-74 C60,-62 63,-52 64,-40 C34,-60 -34,-58 -60,-34 Z', RD)) + ln('M-30,-70 Q0,-96 40,-96', '#b23a36', 4) + cut(p('M-68,-36 C-40,-64 40,-66 70,-42 C76,-32 74,-20 66,-16 C36,-40 -36,-38 -62,-10 C-72,-14 -74,-28 -68,-36 Z', WH)) + cut(el(100, -48, 14, 14, WH));
const hatAt = (x, y, k, r = 0) => g(SANTA, `transform="translate(${x},${y}) rotate(${r}) scale(${k})"`);
const HOLLY = g(cut(p('M0,0 C-10,-16 -34,-18 -44,-6 C-34,8 -12,10 0,0 Z', GR) + p('M0,0 C10,-18 34,-22 46,-10 C36,6 12,10 0,0 Z', GR)) + cut(el(-3, 2, 6.5, 6.5, RD) + el(6, 5, 6.5, 6.5, RD)), 'transform="translate(-26,-66)"');
const KOMA_HAT = g(SANTA, 'transform="rotate(-4)"') + g(cut(p('M-10,0 C-18,-26 -2,-48 22,-46 C6,-38 2,-22 8,-2 Z', C.navy)) + cut(p('M4,0 C6,-20 22,-30 38,-24 C26,-20 20,-12 20,2 Z', C.navy)), 'transform="translate(-14,-106) scale(.95)"');
const H4 = { koma: KOMA_HAT, kagiya: HOLLY };
const CANE = `<clipPath id="cane"><path d="M78,-392 L104,-392 L108,-8 Q91,2 74,-8 Z"/></clipPath><g clip-path="url(#cane)">${Array.from({ length: 14 }, (_, i) => p(`M66,${-400 + i * 32} L116,${-424 + i * 32} V${-408 + i * 32} L66,${-384 + i * 32} Z`, RD)).join('')}</g>`;
const xm = (id, face, hat) => { HAT = hat ? (H4[id] ?? SANTA) : ''; let s = CAST[id].draw({ face, wave: false }); HAT = '';
  if (id === 'bansho') s += CANE + hand(90, -248, 'b', 16);
  if (id === 'tsukugame') s += cut(p('M-74,-214 h84 v40 h-84 Z', '#fffaf0')) + rc(-74, -196, 84, 9, 0, '#f0a9a0') + cut(p('M-80,-216 q8,-16 22,-10 q10,-12 26,-4 q14,-10 26,0 q14,-4 22,14 q-10,12 -24,4 q-12,10 -24,2 q-14,8 -26,0 q-14,6 -22,-6 Z', WH)) + [-58, -32, -6].map(x => cut(el(x, -234, 9, 9, C.coral)) + el(x - 2, -237, 2, 2, '#fff')).join('') + (hat ? hatAt(146, -118, .5, 6) : '');
  if (hat && id === 'reda') s += hatAt(6, -186, .82, -4);
  if (hat && id === 'gogen') s += hatAt(4, -226, .92, -3);
  if (hat && id === 'chalks') s += hatAt(-58, -158, .4) + hatAt(4, -124, .4) + hatAt(60, -90, .4);
  if (hat && id === 'shoko') s += cut(p('M-48,-298 L-44,-362 Q0,-372 44,-362 L48,-298 Z', RD)) + cut(p('M-50,-322 Q0,-330 50,-322 L51,-298 Q0,-306 -51,-298 Z', WH)) + cut(el(0, -374, 17, 17, WH)) + g(HOLLY, 'transform="translate(26,-250) scale(1.1)"');
  if (hat && id === 'ben') s += ''; return s; };
const WHO = ['noboru', 'shiori', 'beaker', 'bansho', 'kagiya', 'ben', 'reda', 'chalks', 'shoko', 'tsukugame', 'gogen'];
for (const id of WHO) { const w = 440, h = 660; S('x_' + id, w, h, w / 2, h - 20, 1.7, () => xm(id, 'normal', false)); S('xw_' + id, w, h, w / 2, h - 20, 1.7, () => xm(id, 'wow', false)); S('xh_' + id, w, h, w / 2, h - 20, 1.7, () => xm(id, 'happy', true)); }
// 宇都うと（寝ころがる。頭が左）
const lie = hat => { HAT = hat ? SANTA : ''; const s = CAST.uto.draw({ face: 'sleepy' }).replace(/<g font-family="Round"[\s\S]*?<\/g>/, ''); HAT = ''; return g(s, 'transform="translate(250,-40) rotate(-88)"'); };
S('uto_lie', 700, 300, 350, 190, 1.7, () => lie(0)); S('uto_lieh', 700, 300, 350, 190, 1.7, () => lie(1));
// 空野コマ：プレゼントを持つ・帽子の後ろ姿
const gift = (x, y, k, a, b) => g(cut(rc(-40, -60, 80, 60, 5, a)) + rc(-8, -60, 16, 60, 0, b) + cut(rc(-46, -72, 92, 18, 5, a)) + rc(-8, -72, 16, 18, 0, b) + cut(p('M0,-72 C-30,-100 -44,-86 -36,-74 Z M0,-72 C30,-100 44,-86 36,-74 Z', b)) + cut(el(0, -74, 8, 7, b)), `transform="translate(${x},${y}) scale(${k})"`);
const komaX = (face, o = {}) => { HAT = KOMA_HAT; const s = CAST.koma.draw({ face, ...o }); HAT = ''; return s + gift(66, -206, 1.05, RD, C.yellow) + hand(34, -222, 'a', 13) + hand(98, -222, 'a', 13); };
for (const f of ['normal', 'happy']) S('kx_' + f, 440, 640, 220, 620, 1.9, () => komaX(f));
S('kf_nor', 460, 620, 230, 600, 1.8, () => CAST.koma.draw({ face: 'normal' }));
S('kbx', 400, 640, 200, 620, 2.4, () => komaBack(0) + g(cut(p('M-62,-30 C-62,-92 -24,-126 14,-122 C64,-118 92,-84 92,-44 C80,-66 70,-70 60,-66 L62,-30 C30,-44 -30,-44 -62,-30 Z', RD)) + cut(p('M-70,-34 C-40,-52 40,-52 70,-34 C76,-22 74,-10 68,-6 C36,-22 -36,-22 -68,-6 C-74,-10 -76,-22 -70,-34 Z', WH)) + cut(el(92, -36, 14, 14, WH)) + g(cut(p('M-10,0 C-18,-26 -2,-48 22,-46 C6,-38 2,-22 8,-2 Z', C.navy)) + cut(p('M4,0 C6,-20 22,-30 38,-24 C26,-20 20,-12 20,2 Z', C.navy)), 'transform="translate(-6,-112)"'), 'transform="translate(0,-396)"'));

// ── ドア（トントン）：リース付き ──
const wreath = (x, y, k) => g(cut(ln('M0,-46 A46,46 0 1 1 -0.1,-46', GR, 30)) + Array.from({ length: 14 }, (_, i) => { const a = i / 14 * 6.283; return cut(p(`M${46 * Math.cos(a)},${46 * Math.sin(a)} l${20 * Math.cos(a + .7)},${20 * Math.sin(a + .7)} l${10 * Math.cos(a - 1.2)},${10 * Math.sin(a - 1.2)} Z`, i % 2 ? '#4f9470' : '#356b4e')); }).join('') + [0.4, 1.7, 3.1, 4.4, 5.5].map(a => cut(el(46 * Math.cos(a), 46 * Math.sin(a), 8, 8, RD))).join('') + cut(p('M0,46 C-30,26 -46,40 -38,58 C-28,66 -10,58 0,48 C10,58 28,66 38,58 C46,40 30,26 0,46 Z', RD)) + cut(el(0, 49, 9, 9, C.yellow)), `transform="translate(${x},${y}) scale(${k})"`);
for (const [n, f] of [['lx_sad', 'sad'], ['lx_wow', 'wow'], ['lx_happy', 'happy'], ['lx_nor', 'normal']]) S(n, 440, 860, 20, 20, 2.0, () => leaf(f) + wreath(196, 610, 1.7));
// 廊下のかざり（ドアの上のモール）
const garl = (w, sag, n) => ln(`M0,0 Q${w / 2},${sag * 2} ${w},0`, '#2f6649', 16) + ln(`M0,0 Q${w / 2},${sag * 2} ${w},0`, GR, 9) + Array.from({ length: n }, (_, i) => { const t = (i + .5) / n, x = w * t, y = 4 * sag * t * (1 - t); return cut(el(x, y + 15, 11, 14, [C.yellow, RD, '#8fc6e0', '#f4ebd8'][i % 4])) + rc(x - 4, y - 3, 8, 8, 2, '#5a6172'); }).join('');
S('gar_door', 560, 160, 40, 30, 1.6, () => cutW(garl(480, 44, 8)) + cut(el(0, 0, 12, 12, RD)) + cut(el(480, 0, 12, 12, RD)));

// ── みんなの部屋（1080×1920） ──
const tree = (star, orn) => cut(rc(-24, -90, 48, 90, 4, '#7b5a3c')) + cut(p('M-90,-10 H90 L76,30 H-76 Z', RD)) + [[-70, 210, 230], [-220, 175, 210], [-360, 130, 190]].map(([y, w, h], i) => cut(p(`M0,${y - h} L${w},${y} Q${w * .66},${y - 18} ${w * .5},${y + 6} Q${w * .25},${y - 14} 0,${y + 8} Q${-w * .25},${y - 14} ${-w * .5},${y + 6} Q${-w * .66},${y - 18} ${-w},${y} Z`, ['#336b4c', '#3f7d5c', '#4c9069'][i]))).join('')
  + (orn ? [[-120, -120, RD], [-30, -110, C.yellow], [90, -130, '#8fc6e0'], [-70, -260, C.yellow], [50, -250, RD], [0, -330, '#f4ebd8'], [-34, -410, RD], [40, -400, C.yellow], [150, -96, '#f4ebd8']] : [[-120, -120, RD], [-30, -110, C.yellow]]).map(([x, y, c]) => cut(el(x, y, 15, 16, c)) + el(x - 5, y - 6, 4, 4, '#fff', 'opacity=".7"')).join('')
  + (star ? cut(p('M0,-600 L13,-566 L50,-564 L21,-541 L31,-505 L0,-526 L-31,-505 L-21,-541 L-50,-564 L-13,-566 Z', C.yellow)) : '');
S('starp', 120, 120, 60, 60, 1.8, () => cut(p('M0,-48 L13,-14 L50,-12 L21,11 L31,47 L0,26 L-31,47 L-21,11 L-50,-12 L-13,-14 Z', C.yellow)));
const home = done => { let s = rc(0, 0, 1080, 1920, 0, '#e9d9bd') + Array.from({ length: 13 }, (_, i) => rc(i * 90 - 10, 0, 40, 960, 0, '#e2cfae')).join('') + cut(rc(-40, 900, 1160, 74, 0, '#c99a6b')) + cut(rc(-40, 960, 1160, 1000, 0, '#b98658')) + Array.from({ length: 9 }, (_, i) => ln(`M${i * 140 + 40},966 L${-260 + i * 210},1916`, '#a87547', 5)).join('');
  s += cut(el(540, 1290, 560, 190, '#b8433f')) + el(540, 1286, 500, 160, '#c95650') + el(540, 1286, 440, 134, 'none', 'stroke="#f4ebd8" stroke-width="8" stroke-dasharray="26 20"');
  // 窓（昼の雪）
  s += cut(rc(812, 470, 230, 260, 8, '#fff')) + rc(828, 486, 198, 228, 3, '#cfe4ee') + cut(p('M828,714 V650 Q880,624 930,650 Q980,626 1026,654 V714 Z', '#fff')) + [[860, 530], [905, 580], [960, 520], [995, 590], [880, 620], [945, 612]].map(([x, y]) => el(x, y, 6, 6, '#fff')).join('') + rc(921, 486, 12, 228, 0, '#fff') + rc(828, 592, 198, 12, 0, '#fff') + cut(rc(796, 724, 262, 22, 5, '#f4ebd8'));
  // 暖炉
  s += cut(rc(392, 500, 296, 440, 6, '#b7604a')) + Array.from({ length: 10 }, (_, r) => Array.from({ length: 5 }, (_, c) => rc(400 + c * 58 - (r % 2) * 26, 556 + r * 38, 50, 30, 3, r * c % 3 ? '#c46d55' : '#a9553f')).join('')).join('') + rc(360, 556, 32, 384, 0, '#e9d9bd') + rc(688, 556, 32, 384, 0, '#e9d9bd') + cut(p('M448,940 V760 Q540,690 632,760 V940 Z', '#3a2f38')) + cut(rc(362, 524, 356, 34, 6, '#8a5a37')) + cut(rc(462, 916, 156, 22, 10, '#7b5a3c'));
  if (done) s += [[410, RD], [486, GR], [594, RD], [670, GR]].map(([x, c]) => cut(p(`M${x - 16},566 H${x + 16} V610 Q${x + 18},622 ${x + 34},626 Q${x + 40},646 ${x + 20},648 H${x - 6} Q${x - 18},646 ${x - 16},630 Z`, c)) + cut(rc(x - 20, 558, 40, 16, 5, WH))).join('');
  return s; };
S('home1', 1080, 1920, 0, 0, 1, () => home(0) + g(tree(0, 0), 'transform="translate(176,1010) rotate(-5) scale(.86)"') + g(cut(rc(-60, -60, 120, 60, 5, '#c9a06c')) + rc(-60, -38, 120, 8, 0, '#b58a56') + cut(el(-20, -66, 14, 14, RD) + el(14, -70, 14, 14, C.yellow)), 'transform="translate(330,1080)"'));
S('home2', 1080, 1920, 0, 0, 1, () => home(1) + g(tree(1, 1), 'transform="translate(176,1010) scale(.86)"') + gift(80, 1075, 1.2, C.teal, C.yellow) + gift(290, 1062, .95, C.yellow, RD));
S('gar_full', 1160, 260, 40, 40, 1.2, () => cutW(garl(540, 60, 9)) + g(cutW(garl(540, 60, 9)), 'transform="translate(540,0)"')); 
S('gar_half', 760, 700, 40, 40, 1.2, () => cutW(garl(540, 60, 9)) + cutW(ln('M540,0 Q590,120 560,330', '#2f6649', 16) + ln('M540,0 Q590,120 560,330', GR, 9)) + [[568, 90, C.yellow], [574, 180, RD], [566, 270, '#8fc6e0']].map(([x, y, c]) => cut(el(x + 10, y, 11, 14, c))).join(''));
S('fire1', 160, 170, 80, 150, 1.6, () => cut(p('M0,-140 C40,-96 62,-60 44,-20 Q20,0 -30,-6 C-62,-30 -48,-70 -26,-90 C-22,-70 -10,-66 -6,-76 C-14,-104 -8,-124 0,-140 Z', '#e8803f')) + cut(p('M4,-82 C26,-56 32,-34 20,-14 Q0,-4 -16,-14 C-28,-34 -10,-48 4,-82 Z', C.yellow)));
S('fire2', 160, 170, 80, 150, 1.6, () => cut(p('M-8,-128 C30,-100 60,-70 50,-26 Q24,0 -26,-4 C-60,-24 -56,-62 -36,-84 C-28,-66 -16,-64 -14,-74 C-22,-98 -18,-114 -8,-128 Z', '#e8803f')) + cut(p('M-2,-74 C22,-54 30,-32 18,-12 Q0,-4 -18,-12 C-30,-32 -16,-46 -2,-74 Z', C.yellow)));

// ── 札とふきだし ──
const ttl = (a, b, col) => cut(rc(50, 14, 980, 222, 16, '#fdfbf5')) + cut(p('M50,30 q0,-16 16,-16 h76 L50,106 Z', RD)) + cut(p('M1030,30 q0,-16 -16,-16 h-76 L1030,106 Z', GR)) + `<text x="540" y="112" text-anchor="middle" font-family="NotoJP" font-weight="900" font-size="72" fill="#1a2038">${a}<tspan fill="${col}">${b}</tspan></text>` + T('本サービスは、学生が「自主創造プロジェクト」の一環として開発・運営している', 540, 166, 23.5, '#3a4264', 'middle', 'NotoJP', 700) + T('試験運用中のサービスです。大学が公式に提供するサービスではありません。', 540, 202, 23.5, '#3a4264', 'middle', 'NotoJP', 700);
S('ttl1', 1080, 260, 0, 0, 1, () => ttl('イブに、', '開けちゃった。', RD)); S('ttl2', 1080, 260, 0, 0, 1, () => ttl('きょうは、', '開けていい日。', GR));
gag('h1', '……あ。', '#ffd45a', 280); gag('h2', '見なかったことに、してください。', '#cfd6ea', 940); gag('h3', '……ツクガメ、まだいる。', '#cfe6b8', 700); gag('h4', 'メリークリスマス！', '#ffd45a', 620);
bub('c1', ['いまは、', '開けないで！'], 370, -60, -1); bub('c2', ['だから、', '言ったのに。'], 350, -60, -1); bub('c3', ['きょうは、', '乗れますぞ。'], 350, 50, 1); bub('c4', ['あと5分だけ、', 'ですよ〜。'], 380, -10, -1); bub('c5', ['きょうは、', 'どうぞ！'], 330, -60, -1);
S('next', 900, 420, 450, 210, 1.4, () => cut(rc(-400, -170, 800, 340, 18, RD)) + rc(-384, -154, 768, 308, 12, 'none', 'stroke="#fdfbf5" stroke-width="4" stroke-dasharray="16 12"') + T('つづきは、あした。', 0, -14, 84, '#fff') + cut(rc(-170, 44, 340, 84, 42, '#fdfbf5')) + `<text x="0" y="104" text-anchor="middle" font-family="Syne" font-weight="800" font-size="52" fill="${RD}">12.25</text>`);
S('ex', 60, 110, 30, 100, 2, () => cut(p('M-11,-96 H11 L6,-34 H-6 Z', RD)) + cut(el(0, -14, 10, 10, RD)));
S('sweat', 50, 70, 25, 35, 2, () => cut(p('M0,-28 C14,-8 18,4 12,16 Q0,28 -12,16 C-18,4 -14,-8 0,-28 Z', '#8fc6e0')) + el(-4, 6, 3, 5, '#fff', 'opacity=".8"'));
gag('h5', 'はい、チーズ！', '#ffd45a', 500);
S('photo', 1000, 1330, 500, 640, 1.2, () => cut(p('M-470,-610 H470 V650 H-470 Z M-430,-570 V440 H430 V-570 Z', '#fffdf7', 'fill-rule="evenodd"')) + T('メリークリスマス！', 0, 540, 76, RD, 'middle', 'Yusei', 400) + T('空きコマの住人たち', 0, 606, 40, '#1a2038', 'middle', 'Yusei', 400));
for (const [n, c] of [['cf1', C.yellow], ['cf2', RD], ['cf3', '#8fc6e0'], ['cf4', C.mint], ['cf5', '#fff']]) S(n, 40, 50, 20, 25, 1.6, () => cut(rc(-10, -15, 20, 30, 3, c)));
S('flake', 40, 40, 20, 20, 2, () => cut(el(0, 0, 11, 11, '#fff')));
