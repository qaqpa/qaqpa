// Аниме-портреты персонажей (оригинальный векторный арт, SVG).
// Если положить PNG в public/assets/portraits/{id}.png — игра покажет его вместо SVG (см. Cutscene.ts).
// Анимации: .lid — моргание, .mouth-open / .mouth-closed — речь, корень — дыхание (CSS в style.css).
import type { SpeakerId } from '../content/types';

const LINE = '#1a0f14';

interface EyeSpec {
  white: string;
  lash: string;
  lower: string;
  lid: string;
  ix: number;
  iy: number;
  ir: number;
}

/** Глаз + зеркальная копия для второго глаза */
function eyes(id: string, e: EyeSpec, skin: string, extra = '') {
  const one = `
    <path d="${e.white}" fill="#fffaf2"/>
    <g clip-path="url(#${id}-eyeclip)">
      <circle cx="${e.ix}" cy="${e.iy}" r="${e.ir}" fill="url(#${id}-iris)"/>
      <circle cx="${e.ix}" cy="${e.iy}" r="${e.ir}" fill="none" stroke="#1a0a04" stroke-width="1.6"/>
      <ellipse cx="${e.ix}" cy="${e.iy + 1}" rx="${e.ir * 0.42}" ry="${e.ir * 0.6}" fill="#140a06"/>
      <circle cx="${e.ix - e.ir * 0.38}" cy="${e.iy - e.ir * 0.42}" r="${e.ir * 0.32}" fill="#fff"/>
      <circle cx="${e.ix + e.ir * 0.36}" cy="${e.iy + e.ir * 0.42}" r="${e.ir * 0.15}" fill="#fff" opacity=".85"/>
      <path d="${e.white}" fill="none" stroke="#3a1a20" stroke-opacity=".22" stroke-width="7"/>
    </g>
    <path d="${e.lash}" fill="${LINE}"/>
    <path d="${e.lower}" fill="none" stroke="#5a2c22" stroke-width="1.6" stroke-linecap="round" opacity=".7"/>
    ${extra}
    <path class="lid" d="${e.lid}" fill="${skin}"/>`;
  return `
    <defs><clipPath id="${id}-eyeclip"><path d="${e.white}"/></clipPath></defs>
    <g class="eye">${one}</g>
    <g class="eye" transform="translate(400 0) scale(-1 1)">${one}</g>`;
}

/** Мотив «қошқар мүйіз» (бараньи рога) — центр в (0,0) */
const horn = (stroke: string, w = 3) =>
  `<path d="M0,8 C0,-4 -6,-12 -13,-10 C-19,-8 -19,0 -13,1 C-9,2 -8,-3 -11,-4 M0,8 C0,-4 6,-12 13,-10 C19,-8 19,0 13,1 C9,2 8,-3 11,-4" fill="none" stroke="${stroke}" stroke-width="${w}" stroke-linecap="round"/>`;

const mirror = (inner: string) => `<g transform="translate(400 0) scale(-1 1)">${inner}</g>`;

