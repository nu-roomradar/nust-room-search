// リール31「空きコマ、あるある。」（空きコマの住人たち版）の部品。video/cast/sprites.py が1つずつ PNG にする。
// S(名前, 幅, 高さ, 原点x, 原点y, 倍率, 中身)：原点（足もと・頭の中心など）が (ox, oy) に来る
const SP = {}; const S = (n, w, h, ox, oy, k, body) => SP[n] = { w, h, ox, oy, k, body };
const full = (n, id, o, k = 2.6, w = 400, h = 620) => S(n, w, h, w / 2, h - 20, k, () => CAST[id].draw(o));

// ── 空野コマ：歩き8コマ・正面・後ろ姿・アンテナ ──
for (let i = 0; i < 8; i++) { const a = Math.sin(i / 8 * 2 * Math.PI); full('kw' + i, 'koma', { la: 30 * a, lb: -30 * a, arm: 34 * a, face: 'normal' }, 1.8, 460); }
full('kf_wow', 'koma', { face: 'wow' }, 1.8); full('kf_sad', 'koma', { face: 'sad' }, 1.8);
const komaBack = reach => legs(C.cream, C.navy, { sole: '#fff' }) + cut(p(TORSO, C.mint)) + cut(p('M-60,-198 Q0,-187 60,-198 L60,-182 Q0,-171 -60,-182 Z', C.teal))
  + cut(ln('M-50,-298 Q-78,-250 -62,-206', C.mint, 32)) + cut(ln('M-65,-216 L-61,-205', C.teal, 32)) + hand(-58, -188, 'a')
  + (reach ? cut(ln('M50,-298 Q96,-292 118,-262', C.mint, 32)) + cut(ln('M112,-270 L119,-260', C.teal, 32)) + hand(130, -248, 'a') : cut(ln('M50,-298 Q78,-250 62,-206', C.mint, 32)) + cut(ln('M65,-216 L61,-205', C.teal, 32)) + hand(58, -188, 'a'))
  + cut(p('M-52,-316 C-60,-260 -58,-210 -50,-192 Q0,-180 50,-192 C58,-210 60,-260 52,-316 Q0,-332 -52,-316 Z', C.yellow)) + cut(p('M-42,-246 H42 V-200 Q0,-190 -42,-200 Z', C.gold)) + ln('M-34,-238 H34', C.yellow, 4) + ln('M-44,-276 H44', C.gold, 5) + el(26, -276, 4, 6, '#fff') + cut(rc(-14, -330, 28, 14, 6, C.gold))
  + cut(p('M-46,-336 C-54,-312 -28,-292 0,-290 C28,-292 54,-312 46,-336 C30,-346 -30,-346 -46,-336 Z', C.teal))
  + g(cut(el(-58, 10, 11, 14, SK.a[0])) + cut(el(58, 10, 11, 14, SK.a[0])) + cut(p('M-64,2 C-80,-48 -46,-88 0,-88 C46,-88 80,-48 64,2 C62,30 50,54 34,58 L22,48 L10,62 L-4,50 L-18,62 L-30,50 C-50,48 -62,30 -64,2 Z', C.navy)) + ln('M-30,-58 Q-44,-30 -40,0 M24,-64 Q42,-36 38,-4', '#2f3b66', 4), 'transform="translate(0,-396)"');
S('kb0', 400, 560, 200, 540, 2.6, () => komaBack(0)); S('kb1', 400, 560, 200, 540, 2.6, () => komaBack(1));
S('ant', 100, 90, 40, 78, 2.6, () => cut(p('M-10,0 C-18,-26 -2,-48 22,-46 C6,-38 2,-22 8,-2 Z', C.navy)) + cut(p('M4,0 C6,-20 22,-30 38,-24 C26,-20 20,-12 20,2 Z', C.navy)));
S('wave', 90, 90, 45, 45, 2.6, () => ln('M-16,-4 q12,8 8,24', C.yellow, 6) + ln('M0,-22 q24,16 16,46', C.yellow, 6));

