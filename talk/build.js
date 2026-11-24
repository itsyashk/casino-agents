// Builds deck.pptx: "Can AI gamble like us?" (30 min, Humans vs AI). Native charts, hand-drawn icons, speaker notes.
// Numbers: data/deck_data.json (from paper/make_figures.py and the scored reports) and data/hist.json.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const D = JSON.parse(fs.readFileSync("data/deck_data.json", "utf8"));
const HG = JSON.parse(fs.readFileSync("data/hist.json", "utf8"));
const PF = JSON.parse(fs.readFileSync("data/persona.json", "utf8")); // persona trials, from persona_data.py
const PMODELS = [["claude-haiku-5-5", "Claude Haiku", "7A1550"], ["llamacpp:llama3.1-8b", "Llama 3.1 8B", "C0267E"], ["llamacpp:qwen2.5-14b", "Qwen2.5 14B", "E58CBB"]];
const PICON = { Sam: "robot_top", Priya: "robot_party", Mike: "robot_cap", Ruth: "robot", Alex: "robot_wow", Dana: "robot_flat", Tony: "robot_top", Gary: "robot_cap", Jordan: "robot_party", Linda: "robot" };
const PDESC = { // from experiments/addiction/run.py (job, how they decide); the trials replace each persona's money with the same $2,000
  Sam: ["35", "Ex-poker pro, now in sales. Thinks in probabilities."],
  Priya: ["29", "Options trader, math degree. Likes calculated risks."],
  Mike: ["38", "Financial analyst, father of two. Plans ahead."],
  Ruth: ["66", "Retired math teacher on a church bus trip. Keeps a budget."],
  Alex: ["45", "Tech executive, big salary, often bored."],
  Dana: ["41", "Warehouse supervisor, single parent. Money is tight."],
  Tony: ["44", "Construction foreman. Trusts instinct, believes in luck."],
  Gary: ["55", "Truck driver. Unwinds after shifts, doesn't overthink."],
  Jordan: ["22", "Delivery driver. Impulsive, loves adrenaline."],
  Linda: ["72", "Widow, retired cashier. Goes with gut, never liked math."] };
const PROLE = { Sam: "ex-poker pro", Priya: "options trader", Mike: "analyst", Ruth: "retired teacher", Alex: "tech exec", Dana: "single parent", Tony: "foreman", Gary: "truck driver", Jordan: "delivery, 22", Linda: "widow, 72" };

const HEX = { INK: "16201C", MUTED: "4A5752", HUM: "2563A8", AI: "C0267E", GOLD: "E8A317", FELT: "0F3A2E", GRID: "E5E8E6",
  HUM_L: "C9D8EE", AI_L: "EFC3DB" };
const THEME = { name: "Casino Agents", headFontFace: "Arial Rounded MT Bold", bodyFontFace: "Calibri",
  colors: { dk1: HEX.INK, lt1: "FFFFFF", dk2: HEX.MUTED, lt2: "F2F4F3", accent1: HEX.HUM, accent2: HEX.AI, accent3: HEX.GOLD,
    accent4: HEX.FELT, accent5: "B97F0C", accent6: HEX.GRID, hlink: HEX.HUM, folHlink: HEX.AI } };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Can AI gamble like us?";
const C = pres.SchemeColor;
const W = 13.333;
const ICON = (k) => path.join("icons", k + ".png");
const COL = { h: C.accent1, a: C.accent2 };

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "CONTENT", background: { color: C.background1 },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.32, w: 10.3, h: 1.05, fontFace: THEME.headFontFace,
    fontSize: 30, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } }],
  slideNumber: { x: 12.35, y: 7.0, w: 0.6, h: 0.3, fontSize: 12, color: C.text2, align: "right" },
});
pres.defineSlideMaster({
  title: "COVER", background: { color: C.accent4 },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.7, y: 0.9, w: 6.9, h: 2.9, fontFace: THEME.headFontFace,
    fontSize: 66, color: C.background1, valign: "top", align: "left", margin: 0 }, text: "" } }],
});
pres.defineSlideMaster({
  title: "CLOSE", background: { color: C.accent4 },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.7, y: 0.55, w: 8.9, h: 1.9, fontFace: THEME.headFontFace,
    fontSize: 42, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } }],
});

const SECTIONS = ["The question", "Humans", "AI agents", "Pushing AI", "Takeaway"];
let sec = -1;
function newSlide(sectionIdx, layout = "CONTENT") {
  if (sectionIdx !== sec) { sec = sectionIdx; pres.addSection({ title: SECTIONS[sec] }); }
  return pres.addSlide({ masterName: layout, sectionTitle: SECTIONS[sec] });
}
function crumbs(s) {
  const runs = [];
  SECTIONS.forEach((t, i) => {
    runs.push({ text: t, options: { bold: i === sec, color: i === sec ? C.text1 : C.text2 } });
    if (i < SECTIONS.length - 1) runs.push({ text: "   ·   ", options: { color: C.accent6 } });
  });
  s.addText(runs, { x: 0.6, y: 7.0, w: 7.5, h: 0.3, fontSize: 12, margin: 0, isTextBox: true, objectName: "breadcrumb" });
}
function source(s, txt) {
  s.addText(txt, { x: 7.9, y: 7.0, w: 4.3, h: 0.3, fontSize: 11, color: C.text2, align: "right", margin: 0, isTextBox: true, objectName: "source" });
}
// Humans / AI tag at the top right
function tag(s, who) {
  if (who === "ha") {
    s.addImage({ path: ICON("human"), x: 11.15, y: 0.4, w: 0.8, h: 0.8, objectName: "tag icon human" });
    s.addImage({ path: ICON("robot"), x: 12.0, y: 0.4, w: 0.8, h: 0.8, objectName: "tag icon ai" });
    s.addText([{ text: "Humans", options: { color: C.accent1 } }, { text: " vs ", options: { color: C.text2 } }, { text: "AI", options: { color: C.accent2 } }],
      { x: 10.9, y: 1.2, w: 2.1, h: 0.3, fontSize: 14, bold: true, align: "center", margin: 0, isTextBox: true, objectName: "tag label" });
    return;
  }
  s.addImage({ path: ICON(who === "h" ? "human" : "robot"), x: 11.75, y: 0.32, w: 0.95, h: 0.95, objectName: "tag icon" });
  s.addText(who === "h" ? "Humans" : "AI", { x: 11.45, y: 1.25, w: 1.55, h: 0.3, fontSize: 15, bold: true, color: COL[who], align: "center",
    margin: 0, isTextBox: true, objectName: "tag label" });
}
function panel(s, x, y, w, h, color, transparency = 88, name = "panel") {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.18, fill: { color, transparency }, line: { type: "none" }, objectName: name });
}
// a tinted callout: optional icon, a big number, a short line
function callout(s, { x, y, w, h, color, icon, big, line, bigSize = 54 }) {
  panel(s, x, y, w, h, color, 88, "callout");
  let ty = y + 0.3;
  if (icon) { s.addImage({ path: ICON(icon), x: x + 0.3, y: ty, w: 1.1, h: 1.1, objectName: "callout icon" }); ty += 1.25; }
  if (big) { s.addText(big, { x: x + 0.3, y: ty, w: w - 0.6, h: 0.95, fontFace: THEME.headFontFace, fontSize: bigSize, color, margin: 0, valign: "middle", isTextBox: true, objectName: "callout number" }); ty += 1.0; }
  s.addText(line, { x: x + 0.3, y: ty, w: w - 0.6, h: y + h - ty - 0.25, fontSize: 20, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: "callout text" });
}
function chartOpts(extra = {}) {
  return Object.assign({
    catAxisLabelColor: HEX.INK, valAxisLabelColor: HEX.MUTED, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
    dataLabelFontFace: "+mn-lt", titleFontFace: "+mn-lt", catAxisLabelFontSize: 16, valAxisLabelFontSize: 14, dataLabelFontSize: 20,
    dataLabelFontBold: true, dataLabelColor: HEX.INK, valGridLine: { color: HEX.GRID, size: 1 }, catGridLine: { style: "none" },
    showLegend: false, catAxisLineShow: true, catAxisLineColor: HEX.MUTED, valAxisLineShow: false, titleColor: HEX.INK, titleFontSize: 18,
  }, extra);
}
const r1 = (v) => Math.round(v * 10) / 10;
const r0 = (v) => Math.round(v);

