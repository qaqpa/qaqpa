// Фоны катсцен (оригинальный векторный арт, 1920×1080).
import type { BgId } from '../content/types';

const horn = (stroke: string, w = 4) =>
  `<path d="M0,8 C0,-4 -6,-12 -13,-10 C-19,-8 -19,0 -13,1 C-9,2 -8,-3 -11,-4 M0,8 C0,-4 6,-12 13,-10 C19,-8 19,0 13,1 C9,2 8,-3 11,-4" fill="none" stroke="${stroke}" stroke-width="${w}" stroke-linecap="round"/>`;

// Псевдослучайность с зерном — фон одинаковый при каждом показе
function rng(seed: number) {
  return () => {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  };
}

function carpet(x: number, y: number, w: number, h: number) {
  let motifs = '';
  for (let iy = 0; iy < 3; iy++)
    for (let ix = 0; ix < 3; ix++)
      motifs += `<g transform="translate(${x + w * (0.2 + ix * 0.3)} ${y + h * (0.22 + iy * 0.28)}) scale(2.2)">${horn('#f2c14e', 3)}</g>`;
  return `
    <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="10" fill="#8e1b25" stroke="#3a0a0e" stroke-width="6"/>
    <rect x="${x + 16}" y="${y + 16}" width="${w - 32}" height="${h - 32}" rx="6" fill="none" stroke="#e8b84a" stroke-width="6"/>
    <rect x="${x + 30}" y="${y + 30}" width="${w - 60}" height="${h - 60}" fill="#6a1220"/>
    ${motifs}`;
}

function yurt() {
  const cx = 960, cy = 70, R = 170;
  let poles = '';
  for (let i = 0; i <= 30; i++) {
    const a = Math.PI * (0.03 + (0.94 * i) / 30);
    const sx = cx - Math.cos(a) * R, sy = cy + Math.sin(a) * R * 0.55;
    const ex = cx - Math.cos(a) * 1500, ey = 470 + Math.sin(a) * 40;
    poles += `<path d="M${sx},${sy} L${ex},${ey}" stroke="#2a140a" stroke-width="16"/><path d="M${sx},${sy} L${ex},${ey}" stroke="#b07a40" stroke-width="9"/>`;
  }
  let bars = '';
  for (let k = -1; k <= 1; k++) {
    bars += `<path d="M${cx + k * 55},${cy - 190} Q${cx + k * 70},${cy} ${cx + k * 55},${cy + 190}" fill="none" stroke="#6a3c1c" stroke-width="18"/>`;
    bars += `<path d="M${cx - 190},${cy + k * 55} Q${cx},${cy + k * 70} ${cx + 190},${cy + k * 55}" fill="none" stroke="#6a3c1c" stroke-width="18"/>`;
  }
  let floorMotifs = '';
  for (let i = 0; i < 9; i++) floorMotifs += `<g transform="translate(${130 + i * 210} 965) scale(3)">${horn('#e8b84a', 3)}</g>`;
  return `
<svg viewBox="0 0 1920 1080" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="y-wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a1a10"/><stop offset="1" stop-color="#140806"/></linearGradient>
    <radialGradient id="y-fire" cx=".5" cy=".95" r=".7"><stop offset="0" stop-color="#ffb060" stop-opacity=".75"/><stop offset=".5" stop-color="#ff7a30" stop-opacity=".25"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>
    <radialGradient id="y-sky" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#e8f6ff"/><stop offset="1" stop-color="#7ab8ff"/></radialGradient>
    <linearGradient id="y-ray" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d8eeff" stop-opacity=".45"/><stop offset="1" stop-color="#d8eeff" stop-opacity="0"/></linearGradient>
    <radialGradient id="y-vig" cx=".5" cy=".5" r=".75"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".8"/></radialGradient>
    <pattern id="y-kerege" width="70" height="70" patternUnits="userSpaceOnUse"><path d="M0,0 L70,70 M70,0 L0,70" stroke="#2a140a" stroke-width="10"/><path d="M0,0 L70,70 M70,0 L0,70" stroke="#9a6434" stroke-width="5"/><circle cx="35" cy="35" r="4" fill="#d8a060"/></pattern>
    <clipPath id="y-ring"><circle cx="${cx}" cy="${cy}" r="${R - 10}"/></clipPath>
  </defs>
  <rect width="1920" height="1080" fill="url(#y-wall)"/>
  <rect x="0" y="440" width="1920" height="440" fill="url(#y-kerege)" opacity=".7"/>
  ${carpet(110, 500, 380, 300)}
  ${carpet(1430, 500, 380, 300)}
  ${poles}
  <circle cx="${cx}" cy="${cy}" r="${R}" fill="url(#y-sky)"/>
  <g clip-path="url(#y-ring)">${bars}</g>
  <circle cx="${cx}" cy="${cy}" r="${R}" fill="none" stroke="#2a140a" stroke-width="36"/>
  <circle cx="${cx}" cy="${cy}" r="${R}" fill="none" stroke="#c08848" stroke-width="24"/>
  <path d="M860,150 L1060,150 L1420,1080 L500,1080Z" fill="url(#y-ray)"/>
  <path d="M920,150 L1000,150 L1150,1080 L770,1080Z" fill="url(#y-ray)" opacity=".7"/>
  <path d="M0,880 L1920,880 L1920,1080 L0,1080Z" fill="#4a0f18"/>
  <path d="M0,880 L1920,880" stroke="#e8b84a" stroke-width="8"/>
  <path d="M0,905 L1920,905 M0,1030 L1920,1030" stroke="#e8b84a" stroke-width="3" opacity=".6"/>
  ${floorMotifs}
  <rect width="1920" height="1080" fill="url(#y-fire)"/>
  <rect width="1920" height="1080" fill="url(#y-vig)"/>
</svg>`;
}

