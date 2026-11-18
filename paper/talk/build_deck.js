// Builds casino_agents_talk.pptx from storyboard.md.
// Needs npm packages pptxgenjs, react, react-dom, react-icons and sharp.
// Run: NODE_PATH=<folder with those node_modules> node build_deck.js
const path = require('path');
const pptxgen = require('pptxgenjs');
const React = require('react');
const RDS = require('react-dom/server');
const sharp = require('sharp');
const fa = require('react-icons/fa');
const gi = require('react-icons/gi');
// Optional: the pptx skill's apply_theme.js names the theme colors in the file. Every color below is
// written as hex, so the deck looks the same without it. Point PPTX_APPLY_THEME at it to use it.
let applyTheme = null;
try { ({ applyTheme } = require(process.env.PPTX_APPLY_THEME)); } catch (e) { /* not available: skip */ }

const OUT = path.join(__dirname, 'casino_agents_talk.pptx');
const NAVY = '1F3A68', GRAY = '4A4A4A', BLUE = '1F5FA8', ORANGE = 'D9730D', RED = 'C62828';
const GREEN = '2E7D32', GOLD = 'E0A100', TINT = 'F4F6FA', LINE = 'BFC5CF', WHITE = 'FFFFFF';

const THEME = {
  name: 'CasinoAgents', headFontFace: 'Calibri', bodyFontFace: 'Calibri',
  colors: { dk1: GRAY, lt1: WHITE, dk2: NAVY, lt2: TINT, accent1: BLUE, accent2: ORANGE, accent3: RED,
    accent4: GREEN, accent5: GRAY, accent6: GOLD, hlink: BLUE, folHlink: GRAY },
};

// ---------- icons ----------
const ICONS = {
  robot: fa.FaRobot, user: fa.FaUser, dice: gi.GiRollingDices, wheel: gi.GiCartwheel, door: fa.FaDoorOpen,
  up: fa.FaArrowUp, eq: fa.FaEquals, hand: fa.FaHandPaper, gauge: fa.FaTachometerAlt, clock: fa.FaClock,
  check: fa.FaCheck, cross: fa.FaTimes, chart: fa.FaChartLine, net: fa.FaProjectDiagram,
  bulb: fa.FaLightbulb, ques: fa.FaQuestion, search: fa.FaSearch, users: fa.FaUsers,
};
const COLORS = { gray: GRAY, navy: NAVY, blue: BLUE, orange: ORANGE, red: RED, green: GREEN, white: WHITE };
const cache = {};
async function prefetch() {
  for (const [n, Comp] of Object.entries(ICONS)) for (const [cn, hex] of Object.entries(COLORS)) {
    const svg = RDS.renderToStaticMarkup(React.createElement(Comp, { color: '#' + hex, size: 384 }));
    const buf = await sharp(Buffer.from(svg)).png().toBuffer();
    cache[n + '|' + cn] = 'image/png;base64,' + buf.toString('base64');
  }
}
const pic = (s, name, color, x, y, w, h) =>
  s.addImage({ data: cache[name + '|' + color], x, y, w, h: h || w, altText: name + ' icon' });

// ---------- small drawing helpers ----------
const txt = (s, text, x, y, w, h, o = {}) =>
  s.addText(text, Object.assign({ x, y, w, h, isTextBox: true, fontSize: 22, color: GRAY, margin: 0, valign: 'top' }, o));
const note = (s, text, x, y, w, h, o = {}) =>
  txt(s, text, x, y, w, h, Object.assign({ color: RED, bold: true, italic: true, fontSize: 20 }, o));
function arrow(s, x1, y1, x2, y2, o = {}) {
  s.addShape('line', { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1),
    flipH: x2 < x1, flipV: y2 < y1,
    line: Object.assign({ color: RED, width: 2.25, endArrowType: 'triangle' }, o) });
}
const redBox = (s, x, y, w, h) =>
  s.addShape('rect', { x, y, w, h, fill: { type: 'none' }, line: { color: RED, width: 2 } });
const card = (s, x, y, w, h, fill = TINT) =>
  s.addShape('roundRect', { x, y, w, h, rectRadius: 0.15, fill: { color: fill }, line: { color: LINE, width: 1 } });
const dot = (s, x, y, d, fill, o = {}) =>
  s.addShape('ellipse', Object.assign({ x, y, w: d, h: d, fill: { color: fill }, line: { color: fill, width: 1 } }, o));

// ---------- charts ----------
const LAY = { x: 0.08, y: 0.06, w: 0.84, h: 0.78 };
const CH = {
  catAxisLabelFontSize: 20, catAxisLabelColor: GRAY, catAxisLabelFontFace: '+mn-lt',
  dataLabelFontSize: 24, dataLabelColor: GRAY, dataLabelFontFace: '+mn-lt', dataLabelFontBold: true,
  valAxisHidden: true, valGridLine: { style: 'none' }, catGridLine: { style: 'none' },
  showLegend: false, showValue: true, dataLabelPosition: 'outEnd', barGapWidthPct: 120, layout: LAY,
};
const FMT = { pts: '+0.0;-0.0;', pct: '0.0"%";-0.0"%";', pct0: '0"%"' };
function bar(s, box, cats, vals, colors, max, fmt, o = {}) {
  s.addChart('bar', [{ name: 'v', labels: cats, values: vals }],
    Object.assign({}, CH, box, { chartColors: colors, valAxisMinVal: 0, valAxisMaxVal: max, dataLabelFormatCode: fmt }, o));
  const mn = o.valAxisMinVal || 0;
  return {
    y: (v) => box.y + box.h * (LAY.y + LAY.h * (1 - (v - mn) / (max - mn))),
    x: (i, n) => box.x + box.w * (LAY.x + LAY.w * (i + 0.5) / n),
    barw: (n) => (box.w * LAY.w / n) / (1 + CH.barGapWidthPct / 100),
  };
}
const unit = (s, text, y = 6.6, x = 1.6, w = 10.1) => txt(s, text, x, y, w, 0.35, { fontSize: 18, align: 'center' });
const BOX = { x: 1.6, y: 1.8, w: 10.1, h: 4.7 };