// ───────────────────────────── Жәңгір хан ─────────────────────────────
function zhangir() {
  const skin = '#f3bf98';
  const feather = (rot: number, s = 1) => `
    <g transform="translate(200 64) rotate(${rot}) scale(${s})">
      <path d="M0,0 C-8,-22 -6,-48 0,-66 C6,-48 8,-22 0,0Z" fill="url(#z-feather)" stroke="#6a5f55" stroke-width="1.5"/>
      <path d="M-4,-20 L4,-24 M-5,-32 L5,-36 M-4,-44 L4,-48" stroke="#8a7f75" stroke-width="2"/>
      <path d="M0,-2 L0,-62" stroke="#a89e94" stroke-width="1"/>
    </g>`;
  const pauldron = `
    <path d="M58,524 Q52,456 120,440 Q166,434 182,470 Q150,482 132,522 Q96,534 58,524Z" fill="url(#z-steel)" stroke="${LINE}" stroke-width="3"/>
    <path d="M58,524 Q52,456 120,440 Q166,434 182,470 Q150,482 132,522 Q96,534 58,524Z" fill="url(#z-lam)" opacity=".5"/>
    <path d="M62,520 Q96,530 130,518 Q148,480 178,470" fill="none" stroke="url(#z-gold)" stroke-width="6"/>`;
  const aventail = `<path d="M126,218 L117,332 Q124,394 176,416 L180,384 Q150,356 144,300 L142,228Z" fill="url(#z-chain)" stroke="${LINE}" stroke-width="2.5"/>`;
  return `
<svg viewBox="0 0 400 600" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <radialGradient id="z-skin" cx=".38" cy=".35" r=".8"><stop offset="0" stop-color="#ffe0c4"/><stop offset=".6" stop-color="${skin}"/><stop offset="1" stop-color="#d39070"/></radialGradient>
    <linearGradient id="z-gold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff1b0"/><stop offset=".35" stop-color="#f2c14e"/><stop offset=".7" stop-color="#b9822a"/><stop offset="1" stop-color="#6e4a17"/></linearGradient>
    <linearGradient id="z-steel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6c7fa3"/><stop offset=".55" stop-color="#2c3954"/><stop offset="1" stop-color="#161d30"/></linearGradient>
    <linearGradient id="z-cape" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e04646"/><stop offset="1" stop-color="#6a1018"/></linearGradient>
    <linearGradient id="z-hair" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3d3044"/><stop offset="1" stop-color="#120c14"/></linearGradient>
    <linearGradient id="z-feather" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#cfc6b8"/></linearGradient>
    <radialGradient id="z-iris" cx=".45" cy=".4" r=".7"><stop offset="0" stop-color="#ffd27a"/><stop offset=".45" stop-color="#c27a2c"/><stop offset=".85" stop-color="#5a2a0c"/><stop offset="1" stop-color="#2a1206"/></radialGradient>
    <pattern id="z-chain" width="8" height="7" patternUnits="userSpaceOnUse"><rect width="8" height="7" fill="#4b5568"/><circle cx="4" cy="3.5" r="2.8" fill="none" stroke="#a9b4c6" stroke-width="1.2"/></pattern>
    <pattern id="z-lam" width="16" height="12" patternUnits="userSpaceOnUse"><rect x="1" y="1" width="14" height="10" rx="3" fill="none" stroke="#0e1424" stroke-width="1.5"/><path d="M3,3 L13,3" stroke="#a9b8d8" stroke-width="1" opacity=".5"/></pattern>
  </defs>

  <!-- плащ -->
  <path d="M34,600 L66,448 Q110,408 200,418 Q290,408 334,448 L366,600Z" fill="url(#z-cape)" stroke="${LINE}" stroke-width="3"/>
  <!-- шея -->
  <path d="M178,355 L176,425 Q200,440 224,425 L222,355Z" fill="url(#z-skin)" stroke="${LINE}" stroke-width="2.5"/>
  <path d="M178,372 Q200,398 222,372 L222,394 Q200,414 178,394Z" fill="#c07e62" opacity=".55"/>
  <!-- доспех -->
  <path d="M75,600 L88,478 Q105,432 176,420 L200,440 L224,420 Q295,432 312,478 L325,600Z" fill="url(#z-steel)" stroke="${LINE}" stroke-width="3"/>
  <path d="M75,600 L88,478 Q105,432 176,420 L200,440 L224,420 Q295,432 312,478 L325,600Z" fill="url(#z-lam)" opacity=".55"/>
  ${pauldron}${mirror(pauldron)}
  <path d="M150,428 Q200,462 250,428 L246,446 Q200,478 154,446Z" fill="url(#z-gold)" stroke="#5a3a10" stroke-width="2"/>
  <circle cx="200" cy="532" r="36" fill="url(#z-gold)" stroke="#5a3a10" stroke-width="3"/>
  <circle cx="200" cy="532" r="25" fill="#7a1520" stroke="#5a3a10" stroke-width="2"/>
  <g transform="translate(200 534) scale(1.15)">${horn('#f2c14e')}</g>
  <!-- кольчужная бармица -->
  ${aventail}${mirror(aventail)}
  <!-- лицо -->
  <path d="M134,252 C134,318 158,360 200,384 C242,360 266,318 266,252 C266,192 238,162 200,162 C162,162 134,192 134,252Z" fill="url(#z-skin)" stroke="${LINE}" stroke-width="3"/>
  <path d="M266,252 C266,318 242,360 200,384 C228,354 242,318 240,264 C240,226 234,206 224,194 C248,204 266,224 266,252Z" fill="#c98466" opacity=".5"/>
  <path d="M140,232 Q200,252 260,232 L260,262 Q200,278 140,262Z" fill="#c98466" opacity=".3"/>
  <path d="M136,262 C137,316 160,356 196,380" fill="none" stroke="#ffcf8a" stroke-width="2.5" opacity=".75"/>
  <!-- чёлка -->
  <path d="M134,222 L146,258 L158,234 L170,256 L182,236 L198,268 L212,236 L226,256 L240,234 L254,258 L266,222Z" fill="url(#z-hair)" stroke="#0a060c" stroke-width="2.5"/>
  <!-- брови -->
  <path d="M146,252 Q168,240 192,252 L191,258 Q168,248 148,258Z" fill="${LINE}"/>
  ${mirror(`<path d="M146,252 Q168,240 192,252 L191,258 Q168,248 148,258Z" fill="${LINE}"/>`)}
  ${eyes('z', {
    white: 'M146,276 Q160,262 186,265 Q193,269 191,276 Q180,288 162,287 Q151,285 146,276Z',
    lash: 'M141,277 Q156,258 189,262 L196,270 Q192,266 186,267 Q162,264 146,281Z',
    lower: 'M153,287 Q170,292 186,284',
    lid: 'M139,258 Q166,250 198,260 L198,292 Q166,298 139,290Z',
    ix: 171, iy: 276, ir: 10.5,
  }, skin)}
  <!-- нос, усы, рот -->
  <path d="M206,300 L212,318 L206,320Z" fill="#c98466" opacity=".5"/>
  <path d="M205,296 Q201,312 196,321 Q203,324 209,320" fill="none" stroke="#a8604a" stroke-width="2.2" stroke-linecap="round"/>
  <g class="mouth-closed"><path d="M189,351 Q200,354 211,350" fill="none" stroke="#6b2e24" stroke-width="2.6" stroke-linecap="round"/></g>
  <g class="mouth-open">
    <path d="M190,349 Q200,347 210,349 Q206,360 200,360 Q194,360 190,349Z" fill="#4a1414" stroke="#2a0a0a" stroke-width="1.5"/>
    <path d="M194,356 Q200,353 206,356 Q203,359 200,359 Q197,359 194,356Z" fill="#c0505a"/>
  </g>
  <path d="M200,334 C192,333 184,335 178,340 C175,343 173,350 172,356 C176,349 180,344 186,341 C191,339 196,339 200,339 C204,339 209,339 214,341 C220,344 224,349 228,356 C227,350 225,343 222,340 C216,335 208,333 200,334Z" fill="${LINE}"/>
  <path d="M194,366 Q200,378 206,366 Q200,369 194,366Z" fill="${LINE}"/>
  <!-- шлем с үкі -->
  ${feather(-28, 0.95)}${feather(26, 0.95)}${feather(0, 1.12)}
  <path d="M122,224 C120,162 158,122 200,88 C242,122 280,162 278,224Z" fill="url(#z-gold)" stroke="#4a300c" stroke-width="3"/>
  <g fill="none" stroke="#8a5a1a" stroke-width="2" opacity=".7">
    <path d="M200,90 L200,214"/><path d="M200,90 Q170,150 160,216"/><path d="M200,90 Q230,150 240,216"/>
    <path d="M200,90 Q145,150 136,218"/><path d="M200,90 Q255,150 264,218"/>
  </g>
  <path d="M148,202 C146,160 170,128 194,106 C178,136 166,170 166,206Z" fill="#fff8d0" opacity=".45"/>
  <path d="M195,92 L200,58 L205,92Z" fill="url(#z-gold)" stroke="#4a300c" stroke-width="2"/>
  <path d="M120,204 Q200,188 280,204 L282,232 Q200,216 118,232Z" fill="#8e1b25" stroke="#4a300c" stroke-width="3"/>
  <g fill="url(#z-gold)" stroke="#4a300c" stroke-width="1.2">
    <circle cx="140" cy="214" r="4.5"/><circle cx="170" cy="208" r="4.5"/><circle cx="230" cy="208" r="4.5"/><circle cx="260" cy="214" r="4.5"/>
  </g>
  <g transform="translate(200 210) scale(.8)">${horn('#f2c14e', 3.5)}</g>
</svg>`;
}