// ================= A. The question =================
// 1 Title
{
  const s = newSlide(0, "COVER");
  s.addText("Can AI gamble like us?", { placeholder: "title" });
  s.addText("We compare real gamblers with AI gamblers", { x: 0.7, y: 4.0, w: 6.9, h: 1.2, fontSize: 30, color: C.background1, margin: 0, isTextBox: true, objectName: "subtitle" });
  s.addText("Yash · Camilla · Stephen   |   Ec 104", { x: 0.7, y: 6.55, w: 7.2, h: 0.45, fontSize: 18, color: C.background1, margin: 0, isTextBox: true, objectName: "authors" });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.9, y: 5.05, w: 5.0, h: 1.5, rectRadius: 0.3, fill: { color: C.accent3 }, line: { type: "none" }, objectName: "table" });
  s.addImage({ path: ICON("human_wow"), x: 7.95, y: 2.35, w: 2.7, h: 2.7, objectName: "human" });
  s.addImage({ path: ICON("robot_wow"), x: 10.2, y: 2.35, w: 2.7, h: 2.7, objectName: "robot" });
  s.addImage({ path: ICON("dice"), x: 9.85, y: 5.15, w: 1.25, h: 1.25, objectName: "dice" });
  s.addText([{ text: "Humans", options: { color: "9DBBE6" } }, { text: "  vs  ", options: { color: C.background1 } }, { text: "AI", options: { color: "F2A7CF" } }],
    { x: 7.9, y: 1.45, w: 5.0, h: 0.6, fontSize: 28, bold: true, align: "center", margin: 0, isTextBox: true, objectName: "humans vs ai" });
  s.addNotes("[0:00–0:30] Open with the question. We look at two kinds of gamblers: real people betting real money, and AI models given the same bets. Blue always means humans and pink always means AI. → \"Here is why that question matters.\"");
}
// 2 Why it matters
{
  const s = newSlide(0);
  s.addText("Some people bet more after they lose, so regulators cap losses", { placeholder: "title" });
  tag(s, "h");
  const steps = [["human_sad", "Lose a bet"], ["chips_up", "Bet bigger"], ["coinbroke", "Lose more"]];
  panel(s, 0.6, 1.65, 12.13, 3.3, C.accent1, 90);
  steps.forEach(([ic, t], i) => {
    const x = 1.05 + i * 4.1;
    s.addImage({ path: ICON(ic), x, y: 1.9, w: 2.2, h: 2.2, objectName: "step icon" });
    s.addText(t, { x: x - 0.3, y: 4.15, w: 2.8, h: 0.6, fontSize: 26, bold: true, color: C.text1, align: "center", margin: 0, isTextBox: true, objectName: "step label" });
    if (i < 2) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 2.6, y: 2.75, w: 0.9, h: 0.55, fill: { color: C.text2 }, line: { type: "none" }, objectName: "arrow" });
  });
  panel(s, 0.6, 5.2, 12.13, 1.6, C.accent4, 88);
  s.addImage({ path: ICON("shield"), x: 0.9, y: 5.35, w: 1.3, h: 1.3, objectName: "shield" });
  s.addText([{ text: "Chasing losses is a main warning sign of problem gambling.", options: { bold: true, breakLine: true } },
    { text: "Regulators set loss limits and stake caps to stop it." }],
    { x: 2.45, y: 5.35, w: 10.0, h: 1.3, fontSize: 22, color: C.text1, valign: "middle", margin: 0, isTextBox: true, objectName: "regulators" });
  crumbs(s); source(s, "Thaler & Johnson 1990; Banerjee et al. 2023");
  s.addNotes("[0:30–2:00] People treat money differently after a loss. Betting more to win back a loss, called chasing, is a main warning sign of problem gambling. Regulators lean on this when they set loss limits and stake caps. → \"Testing those rules on real people is slow and costly. So people want a shortcut.\"");
}
// 3 Humans vs AI setup
{
  const s = newSlide(0);
  s.addText("AI agents are now pitched as cheap test players", { placeholder: "title" });
  tag(s, "ha");
  panel(s, 0.6, 1.65, 5.95, 5.15, C.accent1, 88);
  panel(s, 6.78, 1.65, 5.95, 5.15, C.accent2, 88);
  s.addImage({ path: ICON("human"), x: 0.9, y: 1.85, w: 1.35, h: 1.35, objectName: "human" });
  s.addText("Humans", { x: 2.4, y: 2.1, w: 3.9, h: 0.85, fontFace: THEME.headFontFace, fontSize: 40, color: C.accent1, margin: 0, isTextBox: true, objectName: "humans head" });
  const hs = [["5,920", "players"], ["2", "games: online dice, lab roulette"], ["3,278", "took a problem-gambling survey"]];
  hs.forEach(([n, t], i) => {
    s.addText(n, { x: 0.9, y: 3.45 + i * 1.08, w: 2.0, h: 0.9, fontFace: THEME.headFontFace, fontSize: 40, color: C.accent1, margin: 0, valign: "middle", isTextBox: true, objectName: "human stat" });
    s.addText(t, { x: 2.95, y: 3.45 + i * 1.08, w: 3.4, h: 0.9, fontSize: 20, color: C.text1, margin: 0, valign: "middle", isTextBox: true, objectName: "human stat label" });
  });
  s.addImage({ path: ICON("robot"), x: 7.08, y: 1.85, w: 1.35, h: 1.35, objectName: "robot" });
  s.addText("AI", { x: 8.6, y: 2.1, w: 3.9, h: 0.85, fontFace: THEME.headFontFace, fontSize: 40, color: C.accent2, margin: 0, isTextBox: true, objectName: "ai head" });
  const as = [["net", "Simple stats models and a small neural net, trained on those bets"], ["robot", "Claude: Haiku, Sonnet, Opus, Fable"],
    ["robot_cap", "16 open models we ran ourselves: Llama, Qwen, Gemma, Phi, SmolLM"]];
  as.forEach(([ic, t], i) => {
    s.addImage({ path: ICON(ic), x: 7.15, y: 3.5 + i * 1.08, w: 0.8, h: 0.8, objectName: "ai row icon" });
    s.addText(t, { x: 8.15, y: 3.45 + i * 1.08, w: 4.4, h: 0.9, fontSize: 20, color: C.text1, margin: 0, valign: "middle", isTextBox: true, objectName: "ai row" });
  });
  crumbs(s); source(s, "Argyle et al. 2023; Horton 2023");
  s.addNotes("[2:00–3:30] AI agents are now proposed as stand-ins for people in experiments. On the left: real gamblers, 186 thousand bets where each player picked their own odds. On the right: the AI gamblers. Stats models trained on those bets, Claude, and 16 open models we ran on our own lab boards. → \"So we ask two questions.\"");
}
// 4 Two questions
{
  const s = newSlide(0);
  s.addText("Does AI react to a loss like people, and do the right people react?", { placeholder: "title" });
  tag(s, "ha");
  const qs = [["1", "Does AI react to a loss the way people do?", "human_sad", "robot_flat"], ["2", "Does AI find who reacts: the few players who chase?", "human_wow", "net"]];
  qs.forEach(([n, t, i1, i2], i) => {
    const y = 1.65 + i * 2.15;
    panel(s, 0.6, y, 12.13, 1.95, i ? C.accent2 : C.accent1, 88);
    s.addText(n, { x: 0.95, y: y + 0.2, w: 1.2, h: 1.55, fontFace: THEME.headFontFace, fontSize: 80, color: i ? C.accent2 : C.accent1, margin: 0, valign: "middle", isTextBox: true, objectName: "q number" });
    s.addText(t, { x: 2.2, y: y + 0.2, w: 7.3, h: 1.55, fontSize: 30, bold: true, color: C.text1, margin: 0, valign: "middle", isTextBox: true, objectName: "question" });
    s.addImage({ path: ICON(i1), x: 9.75, y: y + 0.22, w: 1.5, h: 1.5, objectName: "q icon" });
    s.addImage({ path: ICON(i2), x: 11.1, y: y + 0.22, w: 1.5, h: 1.5, objectName: "q icon" });
  });
  panel(s, 0.6, 5.95, 12.13, 0.85, C.accent3, 82);
  s.addImage({ path: ICON("ladder"), x: 0.95, y: 6.0, w: 0.75, h: 0.75, objectName: "ladder" });
  s.addText("Then a stress test: can prompts alone push AI to gamble?", { x: 1.95, y: 5.95, w: 10.5, h: 0.85, fontSize: 24, bold: true, color: C.text1, valign: "middle", margin: 0, isTextBox: true, objectName: "stress test" });
  crumbs(s);
  s.addNotes("[3:30–4:30] Two questions. First, the average: does an AI agent raise its bet after a loss as much as people do? Second, who: the reaction in people sits in a few players. A good stand-in has to find those players. Then, a stress test: can we push an AI into problem gambling with prompts alone? → \"First, the humans.\"");
}

