// Hand-drawn flat icon set for the deck: round, friendly shapes in the deck palette. Writes icons/*.png.
const fs = require("fs");
const sharp = require("sharp");
const P = { HUM: "#2563A8", HUM_L: "#DCE7F5", AI: "#C0267E", AI_L: "#F7DDEB", INK: "#16201C", FELT: "#0F3A2E",
  FELT_L: "#DCEBE4", GOLD: "#E8A317", GOLD_L: "#FBEFD3", W: "#FFFFFF", BLUSH: "#F4A3B5" };

const mouth = {
  smile: (x, y) => `<path d="M${x - 14} ${y} Q${x} ${y + 14} ${x + 14} ${y}" stroke="${P.INK}" stroke-width="5" fill="none" stroke-linecap="round"/>`,
  frown: (x, y) => `<path d="M${x - 13} ${y + 9} Q${x} ${y - 4} ${x + 13} ${y + 9}" stroke="${P.INK}" stroke-width="5" fill="none" stroke-linecap="round"/>`,
  wow: (x, y) => `<ellipse cx="${x}" cy="${y + 5}" rx="7" ry="9" fill="${P.INK}"/>`,
  flat: (x, y) => `<path d="M${x - 11} ${y + 4} L${x + 11} ${y + 4}" stroke="${P.INK}" stroke-width="5" stroke-linecap="round"/>`,
};