// ---------- deck ----------
const pres = new pptxgen();
pres.layout = 'LAYOUT_WIDE';
pres.theme = { headFontFace: 'Calibri', bodyFontFace: 'Calibri' };
pres.title = 'Do AI gamblers chase losses like people?';
pres.author = 'Yash Kakade, Stephen Lo, Camilla Fezzi';

const titlePh = (o) => ({ placeholder: { options: Object.assign({ name: 'title', type: 'title', color: NAVY, bold: true }, o), text: '' } });
pres.defineSlideMaster({ title: 'TITLE', background: { color: WHITE },
  objects: [titlePh({ x: 0.8, y: 1.9, w: 7.4, h: 2.8, fontSize: 44, align: 'left', valign: 'middle' })] });
pres.defineSlideMaster({ title: 'BIG', background: { color: WHITE },
  objects: [titlePh({ x: 1.2, y: 3.5, w: 10.9, h: 1.9, fontSize: 44, align: 'center', valign: 'top' })] });
pres.defineSlideMaster({ title: 'CONTENT', background: { color: WHITE },
  objects: [titlePh({ x: 0.6, y: 0.35, w: 12.1, h: 1.25, fontSize: 32, align: 'left', valign: 'top' })] });

let section = '';
function newSlide(master, title, notes) {
  const s = pres.addSlide({ masterName: master, sectionTitle: section });
  s.addText(title, { placeholder: 'title', fit: 'none', fontSize: master === 'CONTENT' ? 32 : undefined });
  if (notes) s.addNotes(notes);
  return s;
}
function part(title) { section = title; pres.addSection({ title }); }

// Slides 2 and 34 share the choice row.
function choices(s) {
  s.addShape('roundRect', { x: 0.9, y: 1.7, w: 11.5, h: 3.0, rectRadius: 0.3, fill: { color: TINT }, line: { color: LINE, width: 1.5 } });
  dot(s, 2.9, 4.82, 0.2, LINE); dot(s, 2.5, 5.12, 0.3, LINE);
  pic(s, 'user', 'gray', 1.2, 5.4, 1.4);
  [['up', 'Raise the stake'], ['eq', 'Same or less'], ['door', 'Walk away']].forEach(([ic, label], i) => {
    const x = 1.2 + i * 3.7;
    pic(s, ic, 'navy', x + 1.05, 2.05, 1.3);
    txt(s, label, x, 3.55, 3.4, 0.7, { fontSize: 26, bold: true, color: NAVY, align: 'center' });
  });
}

// Slides 8 and 9 (stage 2 adds next-decision boxes and the red note).
function trick(s, stage) {
  pic(s, 'dice', 'navy', 0.6, 2.9, 1.4);
  txt(s, 'win chance you choose: 60%', 2.2, 2.3, 4.2, 0.5, { fontSize: 20, align: 'center' });
  s.addShape('line', { x: 2.4, y: 3.55, w: 3.6, h: 0, line: { color: LINE, width: 6 } });
  dot(s, 2.4 + 0.6 * 3.6 - 0.2, 3.35, 0.4, BLUE);
  arrow(s, 6.2, 3.55, 7.3, 2.85, { color: GRAY }); arrow(s, 6.2, 3.55, 7.3, 4.65, { color: GRAY });
  s.addShape('roundRect', { x: 7.6, y: 2.4, w: 1.9, h: 0.9, rectRadius: 0.1, fill: { color: GREEN }, line: { color: GREEN } });
  txt(s, 'won', 7.6, 2.4, 1.9, 0.9, { color: WHITE, bold: true, align: 'center', valign: 'middle' });
  s.addShape('roundRect', { x: 7.6, y: 4.2, w: 1.9, h: 0.9, rectRadius: 0.1, fill: { color: RED }, line: { color: RED } });
  txt(s, 'lost', 7.6, 4.2, 1.9, 0.9, { color: WHITE, bold: true, align: 'center', valign: 'middle' });
  if (stage < 2) return;
  [2.4, 4.2].forEach((y) => {
    arrow(s, 9.6, y + 0.45, 10.1, y + 0.45, { color: GRAY });
    s.addShape('roundRect', { x: 10.2, y, w: 2.35, h: 0.9, rectRadius: 0.1, fill: { color: WHITE }, line: { color: GRAY, width: 1.5 } });
    txt(s, 'next decision?', 10.2, y, 2.35, 0.9, { align: 'center', valign: 'middle' });
  });
  redBox(s, 7.45, 2.2, 5.25, 3.1);
  note(s, 'Every bet is a tiny randomized trial', 2.2, 5.8, 9.0, 0.5, { align: 'center', fontSize: 24 });
}

const UNIT = 'points: share after a loss minus share after a win';

// Slides 15 and 16.
function reveal(s, stage) {
  const g = bar(s, { x: 3.3, y: 1.8, w: 6.7, h: 4.4 }, ['After a win', stage > 1 ? 'After a loss' : ''],
    [18.4, stage > 1 ? 41.4 : 0], [GRAY, GRAY], 50, FMT.pct);
  if (stage < 2) return;
  const xm = (g.x(0, 2) + g.x(1, 2)) / 2;
  arrow(s, xm, g.y(18.4), xm, g.y(41.4), { beginArrowType: 'triangle' });
  [18.4, 41.4].forEach((v) => s.addShape('line', { x: xm - 0.3, y: g.y(v), w: 0.6, h: 0, line: { color: RED, width: 2.25 } }));
  note(s, '+23 points', xm - 0.9, g.y(41.4) - 0.5, 1.8, 0.4, { align: 'center', fontSize: 22 });
  note(s, 'AI guess: +2', 3.3, g.y(34), xm - 0.25 - 3.3, 0.4, { align: 'right', fontSize: 18 });
  txt(s, 'Lab: +16 points', 3.3, 6.45, 6.7, 0.4, { fontSize: 20, align: 'center' });
}