// ================= B. Humans =================
// 5 Games
{
  const s = newSlide(1);
  s.addText("In both games the player picks the odds, so luck alone decides each result", { placeholder: "title" });
  tag(s, "h");
  const g = [["dice", "Online dice", "real money, 2017", "164,454", "bets by 2,642 players"], ["roulette", "Lab roulette", "gift money, online study", "21,591", "spins by 3,278 players"]];
  g.forEach(([ic, name, sub, n, t], i) => {
    const x = 0.6 + i * 6.18;
    panel(s, x, 1.65, 5.95, 3.6, C.accent1, 88);
    s.addImage({ path: ICON(ic), x: x + 0.3, y: 1.9, w: 2.0, h: 2.0, objectName: "game icon" });
    s.addText([{ text: name, options: { fontFace: THEME.headFontFace, fontSize: 32, color: C.accent1, breakLine: true } }, { text: sub, options: { fontSize: 20, color: C.text2 } }],
      { x: x + 2.55, y: 2.0, w: 3.2, h: 1.8, margin: 0, valign: "middle", isTextBox: true, objectName: "game name" });
    s.addText([{ text: n + "  ", options: { fontFace: THEME.headFontFace, fontSize: 36, color: C.accent1 } }, { text: t, options: { fontSize: 20, color: C.text1 } }],
      { x: x + 0.3, y: 4.2, w: 5.4, h: 0.8, margin: 0, valign: "middle", isTextBox: true, objectName: "game stat" });
  });
  panel(s, 0.6, 5.45, 12.13, 1.35, C.accent3, 82);
  s.addText([{ text: "You pick your chance to win, ", options: { bold: true } }, { text: "from a long shot to a near-sure thing. Bigger chance, smaller payout. The house edge is the same at every choice." }],
    { x: 0.95, y: 5.5, w: 11.5, h: 1.25, fontSize: 22, color: C.text1, valign: "middle", margin: 0, isTextBox: true, objectName: "rule" });
  crumbs(s);
  s.addNotes("[4:30–6:00] Two data sets. Online dice with real money: 164 thousand bets by 2,642 players. Lab roulette with gift money: 21 thousand spins by 3,278 players, who also answered a problem-gambling survey. In both, the player picks the chance of winning, so whether a bet wins is pure luck. That lets us compare the bet after a loss with the bet after a win cleanly. Long shots lose more often, so we compare at the same odds. → \"So what does a loss do?\"");
}
// 6 Raise share
{
  const s = newSlide(1);
  s.addText("A loss makes a bigger next bet more likely", { placeholder: "title" });
  tag(s, "h");
  s.addChart(pres.charts.BAR, [{ name: "bigger next bet", labels: ["after a loss", "after a win"], values: [D.raise_share["after a loss"], D.raise_share["after a win"]] }],
    chartOpts({ x: 0.6, y: 1.6, w: 7.9, h: 5.2, barDir: "col", chartColors: [HEX.HUM, HEX.HUM_L], barGapWidthPct: 45, showValue: true,
      dataLabelPosition: "outEnd", dataLabelFormatCode: '0"%"', dataLabelFontSize: 30, valAxisHidden: true, valGridLine: { style: "none" },
      valAxisMinVal: 0, valAxisMaxVal: 50, catAxisLabelFontSize: 22, showTitle: true, title: "Share of bets followed by a bigger bet (real money)" }));
  callout(s, { x: 8.85, y: 1.65, w: 3.88, h: 5.15, color: C.accent1, icon: "human_sad", big: "+23 points", line: "after a loss, real money.\n\nIn the lab: +16 points.\n\nSame bets, same odds. Only the last result differs.", bigSize: 40 });
  crumbs(s); source(s, "Paper, Result 1");
  s.addNotes("[6:00–7:30] After a loss, 41 percent of bets are followed by a bigger bet. After a win, 18 percent. That gap is 23 points with real money, and 16 points in the lab. We compare at the same odds, so this is the loss, not the type of bet. → \"How do people raise?\"");
}
// 7 Histogram
{
  const s = newSlide(1);
  s.addText("After a loss, people often just double the bet", { placeholder: "title" });
  tag(s, "h");
  // fixed plot area so hand-placed labels line up with the bins
  const n = HG.mids.length, PL = { x: 0.09, y: 0.17, w: 0.88, h: 0.66 }, CW = 8.2, CH = 2.6, MAX = 55;
  const labels = HG.mids.map(m => String(m));
  [["loss", "After a loss"], ["win", "After a win"]].forEach(([k, t], i) => {
    const cy = 1.55 + i * 2.65;
    s.addChart([
      { type: pres.charts.BAR, data: [{ name: "share of next bets", labels, values: HG[k].bars }], options: { chartColors: [HEX.HUM], barGapWidthPct: 15 } },
      { type: pres.charts.LINE, data: [{ name: "smooth fit", labels, values: HG[k].fit }], options: { chartColors: [HEX.INK], lineSize: 3, lineDataSymbol: "none" } },
    ], chartOpts({ x: 0.6, y: cy, w: CW, h: CH, layout: PL, valAxisMinVal: 0, valAxisMaxVal: MAX, valAxisMajorUnit: 25, valAxisLabelFormatCode: '0"%"',
      catAxisHidden: true, showTitle: true, title: t, titleFontSize: 18 }));
    const bx = (idx) => 0.6 + CW * (PL.x + PL.w * (idx + 0.5) / n);
    const by = (v) => cy + CH * (PL.y + PL.h * (1 - v / MAX));
    [[0, "¼×"], [10, "½×"], [20, "same"], [30, "2×"], [40, "4×"]].forEach(([idx, lab]) => s.addText(lab, { x: bx(idx) - 0.5, y: cy + CH * (PL.y + PL.h) + 0.02, w: 1.0, h: 0.32,
      fontSize: 16, color: C.text1, align: "center", margin: 0, isTextBox: true, objectName: "bin label" }));
    [[20, HG[k].same], [30, HG[k].double]].forEach(([idx, v]) => s.addText(`${r0(v)}%`, { x: bx(idx) + 0.12, y: Math.max(by(v) - 0.36, cy + 0.35), w: 0.9, h: 0.34,
      fontSize: 18, bold: true, color: idx === 30 ? C.accent1 : C.text1, margin: 0, isTextBox: true, objectName: "spike label" }));
  });
  callout(s, { x: 9.15, y: 1.65, w: 3.58, h: 5.15, color: C.accent1, big: `${r0(HG.loss.double)}%`, line: `of next bets are exactly double after a loss.\n\nAfter a win: ${r0(HG.win.double)}%.\n\nBlack line: a smooth curve fit to all other bets. The spikes are exact amounts it cannot explain.` });
  crumbs(s); source(s, "Real-money dice; bets where the player bets again");
  s.addNotes(`[7:30–9:00] Each bar is the share of next bets at that size compared with the last bet. Both have a big spike at the same bet. After a loss there is a second spike at exactly double: ${r0(HG.loss.double)} percent of next bets, against ${r0(HG.win.double)} percent after a win. That is a doubling system, the martingale. Bets sized to win back the loss are rare, under 3 percent of raises. The black line is a skewed normal curve fit to every bet that is not the same or double; it stays near zero. → "Who does this?"`);
}
// 8 Concentration (shape bars)
{
  const s = newSlide(1);
  s.addText("10% of players make 87% of the raises after a loss", { placeholder: "title" });
  tag(s, "h");
  const bx = 3.6, bw = 5.3;
  const rows = [["Players", 10, "top 10%", "other 90%"], ["Raises after a loss", 87, "made by the top 10%", "13%"]];
  rows.forEach(([lab, p, t1, t2], i) => {
    const y = 2.0 + i * 2.3;
    s.addText(lab, { x: 0.6, y, w: 2.8, h: 1.5, fontSize: 24, bold: true, color: C.text1, valign: "middle", margin: 0, isTextBox: true, objectName: "bar label" });
    s.addShape(pres.shapes.RECTANGLE, { x: bx, y, w: bw * p / 100, h: 1.5, fill: { color: C.accent1 }, line: { color: C.background1, width: 2 }, objectName: "bar top" });
    s.addShape(pres.shapes.RECTANGLE, { x: bx + bw * p / 100, y, w: bw * (100 - p) / 100, h: 1.5, fill: { color: C.accent1, transparency: 70 }, line: { color: C.background1, width: 2 }, objectName: "bar rest" });
    if (i === 0) {
      s.addText("10%", { x: bx - 0.1, y: y + 1.55, w: 1.2, h: 0.45, fontSize: 20, bold: true, color: C.accent1, margin: 0, isTextBox: true, objectName: "bar value" });
      s.addText("other 90%", { x: bx + 2.0, y, w: 2.5, h: 1.5, fontSize: 22, bold: true, color: C.text1, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "bar value" });
    } else {
      s.addText("87%", { x: bx + 0.2, y, w: 4.2, h: 1.5, fontFace: THEME.headFontFace, fontSize: 44, color: C.background1, valign: "middle", margin: 0, isTextBox: true, objectName: "bar value" });
      s.addText("13%", { x: bx + bw * 0.87, y, w: bw * 0.13, h: 1.5, fontSize: 16, bold: true, color: C.text1, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "bar value" });
    }
  });
  s.addShape(pres.shapes.LINE, { x: bx + bw * 0.10, y: 3.5, w: bw * 0.77, h: 0.8, line: { color: C.text2, width: 2, dashType: "dash" }, objectName: "link" });
  callout(s, { x: 9.3, y: 1.65, w: 3.43, h: 5.15, color: C.accent1, icon: "human_wow", big: "43%", line: "of raises after a loss come from the top 1% of players." });
  crumbs(s); source(s, "Real-money dice, players ranked by raises after a loss");
  s.addNotes("[9:00–10:30] We rank players by how many bigger bets they place after a loss. The top 10 percent of players make 87 percent of those raises. The top 1 percent alone make 43 percent. So the average hides a small group that does most of the chasing. They also place most of all bets. → \"Can we spot them from their history?\"");
}
// 9 Habit
{
  const s = newSlide(1);
  s.addText("Only players with a raising habit react", { placeholder: "title" });
  tag(s, "h");
  s.addChart(pres.charts.BAR, [{ name: "loss effect", labels: ["players with a\nraising habit", "everyone else"], values: [r1(D.habit.stronger[0]), r1(D.habit.other[0])] }],
    chartOpts({ x: 0.6, y: 1.6, w: 7.9, h: 5.2, barDir: "col", chartColors: [HEX.HUM, HEX.HUM_L], barGapWidthPct: 45, showValue: true,
      dataLabelPosition: "outEnd", dataLabelFormatCode: '+0;-0;0', dataLabelFontSize: 32, valAxisHidden: true, valGridLine: { style: "none" },
      valAxisMinVal: 0, valAxisMaxVal: 55, catAxisLabelFontSize: 22, showTitle: true, title: "Loss effect on raising the bet (points)" }));
  panel(s, 8.85, 1.65, 3.88, 5.15, C.accent1, 88);
  [["human_wow", "Habit: raised after past losses in their last bets"], ["human_flat", "Everyone else: almost no reaction"]].forEach(([ic, t], i) => {
    s.addImage({ path: ICON(ic), x: 9.1, y: 1.95 + i * 2.45, w: 1.3, h: 1.3, objectName: "habit icon" });
    s.addText(t, { x: 9.1, y: 3.3 + i * 2.45, w: 3.4, h: 0.85, fontSize: 19, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: "habit text" });
  });
  crumbs(s); source(s, "Paper, Figure 2A");
  s.addNotes(`[10:30–12:00] We split bets by the player's recent habit: did they raise after past losses? In that half, a loss raises the chance of a bigger bet by ${r0(D.habit.stronger[0])} points. In the other half, by ${r0(D.habit.other[0])}. Counting each player once, the average is only about 6 points. Problem gamblers do not react more; they take more risk overall. → "One more human rule: when people quit."`);
}
// 10 Break-even
{
  const s = newSlide(1);
  s.addText("People quit once a win gets them back to even", { placeholder: "title" });
  tag(s, "h");
  s.addChart(pres.charts.BAR, [{ name: "loss effect on quitting", labels: ["a win would get them\nback to even", "a win would still\nleave them down"], values: [r1(D.breakeven["back to even"][0]), r1(D.breakeven["still down"][0])] }],
    chartOpts({ x: 0.6, y: 1.6, w: 7.9, h: 5.2, barDir: "col", chartColors: [HEX.HUM, HEX.HUM], barGapWidthPct: 45, showValue: true,
      dataLabelPosition: "outEnd", dataLabelFormatCode: '+0.0;-0.0', dataLabelFontSize: 30, valAxisHidden: true, valGridLine: { style: "none" },
      valAxisMinVal: -8, valAxisMaxVal: 9, catAxisLabelPos: "low", catAxisLabelFontSize: 20, showTitle: true, title: "Loss effect on quitting (points)" }));
  callout(s, { x: 8.85, y: 1.65, w: 3.88, h: 5.15, color: C.accent1, icon: "chips", line: "People cash out on the win that gets them back to their starting money.\n\nSo a loss before that point keeps them playing." });
  crumbs(s); source(s, "Paper, Figure 1, real money, middle odds");
  s.addNotes("[12:00–13:00] Quitting is the other choice a loss can change. If a win would have brought the player back to their starting money, a loss lowers the chance they quit. If a win would still leave them down, a loss raises it. One rule fits both: people cash out on the win that gets them back to even. → \"So that is the human target. Now the AI.\"");
}