function human(mood = "smile", body = P.HUM) {
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <path d="M38 196 C38 140 66 124 100 124 C134 124 162 140 162 196 Z" fill="${body}"/>
  <circle cx="100" cy="72" r="48" fill="${P.HUM_L}"/>
  <path d="M54 66 C54 30 80 22 100 22 C126 22 148 34 147 64 C134 52 116 46 100 46 C82 46 66 54 54 66 Z" fill="${body}"/>
  <circle cx="83" cy="76" r="6.5" fill="${P.INK}"/><circle cx="117" cy="76" r="6.5" fill="${P.INK}"/>
  <circle cx="72" cy="92" r="7" fill="${P.BLUSH}" opacity="0.8"/><circle cx="128" cy="92" r="7" fill="${P.BLUSH}" opacity="0.8"/>
  ${mouth[mood](100, 94)}
</svg>`;
}

function robot(mood = "smile", hat = "") {
  const hats = {
    top: `<rect x="70" y="2" width="60" height="30" rx="5" fill="${P.INK}"/><rect x="56" y="28" width="88" height="9" rx="4" fill="${P.INK}"/>`,
    party: `<path d="M100 0 L124 40 L76 40 Z" fill="${P.GOLD}"/><circle cx="100" cy="2" r="7" fill="${P.HUM}"/>`,
    cap: `<path d="M58 44 C58 18 142 18 142 44 Z" fill="${P.HUM}"/><rect x="120" y="38" width="44" height="9" rx="4" fill="${P.HUM}"/>`,
  };
  const ant = hat ? "" : `<line x1="100" y1="16" x2="100" y2="38" stroke="${P.AI}" stroke-width="7" stroke-linecap="round"/><circle cx="100" cy="14" r="10" fill="${P.GOLD}"/>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  ${ant}
  <rect x="44" y="150" width="112" height="50" rx="22" fill="${P.AI}"/>
  <rect x="86" y="128" width="28" height="26" fill="${P.AI}"/>
  <rect x="44" y="38" width="112" height="96" rx="30" fill="${P.AI}"/>
  <rect x="34" y="72" width="16" height="30" rx="8" fill="${P.AI}"/><rect x="150" y="72" width="16" height="30" rx="8" fill="${P.AI}"/>
  <rect x="60" y="56" width="80" height="62" rx="20" fill="${P.AI_L}"/>
  <circle cx="83" cy="82" r="7.5" fill="${P.INK}"/><circle cx="117" cy="82" r="7.5" fill="${P.INK}"/>
  ${mouth[mood](100, 96)}
  ${hat ? hats[hat] : ""}
</svg>`;
}

const pip = (x, y) => `<circle cx="${x}" cy="${y}" r="7" fill="${P.INK}"/>`;
const dice = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <g transform="rotate(-12 70 110)"><rect x="18" y="58" width="104" height="104" rx="22" fill="${P.W}" stroke="${P.INK}" stroke-width="7"/>
  ${pip(46, 86)}${pip(94, 86)}${pip(70, 110)}${pip(46, 134)}${pip(94, 134)}</g>
  <g transform="rotate(14 140 80)"><rect x="96" y="28" width="88" height="88" rx="20" fill="${P.HUM}" />
  <circle cx="120" cy="52" r="7" fill="${P.W}"/><circle cx="160" cy="92" r="7" fill="${P.W}"/><circle cx="140" cy="72" r="7" fill="${P.W}"/></g>
</svg>`;

function roulette() {
  let segs = "";
  const n = 16, cx = 100, cy = 100, r = 86;
  for (let i = 0; i < n; i++) {
    const a0 = (i / n) * 2 * Math.PI, a1 = ((i + 1) / n) * 2 * Math.PI;
    const x0 = cx + r * Math.cos(a0), y0 = cy + r * Math.sin(a0), x1 = cx + r * Math.cos(a1), y1 = cy + r * Math.sin(a1);
    segs += `<path d="M${cx} ${cy} L${x0.toFixed(1)} ${y0.toFixed(1)} A${r} ${r} 0 0 1 ${x1.toFixed(1)} ${y1.toFixed(1)} Z" fill="${i % 2 ? P.INK : P.AI}"/>`;
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <circle cx="100" cy="100" r="98" fill="${P.GOLD}"/>${segs}
  <circle cx="100" cy="100" r="50" fill="${P.FELT}"/><circle cx="100" cy="100" r="16" fill="${P.GOLD}"/>
  <circle cx="100" cy="30" r="9" fill="${P.W}"/>
</svg>`;
}

const slot = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <rect x="166" y="60" width="10" height="66" rx="5" fill="${P.INK}"/><circle cx="171" cy="54" r="13" fill="${P.AI}"/>
  <rect x="14" y="30" width="150" height="160" rx="26" fill="${P.GOLD}"/>
  <rect x="30" y="66" width="118" height="62" rx="12" fill="${P.W}"/>
  <text x="49" y="114" font-family="Arial Rounded MT Bold, Arial" font-size="44" font-weight="bold" fill="${P.AI}" text-anchor="middle">7</text>
  <text x="89" y="114" font-family="Arial Rounded MT Bold, Arial" font-size="44" font-weight="bold" fill="${P.AI}" text-anchor="middle">7</text>
  <text x="129" y="114" font-family="Arial Rounded MT Bold, Arial" font-size="44" font-weight="bold" fill="${P.HUM}" text-anchor="middle">7</text>
  <rect x="44" y="146" width="90" height="16" rx="8" fill="${P.INK}"/>
  <rect x="40" y="10" width="98" height="28" rx="12" fill="${P.AI}"/>
</svg>`;

function chips(arrow = false) {
  let s = "";
  for (let i = 0; i < 4; i++) {
    const y = 160 - i * 24;
    s += `<ellipse cx="80" cy="${y + 8}" rx="56" ry="20" fill="#B97F0C"/><ellipse cx="80" cy="${y}" rx="56" ry="20" fill="${P.GOLD}"/>
    <ellipse cx="80" cy="${y}" rx="34" ry="11" fill="none" stroke="${P.W}" stroke-width="5" stroke-dasharray="10 8"/>`;
  }
  const a = arrow ? `<path d="M160 150 L160 60" stroke="${P.FELT}" stroke-width="16" stroke-linecap="round"/><path d="M134 82 L160 50 L186 82" stroke="${P.FELT}" stroke-width="16" fill="none" stroke-linecap="round" stroke-linejoin="round"/>` : "";
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">${s}${a}</svg>`;
}

const ladder = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <rect x="50" y="6" width="16" height="190" rx="8" fill="${P.FELT}"/><rect x="134" y="6" width="16" height="190" rx="8" fill="${P.FELT}"/>
  ${[0, 1, 2, 3, 4, 5].map(i => `<rect x="58" y="${170 - i * 31}" width="84" height="12" rx="6" fill="${i === 5 ? P.AI : P.FELT}"/>`).join("")}
</svg>`;

const target = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <circle cx="100" cy="104" r="88" fill="${P.AI}"/><circle cx="100" cy="104" r="64" fill="${P.W}"/>
  <circle cx="100" cy="104" r="40" fill="${P.AI}"/><circle cx="100" cy="104" r="18" fill="${P.W}"/>
  <text x="100" y="116" font-family="Arial Rounded MT Bold, Arial" font-size="32" font-weight="bold" fill="${P.AI}" text-anchor="middle">$</text>
</svg>`;

const shield = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <path d="M100 8 L176 36 C176 110 150 162 100 192 C50 162 24 110 24 36 Z" fill="${P.FELT}"/>
  <path d="M64 102 L90 128 L140 74" stroke="${P.W}" stroke-width="18" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
</svg>`;

const net = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  ${[[40, 50], [40, 100], [40, 150]].flatMap(a => [[100, 70], [100, 130]].map(b => `<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" stroke="${P.INK}" stroke-width="5"/>`)).join("")}
  ${[[100, 70], [100, 130]].map(b => `<line x1="${b[0]}" y1="${b[1]}" x2="160" y2="100" stroke="${P.INK}" stroke-width="5"/>`).join("")}
  ${[[40, 50], [40, 100], [40, 150], [100, 70], [100, 130]].map(c => `<circle cx="${c[0]}" cy="${c[1]}" r="18" fill="${P.AI}"/>`).join("")}
  <circle cx="160" cy="100" r="22" fill="${P.GOLD}"/>
</svg>`;

const question = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <path d="M30 20 H170 A24 24 0 0 1 194 44 V126 A24 24 0 0 1 170 150 H86 L46 186 L54 150 H30 A24 24 0 0 1 6 126 V44 A24 24 0 0 1 30 20 Z" fill="${P.GOLD}"/>
  <text x="100" y="122" font-family="Arial Rounded MT Bold, Arial" font-size="96" font-weight="bold" fill="${P.W}" text-anchor="middle">?</text>
</svg>`;

const coinbroke = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <circle cx="100" cy="100" r="84" fill="${P.GOLD_L}" stroke="${P.GOLD}" stroke-width="12"/>
  <text x="100" y="128" font-family="Arial Rounded MT Bold, Arial" font-size="78" font-weight="bold" fill="${P.INK}" text-anchor="middle">$0</text>
</svg>`;

const icons = {
  human: human("smile"), human_sad: human("frown"), human_wow: human("wow"), human_flat: human("flat"),
  robot: robot("smile"), robot_flat: robot("flat"), robot_wow: robot("wow"),
  robot_top: robot("smile", "top"), robot_party: robot("wow", "party"), robot_cap: robot("flat", "cap"),
  dice, roulette: roulette(), slot, chips: chips(false), chips_up: chips(true), ladder, target, shield, net, question, coinbroke,
};
fs.mkdirSync("icons", { recursive: true });
(async () => {
  for (const [k, svg] of Object.entries(icons)) await sharp(Buffer.from(svg)).resize(600, 600).png().toFile(`icons/${k}.png`);
  // contact sheet for a visual check
  const names = Object.keys(icons), cols = 7, cell = 220;
  const comp = names.map((k, i) => ({ input: `icons/${k}.png`, left: (i % cols) * cell + 10, top: Math.floor(i / cols) * cell + 10 }));
  const resized = await Promise.all(comp.map(async c => ({ ...c, input: await sharp(c.input).resize(200, 200).toBuffer() })));
  await sharp({ create: { width: cols * cell, height: Math.ceil(names.length / cols) * cell, channels: 3, background: "#FFFFFF" } })
    .composite(resized).png().toFile("icons_sheet.png");
  console.log("ok", names.length);
})();