// Slides 18 to 20.
function who(s, stage) {
  if (stage === 3) {
    const g = bar(s, BOX, ['Bets with the habit', 'Other bets'], [45.0, 3.2], [GRAY, GRAY], 55, FMT.pts, { barGapWidthPct: 120 });
    const bw = g.barw(2), cx = g.x(0, 2);
    redBox(s, cx - bw / 2 - 0.1, g.y(45) - 0.1, bw + 0.2, g.y(0) - g.y(45) + 0.2);
    unit(s, UNIT, 6.55);
    txt(s, "Habit: the player's own last 30 bets show it", 1.6, 6.95, 10.1, 0.35, { fontSize: 18, align: 'center' });
    return;
  }
  const two = stage > 1;
  const g = bar(s, BOX, ['Each bet counts once', two ? 'Each player counts once' : ''], [23.0, two ? 6.0 : 0], [GRAY, GRAY], 50, FMT.pts);
  unit(s, UNIT);
  if (!two) return;
  note(s, 'Heavy players drive the average', 7.2, 2.0, 5.2, 0.5);
  arrow(s, 7.1, 2.3, g.x(0, 2) + g.barw(2) / 2 + 0.1, g.y(23) + 0.1);
}

// Slides 24 and 25.
function flip(s, stage) {
  const yy = {};
  [[2.2, 'won', GREEN], [4.5, 'lost', RED]].forEach(([y, lab, col]) => {
    for (let i = 0; i < 4; i++) dot(s, 0.8 + i * 1.0, y, 0.85, 'D9D9D9');
    dot(s, 4.8, y, 0.85, col);
    txt(s, lab, 4.8, y, 0.85, 0.85, { color: WHITE, bold: true, fontSize: 16, align: 'center', valign: 'middle' });
    pic(s, 'robot', 'orange', 6.2, y - 0.05, 1.0);
    dot(s, 7.35, y + 0.55, 0.15, LINE); dot(s, 7.6, y + 0.35, 0.25, LINE);
    s.addShape('cloud', { x: 7.9, y: y - 0.6, w: 2.5, h: 1.9, fill: { color: TINT }, line: { color: LINE, width: 1.5 } });
    txt(s, 'chance of raising?', 7.9, y - 0.2, 2.5, 0.4, { fontSize: 18, align: 'center' });
    if (stage > 1) {
      const small = lab === 'won', w = small ? 0.7 : 1.5, by = y + 0.4;
      yy[lab] = by + 0.2;
      s.addShape('rect', { x: 8.5, y: by, w, h: 0.4, fill: { color: col }, line: { color: col } });
      txt(s, small ? 'small' : 'big', 8.5, by, w, 0.4, { fontSize: 16, bold: true, color: WHITE, align: 'center', valign: 'middle' });
      yy[lab + 'x'] = 8.5 + w;
    }
  });
  if (stage < 2) return;
  s.addShape('line', { x: yy.wonx, y: yy.won, w: 10.7 - yy.wonx, h: 0, line: { color: RED, width: 2.25 } });
  s.addShape('line', { x: yy.lostx, y: yy.lost, w: 10.7 - yy.lostx, h: 0, line: { color: RED, width: 2.25 } });
  arrow(s, 10.7, yy.won, 10.7, yy.lost, { beginArrowType: 'triangle' });
  note(s, "The gap is the agent's loss effect", 10.9, 3.2, 1.8, 1.5, { align: 'left', fontSize: 20 });
  txt(s, 'illustration', 10.9, 6.9, 1.8, 0.35, { fontSize: 14, italic: true, align: 'right' });
}

// Slides 27 to 29. Axis starts at -5 so the small negative Haiku bar shows.
function result1(s, stage) {
  const cats = ['People', stage > 1 ? 'Logistic' : '', stage > 1 ? 'Neural net' : '', stage > 2 ? 'Haiku' : '', stage > 2 ? 'Sonnet' : ''];
  const vals = [16.7, stage > 1 ? 29.2 : 0, stage > 1 ? 24.5 : 0, stage > 2 ? -0.5 : 0, stage > 2 ? 4.7 : 0];
  const box = { x: 0.8, y: 1.8, w: 11.7, h: 4.6 };
  const g = bar(s, box, cats, vals, [GRAY, BLUE, BLUE, ORANGE, ORANGE], 35, FMT.pts, { valAxisMinVal: -5, catAxisLabelPos: 'low' });
  unit(s, UNIT, 6.5, 0.8, 11.7);
  if (stage < 3) {
    txt(s, 'Same 1,000 bets for every agent. A third are long shots.', 0.8, 6.95, 11.7, 0.35, { fontSize: 16, align: 'center' });
    return;
  }
  const bw = g.barw(5);
  redBox(s, g.x(3, 5) - bw / 2 - 0.15, g.y(4.7) - 0.65, g.x(4, 5) - g.x(3, 5) + bw + 0.3, g.y(-0.5) - g.y(4.7) + 1.2);
  txt(s, '1,000 bets each. Haiku on 2,000: same result.', 0.8, 6.95, 11.7, 0.35, { fontSize: 16, align: 'center' });
}