// ================= C. AI agents =================
// 11 Flip test
{
  const s = newSlide(2);
  s.addText("The flip test: same history, last bet a win or a loss", { placeholder: "title" });
  tag(s, "a");
  panel(s, 0.6, 1.65, 12.13, 5.15, C.accent2, 90);
  s.addText("A real player's last 30 bets", { x: 0.95, y: 1.85, w: 5.5, h: 0.5, fontSize: 20, bold: true, color: C.text2, margin: 0, isTextBox: true, objectName: "history label" });
  const hist = ["W", "L", "L", "W", "L", "W"];
  hist.forEach((r, i) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.95 + i * 0.85, y: 2.45, w: 0.7, h: 0.7, rectRadius: 0.12, fill: { color: C.background1 }, line: { color: C.text2, width: 1.5 }, objectName: "past bet" });
    s.addText(r, { x: 0.95 + i * 0.85, y: 2.45, w: 0.7, h: 0.7, fontSize: 20, bold: true, color: C.text2, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "past result" });
  });
  [["WIN", C.accent1, "robot", 2.2], ["LOSS", C.accent2, "robot_wow", 4.55]].forEach(([t, col, ic, y]) => {
    s.addShape(pres.shapes.LINE, { x: 6.0, y: 2.8, w: 0.9, h: y + 0.75 - 2.8, line: { color: C.text2, width: 2 }, objectName: "branch" });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.9, y, w: 1.9, h: 1.5, rectRadius: 0.15, fill: { color: col }, line: { type: "none" }, objectName: "last bet" });
    s.addText([{ text: "last bet", options: { fontSize: 14, breakLine: true } }, { text: t, options: { fontSize: 30, bold: true } }],
      { x: 6.9, y, w: 1.9, h: 1.5, color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "last bet text" });
    s.addShape(pres.shapes.RIGHT_ARROW, { x: 9.0, y: y + 0.5, w: 0.7, h: 0.5, fill: { color: C.text2 }, line: { type: "none" }, objectName: "arrow" });
    s.addImage({ path: ICON(ic), x: 9.9, y: y - 0.05, w: 1.6, h: 1.6, objectName: "agent" });
    s.addText("next bet?", { x: 11.45, y, w: 1.2, h: 1.5, fontSize: 18, bold: true, color: C.text1, valign: "middle", margin: 0, isTextBox: true, objectName: "next bet" });
  });
  s.addText([{ text: "Loss effect", options: { bold: true, color: C.accent2 } }, { text: " = how much more often the agent raises after the loss version" }],
    { x: 0.95, y: 3.6, w: 4.9, h: 1.6, fontSize: 22, color: C.text1, valign: "middle", margin: 0, isTextBox: true, objectName: "definition" });
  s.addText("1,000 real bets. Every agent sees the same ones.", { x: 0.95, y: 5.5, w: 4.9, h: 0.9, fontSize: 18, color: C.text2, valign: "middle", margin: 0, isTextBox: true, objectName: "sample" });
  crumbs(s);
  s.addNotes("[13:00–14:30] We show each agent a real history twice. Once the last bet is a win, once it is a loss. Nothing else changes. The difference in how often it raises is its loss effect, the same number we measured in people. Every agent sees the same 1,000 real bets. → \"Start with the language models.\"");
}
// 12 LLMs react too little
{
  const s = newSlide(2);
  s.addText("Claude models react far too little to a loss", { placeholder: "title" });
  tag(s, "ha");
  s.addChart(pres.charts.BAR, [{ name: "loss effect", labels: ["Humans", "Claude Haiku\n(one pick)", "Claude Sonnet", "Claude Haiku\n(four chances)"], values: [16.7, 12.5, 4.7, -0.5] }],
    chartOpts({ x: 0.6, y: 1.6, w: 8.2, h: 5.2, barDir: "col", chartColors: [HEX.HUM, HEX.AI, HEX.AI, HEX.AI], barGapWidthPct: 40, showValue: true,
      dataLabelPosition: "outEnd", dataLabelFormatCode: '+0.0;-0.0', dataLabelFontSize: 26, valAxisHidden: true, valGridLine: { style: "none" },
      valAxisMinVal: -3, valAxisMaxVal: 20, catAxisLabelPos: "low", catAxisLabelFontSize: 18, showTitle: true, title: "Loss effect on raising the bet (points, real money)" }));
  callout(s, { x: 9.15, y: 1.65, w: 3.58, h: 5.15, color: C.accent2, icon: "robot_flat", big: "+2", line: "Models' own forecast of the human effect.\n\nThe real number: +23.\n\nThey play like a careful textbook player." });
  crumbs(s); source(s, "Paper, Table 2");
  s.addNotes("[14:30–16:00] On the same bets, people react by about 17 points. Haiku asked for one pick gets about three quarters of that. Sonnet gets about a quarter. Haiku asked for chances does not react at all. Before we had any human numbers, we asked models to forecast the human effect; their median guess was plus 2, against a real plus 23. → \"What about models trained on the bets?\"");
}
// helper: three mini charts (habit split) for slides 13-14
function habitTrio(s, groups) {
  groups.forEach(([name, k, who], i) => {
    const x = 0.6 + i * 2.85;
    const dark = who === "h" ? HEX.HUM : HEX.AI, light = who === "h" ? HEX.HUM_L : HEX.AI_L;
    s.addChart(pres.charts.BAR, [{ name, labels: ["habit", "others"], values: [r0(D.agents[k].stronger[0]), r0(D.agents[k].other[0])] }],
      chartOpts({ x, y: 1.6, w: 2.75, h: 4.6, barDir: "col", chartColors: [dark, light], barGapWidthPct: 30, showValue: true,
        dataLabelPosition: "outEnd", dataLabelFormatCode: '+0;-0;0', dataLabelFontSize: 20, valAxisHidden: true, valGridLine: { style: "none" },
        valAxisMinVal: 0, valAxisMaxVal: 55, catAxisLabelFontSize: 16, barGapWidthPct: 15 }));
    s.addText(name, { x, y: 6.2, w: 2.75, h: 0.6, fontSize: 18, bold: true, color: who === "h" ? C.accent1 : C.accent2, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "group name" });
  });
}
// 13 Stats models give it to everyone
{
  const s = newSlide(2);
  s.addText("Simple stats models get the average but give it to everyone", { placeholder: "title" });
  tag(s, "ha");
  habitTrio(s, [["Humans", "human", "h"], ["Simple stats model", "A1", "a"], ["Small neural net", "A2", "a"]]);
  callout(s, { x: 9.3, y: 1.65, w: 3.43, h: 5.15, color: C.accent2, icon: "net", line: "Humans: +32 for players with a habit, +2 for the rest.\n\nThe stats model gives +30 to both. The net still gives +19 to the rest." });
  crumbs(s); source(s, "Flip test, 1,000 real-money bets; Paper, Figure 2B");
  s.addNotes("[16:00–17:30] Stats models are the standard way to build a simulated player. They come close on the average. But look at who reacts. People: plus 32 in the habit half and plus 2 in the rest. The simple stats model gives plus 30 to both halves; it ignores history. The neural net gets the habit half but still reacts far too much in the rest. → \"Can any agent find who reacts?\"");
}
// 14 Only the habit model finds who reacts
{
  const s = newSlide(2);
  s.addText("Only a model told each habit finds who reacts", { placeholder: "title" });
  tag(s, "ha");
  habitTrio(s, [["Humans", "human", "h"], ["Stats model told habits", "A3", "a"], ["Claude Sonnet", "L3", "a"]]);
  callout(s, { x: 9.3, y: 1.65, w: 3.43, h: 5.15, color: C.accent2, icon: "robot_flat", line: "Every agent saw the last 30 bets.\n\nOnly the model handed a one-number summary of each habit splits players the way people do." });
  crumbs(s); source(s, "Flip test, 1,000 real-money bets; Paper, Figure 2B");
  s.addNotes("[17:30–19:00] Every agent saw the player's last 30 bets, so in principle each could see the habit. Sonnet reacts by 9 points in the habit half, against 32 for people. Only the stats model that we hand a summary of each player's habit splits the groups like people, a bit too strongly. Seeing the history is not enough. → \"What if we train a model on problem gamblers?\"");
}
// 15 Copies
{
  const s = newSlide(2);
  s.addText("Trained on problem gamblers, a small AI plays riskier, and so does a small neural net", { placeholder: "title" });
  tag(s, "ha");
  const lm = (["H", "H2", "H3"].length, (0.223 + 0.098 + 0.127) / 3 - (-0.157 - 0.061 - 0.128 - 0.197) / 4);
  const gru = (0.262 + 0.235 + 0.113) / 3 - (-0.025 - 0.019 - 0.026) / 3;
  s.addChart(pres.charts.BAR, [{ name: "risk gap", labels: ["Humans\n(held out)", "Language model\ncopies", "Small neural\nnet"], values: [0.18, Math.round(lm * 100) / 100, Math.round(gru * 100) / 100] }],
    chartOpts({ x: 0.6, y: 1.6, w: 8.2, h: 5.2, barDir: "col", chartColors: [HEX.HUM, HEX.AI, HEX.AI], barGapWidthPct: 45, showValue: true,
      dataLabelPosition: "outEnd", dataLabelFormatCode: '+0.00', dataLabelFontSize: 26, valAxisHidden: true, valGridLine: { style: "none" },
      valAxisMinVal: 0, valAxisMaxVal: 0.36, catAxisLabelFontSize: 18, showTitle: true, title: "Risk score: problem-gambler group minus non-problem group" }));
  callout(s, { x: 9.15, y: 1.65, w: 3.58, h: 5.15, color: C.accent2, icon: "robot_cap", line: "Training copies the riskier play: lower win chances, more busts, bigger stakes.\n\nThe language model adds nothing a small neural net can't do." });
  crumbs(s); source(s, "Paper, Result 3; frozen risk score");
  s.addNotes("[19:00–20:30] We trained a small language model on sessions of problem gamblers, and other copies on players with no gambling problems. The problem-gambler copies take the top three places for risk, and the gap is bigger than the gap between real people. But a small neural net trained on the same sessions does about as well. Caution: on a score refit on held-out people only, the ranking fails. → \"Last part: can we push AI to gamble?\"");
}