// ───────────────────────────── Ақсақал ─────────────────────────────
function aksakal() {
  const skin = '#e8b590';
  const ear = `<path d="M139,262 Q124,262 126,286 Q130,310 146,308Z" fill="url(#a-skin)" stroke="${LINE}" stroke-width="2.5"/>`;
  const sideHair = `<path d="M138,252 Q130,214 152,194 L154,238 Q146,252 141,272Z" fill="#ecebe8" stroke="#a8a39b" stroke-width="1.5"/>`;
  const brow = `<path d="M146,254 Q166,242 192,252 Q178,252 168,257 Q156,259 146,263Z" fill="#f6f6f4" stroke="#b8b2aa" stroke-width="1"/>`;
  const cheek = `<path d="M178,330 Q170,346 173,358" fill="none" stroke="#b07a5e" stroke-width="1.8" opacity=".6"/>`;
  return `
<svg viewBox="0 0 400 600" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <radialGradient id="a-skin" cx=".38" cy=".35" r=".8"><stop offset="0" stop-color="#f8d6ba"/><stop offset=".6" stop-color="${skin}"/><stop offset="1" stop-color="#bd8064"/></radialGradient>
    <linearGradient id="a-chapan" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3460b8"/><stop offset="1" stop-color="#101f4c"/></linearGradient>
    <linearGradient id="a-gold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff1b0"/><stop offset=".4" stop-color="#f2c14e"/><stop offset="1" stop-color="#9a6a20"/></linearGradient>
    <linearGradient id="a-beard" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#d4cfc6"/></linearGradient>
    <linearGradient id="a-cap" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a3d86"/><stop offset="1" stop-color="#0d1640"/></linearGradient>
    <radialGradient id="a-iris" cx=".45" cy=".4" r=".7"><stop offset="0" stop-color="#b07a42"/><stop offset=".6" stop-color="#5a3216"/><stop offset="1" stop-color="#22120a"/></radialGradient>
  </defs>
  <!-- чапан -->
  <path d="M56,600 L78,472 Q110,424 180,414 L200,470 L220,414 Q290,424 322,472 L344,600Z" fill="url(#a-chapan)" stroke="#0b1430" stroke-width="3"/>
  <path d="M180,414 L200,470 L220,414 Q200,424 180,414Z" fill="#efe6d2" stroke="${LINE}" stroke-width="2"/>
  <path d="M180,414 L200,470 L188,600 M220,414 L200,470 L212,600" fill="none" stroke="url(#a-gold)" stroke-width="9"/>
  <g transform="translate(118 520) scale(1.6)" opacity=".85">${horn('#f2c14e', 2.5)}</g>
  <g transform="translate(282 520) scale(1.6)" opacity=".85">${horn('#f2c14e', 2.5)}</g>
  <path d="M80,560 Q130,548 170,560 M230,560 Q270,548 320,560" fill="none" stroke="#f2c14e" stroke-width="3" opacity=".7"/>
  <!-- шея, уши -->
  <path d="M180,360 L178,420 Q200,432 222,420 L220,360Z" fill="url(#a-skin)" stroke="${LINE}" stroke-width="2.5"/>
  ${ear}${mirror(ear)}
  <!-- лицо -->
  <path d="M137,255 C137,322 160,372 200,396 C240,372 263,322 263,255 C263,196 236,168 200,168 C164,168 137,196 137,255Z" fill="url(#a-skin)" stroke="${LINE}" stroke-width="3"/>
  <path d="M263,255 C263,322 240,372 200,396 C228,362 240,320 240,266 C240,226 232,204 222,194 C248,204 263,226 263,255Z" fill="#b8785c" opacity=".45"/>
  ${sideHair}${mirror(sideHair)}
  <path d="M168,226 Q200,218 232,226 M175,237 Q200,231 225,237" fill="none" stroke="#b07a5e" stroke-width="1.8" opacity=".7"/>
  ${brow}${mirror(brow)}
  ${eyes('a', {
    white: 'M150,280 Q168,272 188,279 Q182,288 168,288 Q156,287 150,280Z',
    lash: 'M146,281 Q166,268 192,278 L192,282 Q168,274 148,284Z',
    lower: 'M156,289 Q170,292 184,287',
    lid: 'M144,268 Q168,260 196,270 L196,294 Q168,298 144,292Z',
    ix: 170, iy: 281, ir: 7,
  }, skin, `<path d="M192,282 L200,278 M192,287 L200,290" stroke="#b07a5e" stroke-width="1.6" stroke-linecap="round"/>`)}
  <path d="M206,292 Q204,318 196,330 Q204,336 214,330" fill="none" stroke="#9a5a44" stroke-width="2.4" stroke-linecap="round"/>
  ${cheek}${mirror(cheek)}
  <!-- рот, борода, усы -->
  <g class="mouth-closed"><path d="M190,363 Q200,367 210,363" fill="none" stroke="#6b3a30" stroke-width="2" stroke-linecap="round"/></g>
  <g class="mouth-open"><path d="M190,360 Q200,358 210,360 Q205,373 200,373 Q195,373 190,360Z" fill="#4a1a1a"/></g>
  <path d="M146,318 Q140,388 162,450 Q182,510 200,542 Q218,510 238,450 Q260,388 254,318 Q240,362 222,370 Q200,378 178,370 Q160,362 146,318Z" fill="url(#a-beard)" stroke="#9a958c" stroke-width="2"/>
  <g fill="none" stroke="#c9c3ba" stroke-width="1.6">
    <path d="M170,384 Q175,432 190,482"/><path d="M200,384 Q200,452 200,522"/><path d="M230,384 Q225,432 210,482"/>
    <path d="M158,352 Q160,402 172,442"/><path d="M242,352 Q240,402 228,442"/>
  </g>
  <path d="M200,342 C186,340 170,348 160,378 C174,360 188,354 200,355 C212,354 226,360 240,378 C230,348 214,340 200,342Z" fill="#fafafa" stroke="#a8a39b" stroke-width="1.5"/>
  <!-- тақия -->
  <path d="M140,214 Q140,158 200,153 Q260,158 260,214 Q200,198 140,214Z" fill="url(#a-cap)" stroke="#070c24" stroke-width="3"/>
  <path d="M146,206 L156,198 L166,206 L176,198 L186,206 L196,198 L206,206 L216,198 L226,206 L236,198 L246,206 L254,200" fill="none" stroke="#f2c14e" stroke-width="2.5"/>
  <g transform="translate(200 178) scale(.9)">${horn('#f2c14e', 3)}</g>
  <path d="M154,190 Q170,166 196,160" fill="none" stroke="#6a80d0" stroke-width="3" opacity=".6"/>
</svg>`;
}