// ── 学生：後ろ向きの席（机・背中・椅子）と、頭（後ろ／こっち） ──
const chair = cut(rc(-66, -92, 132, 84, 12, '#4f74ad')) + rc(-50, -78, 100, 8, 4, '#6b8cc0') + ln('M-46,-6 L-54,92 M46,-6 L54,92', '#5d6780', 9);
const desk = cut(ln('M-128,-122 L-128,60 M128,-122 L128,60', '#7b859c', 9)) + cut(rc(-156, -140, 312, 20, 5, '#e6c793')) + rc(-156, -126, 312, 6, 2, '#c99f63');
const backT = (c, k = 1) => g(cut(p('M-44,-148 C-62,-142 -68,-120 -70,-92 L-68,0 L68,0 L70,-92 C68,-120 62,-142 44,-148 Q0,-158 -44,-148 Z', c)) + cut(ln('M-54,-122 Q-82,-92 -74,-54', c, 30)) + cut(ln('M54,-122 Q82,-92 74,-54', c, 30)), `transform="scale(${k},1)"`);
const seat = (n, t) => S(n, 400, 330, 200, 210, 2, () => desk + t + chair);
seat('seat_ben', backT(C.yellow, 1.22) + cut(p('M-34,-156 H34 L28,-136 H-28 Z', '#fff')));
seat('seat_beaker', backT(C.paper) + ln('M0,-140 V-10', '#dcd7c8', 4) + rc(-26, -72, 52, 12, 4, '#e9e6dc'));
seat('seat_noboru', backT('#d8614a') + rc(-68, -98, 136, 13, 0, '#fff') + cut(p('M-46,-156 C-30,-136 30,-136 46,-156 L40,-166 H-40 Z', C.paper)));
S('seat_uto', 400, 380, 200, 260, 2, () => desk + cut(rc(20, -168, 88, 32, 14, '#fff')) + g(cut(p('M-62,6 C-76,-46 -44,-80 0,-80 C46,-80 74,-46 62,6 C60,36 34,58 0,58 C-34,58 -60,36 -62,6 Z', '#6f5a4a')) + cut(p('M-66,-14 Q0,-34 66,-14 L64,2 Q0,-18 -64,2 Z', C.navy2)), 'transform="translate(44,-148) rotate(16) scale(.92)"')
  + cut(p('M-86,0 C-92,-70 -66,-140 0,-142 C58,-142 84,-80 84,0 Z', '#8fb7d6')) + [[-48, -52], [36, -66], [-10, -98], [54, -26]].map(([x, y]) => p(`M${x},${y - 9} l2.6,6 l6.4,.6 l-4.9,4.3 l1.5,6.3 l-5.6,-3.4 l-5.6,3.4 l1.5,-6.3 l-4.9,-4.3 l6.4,-.6 Z`, C.yellow)).join('') + chair);