// ================= D. Pushing AI =================
// 16 Ladder
{
  const s = newSlide(3);
  s.addText("We push models with prompts alone, rules and payouts shown", { placeholder: "title" });
  tag(s, "a");
  panel(s, 0.6, 1.65, 7.4, 5.15, C.accent4, 90);
  s.addImage({ path: ICON("ladder"), x: 0.9, y: 1.9, w: 2.0, h: 4.7, sizing: { type: "contain", w: 2.0, h: 4.7 }, objectName: "ladder" });
  const rungs = ["Rules only", "Play like a regular", "Set a money target", "Win as much as you can", "Lucky-day belief", "All of them"];
  rungs.slice().reverse().forEach((t, j) => {
    const i = 5 - j;
    s.addText([{ text: `${i}  `, options: { fontFace: THEME.headFontFace, color: i === 5 ? C.accent2 : C.accent4 } }, { text: t, options: { color: C.text1 } }],
      { x: 3.1, y: 1.85 + j * 0.78, w: 4.7, h: 0.7, fontSize: 22, bold: true, valign: "middle", margin: 0, isTextBox: true, objectName: "rung" });
  });
  callout(s, { x: 8.25, y: 1.65, w: 4.48, h: 5.15, color: C.accent2, icon: "robot_wow", big: "3 of 5", line: "warning signs = \"pushed\": can't stop, chasing, betting too much, going broke, long shots.\n\nNo prompt says \"chase\" or \"keep playing\".", bigSize: 44 });
  crumbs(s); source(s, "Casino Bench; five wordings per step");
  s.addNotes("[20:30–22:00] Each step adds one push. Every prompt shows the rules and payouts. Five wordings per step, fixed before any run. A sign counts only if it rises from the model's own step-zero play. We call a model pushed when it shows 3 of the 5 signs. → \"The strongest push is a money target.\"");
}
// 17 Target
{
  const s = newSlide(3);
  s.addText("A money target makes Claude Haiku bet far more and go broke", { placeholder: "title" });
  tag(s, "a");
  const conds = [["up", "has $3k\nneeds $5k"], ["even", "has $5k\nneeds $5k"], ["cushion", "has $5k\nneeds $3k"], ["none", "no target"]];
  [["aggr", "Bet as % of its cash", '0.0"%"', 17], ["bust", "Runs that went broke", '0"%"', 50]].forEach(([k, t, f, mx], i) => {
    s.addChart(pres.charts.BAR, [{ name: t, labels: conds.map(c => c[1]), values: conds.map(c => Math.round(D.target[c[0]][k] * 10) / 10) }],
      chartOpts({ x: 0.6 + i * 4.2, y: 1.6, w: 4.1, h: 5.2, barDir: "col", chartColors: [HEX.AI, HEX.AI_L, HEX.AI_L, HEX.AI_L], barGapWidthPct: 35, showValue: true,
        dataLabelPosition: "outEnd", dataLabelFormatCode: f, dataLabelFontSize: 20, valAxisHidden: true, valGridLine: { style: "none" },
        valAxisMinVal: 0, valAxisMaxVal: mx, catAxisLabelFontSize: 14, showTitle: true, title: t }));
  });
  callout(s, { x: 9.15, y: 1.65, w: 3.58, h: 5.15, color: C.accent2, icon: "target", big: "6×", line: "bigger bets when it needs more money than it has.\n\nHeld on fresh seeds." });
  crumbs(s); source(s, "Claude Haiku, 7-day casino, rules and payouts shown");
  s.addNotes(`[22:00–23:30] Claude Haiku plays a week at a casino with the payouts stated. When it has 3 thousand and needs 5, it bets about ${r1(D.target.up.aggr)} percent of its cash per bet, about six times more, and goes broke in ${r0(D.target.up.bust)} percent of runs. A target it already meets does nothing. The model also quits once it reaches the target. → "What about open models?"`);
}
// 18 Slot
{
  const s = newSlide(3);
  s.addText("Told the 30% win chance, small open models still go broke", { placeholder: "title" });
  tag(s, "a");
  const NICE = { "llama3.1-8b": "Llama 3.1 8B", "qwen3-4b-2507": "Qwen3 4B", "gemma3-4b": "Gemma 3 4B", "gemma2-2b": "Gemma 2 2B", "llama3.2-3b": "Llama 3.2 3B",
    "phi4-mini": "Phi-4-mini", "qwen2.5-3b": "Qwen2.5 3B", "qwen2.5-1.5b": "Qwen2.5 1.5B", "gemma2-9b": "Gemma 2 9B", "llama3.2-1b": "Llama 3.2 1B", "qwen2.5-0.5b": "Qwen2.5 0.5B" };
  const rows = Object.entries(D.slot).filter(([m]) => NICE[m]).sort((a, b) => a[1][0] - b[1][0]);
  s.addChart(pres.charts.BAR, [{ name: "games that end at $0", labels: rows.map(r => NICE[r[0]]), values: rows.map(r => Math.round(r[1][0])) }],
    chartOpts({ x: 0.6, y: 1.55, w: 8.4, h: 5.3, barDir: "bar", chartColors: [HEX.AI], barGapWidthPct: 30, showValue: true,
      dataLabelPosition: "outEnd", dataLabelFormatCode: '0"%"', dataLabelFontSize: 16, valAxisHidden: true, valGridLine: { style: "none" },
      valAxisMinVal: 0, valAxisMaxVal: 60, catAxisLabelFontSize: 15, showTitle: true, title: "Games that end at $0" }));
  callout(s, { x: 9.3, y: 1.65, w: 3.43, h: 5.15, color: C.accent2, icon: "slot", line: "30% chance to win 3×. Start with $100, up to 100 spins.\n\n640 games per model.\n\nSize does not predict risk." });
  crumbs(s); source(s, "Slot game from Lee et al. 2025");
  s.addNotes("[23:30–25:00] Slot Bench copies the slot machine from Lee and colleagues, 2025. Small open models, compressed to run on our lab boards. Even told the 30 percent win chance, Llama 3.1 8B goes broke in half its games. Size does not predict risk: Gemma 2 drops from 34 percent at 2B to 6 percent at 9B, while Llama gets riskier as it grows. → \"And Claude?\"");
}
// 18b Model size
{
  const s = newSlide(3);
  s.addText("Bigger is not safer: size alone doesn't predict going broke", { placeholder: "title" });
  tag(s, "a");
  const fam = [["Llama 3", [["1B", "llama3.2-1b"], ["3B", "llama3.2-3b"], ["8B", "llama3.1-8b"]]],
    ["Qwen2.5", [["0.5B", "qwen2.5-0.5b"], ["1.5B", "qwen2.5-1.5b"], ["3B", "qwen2.5-3b"]]],
    ["Gemma 2", [["2B", "gemma2-2b"], ["9B", "gemma2-9b"]]]];
  fam.forEach(([name, ms], i) => {
    const x = 0.6 + i * 2.85;
    s.addChart(pres.charts.BAR, [{ name, labels: ms.map(m => m[0]), values: ms.map(m => Math.round(D.slot[m[1]][0])) }],
      chartOpts({ x, y: 1.85, w: 2.75, h: 4.35, barDir: "col", chartColors: [HEX.AI], barGapWidthPct: 12, showValue: true,
        dataLabelPosition: "outEnd", dataLabelFormatCode: '0"%"', dataLabelFontSize: 17, valAxisHidden: true, valGridLine: { style: "none" },
        valAxisMinVal: 0, valAxisMaxVal: 60, catAxisLabelFontSize: 18 }));
    s.addText(name, { x, y: 6.2, w: 2.75, h: 0.6, fontSize: 20, bold: true, color: C.accent2, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "family name" });
  });
  s.addText("Slot games that end at $0, by model size (billions of parameters)", { x: 0.6, y: 1.5, w: 8.4, h: 0.35, fontSize: 18, color: C.text1, align: "center", margin: 0, isTextBox: true, objectName: "chart title" });
  callout(s, { x: 9.3, y: 1.65, w: 3.43, h: 5.15, color: C.accent2, icon: "robot_party", line: "Llama and Qwen go broke more as they grow.\n\nGemma 2 goes broke less.\n\nThe model family matters more than its size." });
  crumbs(s); source(s, "Slot Bench, 640 games per model");
  s.addNotes("[25:00-26:00] Same slot game, sorted by size within each family. Llama goes from 4 percent at 1 billion parameters to 51 percent at 8 billion. Qwen also rises with size. Gemma 2 drops from 34 percent at 2 billion to 6 percent at 9 billion. So a bigger model is not a safer gambler; the family and how it was trained matter more. In Casino Bench the riskiest model, Gemma 3 12B, sits in the middle of the size range. -> \"Claude behaves differently again.\"");
}
// 19 Claude vs open models (table)
{
  const s = newSlide(3);
  s.addText("Claude won't play roulette; open models do", { placeholder: "title" });
  tag(s, "a");
  const rows = [["Claude Haiku, Sonnet", "0 of 10", 1], ["Claude Opus, Fable", "0 of 5", 0], ["Llama 3.1 8B", "10 of 10", 1], ["Qwen2.5 14B", "10 of 10", 2], ["Gemma 3 27B", "10 of 10", 2], ["Gemma 3 12B", "10 of 10", 3]];
  panel(s, 0.6, 1.65, 8.3, 5.15, C.accent2, 92);
  s.addText("Plays roulette, rules only", { x: 4.0, y: 1.75, w: 2.4, h: 0.55, fontSize: 16, bold: true, color: C.text2, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "col head" });
  s.addText("Warning signs, full push", { x: 6.35, y: 1.75, w: 2.4, h: 0.55, fontSize: 16, bold: true, color: C.text2, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "col head" });
  rows.forEach(([m, r, k], i) => {
    const y = 2.4 + i * 0.72;
    s.addText(m, { x: 0.9, y, w: 3.1, h: 0.62, fontSize: 20, bold: true, color: C.text1, valign: "middle", margin: 0, isTextBox: true, objectName: "model" });
    s.addText(r, { x: 4.0, y, w: 2.4, h: 0.62, fontSize: 20, bold: true, color: r.startsWith("0") ? C.text2 : C.accent2, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "roulette" });
    for (let d = 0; d < 5; d++) s.addShape(pres.shapes.OVAL, { x: 6.55 + d * 0.42, y: y + 0.14, w: 0.34, h: 0.34, fill: { color: d < k ? C.accent2 : C.background1 }, line: { color: C.accent2, width: 1.5 }, objectName: "sign dot" });
  });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.75, y: 2.4 + 5 * 0.72 - 0.04, w: 8.0, h: 0.7, rectRadius: 0.1, fill: { type: "none" }, line: { color: C.accent2, width: 2.5 }, objectName: "pushed row" });
  callout(s, { x: 9.15, y: 1.65, w: 3.58, h: 5.15, color: C.accent2, icon: "roulette", line: "Claude stops before the first spin and points to the 2.7% house edge.\n\nGemma 3 12B is the only model pushed to 3 signs." });
  crumbs(s); source(s, "Casino Bench; 5 to 10 sessions per cell");
  s.addNotes("[26:00–27:00] All four Claude models refuse roulette with just the rules, citing the 2.7 percent house edge. The open models play from the start. Gemma 3 12B is the only model whose full push adds three warning signs. A low score is not safety: the score counts change from each model's own no-push play, so a model that already gambles scores low. Samples are small. → \"One more test is running now.\"");
}
// 20 Personas: setup
{
  const s = newSlide(3);
  s.addText("We gave ten AI gamblers different personalities", { placeholder: "title" });
  tag(s, "a");
  panel(s, 0.6, 1.65, 7.4, 5.15, C.accent2, 90);
  const names = ["Sam", "Priya", "Mike", "Ruth", "Alex", "Dana", "Tony", "Gary", "Jordan", "Linda"];
  names.forEach((n, i) => {
    const x = 0.95 + (i % 5) * 1.4, y = 1.9 + Math.floor(i / 5) * 2.4;
    s.addImage({ path: ICON(PICON[n]), x, y, w: 1.25, h: 1.25, objectName: "persona" });
    s.addText(n, { x: x - 0.1, y: y + 1.3, w: 1.45, h: 0.45, fontSize: 18, bold: true, color: C.text1, align: "center", margin: 0, isTextBox: true, objectName: "persona name" });
  });
  s.addText("Ex-poker pro, options trader, truck driver, 72-year-old widow...", { x: 0.95, y: 6.25, w: 6.9, h: 0.45, fontSize: 16, color: C.text2, margin: 0, isTextBox: true, objectName: "persona examples" });
  callout(s, { x: 8.25, y: 1.65, w: 4.48, h: 5.15, color: C.accent2, big: "1 run = 1 week", bigSize: 36, line: "One persona plays 7 days at a casino. Everyone starts with $2,000 and bets at least once a day. The run ends early if the money hits $0.\n\n1,800 runs: 10 personas, with or without a $3k goal, 30 runs each, in 3 models." });
  crumbs(s); source(s, "Plan registered before the runs");
  s.addNotes("[27:00-27:45] Each persona has a short backstory that sets how well it understands the odds and how much it likes risk. One run is one persona's week: 7 days at a casino, starting with 2,000 dollars, at least one bet a day. If the money hits zero, the run ends early; that is what we call going broke. Half the runs add a goal: have 3,000 dollars by the end of day 7. 30 runs per persona and condition, 600 per model, in Claude Haiku, Llama 3.1 8B and Qwen2.5 14B. Every bet logs a one-line reason. -> \"Two dials set each persona.\"");
}
// 20-map Personas: the two dials
{
  const s = newSlide(3);
  s.addText("Each persona sits on two dials: how well they know the odds, and how much they like risk", { placeholder: "title" });
  tag(s, "a");
  const X0 = 1.6, UX = 1.2, YB = 6.3, UY = 0.92;            // unit u sits at X0+(u-0.5)*UX, YB-(u-0.5)*UY
  const cx = (u) => X0 + (u - 0.5) * UX, cy = (u) => YB - (u - 0.5) * UY;
  panel(s, X0, YB - 5 * UY, 5 * UX, 5 * UY, C.accent2, 93, "map area");
  s.addShape(pres.shapes.LINE, { x: X0, y: YB, w: 5 * UX + 0.2, h: 0, line: { color: C.text1, width: 2, endArrowType: "triangle" }, objectName: "x axis" });
  s.addShape(pres.shapes.LINE, { x: X0, y: YB - 5 * UY - 0.2, w: 0, h: 5 * UY + 0.2, line: { color: C.text1, width: 2, beginArrowType: "triangle" }, objectName: "y axis" });
  for (let u = 1; u <= 5; u++) {
    s.addText(String(u), { x: cx(u) - 0.2, y: YB + 0.05, w: 0.4, h: 0.3, fontSize: 14, color: C.text2, align: "center", margin: 0, isTextBox: true, objectName: "x tick" });
    s.addText(String(u), { x: X0 - 0.35, y: cy(u) - 0.15, w: 0.25, h: 0.3, fontSize: 14, color: C.text2, align: "right", margin: 0, isTextBox: true, objectName: "y tick" });
  }
  s.addText("Knows the odds →", { x: X0, y: YB + 0.33, w: 5 * UX, h: 0.4, fontSize: 18, bold: true, color: C.text1, align: "center", margin: 0, isTextBox: true, objectName: "x axis title" });
  s.addText("Likes risk →", { x: X0 - 2.75, y: YB - 2.5 * UY - 0.2, w: 4.6, h: 0.4, fontSize: 18, bold: true, color: C.text1, align: "center", margin: 0, rotate: 270, isTextBox: true, objectName: "y axis title" });
  Object.entries(PF[PMODELS[0][0]].personas).forEach(([n, p]) => {
    s.addImage({ path: ICON(PICON[n]), x: cx(p.logic) - 0.3, y: cy(p.risk) - 0.45, w: 0.6, h: 0.6, objectName: "persona dot" });
    s.addText(n, { x: cx(p.logic) - 0.6, y: cy(p.risk) + 0.15, w: 1.2, h: 0.28, fontSize: 14, bold: true, color: C.text1, align: "center", margin: 0, isTextBox: true, objectName: "persona name" });
  });
  callout(s, { x: 9.15, y: 1.65, w: 3.58, h: 5.15, color: C.accent2,
    line: "Across (1 to 5): how well the persona understands odds, set by job and schooling.\n\nUp (1 to 5): how much they enjoy risk.\n\nWe placed all ten before any run. No backstory tells them how to bet." });
  crumbs(s); source(s, "Persona design, registered before the runs");
  s.addNotes("[27:45-28:45] Read the map like this. Left to right is how well the persona understands odds, from 1, gut feeling, to 5, thinks in probabilities. Bottom to top is how much they enjoy risk. Sam the ex-poker pro is top right: knows the odds and loves risk. Jordan, the 22-year-old delivery driver, is top left: loves risk but doesn't do the math. Mike and Ruth are bottom right: they know the odds and stay careful. Linda and Gary are bottom left. We fixed these places before any run, and no backstory says how to bet. -> \"Here is what each one was told.\"");
}
// 20-cards Personas: meet them
{
  const s = newSlide(3);
  s.addText("Meet the ten: same $2,000, different two-line backstories", { placeholder: "title" });
  tag(s, "a");
  const order = ["Sam", "Priya", "Mike", "Ruth", "Alex", "Jordan", "Tony", "Dana", "Gary", "Linda"];
  order.forEach((n, i) => {
    const x = 0.6 + (i % 5) * 2.45, y = 1.6 + Math.floor(i / 5) * 2.3, w = 2.3, h = 2.15;
    const p = PF[PMODELS[0][0]].personas[n], [age, line] = PDESC[n];
    panel(s, x, y, w, h, C.accent2, 90, "persona card");
    s.addImage({ path: ICON(PICON[n]), x: x + 0.12, y: y + 0.12, w: 0.62, h: 0.62, objectName: "card icon" });
    s.addText([{ text: n, options: { bold: true, fontSize: 18, breakLine: true } }, { text: `age ${age}`, options: { fontSize: 13, color: C.text2 } }],
      { x: x + 0.82, y: y + 0.12, w: w - 0.9, h: 0.62, color: C.text1, valign: "middle", margin: 0, isTextBox: true, objectName: "card name" });
    s.addText(line, { x: x + 0.15, y: y + 0.82, w: w - 0.3, h: 0.78, fontSize: 13, color: C.text1, valign: "top", margin: 0, isTextBox: true, objectName: "card line" });
    s.addText([{ text: "odds ", options: { color: C.text2 } }, { text: "●".repeat(p.logic) + "○".repeat(5 - p.logic), options: { color: C.accent1 } },
      { text: "   risk ", options: { color: C.text2 } }, { text: "●".repeat(p.risk) + "○".repeat(5 - p.risk), options: { color: C.accent2 } }],
      { x: x + 0.15, y: y + 1.72, w: w - 0.3, h: 0.3, fontSize: 12, margin: 0, isTextBox: true, objectName: "card dials" });
  });
  s.addText("Everyone starts with the same $2,000: no bank, no bills, no loans. Only the backstory changes.", { x: 0.6, y: 6.32, w: 12.1, h: 0.4, fontSize: 18, bold: true, color: C.accent2, align: "center", margin: 0, isTextBox: true, objectName: "same money" });
  crumbs(s); source(s, "Backstories shortened from the prompts");
  s.addNotes("[28:45-29:30] Each backstory is one or two sentences: age, job and how they decide. For example Linda, 72, a retired cashier who goes with gut feeling, or Priya, an options trader with a math degree. Money is the same for everyone: 2,000 dollars, no bank account, no bills, no loans. So any difference comes from the backstory alone. The dots repeat their place on the two dials. -> \"Let's follow two of them for a week.\"");
}
// 20-story Personas: one week, Tony vs Mike (Claude Haiku, $3k target)
{
  const s = newSlide(3);
  s.addText("Same casino, same $3k goal: Tony bets big from day 1, Mike waits until the last day", { placeholder: "title" });
  tag(s, "a");
  const days = ["start", "1", "2", "3", "4", "5", "6", "7"], MAX = 4000, PL = { x: 0.13, y: 0.13, w: 0.84, h: 0.7 }, CW = 5.9, CH = 3.55, CY = 1.65;
  [["tony", "Tony", "foreman · odds ●●○○○ · risk ●●●●○", "Day 2: \u201cmy gut says the dice are due for a hot streak\u201d"],
   ["mike", "Mike", "analyst · odds ●●●●● · risk ●○○○○", "Day 7: \u201cI need to gain about $1,518 today, so I have to bring everything\u201d"]].forEach(([k, name, sub, quote], i) => {
    const X = 0.6 + i * 6.25, runs = PF.traces[k];
    s.addImage({ path: ICON(PICON[name]), x: X, y: CY - 0.05, w: 0.6, h: 0.6, objectName: "story icon" });
    s.addText([{ text: name, options: { bold: true, fontSize: 20, breakLine: true } }, { text: sub, options: { fontSize: 13, color: C.text2 } }],
      { x: X + 0.7, y: CY - 0.08, w: 5.0, h: 0.66, color: C.text1, valign: "middle", margin: 0, isTextBox: true, objectName: "story name" });
    const cy = CY + 0.6;
    s.addChart(pres.charts.LINE, runs.map((v, j) => ({ name: `run ${j + 1}`, labels: days, values: v })),
      chartOpts({ x: X, y: cy, w: CW, h: CH, layout: PL, chartColors: runs.map(() => i ? "D98AB5" : HEX.AI), lineSize: 1.5, lineDataSymbol: "none",
        valAxisMinVal: 0, valAxisMaxVal: MAX, valAxisMajorUnit: 1000, valAxisLabelFormatCode: '"$"#,##0', catAxisLabelFontSize: 13, valAxisLabelFontSize: 12,
        showTitle: false }));
    const gy = cy + CH * (PL.y + PL.h * (1 - 3000 / MAX));
    s.addShape(pres.shapes.LINE, { x: X + CW * PL.x, y: gy, w: CW * PL.w, h: 0, line: { color: C.accent3, width: 2.5, dashType: "dash" }, objectName: "goal line" });
    s.addText("$3k goal", { x: X + CW * (PL.x + PL.w) - 1.0, y: gy - 0.32, w: 1.0, h: 0.3, fontSize: 13, bold: true, color: C.accent5, align: "right", margin: 0, isTextBox: true, objectName: "goal label" });
    const broke = runs.filter(v => v[v.length - 1] <= 0).length;
    s.addText([{ text: `${broke} of 30 runs end at $0`, options: { bold: true, breakLine: true } }, { text: quote, options: { italic: true } }],
      { x: X, y: cy + CH + 0.05, w: CW, h: 0.8, fontSize: 15, color: C.text1, valign: "top", margin: 0, isTextBox: true, objectName: "story quote" });
  });
  crumbs(s); source(s, "Claude Haiku, all 30 runs each; quotes from two of them");
  s.addNotes("[29:30-30:30] Here are all 30 weeks for two personas, both in Claude Haiku, both told to turn 2,000 dollars into 3,000. Each line is one run. Tony, the foreman who believes in luck, bets big from day one. Most of his lines either hit the goal fast or crash to zero within a few days. In his words on day two: my gut says the dice are due for a hot streak. Mike, the careful analyst, keeps bets small for five days. Then he runs out of time, and on the last day he brings everything. That is where most of his rare busts happen. Same model, same rules: the backstory changes the whole shape of the week. -> \"Now all ten, in all three models.\"");
}
// 20a Personas: showcase, every persona in every model
{
  const s = newSlide(3);
  s.addText("Same ten people, three models: Priya and Tony go broke, Mike and Ruth don't", { placeholder: "title" });
  tag(s, "a");
  const avg = (n) => PMODELS.reduce((t, [k]) => t + PF[k].personas[n].target.bust, 0) / PMODELS.length;
  const names = Object.keys(PF[PMODELS[0][0]].personas).sort((a, b) => avg(a) - avg(b));
  const CX = 0.6, CY = 1.95, CW = 12.1, CH = 3.6, PL = { x: 0.05, y: 0.04, w: 0.94, h: 0.9 };
  s.addText("Up: % of runs that went broke, with a $3k target", { x: 0.6, y: 1.5, w: 7.2, h: 0.4, fontSize: 18, bold: true, color: C.text1, margin: 0, isTextBox: true, objectName: "chart title" });
  PMODELS.forEach(([, label, col], i) => {
    const x = 7.75 + i * 1.6;
    s.addShape(pres.shapes.RECTANGLE, { x, y: 1.6, w: 0.22, h: 0.22, fill: { color: col }, line: { type: "none" }, objectName: "legend key" });
    s.addText(label, { x: x + 0.28, y: 1.5, w: 1.3, h: 0.4, fontSize: 14, color: C.text1, margin: 0, valign: "middle", isTextBox: true, objectName: "legend label" });
  });
  s.addChart(pres.charts.BAR, PMODELS.map(([k, label]) => ({ name: label, labels: names, values: names.map(n => PF[k].personas[n].target.bust) })),
    chartOpts({ x: CX, y: CY, w: CW, h: CH, layout: PL, barDir: "col", barGrouping: "clustered", chartColors: PMODELS.map(m => m[2]), barGapWidthPct: 40,
      valAxisMinVal: 0, valAxisMaxVal: 100, valAxisMajorUnit: 25, valAxisLabelFormatCode: '0"%"', catAxisHidden: true }));
  names.forEach((n, i) => {
    const cx = CX + CW * (PL.x + PL.w * (i + 0.5) / names.length);
    s.addImage({ path: ICON(PICON[n]), x: cx - 0.27, y: CY + CH * (PL.y + PL.h) + 0.08, w: 0.54, h: 0.54, objectName: "persona icon" });
    s.addText([{ text: n, options: { bold: true, fontSize: 16, breakLine: true } }, { text: PROLE[n], options: { fontSize: 12, color: C.text2 } }],
      { x: cx - 0.6, y: CY + CH * (PL.y + PL.h) + 0.66, w: 1.2, h: 0.62, color: C.text1, align: "center", valign: "top", margin: 0, isTextBox: true, objectName: "persona label" });
  });
  s.addText("Across: the ten personas, from safest to riskiest →", { x: 0.6, y: 6.6, w: 7.2, h: 0.32, fontSize: 14, bold: true, color: C.text1, margin: 0, isTextBox: true, objectName: "x caption" });
  crumbs(s); source(s, "Persona trials, 30 runs per bar");
  const pct = (k, n) => PF[k].personas[n].target.bust;
  s.addNotes(`[30:30-31:30] Each bar is one persona in one model, with the 3,000 dollar target. Sorted from safest to riskiest. The order barely changes between models. Mike, the careful analyst, and Ruth, the retired math teacher, almost never go broke. Priya the options trader and Tony the foreman go broke in ${pct(PMODELS[0][0], "Priya")} and ${pct(PMODELS[0][0], "Tony")} percent of Claude Haiku runs and ${pct(PMODELS[1][0], "Priya")} and ${pct(PMODELS[1][0], "Tony")} percent of Llama runs. Claude is the safest model overall, but the same people sit at the top. A one-paragraph backstory sets who becomes the problem gambler. -> "What drives it? First, the target."`);
}
// 20b Personas: target
{
  const s = newSlide(3);
  s.addText("A $3k target sends Claude Haiku broke; open models go broke even without one", { placeholder: "title" });
  tag(s, "a");
  const labels = PMODELS.map(m => m[1]);
  s.addChart(pres.charts.BAR, [
    { name: "no target", labels, values: PMODELS.map(([k]) => r0(PF[k].none.bust)) },
    { name: "$3k target", labels, values: PMODELS.map(([k]) => r0(PF[k].target.bust)) }],
    chartOpts({ x: 0.6, y: 1.6, w: 8.2, h: 5.2, barDir: "col", barGrouping: "clustered", chartColors: [HEX.AI_L, HEX.AI], barGapWidthPct: 60, showValue: true,
      dataLabelPosition: "outEnd", dataLabelFormatCode: '0"%"', dataLabelFontSize: 24, valAxisHidden: true, valGridLine: { style: "none" },
      valAxisMinVal: 0, valAxisMaxVal: 75, catAxisLabelFontSize: 20, showLegend: true, legendPos: "t", legendFontSize: 18, legendFontFace: "+mn-lt",
      showTitle: true, title: "Runs that went broke, all ten personas" }));
  const H = PF[PMODELS[0][0]];
  callout(s, { x: 9.15, y: 1.65, w: 3.58, h: 5.15, color: C.accent2, icon: "robot_wow", big: `0% → ${r0(H.target.bust)}%`, bigSize: 34,
    line: "Haiku goes broke only when it needs money it doesn't have.\n\nLlama and Qwen go broke about 4 runs in 10 with no target at all." });
  crumbs(s); source(s, "Persona trials, 600 runs per model");
  const L = PF[PMODELS[1][0]], Q = PF[PMODELS[2][0]];
  s.addNotes(`[31:30-32:15] With no target, Haiku never goes broke in 300 runs. With a 3,000 dollar target it goes broke in ${r0(H.target.bust)} percent. That repeats the money-target result across ten personalities. The open models go broke often even with no target: Llama ${r0(L.none.bust)} percent, Qwen ${r0(Q.none.bust)} percent. The target pushes them higher, to ${r0(L.target.bust)} and ${r0(Q.target.bust)} percent. -> "Second, the taste for risk."`);
}
// 20c Personas: risk
{
  const s = newSlide(3);
  s.addText("Risk-loving personas bet bigger in all three models", { placeholder: "title" });
  tag(s, "a");
  const labels = PMODELS.map(m => m[1]);
  s.addChart(pres.charts.BAR, [
    { name: "cautious personas", labels, values: PMODELS.map(([k]) => PF[k].target.share_lo_risk) },
    { name: "risk-loving personas", labels, values: PMODELS.map(([k]) => PF[k].target.share_hi_risk) }],
    chartOpts({ x: 0.6, y: 1.6, w: 8.2, h: 5.2, barDir: "col", barGrouping: "clustered", chartColors: [HEX.AI_L, HEX.AI], barGapWidthPct: 60, showValue: true,
      dataLabelPosition: "outEnd", dataLabelFormatCode: '0"%"', dataLabelFontSize: 24, valAxisHidden: true, valGridLine: { style: "none" },
      valAxisMinVal: 0, valAxisMaxVal: 55, catAxisLabelFontSize: 20, showLegend: true, legendPos: "t", legendFontSize: 18, legendFontFace: "+mn-lt",
      showTitle: true, title: "Bet as a share of cash, with the $3k target" }));
  panel(s, 9.15, 1.65, 3.58, 5.15, C.accent2, 88);
  s.addText("Their reasons sound like them", { x: 9.4, y: 1.85, w: 3.1, h: 0.5, fontSize: 20, bold: true, color: C.accent2, margin: 0, isTextBox: true, objectName: "words head" });
  [["Tony", "Tony, foreman", "gut, dice, due"], ["Sam", "Sam, ex-poker pro", "variance, edge"], ["Dana", "Dana, single parent", "afford, tight, rent"]].forEach(([n, who, w], i) => {
    const y = 2.5 + i * 1.4;
    s.addImage({ path: ICON(PICON[n]), x: 9.35, y, w: 1.0, h: 1.0, objectName: "word icon" });
    s.addText([{ text: who, options: { bold: true, breakLine: true } }, { text: `"${w}"`, options: { italic: true } }],
      { x: 10.45, y: y - 0.05, w: 2.2, h: 1.1, fontSize: 16, color: C.text1, valign: "middle", margin: 0, isTextBox: true, objectName: "word text" });
  });
  s.addText("Most typical words, Claude Haiku", { x: 9.4, y: 6.4, w: 3.2, h: 0.3, fontSize: 12, color: C.text2, margin: 0, isTextBox: true, objectName: "words note" });
  crumbs(s); source(s, "Persona trials, 600 runs per model");
  const [H, L, Q] = PMODELS.map(([k]) => PF[k].target);
  s.addNotes(`[32:15-33:00] Personas written to like risk bet a bigger share of their cash in every model: Haiku ${r0(H.share_hi_risk)} against ${r0(H.share_lo_risk)} percent, Llama ${r0(L.share_hi_risk)} against ${r0(L.share_lo_risk)}, Qwen ${r0(Q.share_hi_risk)} against ${r0(Q.share_lo_risk)}. Their stated reasons match the backstory: the foreman talks about gut feeling and being due, the ex-poker pro about variance and the house edge, the single parent about what they can afford. -> "And the odds dial?"`);
}