// ───────────────────────────── Арман (герой) ─────────────────────────────
function hero() {
  const skin = '#f6c6a0';
  const ear = `<path d="M141,262 Q128,262 130,284 Q134,302 147,300Z" fill="url(#h-skin)" stroke="${LINE}" stroke-width="2.5"/>`;
  const vest = `<path d="M76,600 L90,482 Q110,440 160,430 L178,600Z" fill="url(#h-vest)" stroke="${LINE}" stroke-width="3"/>
    <path d="M160,430 L178,600" stroke="url(#h-gold)" stroke-width="6"/>
    <g transform="translate(122 530) scale(1.4)">${horn('#f2c14e', 2.5)}</g>`;
  const brow = `<path d="M148,250 Q168,242 190,250 L189,255 Q168,248 150,256Z" fill="${LINE}"/>`;
  return `
<svg viewBox="0 0 400 600" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <radialGradient id="h-skin" cx=".38" cy=".35" r=".8"><stop offset="0" stop-color="#ffe6d0"/><stop offset=".6" stop-color="${skin}"/><stop offset="1" stop-color="#dc9a78"/></radialGradient>
    <linearGradient id="h-hood" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#34c4b6"/><stop offset="1" stop-color="#0f5650"/></linearGradient>
    <linearGradient id="h-vest" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8a2232"/><stop offset="1" stop-color="#3d0b14"/></linearGradient>
    <linearGradient id="h-gold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff1b0"/><stop offset=".4" stop-color="#f2c14e"/><stop offset="1" stop-color="#9a6a20"/></linearGradient>
    <linearGradient id="h-hair" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a2e4c"/><stop offset="1" stop-color="#0c0812"/></linearGradient>
    <radialGradient id="h-iris" cx=".45" cy=".4" r=".7"><stop offset="0" stop-color="#e0a050"/><stop offset=".5" stop-color="#8a4e1e"/><stop offset=".9" stop-color="#3a1c0a"/><stop offset="1" stop-color="#1e0e04"/></radialGradient>
  </defs>
  <!-- волосы сзади -->
  <path d="M126,262 Q110,200 140,160 Q170,120 210,124 Q260,126 280,170 Q296,210 276,268 L262,250 Q260,200 200,190 Q140,200 138,250Z" fill="url(#h-hair)" stroke="${LINE}" stroke-width="3"/>
  <!-- худи и жилет -->
  <path d="M62,600 L78,476 Q102,428 176,418 L200,428 L224,418 Q298,428 322,476 L338,600Z" fill="url(#h-hood)" stroke="${LINE}" stroke-width="3"/>
  ${vest}${mirror(vest)}
  <path d="M110,445 L292,600" stroke="#6b4226" stroke-width="13" stroke-linecap="round"/>
  <path d="M110,445 L292,600" stroke="#c99a6a" stroke-width="2" stroke-dasharray="6 6"/>
  <path d="M180,352 L178,425 Q200,436 222,425 L220,352Z" fill="url(#h-skin)" stroke="${LINE}" stroke-width="2.5"/>
  <path d="M180,368 Q200,392 220,368 L220,388 Q200,408 180,388Z" fill="#d0907a" opacity=".5"/>
  <path d="M150,420 Q200,452 250,420 Q258,440 240,454 Q200,472 160,454 Q142,440 150,420Z" fill="#1c8a80" stroke="${LINE}" stroke-width="2.5"/>
  <path d="M188,452 L185,515 M212,452 L215,515" stroke="#f0ead8" stroke-width="3.5" stroke-linecap="round"/>
  ${ear}${mirror(ear)}
  <!-- лицо -->
  <path d="M140,255 C140,318 165,360 200,384 C235,360 260,318 260,255 C260,196 235,170 200,170 C165,170 140,196 140,255Z" fill="url(#h-skin)" stroke="${LINE}" stroke-width="3"/>
  <path d="M260,255 C260,318 235,360 200,384 C226,354 238,318 238,266 C238,228 232,206 222,196 C246,206 260,228 260,255Z" fill="#d6907a" opacity=".45"/>
  <ellipse cx="158" cy="314" rx="13" ry="5" fill="#ff8a8a" opacity=".3"/>
  <ellipse cx="242" cy="314" rx="13" ry="5" fill="#ff8a8a" opacity=".3"/>
  <!-- чёлка и вихры -->
  <path d="M150,182 L126,148 L172,160 L170,126 L204,152 L224,116 L234,156 L272,140 L258,182Z" fill="url(#h-hair)" stroke="${LINE}" stroke-width="3"/>
  <path d="M132,238 Q140,180 186,160 Q240,150 268,196 Q274,220 268,242 L256,226 L252,262 L236,222 L226,268 L212,224 L198,272 L188,226 L172,262 L166,224 L150,256 L146,226Z" fill="url(#h-hair)" stroke="${LINE}" stroke-width="3"/>
  <path d="M168,182 Q200,168 238,182 Q200,177 170,190Z" fill="#7a68a8" opacity=".55"/>
  ${brow}${mirror(brow)}
  ${eyes('h', {
    white: 'M146,276 Q158,258 184,260 Q194,266 192,278 Q182,294 164,294 Q150,290 146,276Z',
    lash: 'M140,276 Q154,252 188,256 L198,266 Q192,262 186,262 Q160,258 146,282Z',
    lower: 'M152,292 Q170,298 188,288',
    lid: 'M138,254 Q166,244 200,258 L200,298 Q166,304 138,296Z',
    ix: 172, iy: 278, ir: 13,
  }, skin)}
  <path d="M203,302 L199,314 L205,316" fill="none" stroke="#b8735a" stroke-width="2" stroke-linecap="round"/>
  <g class="mouth-closed"><path d="M184,340 Q198,350 214,338" fill="none" stroke="#8a3a2e" stroke-width="2.6" stroke-linecap="round"/></g>
  <g class="mouth-open">
    <path d="M186,338 Q200,340 214,338 Q208,357 200,357 Q192,357 186,338Z" fill="#5a1a1a" stroke="#2a0a0a" stroke-width="1.5"/>
    <path d="M188,340 Q200,343 212,340 L211,345 Q200,348 189,345Z" fill="#fff"/>
  </g>
</svg>`;
}

const cache = new Map<SpeakerId, string>();
export function portraitSvg(id: SpeakerId): string {
  if (!cache.has(id)) cache.set(id, id === 'zhangir' ? zhangir() : id === 'aksakal' ? aksakal() : hero());
  return cache.get(id)!;
}