function gorge() {
  const r = rng(7);
  const ridge = (y0: number, amp: number, step: number, seed: number) => {
    const rr = rng(seed);
    let d = `M0,1080 L0,${y0}`;
    const peaks: [number, number][] = [];
    for (let x = 0; x <= 1920 + step; x += step) {
      const y = y0 - rr() * amp;
      d += ` L${x},${y}`;
      peaks.push([x, y]);
    }
    return { d: d + ' L1920,1080Z', peaks };
  };
  const far = ridge(640, 190, 120, 3);
  const mid = ridge(730, 120, 90, 11);
  let snow = '';
  for (const [x, y] of far.peaks) if (y < 520) snow += `<path d="M${x - 34},${y + 38} L${x},${y} L${x + 34},${y + 38} L${x + 14},${y + 30} L${x},${y + 42} L${x - 12},${y + 30}Z" fill="#f4eefc" opacity=".9"/>`;
  let stakes = '';
  for (let x = 330; x < 1600; x += 22) {
    const y = 852 - Math.sin(((x - 330) / 1270) * Math.PI) * 26;
    const h = 30 + r() * 14;
    stakes += `<path d="M${x},${y} L${x + 5},${y - h} L${x + 10},${y}Z" fill="#2a1810" stroke="#0e0806" stroke-width="2"/>`;
  }
  let yurts = '';
  [640, 760, 1110, 1230, 1330].forEach((x, i) => {
    const s = 0.8 + (i % 2) * 0.25;
    yurts += `<g transform="translate(${x} 800) scale(${s})"><path d="M-50,0 L-50,-30 Q-50,-62 0,-70 Q50,-62 50,-30 L50,0Z" fill="#2a1824" stroke="#120a10" stroke-width="3"/><rect x="-10" y="-26" width="20" height="26" fill="#ffb060"/><path d="M-50,-30 L50,-30" stroke="#6a4050" stroke-width="3"/></g>`;
  });
  const tug = (x: number, y: number, col: string) => `
    <path d="M${x},${y} L${x},${y - 260}" stroke="#1a0e0a" stroke-width="7"/>
    <path d="M${x - 8},${y - 260} L${x},${y - 296} L${x + 8},${y - 260}Z" fill="#d8c8a0"/>
    <path d="M${x - 14},${y - 250} Q${x - 22},${y - 190} ${x - 6},${y - 150} Q${x},${y - 190} ${x + 6},${y - 150} Q${x + 22},${y - 190} ${x + 14},${y - 250}Z" fill="#141010"/>
    <path d="M${x},${y - 245} Q${x + 70},${y - 255} ${x + 120},${y - 225} Q${x + 70},${y - 215} ${x},${y - 200}Z" fill="${col}" stroke="#120a10" stroke-width="3"/>`;
  let grass = '';
  for (let x = -10; x < 1940; x += 9) {
    const h = 40 + r() * 70;
    grass += `<path d="M${x},1080 Q${x + 4},${1080 - h * 0.6} ${x + 2 + (r() - 0.5) * 20},${1080 - h} Q${x + 6},${1080 - h * 0.5} ${x + 9},1080Z" fill="#120c10"/>`;
  }
  let tulips = '';
  for (let i = 0; i < 26; i++) {
    const x = r() * 1920, y = 1040 - r() * 50;
    tulips += `<path d="M${x},${y + 60} Q${x + 2},${y + 30} ${x},${y}" stroke="#1e2a14" stroke-width="3" fill="none"/><path d="M${x - 9},${y} Q${x - 10},${y - 18} ${x - 4},${y - 22} L${x},${y - 12} L${x + 4},${y - 22} Q${x + 10},${y - 18} ${x + 9},${y} Q${x},${y + 6} ${x - 9},${y}Z" fill="${r() > 0.3 ? '#d83040' : '#f2c14e'}"/>`;
  }
  return `
<svg viewBox="0 0 1920 1080" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="g-sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#1b1240"/><stop offset=".38" stop-color="#5a2668"/><stop offset=".6" stop-color="#d4506a"/><stop offset=".75" stop-color="#ff9a5a"/><stop offset="1" stop-color="#ffd08a"/>
    </linearGradient>
    <radialGradient id="g-sun" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff4d0" stop-opacity=".9"/><stop offset=".3" stop-color="#ffc070" stop-opacity=".45"/><stop offset="1" stop-color="#ff8040" stop-opacity="0"/></radialGradient>
    <linearGradient id="g-far" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8a5a9a"/><stop offset="1" stop-color="#4a2a5a"/></linearGradient>
    <linearGradient id="g-mid" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4a2a5a"/><stop offset="1" stop-color="#24142e"/></linearGradient>
    <linearGradient id="g-floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a2228"/><stop offset="1" stop-color="#140c10"/></linearGradient>
    <radialGradient id="g-fire" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ffb060" stop-opacity=".7"/><stop offset="1" stop-color="#ff6020" stop-opacity="0"/></radialGradient>
    <radialGradient id="g-vig" cx=".5" cy=".5" r=".75"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".75"/></radialGradient>
  </defs>
  <rect width="1920" height="1080" fill="url(#g-sky)"/>
  <circle cx="1240" cy="600" r="520" fill="url(#g-sun)"/>
  <circle cx="1240" cy="600" r="115" fill="#fff0c8"/>
  <path d="M200,300 Q420,250 640,300 Q520,320 200,300Z M1300,220 Q1560,170 1820,230 Q1600,250 1300,220Z M800,420 Q1000,390 1180,430 Q1000,440 800,420Z" fill="#ff9a80" opacity=".45"/>
  <path d="M100,340 Q350,300 560,345 Q380,360 100,340Z M1400,300 Q1650,260 1900,310 Q1700,330 1400,300Z" fill="#6a2a6a" opacity=".5"/>
  <path d="${far.d}" fill="url(#g-far)"/>
  ${snow}
  <path d="${mid.d}" fill="url(#g-mid)"/>
  <path d="M0,0 L0,1080 L560,1080 Q500,900 430,820 Q470,700 380,580 Q420,420 300,300 Q330,150 220,0Z" fill="#160c1e"/>
  <path d="M560,1080 Q500,900 430,820 Q470,700 380,580 Q420,420 300,300 Q330,150 220,0" fill="none" stroke="#ff9a5a" stroke-width="5" opacity=".7"/>
  <path d="M1920,0 L1920,1080 L1380,1080 Q1440,880 1520,800 Q1480,680 1580,560 Q1540,400 1660,280 Q1640,140 1740,0Z" fill="#160c1e"/>
  <path d="M1380,1080 Q1440,880 1520,800 Q1480,680 1580,560 Q1540,400 1660,280 Q1640,140 1740,0" fill="none" stroke="#ff9a5a" stroke-width="4" opacity=".5"/>
  <path d="M420,780 Q960,740 1520,780 L1600,1080 L340,1080Z" fill="url(#g-floor)"/>
  ${yurts}
  <path d="M900,790 Q880,700 920,620 Q900,560 940,500" fill="none" stroke="#fff" stroke-width="30" opacity=".06" stroke-linecap="round"/>
  <circle cx="960" cy="840" r="220" fill="url(#g-fire)"/>
  <path d="M300,862 Q960,826 1620,862 L1620,890 Q960,854 300,890Z" fill="#0c0606"/>
  ${stakes}
  ${tug(520, 900, '#b8303a')}
  ${tug(1430, 900, '#2e5aa8')}
  ${grass}
  ${tulips}
  <rect width="1920" height="1080" fill="url(#g-vig)"/>
</svg>`;
}

const cache = new Map<BgId, string>();
export function backgroundSvg(id: BgId): string {
  if (!cache.has(id)) cache.set(id, id === 'yurt' ? yurt() : gorge());
  return cache.get(id)!;
}