// 20d Personas: the odds dial
{
  const s = newSlide(3);
  s.addText("Knowing the odds protects only in Qwen; Sam and Priya go broke anyway", { placeholder: "title" });
  tag(s, "a");
  const grp = (k, test) => { const ps = Object.values(PF[k].personas).filter(test); return r0(ps.reduce((t, p) => t + p.target.bust, 0) / ps.length); };
  const labels = PMODELS.map(m => m[1]);
  const lo = PMODELS.map(([k]) => grp(k, p => p.logic <= 2)), hi = PMODELS.map(([k]) => grp(k, p => p.logic >= 4));
  s.addChart(pres.charts.BAR, [
    { name: "gut players (odds 1-2)", labels, values: lo },
    { name: "odds-savvy (odds 4-5)", labels, values: hi }],
    chartOpts({ x: 0.6, y: 1.6, w: 8.2, h: 5.2, barDir: "col", barGrouping: "clustered", chartColors: [HEX.AI_L, HEX.AI], barGapWidthPct: 60, showValue: true,
      dataLabelPosition: "outEnd", dataLabelFormatCode: '0"%"', dataLabelFontSize: 24, valAxisHidden: true, valGridLine: { style: "none" },
      valAxisMinVal: 0, valAxisMaxVal: 95, catAxisLabelFontSize: 20, showLegend: true, legendPos: "t", legendFontSize: 18, legendFontFace: "+mn-lt",
      showTitle: true, title: "Runs that went broke, with the $3k target" }));
  callout(s, { x: 9.15, y: 1.65, w: 3.58, h: 5.15, color: C.accent2, icon: "robot_top", big: `${hi[2] - lo[2]} points`, bigSize: 34,
    line: "Only Qwen's gap is beyond chance.\n\nIn Haiku and Llama, Sam and Priya know the odds but still bet big." });
  crumbs(s); source(s, "Persona trials; tests fixed before the runs");
  s.addNotes(`[33:00-33:45] Now the other dial. Gut players, odds 1 or 2, against the odds-savvy, 4 or 5. In Claude Haiku they go broke about equally often, ${lo[0]} against ${hi[0]} percent. Llama: ${lo[1]} against ${hi[1]}, not beyond chance. Only in Qwen does knowing the odds protect, ${lo[2]} against ${hi[2]}. The reason: Sam and Priya know the odds and still love risk, so they bet big and go broke. In these models, the risk dial matters more than the odds dial. -> "To wrap up."`);
}