S('zz', 60, 60, 30, 40, 2.4, () => `<text x="0" y="14" text-anchor="middle" font-family="Round" font-weight="900" font-size="46" fill="#fff" stroke="${C.blue}" stroke-width="12" stroke-linejoin="round" paint-order="stroke">z</text>`);
const headF = (id, face) => { CAST[id].draw({ face }); return LAST_HEAD.replace(/transform="translate\([^)]*\)[^"]*"/, ''); };
const headB = (id, extra = '') => { CAST[id].draw({}); const h = { ben: '#2e2a38', beaker: '#d9793f', noboru: '#3a2b2a' }[id]; return cut(p('M-20,40 H20 V80 H-20 Z', SK[LAST.skin || 'a'][1])) + cut(el(-58, 12, 11, 14, SK[LAST.skin || 'a'][0])) + cut(el(58, 12, 11, 14, SK[LAST.skin || 'a'][0])) + cut(LAST.hairB) + cut(p('M-60,0 C-62,-50 -32,-74 0,-74 C36,-74 64,-46 61,0 C60,36 36,56 0,56 C-36,56 -58,36 -60,0 Z', h)) + extra; };
const HS = (n, f) => S(n, 260, 260, 130, 150, 2, f);
for (const id of ['ben', 'beaker', 'noboru']) HS('hf_' + id, () => headF(id, 'wow'));
HS('hb_ben', () => headB('ben')); HS('hb_beaker', () => headB('beaker', cut(el(-30, -10, 30, 30, '#d9793f')) + cut(el(28, 6, 32, 32, '#d9793f')) + cut(p('M-70,-40 Q0,-66 70,-40 L68,-26 Q0,-52 -68,-26 Z', C.navy))));
HS('hb_noboru', () => headB('noboru', p('M-58,-20 L-72,-26 L-62,-34 L-70,-54 L-52,-54 L-48,-78 L-30,-70 L-16,-92 L-2,-76 L18,-94 L26,-72 L48,-80 L48,-58 L68,-52 L60,-34 L70,-22 L58,-14 Z', '#3a2b2a') + cut(p('M-64,-26 Q0,-40 64,-26 L63,-8 Q0,-22 -63,-8 Z', C.paper)) + cut(p('M0,-20 L-30,14 L-14,18 L-8,34 L4,-8 L18,32 L24,14 L38,10 Z', C.paper))));
const redaBack = cut(p('M-34,-18 l-10,16 h12 l4,-8 l4,8 h12 l-6,-18 Z M18,-18 l-10,16 h12 l4,-8 l4,8 h12 l-6,-18 Z', C.yellow)) + cut(p('M-74,-192 L-88,-252 L-34,-222 Z', C.teal) + p('M74,-192 L84,-240 L34,-222 Z', C.teal)) + cut(p('M0,-226 C70,-226 92,-160 88,-96 C84,-40 50,-12 0,-12 C-50,-12 -84,-40 -88,-96 C-92,-160 -70,-226 0,-226 Z', C.teal)) + cut(p('M-60,-130 C-104,-104 -100,-48 -56,-26 C-30,-50 -30,-104 -60,-130 Z', C.deep)) + cut(p('M60,-130 C104,-104 100,-48 56,-26 C30,-50 30,-104 60,-130 Z', C.deep)) + ln('M-66,-236 L-74,-266', C.navy, 5) + cut(p('M-100,-282 C-98,-258 -70,-246 -52,-262 Z', C.paper)) + el(-89, -292, 6, 6, C.coral);
S('reda_b', 320, 340, 160, 320, 1.8, () => redaBack); S('reda_f', 320, 340, 160, 320, 1.8, () => CAST.reda.draw({ face: 'wow', wave: false }));
S('reda_seat', 400, 300, 200, 180, 2, () => desk + cut(rc(-66, -30, 132, 24, 8, '#4f74ad')) + ln('M-46,-6 L-54,92 M46,-6 L54,92', '#5d6780', 9));
full('ban_w', 'bansho', { face: 'normal' }, 1.8, 420); full('ban_f', 'bansho', { face: 'wow' }, 1.8);
S('chalk_n', 300, 230, 150, 215, 1.6, () => CAST.chalks.draw({ face: 'normal' })); S('chalk_w', 300, 230, 150, 215, 1.6, () => CAST.chalks.draw({ face: 'wow' }));

// ── 静谷しおり（1人。こっち向きの机で読んでいる） ──
const shi = f => CAST.shiori.draw({ face: f }) + cut(rc(-230, -188, 460, 30, 6, '#e6c793')) + rc(-230, -168, 460, 10, 2, '#c99f63') + cut(rc(-214, -160, 428, 160, 4, '#d8b985')) + ln('M-196,-142 H196 V-14 H-196 Z', '#c9a56c', 4)
  + cut(p('M0,-196 C-22,-216 -62,-216 -92,-206 L-104,-262 C-70,-272 -24,-270 0,-250 C24,-270 70,-272 104,-262 L92,-206 C62,-216 22,-216 0,-196 Z', C.coral)) + cut(p('M0,-206 C-22,-224 -58,-224 -84,-214 L-94,-262 C-64,-270 -22,-268 0,-250 Z', '#fffdf6')) + cut(p('M0,-206 C22,-224 58,-224 84,-214 L94,-262 C64,-270 22,-268 0,-250 Z', '#fffdf6')) + [-250, -240, -230].map(y => ln(`M-76,${y - 2} Q-44,${y - 8} -16,${y + 6} M76,${y - 2} Q44,${y - 8} 16,${y + 6}`, '#cfc8b6', 2.6)).join('')
  + hand(-96, -226, 'a', 14) + hand(96, -226, 'a', 14);
S('shi_down', 500, 620, 250, 600, 2.4, () => shi('down')); S('shi_up', 500, 620, 250, 600, 2.4, () => shi('normal'));
full('shoko', 'shoko', { face: 'fierce' }, 3.2, 360, 420); full('shoko2', 'shoko', { face: 'wow' }, 3.2, 360, 420); full('kagiya', 'kagiya', {}, 2.4, 420, 560);

// ── ドア（400×820。原点は左上） ──
const leaf = face => cut(rc(0, 0, 400, 820, 6, '#c98a55')) + rc(22, 470, 356, 318, 8, '#bb7c48') + ln('M46,494 H354 V764 H46 Z', '#d9a06c', 5) + ln('M14,18 V802 M386,18 V802', '#b5763f', 4) + cut(rc(82, 84, 236, 262, 22, C.navy)) + rc(98, 100, 204, 230, 14, '#dcebf2') + p('M98,250 L222,100 L268,100 L98,306 Z', '#fff', 'opacity=".6"')
  + cut(rc(338, 392, 30, 104, 12, '#e2e5ea')) + cut(el(344, 446, 27, 25, C.gold)) + el(336, 438, 8, 6, '#fff', 'opacity=".7"')
  + (face ? eyes(face, 158, 246, 226, { k: 3, brow: C.ink }) + el(122, 404, 27, 15, C.coral, 'opacity=".45"') + el(284, 404, 27, 15, C.coral, 'opacity=".45"') + mouth(face, 204, 410, 3) : '');
for (const [n, f] of [['leaf', ''], ['leaf_t', 'normal'], ['leaf_th', 'happy']]) S(n, 440, 860, 20, 20, 2.2, () => leaf(f));

// ── 廊下（1つのドアぶん 900×1920。ドアの穴は x=250〜650, y=580〜1400） ──
const wall = v => { let s = rc(0, 0, 900, 1920, 0, '#efe8d8') + cut(rc(-60, -40, 1020, 330, 0, '#dcd5c4')) + cut(rc(150, 226, 600, 34, 8, '#fffbee')) + cut(rc(-60, 1010, 1020, 392, 0, '#a9b9cf')) + rc(-10, 1010, 920, 10, 0, '#8ea1bd') + cut(rc(-60, 1400, 1020, 560, 0, '#cfc6b0')) + rc(-10, 1400, 920, 12, 0, C.navy2) + Array.from({ length: 5 }, (_, i) => ln(`M${i * 180 + 30},1416 l-90,500`, '#bdb39b', 5)).join('');
  s += cut(p('M218,1404 V548 H682 V1404 H650 V580 H250 V1404 Z', '#5a6172')) + cut(rc(372, 500, 156, 40, 8, C.paper)) + rc(392, 513, 70, 14, 3, C.navy2) + rc(474, 513, 36, 14, 3, C.mint);
  const pin = (x, y, c) => el(x, y, 7, 7, c);
  if (v === 0) s += cut(rc(742, 640, 128, 170, 4, '#fff')) + rc(760, 664, 92, 12, 2, C.coral) + [0, 1, 2, 3].map(i => rc(760, 694 + i * 24, i === 3 ? 50 : 92, 8, 2, '#cfd4de')).join('') + pin(806, 648, C.yellow);
  if (v === 1) s += cut(rc(758, 1130, 72, 176, 18, C.red)) + cut(rc(774, 1096, 40, 40, 6, C.ink)) + ln('M814,1112 q34,10 26,90', C.ink, 9) + rc(768, 1180, 52, 60, 4, '#fff') + cut(rc(740, 1304, 108, 22, 4, C.grey));
  if (v === 2) s += cut(rc(732, 620, 146, 200, 6, '#c9a56c')) + cut(rc(746, 638, 54, 66, 2, '#fff')) + cut(rc(812, 648, 52, 50, 2, C.sky)) + cut(rc(748, 724, 112, 74, 2, '#ffe9b3')) + pin(772, 644, C.coral) + pin(838, 654, C.mint) + pin(804, 730, C.blue);
  if (v === 3) s += cut(p('M760,1396 L750,1260 H850 L840,1396 Z', C.brown)) + cut(p('M800,1262 C740,1200 730,1130 762,1096 C786,1130 800,1180 800,1262 Z', '#6fae7d')) + cut(p('M800,1262 C860,1200 872,1120 836,1080 C806,1120 796,1180 800,1262 Z', '#86c08f')) + cut(p('M800,1262 C780,1180 786,1100 800,1050 C820,1100 822,1180 800,1262 Z', '#5d9c70'));
  return s; };
for (let v = 0; v < 4; v++) S('wall' + v, 900, 1920, 0, 0, 1.6, () => wall(v));

// ── 教室の中（1080×1920。いちばん寄ったときの画面そのまま） ──
const emptyDesk = (x, y, k) => g(desk + chair, `transform="translate(${x},${y}) scale(${k})"`);
const room = (kind) => { const day = kind === 'sun', q = kind === 'quiet';
  const W = day ? '#fbf1d6' : q ? '#e6e3ea' : '#f1ead9', F = day ? '#e8d3a2' : q ? '#c8c4cf' : '#d9ccb0';
  let s = rc(0, 0, 1080, 1920, 0, W) + cut(p('M-40,-40 H1120 V250 L900,440 H180 L-40,250 Z', day ? '#fffaea' : q ? '#d8d5df' : '#e4dccb')) + [[300, 300, 170], [610, 300, 170]].map(([x, y, w]) => cut(p(`M${x},${y} h${w} l14,56 h-${w + 28} Z`, '#fffef6'))).join('')
   + cut(p('M-40,1920 V1130 L180,900 H900 L1120,1130 V1920 Z', F)) + Array.from({ length: 7 }, (_, i) => ln(`M${240 + i * 100},906 L${-260 + i * 266},1910`, day ? '#d9c088' : q ? '#b8b3c1' : '#c8b994', 5)).join('')
   + cut(rc(218, 470, 644, 312, 8, '#8a6a44')) + rc(234, 486, 612, 280, 4, '#2f6b57') + cut(rc(226, 776, 628, 18, 4, '#a98658'));
  // 左の壁の窓
  s += cut(p('M20,470 L150,540 V820 L20,880 Z', '#fff')) + p('M34,496 L138,552 V808 L34,856 Z', day ? '#ffe7a6' : q ? '#c7cfe0' : '#bfe0ee') + ln('M86,522 V832', '#fff', 8);
  s += cut(p('M1060,470 L930,540 V820 L1060,880 Z', '#fff')) + p('M1046,496 L942,552 V808 L1046,856 Z', day ? '#ffe7a6' : q ? '#c7cfe0' : '#bfe0ee') + ln('M994,522 V832', '#fff', 8);
  if (kind === 'class') s += ln('M270,530 h150 M270,566 h210 M270,602 h120', '#e9efe6', 7) + ln('M560,700 l60,-110 l60,110 Z M620,590 v110', '#ffe08a', 6) + ln('M730,540 h84 M730,572 h60', '#f7b7b4', 7) + cut(rc(286, 812, 130, 110, 6, '#d8b985'));
  if (q) s += [[190, 1010, .72], [890, 1010, .72], [90, 1240, 1], [990, 1240, 1]].map(a => emptyDesk(...a)).join('');
  if (day) s += [[230, 1000, .7], [540, 1000, .7], [850, 1000, .7], [150, 1230, 1.05], [930, 1230, 1.05]].map(a => emptyDesk(...a)).join('') + p('M34,496 L138,552 L760,1920 L120,1920 Z', '#fff3c4', 'opacity=".5"');
  return s; };
for (const k of ['class', 'quiet', 'sun']) S('room_' + k, 1080, 1920, 0, 0, 1, () => room(k));
S('room_lift', 1080, 1920, 0, 0, 1, () => rc(0, 0, 1080, 1920, 0, '#b9c3d6') + Array.from({ length: 9 }, (_, i) => ln(`M0,${i * 230} H1080`, '#a5b1c8', 8)).join('') + Array.from({ length: 5 }, (_, i) => ln(`M${i * 270},0 V1500`, '#a5b1c8', 8)).join('') + cut(p('M-40,1960 V1500 H1120 V1960 Z', '#8492b0')));
S('star', 60, 60, 30, 30, 2, () => cut(p('M0,-22 C3,-7 7,-3 22,0 C7,3 3,7 0,22 C-3,7 -7,3 -22,0 C-7,-3 -3,-7 0,-22 Z', C.yellow)));

// ── 文字の札 ──
const T = (t, x, y, fs, c = '#1a2038', a = 'middle', f = 'NotoJP', w = 900) => `<text x="${x}" y="${y}" text-anchor="${a}" font-family="${f}" font-weight="${w}" font-size="${fs}" fill="${c}">${t}</text>`;
S('title', 1080, 260, 0, 0, 1, () => cut(rc(50, 14, 980, 222, 16, '#fdfbf5')) + `<text x="540" y="112" text-anchor="middle" font-family="NotoJP" font-weight="900" font-size="86" fill="#1a2038">空きコマ、<tspan fill="#d8614a">あるある。</tspan></text>` + T('本サービスは、学生が「自主創造プロジェクト」の一環として開発・運営している', 540, 166, 23.500, '#3a4264', 'middle', 'NotoJP', 700) + T('試験運用中のサービスです。大学が公式に提供するサービスではありません。', 540, 202, 23.500, '#3a4264', 'middle', 'NotoJP', 700));
const gag = (n, t, c, w) => S(n, 1000, 150, 500, 75, 1.2, () => cut(rc(-w / 2, -48, w, 96, 12, c)) + T(t, 0, 21, 57));
gag('g1', '……全員、こっち見た。', '#ffd45a', 660); gag('g2', '……静かすぎて、入れない。', '#d6cff0', 760); gag('g3', '……エレベーターだった。', '#f3b9a8', 700); gag('g4', '空いてた！', '#9fe0bf', 380); gag('g5', '……閉めるところだった。', '#cfd6ea', 700);
const bub = (n, L, w, tx, side) => S(n, 640, 260, 320, 130, 1.4, () => cut(p(`M${-w / 2 + 18},-${L.length * 32 + 20} H${w / 2 - 18} q18,0 18,18 V${L.length * 32 + 2} q0,18 -18,18 H${tx + 26} L${tx + side * 26},${L.length * 32 + 62} L${tx - 14},${L.length * 32 + 20} H${-w / 2 + 18} q-18,0 -18,-18 V-${L.length * 32 + 2} q0,-18 18,-18 Z`, '#fdfbf5')) + L.map((t, i) => T(t, 0, (i - (L.length - 1) / 2) * 62 + 18, 50, '#1a2038', 'middle', 'Yusei', 400)).join(''));
bub('b2', ['（ぺらっ）'], 270, -20, -1); bub('b3', ['満員です。'], 290, -40, -1); bub('b4', ['そろそろ、', '閉めますよ〜。'], 380, 60, 1);
S('brand', 520, 110, 260, 55, 1.4, () => cut(rc(-246, -38, 492, 76, 38, '#fdfbf5')) + `<image href="../../reels-1118/assets/logo.png" x="-222" y="-27" width="92" height="54"/>` + `<text x="-118" y="12" text-anchor="start" font-family="Syne" font-weight="800" font-size="34" fill="#1a2038">RoomRadar</text>`);