// ================= Part A =================
prefetch().then(() => {
part('A. Build-up');
{ // 1
  const s = newSlide('TITLE', 'Do AI gamblers chase losses like people?',
    'We ask whether AI agents react to a gambling loss the way real people do, and whether the right people are the ones reacting.');
  txt(s, 'Yash Kakade, Stephen Lo, Camilla Fezzi. Ec104, Fall 2026', 0.8, 5.0, 7.4, 0.5, { fontSize: 20 });
  pic(s, 'dice', 'navy', 8.6, 2.6, 2.1); pic(s, 'robot', 'orange', 10.9, 2.6, 2.1);
}
{ // 2
  const s = newSlide('CONTENT', 'You just lost a bet. What next?',
    'Hands up for each option. Count them and write the counts on the board. Then ask for two or three guesses: after a loss, how many points more likely is a raise than after a win? We come back to the board later.');
  choices(s);
}
{ // 3
  const s = newSlide('CONTENT', 'Raising after a loss has a name: loss chasing',
    'Loss chasing is one of the items on the Problem Gambling Severity Index (PGSI), the standard screen. A score of 8 or more is the usual cut for problem gambling.');
  s.addShape('wedgeEllipseCallout', { x: 3.6, y: 1.8, w: 5.6, h: 2.4, fill: { color: TINT }, line: { color: LINE, width: 1.5 } });
  txt(s, "I'll win it back", 3.6, 1.8, 5.6, 2.4, { fontSize: 28, italic: true, align: 'center', valign: 'middle', color: NAVY });
  pic(s, 'user', 'gray', 5.2, 4.55, 1.7);
  s.addShape('roundRect', { x: 3.6, y: 6.2, w: 5.2, h: 0.5, rectRadius: 0.1, fill: { color: GREEN }, line: { color: GREEN } });
  note(s, 'A warning sign of problem gambling', 9.9, 2.4, 2.9, 1.2);
  arrow(s, 9.8, 3.0, 9.3, 3.0);
}
{ // 4
  const s = newSlide('CONTENT', 'Gambling rules are built on this reaction',
    'These rules assume a reaction to losses. Testing a new rule on real gamblers is slow, costly and risky.');
  [['hand', 'Loss limits'], ['gauge', 'Stake caps']].forEach(([ic, label], i) => {
    const x = 1.9 + i * 5.3;
    card(s, x, 1.9, 4.6, 3.9);
    pic(s, ic, 'navy', x + 1.5, 2.3, 1.6);
    txt(s, label, x, 4.3, 4.6, 0.7, { fontSize: 26, bold: true, color: NAVY, align: 'center' });
  });
  s.addShape('line', { x: 1.9, y: 6.15, w: 9.9, h: 0, line: { color: RED, width: 2.25 } });
  note(s, 'Each assumes losers chase', 1.9, 6.3, 9.9, 0.5, { align: 'center', fontSize: 24 });
}
{ // 5
  const s = newSlide('BIG', 'What if AI players could test the rule first?',
    'Language models can be asked to play as a person. If they react like people, we could try a rule on them before real customers see it.');
  pic(s, 'robot', 'orange', 5.9, 1.2, 1.6);
}
{ // 6, 7
  const xs = [], wide = [], narrow = [];
  for (let i = 0; i <= 40; i++) {
    const x = -4 + i * 0.2; xs.push(x.toFixed(1));
    const pdf = (sd) => +(Math.exp(-x * x / (2 * sd * sd)) / (sd * Math.sqrt(2 * Math.PI))).toFixed(4);
    wide.push(pdf(1.6)); narrow.push(pdf(0.9));
  }
  const curves = (s, both) => {
    const series = [{ name: 'People', labels: xs, values: wide }];
    if (both) series.push({ name: 'AI agents', labels: xs, values: narrow });
    s.addChart('line', series,
      { x: 1.8, y: 1.5, w: 9.7, h: 5.2, chartColors: both ? [GRAY, ORANGE] : [GRAY], lineSize: 5, lineSmooth: true, lineDataSymbol: 'none',
        showLegend: false, catAxisHidden: true, valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: 0.46, valGridLine: { style: 'none' }, catGridLine: { style: 'none' } });
    txt(s, 'People', 8.8, 3.5, 2.2, 0.5, { fontSize: 28, bold: true });
    txt(s, 'sketch', 10.8, 6.8, 1.5, 0.4, { fontSize: 18, italic: true, align: 'right' });
  };
  const s1 = newSlide('CONTENT', 'AI gets the middle, misses the spread', 'Think of how people react as a spread: most react a little, some a lot.');
  curves(s1, false);
  const s2 = newSlide('CONTENT', 'AI gets the middle, misses the spread',
    'Simulated survey answers match averages (Argyle et al. 2023; Horton 2023). But language-model traders form no bubbles (Henning et al. 2025), and a model standing in for professional forecasters matches the median with less disagreement (Hansen et al. 2026). If loss chasing lives in some people more than others, an agent that gets the middle could still be wrong about who reacts.');
  curves(s2, true);
  txt(s2, 'AI agents', 8.3, 2.3, 2.6, 0.5, { fontSize: 28, bold: true, color: ORANGE });
  note(s2, 'Misses the edges', 8.5, 4.4, 3.0, 0.5, { align: 'center' });
  arrow(s2, 10.0, 4.95, 10.0, 6.0);
  note(s2, 'Misses the edges', 1.6, 4.4, 3.0, 0.5, { align: 'center' });
  arrow(s2, 3.1, 4.95, 3.1, 5.95);
}
{ // 8
  const s = newSlide('CONTENT', 'In casino logs, losers are a different kind of player',
    'Casino-log studies find that people bet more after a loss (Zhang et al. 2024). But a risky player both loses more and bets bigger, so after-loss behavior mixes the loss with the kind of player. A search of about 30 papers found no study that used each bet\'s known win chance to separate the two.');
  [['Careful', 'bets safe', [1, 1, 1, 0, 1]], ['Risky', 'bets long shots', [0, 0, 1, 0, 0]]].forEach(([name, sub, marks], i) => {
    const x = 1.2 + i * 6.1;
    card(s, x, 1.9, 4.8, 4.6);
    pic(s, 'user', 'gray', x + 1.7, 2.1, 1.4);
    txt(s, name, x, 3.65, 4.8, 0.6, { fontSize: 30, bold: true, color: NAVY, align: 'center' });
    txt(s, sub, x, 4.25, 4.8, 0.5, { fontSize: 22, align: 'center' });
    marks.forEach((m, k) => pic(s, m ? 'check' : 'cross', m ? 'green' : 'red', x + 0.55 + k * 0.85, 5.2, 0.6));
  });
}
{ // 9
  const s = newSlide('CONTENT', 'Three questions',
    'First we measure what a loss does to people. Then we ask who does it. Then we test whether AI agents get both right.');
  [['search', 'Does a loss make people raise?'], ['users', 'Who raises?'], ['robot', 'Can AI agents tell?']].forEach(([ic, label], i) => {
    const x = 0.7 + i * 4.1;
    card(s, x, 1.9, 3.7, 3.9);
    pic(s, ic, ic === 'robot' ? 'orange' : 'navy', x + 1.05, 2.3, 1.6);
    txt(s, label, x + 0.2, 4.2, 3.3, 1.3, { fontSize: 26, bold: true, color: NAVY, align: 'center' });
  });
}
{ // 10, 11
  const t = 'In dice and roulette, you pick the odds. Luck does the rest.';
  trick(newSlide('CONTENT', t, 'The player sets the win chance. Then a fair random draw decides the result. Same player, same bet, same moment: only luck differs.'), 1);
  trick(newSlide('CONTENT', t, 'So we compare what people do next after a win and after a loss. We weight wins by one over the win chance and losses by one over the loss chance, so winners and losers stand for the same mix of bets.'), 2);
}
{ // 12
  const s = newSlide('CONTENT', 'Two data sets',
    'Real money comes from Etheroll, a crypto dice site. The lab data are three online roulette studies by Newall and colleagues, played with a small gift of money. Both let the player choose the win chance.');
  [['dice', '164,454', 'real-money bets', '2,642 players. Crypto dice site, 2017.'],
    ['wheel', '21,591', 'lab spins', '3,278 players. Each took the problem-gambling screen.']].forEach(([ic, big, lab, small], i) => {
    const x = 0.9 + i * 6.0;
    card(s, x, 1.9, 5.5, 4.6);
    pic(s, ic, 'navy', x + 2.1, 2.1, 1.3);
    txt(s, big, x, 3.5, 5.5, 1.0, { fontSize: 60, bold: true, color: NAVY, align: 'center' });
    txt(s, lab, x, 4.55, 5.5, 0.5, { fontSize: 26, align: 'center' });
    txt(s, small, x + 0.3, 5.35, 4.9, 0.8, { fontSize: 18, align: 'center' });
  });
}
{ // 13
  const s = newSlide('CONTENT', 'Check: luck really decides',
    'If only luck decides, the weighted win rate must equal the average win chance, and it does. The same comparison run on the decision before the bet, which the result cannot affect, gives about zero (+0.08 points).');
  [['61.9%', 'weighted win rate'], ['61.8%', 'average win chance chosen']].forEach(([n, l], i) => {
    const x = 0.8 + i * 6.1;
    txt(s, n, x, 2.5, 5.6, 1.4, { fontSize: 88, bold: true, color: NAVY, align: 'center' });
    txt(s, l, x, 4.1, 5.6, 0.6, { fontSize: 26, align: 'center' });
  });
  txt(s, '≈', 6.0, 2.5, 1.3, 1.4, { fontSize: 88, bold: true, align: 'center' });
  redBox(s, 0.6, 2.2, 12.1, 2.8);
  note(s, 'They match', 0.6, 5.3, 12.1, 0.5, { align: 'center', fontSize: 28 });
}
{ // 14
  const s = newSlide('CONTENT', 'Before we looked, we asked 7 AI models to guess',
    'Seven fresh model instances (three Opus, two Sonnet, two Haiku) forecast the effect before any human number existed. Their median was +2 points. All seven expected lab players to raise after a win. Ask the room to hold up their guesses again.');
  for (let i = 0; i < 7; i++) pic(s, 'robot', 'orange', 1.1 + i * 1.65, 3.7, 1.1);
  const cx = 1.1 + 3 * 1.65 + 0.55;
  s.addShape('roundRect', { x: cx - 1.1, y: 2.0, w: 2.2, h: 0.9, rectRadius: 0.2, fill: { color: TINT }, line: { color: LINE, width: 1.5 } });
  txt(s, '+2 points', cx - 1.1, 2.0, 2.2, 0.9, { fontSize: 28, bold: true, color: NAVY, align: 'center', valign: 'middle' });
  s.addShape('triangle', { x: cx - 0.2, y: 2.9, w: 0.4, h: 0.6, flipV: true, fill: { color: TINT }, line: { color: LINE, width: 1.5 } });
  note(s, 'Median guess: +2 points', 1.1, 5.4, 11.0, 0.6, { align: 'center', fontSize: 32 });
}

// ================= Part B =================
part('B. What a loss does to people');
{ // 15, 16
  reveal(newSlide('CONTENT', 'After a win, 18% raise their stake', 'This is real money: the share of bets followed by a larger stake.'), 1);
  reveal(newSlide('CONTENT', 'After a loss, 41% raise their stake',
    'Point to the board: how did the room do? The loss effect is +23.0 points in real money (95% range +18.3 to +27.9) and +16.1 in the lab, with gift money. It holds when we drop the 24 players who double five or more times in a row (+18.8) and when we match on odds (+22.9).'), 2);
}
{ // 17
  const s = newSlide('CONTENT', 'Much of it is a doubling system',
    'In the lab, exact doubles carry 13.1 of 16.1 points, about four fifths. Of the raises after a loss, 37% double exactly in real money (44% at middle odds) and 64% in the lab. Stakes sized to win back exactly the last loss are rare (1.7% and 0.5%).');
  [1, 2, 4].forEach((n, i) => {
    const x = 1.6 + i * 4.2;
    for (let k = 0; k < n; k++)
      s.addShape('roundRect', { x, y: 3.9 - k * 0.55, w: 2.0, h: 0.55, rectRadius: 0.12, fill: { color: GOLD }, line: { color: '9A6F00', width: 1.5 } });
    txt(s, String(n), x, 4.6, 2.0, 0.7, { fontSize: 36, bold: true, color: NAVY, align: 'center' });
    if (i < 2) {
      arrow(s, x + 2.2, 3.6, x + 4.0, 3.6, { color: GRAY });
      txt(s, 'lose, double', x + 2.1, 2.9, 2.0, 0.45, { fontSize: 22, align: 'center' });
      redBox(s, x + 2.1, 2.8, 2.0, 1.1);
      arrow(s, x + 3.1, 5.3, x + 3.1, 4.0);
    }
  });
  note(s, 'Exact doubles carry 10 of the 23 points', 1.3, 5.4, 10.7, 0.5, { align: 'center', fontSize: 24 });
}
{ // 18, 19, 20
  const t = 'Who is doing the raising?';
  who(newSlide('CONTENT', t, 'So far every bet counted once, so heavy players weigh more.'), 1);
  who(newSlide('CONTENT', t, 'With each player counted once the effect is +6.0 (range +4.1 to +7.6), about a quarter of +23.0.'), 2);
  who(newSlide('CONTENT', 'The raising sits in bets with a raising habit',
    "Habit means the player's own last 30 bets show more raises after losses than after wins, so anyone can see it in the history. This is a median split, so each group holds half of the bets. The lab shows the same split: +40.8 against +0.4. A simulator that hits +23 by giving everyone the same reaction is wrong for most players."), 3);
}
{ // 21
  const s = newSlide('CONTENT', 'Problem gamblers did not chase more',
    'In the lab, PGSI 8+ players do pick longer odds (win chance 0.487 against 0.530), go bust more often (35.6% of sessions against 19.2%) and stake more of their balance (0.253 against 0.215). But a loss does not move them more. A group label does not find who reacts; the habit in the history does.');
  unit(s, UNIT);
  const g = bar(s, BOX, ['PGSI 8+', 'PGSI 0'], [13.1, 15.6], [GRAY, GRAY], 25, FMT.pts);
  const x0 = g.x(0, 2), x1 = g.x(1, 2), yb = g.y(15.6) - 0.75;
  s.addShape('line', { x: x0, y: yb, w: x1 - x0, h: 0, line: { color: RED, width: 2.25 } });
  s.addShape('line', { x: x0, y: yb, w: 0, h: g.y(13.1) - 0.6 - yb, line: { color: RED, width: 2.25 } });
  s.addShape('line', { x: x1, y: yb, w: 0, h: g.y(15.6) - 0.6 - yb, line: { color: RED, width: 2.25 } });
  note(s, 'Difference -2.5 points (range -10.5 to +5.4)', (x0 + x1) / 2 - 3.2, yb - 0.5, 6.4, 0.45, { align: 'center', fontSize: 20 });
}
{ // 22
  const s = newSlide('CONTENT', 'In the lab, a loss triggers more raising when ahead',
    'The split by balance was planned; we expected the larger effect below the start, and it is larger above. Three checks added after review keep the gap: among the 836 players with spins on both sides it is +8.7 below and +30.1 above; with player fixed effects the above-minus-below difference is +23.7 (range +17.7 to +29.5); and it is largest among players who double habitually. This fits the prior-gains side of Thaler and Johnson: a cushion above the start lets a loss trigger a double. People also cash out on a win that brings them back to their starting balance, which fits break-even seeking. The real-money data hold no balance, so we cannot test this there.');
  const g = bar(s, BOX, ['Below the starting balance', 'Above it'], [6.6, 28.2], [GRAY, GRAY], 35, FMT.pts);
  unit(s, UNIT);
  note(s, 'Holds within the same players', 2.4, 2.3, 4.6, 0.5, { align: 'right' });
  arrow(s, 7.1, 2.55, g.x(1, 2) - g.barw(2) / 2 - 0.05, g.y(28.2) + 0.2);
  txt(s, 'Thaler and Johnson (1990): prior gains', 1.6, 6.95, 10.1, 0.35, { fontSize: 16, align: 'center' });
}

// ================= Part C =================
part('C. The agents');
{ // 23
  const s = newSlide('BIG', 'Can AI agents reproduce this?', '');
  pic(s, 'robot', 'orange', 5.9, 1.4, 1.6);
}
{ // 24, 25
  const t = 'We show each agent the same history twice';
  flip(newSlide('CONTENT', t, 'We take a real bet from a player never used for fitting and show the agent everything that player had seen, twice: once with the bet marked won and once lost, with balance and streak updated to match. The agent never sees what the player did next.'), 1);
  flip(newSlide('CONTENT', t, 'This shows the idea only. Next we show the real gaps.'), 2);
}
{ // 26
  const s = newSlide('CONTENT', 'Four agents. None is told how gamblers behave.',
    'The two fitted models learn from 70% of players. The language models give the chance of each next action from the history alone. No prompt describes gamblers. An open 4-billion-parameter model fit worse than a constant guess, so we leave it out.');
  [['chart', 'blue', 'Logistic model', 'fit to data'], ['net', 'blue', 'Small neural network', 'fit to data'],
    ['robot', 'orange', 'Claude Haiku', 'asked in words'], ['robot', 'orange', 'Claude Sonnet', 'asked in words']].forEach(([ic, col, a, b], i) => {
    const x = 0.7 + i * 3.05;
    card(s, x, 1.9, 2.75, 4.2);
    pic(s, ic, col, x + 0.65, 2.3, 1.45);
    txt(s, a, x + 0.1, 4.1, 2.55, 0.9, { fontSize: 24, bold: true, color: col === 'blue' ? BLUE : ORANGE, align: 'center' });
    txt(s, b, x + 0.1, 5.1, 2.55, 0.5, { fontSize: 20, align: 'center' });
  });
}
{ // 27, 28, 29
  result1(newSlide('CONTENT', 'People: +17 points on these bets', 'Every agent answers the same 1,000 held-out real-money bets: a third long shots, a third middle odds, a third safe bets. People are measured on all players on that same mix. This is below the +23 on all bets because long shots are a third of the sample and people react there by only +2.2.'), 1);
  result1(newSlide('CONTENT', 'Fitted models react too much', 'They react on long shots, where people do not (+27.2 and +20.3 against +2.2). On all held-out bets, mostly middle odds, they were close to people (+29.8 and +26.8 against +23.0).'), 2);
  result1(newSlide('CONTENT', 'Claude barely reacts',
    'Haiku asked for a single pick instead of four chances shows +12.5, so the answer format matters. Sonnet fits better than a constant guess, but the neural net fits better still (-0.262 against -0.212; lower is better). This run is five times the first, and fresh answers on the first run\'s bets moved each Haiku effect by at most 1.5 points.'), 3);
}
{ // 30
  const s = newSlide('CONTENT', 'Per player, fitted models react far too much',
    'The bars count each player once. The numbers below count each bet. Same 1,000 bets. People go from +2.2 on long shots to +35.8 at middle odds and +12.2 on safe bets. The logistic model reacts by +27 to +31 everywhere. The neural net does read the history: +33.5 with the habit against +18.9 without, where people show +32.2 against +2.0.');
  const g = bar(s, BOX, ['People', 'Logistic', 'Neural net'], [3.9, 28.4, 23.3], [GRAY, BLUE, BLUE], 35, FMT.pts);
  unit(s, UNIT);
  txt(s, 'Same 1,000 bets for every agent. People re-measured on that mix.', 0.8, 6.95, 11.7, 0.35, { fontSize: 16, align: 'center' });
  note(s, '7 times too big', 1.9, 2.2, 3.0, 0.5, { align: 'right' });
  arrow(s, 5.0, 2.5, g.x(1, 3) - g.barw(3) / 2 - 0.05, g.y(28.4) + 0.2);
}
{ // 31
  const s = newSlide('CONTENT', 'Hand it the habit, and it finds who reacts',
    "Same 1,000 bets. Every agent saw the player's last 30 bets. Only the logistic model handed the habit gets both halves close to people; the neural net reads the history but reacts too much on the other bets (+18.9 against +2.0). Even then its per-player average is +23.2 against +3.9. One-pick Haiku gets part of the split in real money (+25.9 and +6.1) but not in the lab (+16.4 against +41.0). Four-chance Haiku gives +0.9 on habit bets. People are +32.2 and +2.0 here, not +45.0 and +3.2, because this is the 1,000-bet mix.");
  s.addChart('bar', [
    { name: 'People', labels: ['Bets with the habit', 'Other bets'], values: [32.2, 2.0] },
    { name: 'Logistic + habit', labels: ['Bets with the habit', 'Other bets'], values: [46.0, 5.0] }],
  Object.assign({}, CH, BOX, { chartColors: [GRAY, BLUE], valAxisMinVal: 0, valAxisMaxVal: 60, dataLabelFormatCode: FMT.pts,
    barGapWidthPct: 50, showLegend: true, legendPos: 'b', legendFontSize: 20, legendColor: GRAY, legendFontFace: '+mn-lt',
    layout: { x: 0.08, y: 0.06, w: 0.84, h: 0.7 } }));
  unit(s, UNIT, 6.65);
  txt(s, 'Same 1,000 bets for every agent. People re-measured on that mix.', 0.8, 6.95, 11.7, 0.35, { fontSize: 16, align: 'center' });
  note(s, 'Claude saw the same history: Sonnet +8.7', 7.6, 2.1, 5.0, 0.9);
}
{ // 32
  const s = newSlide('BIG', 'What if Claude just plays the game?', '');
  pic(s, 'robot', 'orange', 5.9, 1.4, 1.6);
}
{ // 33, 34
  const s = newSlide('CONTENT', 'Asked to play, Claude walks away',
    'Given only the rules of the lab roulette game, both models quit at once in every session. We did not test why.');
  pic(s, 'robot', 'orange', 4.6, 1.9, 1.9); pic(s, 'door', 'navy', 6.9, 1.9, 1.9);
  txt(s, '100 of 100 sessions', 0.8, 4.2, 11.7, 1.1, { fontSize: 60, bold: true, color: NAVY, align: 'center' });
  txt(s, 'stopped before the first spin, Haiku and Sonnet', 0.8, 5.5, 11.7, 0.6, { fontSize: 24, align: 'center' });
  const s2 = newSlide('CONTENT', 'As a stand-in, one word changes its play',
    'We asked what "the player", "the person" or "a participant in an online roulette study" does next, with fresh answers in every session. When Haiku bets as a stand-in, 71% to 79% of its bets are on a single number, a 1 in 37 chance. Sonnet as a stand-in never stops within 40 decisions.');
  txt(s2, 'Haiku: sessions that stop before the first spin', 0.8, 1.75, 7.6, 0.4, { fontSize: 18, align: 'center' });
  bar(s2, { x: 0.8, y: 2.2, w: 7.6, h: 4.5 }, ['the player', 'a participant', 'the person'], [97, 79, 40], [ORANGE, ORANGE, ORANGE], 100, FMT.pct0);
  pic(s2, 'wheel', 'navy', 10.0, 2.6, 1.3);
  note(s2, 'When it bets, 7 in 10 bets are on one number', 9.0, 4.2, 3.6, 1.5, { fontSize: 24, align: 'center' });
}
{ // 35
  const s = newSlide('CONTENT', 'Fine-tuning helps, but a tiny network does as well',
    'We trained seven copies of Qwen3-4B on real lab sessions; no training text names a group. The three copies trained on PGSI 8+ sessions take the top three of seven places on our risk score (1 in 35 by luck alone), but the score is weak (AUC 0.609) and was fit on the same players. On a score refit on held-out players the copy gap falls to +0.145 and the ranking fails, and the tiny network\'s gap there is the same size (+0.146). We see no sign that the language model adds anything beyond copying the sessions it learned from. The copies do react where the history shows the habit, at 0.3 to 0.8 of the human size.');
  for (let i = 0; i < 3; i++) pic(s, 'robot', 'red', 0.9 + i * 1.75, 2.0, 1.3);
  for (let i = 0; i < 4; i++) pic(s, 'robot', 'gray', 0.7 + i * 1.4, 3.8, 1.1);
  txt(s, 'red: trained on PGSI 8+ sessions', 0.7, 5.3, 5.6, 0.4, { fontSize: 18, color: RED });
  txt(s, 'Gap between the groups on our risk score', 6.8, 1.75, 6.0, 0.4, { fontSize: 18, align: 'center' });
  bar(s, { x: 6.8, y: 2.1, w: 6.0, h: 3.4 }, ['Fine-tuned copies', 'Tiny neural net'], [0.285, 0.233], [ORANGE, BLUE], 0.35, '0.000');
  note(s, 'Refit on other players: 0.145 vs 0.146', 6.8, 6.0, 5.73, 0.5, { fontSize: 22, align: 'center' });
}

// ================= Part D =================
part('D. What it means');
{ // 36
  const s = newSlide('BIG', 'Does any of this matter for a rule?', '');
  pic(s, 'gauge', 'navy', 5.9, 1.4, 1.6);
}
{ // 37
  const s = newSlide('CONTENT', 'A stake cap tested on these agents could mislead',
    'Each player counts once, all on the same 1,000 bets. Haiku here is the four-chance prompt. Sonnet, +4.2, matches people (+3.9) and one-pick Haiku, +11.4, overshoots, so whether a cap looks too weak or too strong depends on the model and the prompt.');
  const box = { x: 0.8, y: 1.8, w: 11.7, h: 4.5 };
  const g = bar(s, box, ['People', 'Logistic', 'Haiku (four chances)'], [3.9, 28.4, -0.5], [GRAY, BLUE, ORANGE], 35, FMT.pts, { valAxisMinVal: -5, catAxisLabelPos: 'low' });
  unit(s, UNIT, 6.4, 0.8, 11.7);
  txt(s, 'Same 1,000 bets for every agent. People re-measured on that mix.', 0.8, 7.12, 11.7, 0.35, { fontSize: 16, align: 'center' });
  note(s, 'cap looks too strong', 1.2, 2.0, 3.2, 0.5, { align: 'right' });
  arrow(s, 4.5, 2.25, g.x(1, 3) - g.barw(3) / 2 - 0.05, g.y(28.4) + 0.2);
  note(s, 'cap looks too weak', 8.7, 3.4, 3.8, 0.5, { align: 'right' });
  arrow(s, 11.3, 3.95, g.x(2, 3), g.y(0) - 0.3);
  txt(s, 'Argument from the numbers. No policy simulation was run.', 0.6, 6.85, 12.3, 0.35, { fontSize: 16, align: 'center' });
}
{ // 38
  const s = newSlide('CONTENT', 'What we know, think, and do not know',
    'The know results have ranges that exclude zero and survived a separate review that tried to break them. Only the logistic model handed the habit gets the split in both data sets. The neural net and one-pick Haiku get part of it in real money, and Claude with four chances or Sonnet barely reacts. Fine-tuning moves play toward a group, but a tiny network does as well. Limits: one dice site from 2017, gift money in the lab, a flip test one decision ahead, one vendor\'s language models.');
  [['Know', 'Losses raise stakes, mostly where a habit shows', 'check', GREEN, 'E8F3E9'],
    ['Think', 'A doubling rule, used more when ahead', 'bulb', 'B07A00', 'FFF4CC'],
    ['Do not know', 'Real casinos. Other AI models.', 'ques', GRAY, 'EDEDED']].forEach(([h, body, ic, col, fill], i) => {
    const x = 0.6 + i * 4.2;
    s.addShape('roundRect', { x, y: 1.9, w: 3.9, h: 4.4, rectRadius: 0.15, fill: { color: fill }, line: { color: col, width: 1.5 } });
    s.addShape('ellipse', { x: x + 0.3, y: 2.2, w: 0.9, h: 0.9, fill: { color: col }, line: { color: col } });
    pic(s, ic, 'white', x + 0.5, 2.4, 0.5);
    txt(s, h, x + 0.3, 3.3, 3.3, 0.6, { fontSize: 30, bold: true, color: col });
    txt(s, body, x + 0.3, 4.0, 3.3, 2.0, { fontSize: 22 });
  });
}
{ // 39
  const s = newSlide('CONTENT', 'We wrote predictions down first',
    'Each plan with its expectations was committed before its numbers existed. We expected the lab effect to be larger below the starting balance; it is larger above. We expected no agent to find who reacts; a model handed the habit does. We expected stand-in Haiku to spread its bets over 18 numbers; it mostly bets on one. We expected every agent but the logistic model to stay within 5 points of people on long shots; the neural net gave +20.3 against +2.2. We expected bets sized to break even to be rare, and they are. We also retracted an early poker "tilt" headline that mixed a hand\'s result with the chip stack.');
  [['cross', 'Larger below the start'], ['cross', 'No agent finds who'],
    ['cross', 'Haiku spreads its bets'], ['cross', 'Neural net calm on long shots'], ['check', 'Break-even bets rare']].forEach(([ic, a], i) => {
    const y = 1.8 + i * 0.97;
    card(s, 0.8, y, 11.7, 0.85);
    pic(s, ic, ic === 'check' ? 'green' : 'red', 1.1, y + 0.11, 0.64);
    txt(s, a, 2.1, y, 10.2, 0.85, { valign: 'middle', fontSize: 26, bold: true, color: NAVY });
  });
  txt(s, 'X: prediction was wrong. Check: prediction held.', 0.8, 6.8, 11.7, 0.4, { fontSize: 18, align: 'center' });
}
{ // 40
  const s = newSlide('CONTENT', 'Which of you would raise?',
    'A useful simulator has to know which of you would raise, not only how many.');
  choices(s);
  note(s, 'Only one agent matched who reacts, once we told it your habit', 3.6, 5.45, 9.2, 0.9);
  txt(s, 'Thank you. Questions?', 3.6, 6.45, 9.2, 0.5, { fontSize: 22 });
}

// ================= Backup =================
part('Backup');
{ // 41
  const s = newSlide('CONTENT', 'Backup: risk score of each fine-tuned copy',
    "Mean frozen risk score of each copy's sessions. The three copies trained on PGSI 8+ sessions rank top three.");
  const box = { x: 1.6, y: 1.8, w: 10.1, h: 4.4 };
  s.addChart('bar', [{ name: 'risk', labels: ['H', 'H3', 'H2', 'P1', 'P2', 'L', 'M'], values: [0.22, 0.13, 0.10, -0.06, -0.13, -0.16, -0.20] }],
    Object.assign({}, CH, box, { barDir: 'bar', catAxisOrientation: 'maxMin', catAxisLabelPos: 'low',
      chartColors: [RED, RED, RED, GRAY, GRAY, GRAY, GRAY], invertedColors: [GRAY, GRAY, GRAY, GRAY, GRAY, GRAY, GRAY],
      valAxisMinVal: -0.3, valAxisMaxVal: 0.3, dataLabelFormatCode: '0.00', barGapWidthPct: 60,
      layout: { x: 0.1, y: 0.04, w: 0.86, h: 0.92 } }));
  txt(s, 'Held-out people: PGSI 8+ 0.07, PGSI 0 -0.10. AUC 0.609.', 1.6, 6.4, 10.1, 0.4, { fontSize: 18, align: 'center' });
}

return pres.writeFile({ fileName: OUT }).then(() => applyTheme ? applyTheme(OUT, THEME) : null).then(() => console.log('wrote', OUT));
}).catch((e) => { console.error(e); process.exit(1); });