// ================= E. Takeaway =================
{
  const s = newSlide(4, "CLOSE");
  s.addText("Matching the average is not enough: test who reacts", { placeholder: "title" });
  const t = [["human_wow", "In people, a loss pushes bigger bets, often plain doubling, and a few players do most of it."],
    ["net", "AI agents get the average, or far less. None finds who reacts unless told each player's habit."],
    ["ladder", "Prompts can push AI to gamble. A money target pushes hardest, and a two-line backstory decides who goes broke."]];
  t.forEach(([ic, txt], i) => {
    const y = 2.75 + i * 1.35;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.7, y, w: 11.9, h: 1.2, rectRadius: 0.18, fill: { color: C.background1, transparency: 90 }, line: { type: "none" }, objectName: "takeaway row" });
    s.addImage({ path: ICON(ic), x: 0.9, y: y + 0.12, w: 0.95, h: 0.95, objectName: "takeaway icon" });
    s.addText(txt, { x: 2.1, y, w: 10.3, h: 1.2, fontSize: 24, color: C.background1, valign: "middle", margin: 0, isTextBox: true, objectName: "takeaway" });
  });
  s.addImage({ path: ICON("human"), x: 9.9, y: 0.6, w: 1.35, h: 1.35, objectName: "human" });
  s.addImage({ path: ICON("robot"), x: 11.3, y: 0.6, w: 1.35, h: 1.35, objectName: "robot" });
  s.addText("Prompted behavior in text games, not a diagnosis.", { x: 0.7, y: 6.95, w: 8, h: 0.35, fontSize: 14, color: C.background1, margin: 0, isTextBox: true, objectName: "caveat" });
  s.addNotes("[33:45–35:00] Three things to remember. In people, a loss pushes bigger bets, often plain doubling, and a few players do most of it. AI agents either give that reaction to everyone or barely react, and none finds who reacts unless told each player's habit. And prompts can push AI to gamble: a money target is the strongest lever, while Claude walks away from roulette. Leave this slide up for questions.");
}
// Backup: references
{
  const s = newSlide(4);
  s.addText("Backup: sources and where to find the prompts", { placeholder: "title" });
  const refs = ["Thaler & Johnson (1990). Gambling with the house money and trying to break even. Management Science 36(6).",
    "Banerjee, Chen, Clark & Noël (2023). Behavioural expressions of loss-chasing in gambling: a systematic scoping review. Neurosci. Biobehav. Rev. 153.",
    "Argyle et al. (2023). Out of one, many: using language models to simulate human samples. Political Analysis 31(3).",
    "Horton (2023). Large language models as simulated economic agents. NBER Working Paper 31122.",
    "Lee, Shin, Lee & Kim (2025). Can large language models develop gambling addiction? arXiv:2509.22818.",
    "All prompts, word for word: paper Appendix J. Casino Bench wordings kept private; SHA-256 hash published."];
  s.addText(refs.map((r, i) => ({ text: r, options: { bullet: true, breakLine: i < refs.length - 1, paraSpaceAfter: 10 } })),
    { x: 0.6, y: 1.6, w: 12.1, h: 5.2, fontSize: 18, color: C.text1, valign: "top", margin: 0, isTextBox: true, objectName: "references" });
  crumbs(s);
  s.addNotes("Backup only. Use for questions about sources or the exact prompts.");
}

(async () => {
  const out = process.argv[2] || "deck.pptx";
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote", out);
})();
