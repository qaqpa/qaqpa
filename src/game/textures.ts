// Процедурный пиксель-арт: персонажи по пиксельным картам, тайлы и декор — генерацией.
import Phaser from 'phaser';
import { GAME_H, GAME_W } from '../config';

type Pal = Record<string, string>;

function fromMap(scene: Phaser.Scene, key: string, rows: string[], pal: Pal) {
  if (scene.textures.exists(key)) scene.textures.remove(key);
  const w = rows[0].length, h = rows.length;
  const tex = scene.textures.createCanvas(key, w, h)!;
  const ctx = tex.getContext();
  rows.forEach((row, y) => {
    for (let x = 0; x < w; x++) {
      const c = pal[row[x]];
      if (!c) continue;
      ctx.fillStyle = c;
      ctx.fillRect(x, y, 1, 1);
    }
  });
  tex.refresh();
}

function canvasTex(scene: Phaser.Scene, key: string, w: number, h: number, draw: (ctx: CanvasRenderingContext2D) => void) {
  if (scene.textures.exists(key)) scene.textures.remove(key);
  const tex = scene.textures.createCanvas(key, w, h)!;
  draw(tex.getContext());
  tex.refresh();
}

/** Детерминированный ГПСЧ */
export function rng(seed: number) {
  let s = seed % 2147483647;
  if (s <= 0) s += 2147483646;
  return () => (s = (s * 16807) % 2147483647) / 2147483647;
}

// ───── Герой: лучник в калпаке и синем чапане (16×16) ─────
const PLAYER_TOP = [
  '......kkkk......',
  '.....kwwwwk.....',
  '....kwwwwwwk....',
  '...kWwwwwwwWk...',
  '...kgggggggggk..',
  '...khhssssssk...',
  '...khssssesk....',
  '...kSssssssssk..',
  '....kSsssssk....',
  '...kbbgbbbbbk...',
  '..kbbbgbbbbbbk..',
  '..ksbbgbbbbbsk..',
  '...krrrrrrrrk...',
  '...kbbbbBBBBk...',
];
const PLAYER_LEGS = [
  ['...kppk..kppk...', '...kook..kook...'],
  ['..kppk....kppk..', '..kook....kook..'],
  ['....kppkkppk....', '....kookkook....'],
];
const PLAYER_PAL: Pal = {
  k: '#1a1020', w: '#f4efe6', W: '#c9c1b4', g: '#f2c14e', h: '#2a1e2a', s: '#f2c29b', S: '#c98a6b',
  e: '#1a1020', b: '#2f6fb3', B: '#1f4a80', r: '#c0392b', p: '#3a2b3f', o: '#5b3a29',
};

// ───── Искажение-тень (16×16), 2 кадра ─────
const WISP_BODY = [
  '................',
  '.....kkkkkk.....',
  '....kDDDDDDk....',
  '...kDvvDDDDDk...',
  '..kDvDDDDDDDDk..',
  '..kDDyyDDyyDDk..',
  '..kDDyyDDyyDDk..',
  '..kdDDDDDDDDdk..',
  '..kddDDDDDDddk..',
  '..kdddDDDDdddk..',
  '..kddddddddddk..',
  '..kddddddddddk..',
];
const WISP_TAIL = [
  ['..kdddkddkdddk..', '..kddk.kk.kddk..', '...kk......kk...', '................'],
  ['..kddddkkddddk..', '...kddk..kddk...', '....kk....kk....', '................'],
];
const CROWN = ['...k...kk...k...', '..kgk.kggk.kgk..', '..kggkggggkggk..'];

const WISP_PAL: Pal = { k: '#0d0614', d: '#2b1840', D: '#46256b', v: '#8a4fc8', y: '#ff5fe0' };
const ARCHER_PAL: Pal = { k: '#14040a', d: '#4a1020', D: '#7a1a30', v: '#d04a5a', y: '#ffb030' };
const BOSS_PAL: Pal = { k: '#0a0410', d: '#2a0c30', D: '#4a1450', v: '#a040c0', y: '#ff3040', g: '#f2c14e' };

const BOW = [
  '.kk....', '.wkk...', '.w.kk..', '.w..ko.', '.w...ko', '.w...ko', '.w...ko',
  '.w...ko', '.w...ko', '.w..ko.', '.w.kk..', '.wkk...', '.kk....',
];
const HEART = ['.kk.kk.', 'krrkrrk', 'krrrrrk', '.krrrk.', '..krk..', '...k...'];

export function makeTextures(scene: Phaser.Scene) {
  PLAYER_LEGS.forEach((legs, i) => fromMap(scene, `player${i}`, [...PLAYER_TOP, ...legs], PLAYER_PAL));
  WISP_TAIL.forEach((tail, i) => {
    fromMap(scene, `wisp${i}`, [...WISP_BODY, ...tail], WISP_PAL);
    fromMap(scene, `archer${i}`, [...WISP_BODY, ...tail], ARCHER_PAL);
    fromMap(scene, `boss${i}`, [...CROWN, ...WISP_BODY, ...tail], BOSS_PAL);
  });
  fromMap(scene, 'bow', BOW, { k: '#2a1408', o: '#8b5a2b', w: '#e8e0d0' });
  fromMap(scene, 'heart', HEART, { k: '#2a0810', r: '#ff4a5a' });

  canvasTex(scene, 'arrow', 10, 3, (c) => {
    c.fillStyle = '#e8e0d0'; c.fillRect(0, 0, 2, 1); c.fillRect(0, 2, 2, 1);
    c.fillStyle = '#c99a5a'; c.fillRect(0, 1, 8, 1);
    c.fillStyle = '#dfe6ee'; c.fillRect(8, 0, 1, 3); c.fillRect(9, 1, 1, 1);
  });
  const orb = (key: string, size: number, inner: string, outer: string) =>
    canvasTex(scene, key, size, size, (c) => {
      const g = c.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
      g.addColorStop(0, '#ffffff'); g.addColorStop(0.35, inner); g.addColorStop(1, outer);
      c.fillStyle = g; c.beginPath(); c.arc(size / 2, size / 2, size / 2, 0, Math.PI * 2); c.fill();
    });
  orb('orb', 8, '#ff6ae6', 'rgba(140,30,160,0)');
  orb('orbBoss', 10, '#ff4a4a', 'rgba(160,20,40,0)');
  canvasTex(scene, 'soft', 32, 32, (c) => {
    const g = c.createRadialGradient(16, 16, 0, 16, 16, 16);
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = g; c.fillRect(0, 0, 32, 32);
  });
  canvasTex(scene, 'px', 2, 2, (c) => { c.fillStyle = '#fff'; c.fillRect(0, 0, 2, 2); });
  canvasTex(scene, 'shadow', 14, 5, (c) => {
    c.fillStyle = 'rgba(10,4,16,0.45)'; c.beginPath(); c.ellipse(7, 2.5, 7, 2.5, 0, 0, Math.PI * 2); c.fill();
  });
  canvasTex(scene, 'spawn', 20, 8, (c) => {
    c.strokeStyle = '#c050ff'; c.lineWidth = 1.5; c.beginPath(); c.ellipse(10, 4, 9, 3.2, 0, 0, Math.PI * 2); c.stroke();
    c.fillStyle = 'rgba(80,10,120,0.6)'; c.fill();
  });
  makeTree(scene);
  makeRock(scene);
  makeStake(scene);
  makeGate(scene);
  makeOverlays(scene);
}

function makeTree(scene: Phaser.Scene) {
  // Тянь-шаньская ель
  canvasTex(scene, 'tree', 20, 34, (c) => {
    const r = rng(5);
    c.fillStyle = '#3a2416'; c.fillRect(9, 28, 3, 6);
    const tiers = [[4, 10, 10], [10, 16, 8], [16, 23, 6], [22, 30, 5]] as const;
    tiers.forEach(([y0, y1]) => {
      for (let y = y0; y <= y1; y++) {
        const half = Math.round(((y - y0) / (y1 - y0)) * (3 + y0 / 5)) + 1;
        for (let x = 10 - half; x <= 10 + half; x++) {
          const edge = x === 10 - half || x === 10 + half || y === y1;
          const lit = x < 10 && r() > 0.35;
          c.fillStyle = edge ? '#0e2418' : lit ? '#3d7a4e' : r() > 0.5 ? '#2a5c3c' : '#21503a';
          c.fillRect(x, y, 1, 1);
        }
      }
    });
    c.fillStyle = '#0e2418'; c.fillRect(10, 2, 1, 3);
    c.fillStyle = '#e8f0f4'; [[8, 9], [12, 14], [7, 20], [13, 25]].forEach(([x, y]) => c.fillRect(x, y, 2, 1));
  });
}

function makeRock(scene: Phaser.Scene) {
  canvasTex(scene, 'rock', 18, 13, (c) => {
    const r = rng(9);
    for (let y = 0; y < 13; y++)
      for (let x = 0; x < 18; x++) {
        const dx = (x - 9) / 9, dy = (y - 7) / 6.5;
        const d = dx * dx + dy * dy;
        if (d > 1) continue;
        const edge = d > 0.78;
        const lit = dx + dy < -0.5;
        c.fillStyle = edge ? '#2a2834' : lit ? '#a9a6b8' : dy > 0.3 ? '#4e4a5c' : r() > 0.8 ? '#7a768a' : '#6c687c';
        c.fillRect(x, y, 1, 1);
      }
    c.fillStyle = '#5e8a46'; c.fillRect(5, 1, 4, 1); c.fillRect(6, 0, 2, 1);
  });
}

function makeStake(scene: Phaser.Scene) {
  // Частокол у окопа
  canvasTex(scene, 'stake', 10, 18, (c) => {
    c.fillStyle = '#1a0e08'; c.fillRect(0, 14, 10, 4);
    [[1, '#7a5030'], [4, '#8a5c38'], [7, '#6e4628']].forEach(([x, col]) => {
      c.fillStyle = '#2a1608'; c.fillRect(x as number, 4, 3, 11);
      c.fillStyle = col as string; c.fillRect((x as number), 5, 2, 10);
      c.fillStyle = '#c9a070'; c.fillRect((x as number), 3, 1, 2);
    });
    c.fillStyle = '#3a2410'; c.fillRect(0, 8, 10, 1);
  });
}

function makeGate(scene: Phaser.Scene) {
  // Қақпа — арка с орнаментом
  canvasTex(scene, 'gate', 30, 46, (c) => {
    c.fillStyle = '#1a0e08'; c.fillRect(0, 8, 6, 38); c.fillRect(24, 8, 6, 38);
    c.fillStyle = '#7a4a24'; c.fillRect(1, 9, 4, 37); c.fillRect(25, 9, 4, 37);
    c.fillStyle = '#a8703a'; c.fillRect(1, 9, 1, 37); c.fillRect(25, 9, 1, 37);
    c.fillStyle = '#1a0e08'; c.fillRect(0, 2, 30, 8);
    c.fillStyle = '#8e1b25'; c.fillRect(1, 3, 28, 6);
    c.fillStyle = '#f2c14e';
    for (let x = 3; x < 28; x += 4) { c.fillRect(x, 5, 2, 2); }
    c.fillRect(13, 0, 4, 3); c.fillRect(14, -1, 2, 1);
    c.fillRect(1, 9, 28, 1);
  });
  canvasTex(scene, 'portal', 18, 36, (c) => {
    const g = c.createRadialGradient(9, 18, 1, 9, 18, 18);
    g.addColorStop(0, '#ffffff'); g.addColorStop(0.3, '#ffe08a'); g.addColorStop(0.7, '#4aa8ff'); g.addColorStop(1, 'rgba(40,60,200,0)');
    c.fillStyle = g; c.beginPath(); c.ellipse(9, 18, 9, 18, 0, 0, Math.PI * 2); c.fill();
  });
  canvasTex(scene, 'barrier', 18, 36, (c) => {
    c.fillStyle = 'rgba(160,30,90,0.55)'; c.fillRect(0, 0, 18, 36);
    c.fillStyle = 'rgba(255,90,170,0.6)';
    for (let y = 0; y < 36; y += 4) c.fillRect(0, y, 18, 1);
  });
}

function makeOverlays(scene: Phaser.Scene) {
  canvasTex(scene, 'sunlight', GAME_W, GAME_H, (c) => {
    const g = c.createRadialGradient(GAME_W * 0.85, -40, 10, GAME_W * 0.85, -40, GAME_W * 0.9);
    g.addColorStop(0, 'rgba(255,190,110,0.55)'); g.addColorStop(1, 'rgba(255,120,60,0)');
    c.fillStyle = g; c.fillRect(0, 0, GAME_W, GAME_H);
    c.globalAlpha = 0.07; c.fillStyle = '#ffe0b0';
    for (let i = 0; i < 4; i++) {
      c.beginPath();
      const x = GAME_W * (0.55 + i * 0.12);
      c.moveTo(x, 0); c.lineTo(x + 26, 0); c.lineTo(x - 120, GAME_H); c.lineTo(x - 170, GAME_H); c.fill();
    }
  });
  canvasTex(scene, 'vignette', GAME_W, GAME_H, (c) => {
    const g = c.createRadialGradient(GAME_W / 2, GAME_H / 2, GAME_H * 0.35, GAME_W / 2, GAME_H / 2, GAME_W * 0.62);
    g.addColorStop(0, 'rgba(10,4,20,0)'); g.addColorStop(1, 'rgba(10,4,20,0.7)');
    c.fillStyle = g; c.fillRect(0, 0, GAME_W, GAME_H);
  });
}

/** Пол комнаты: трава, тюльпаны, тропинки, скалы ущелья по краям */
export function makeFloor(scene: Phaser.Scene, key: string, seed: number, boss = false) {
  canvasTex(scene, key, GAME_W, GAME_H, (c) => {
    const r = rng(seed);
    const grass = boss ? ['#4a6a34', '#53733a', '#5a7b40', '#45622f'] : ['#4a7636', '#548540', '#5c8c45', '#45702f'];
    for (let y = 0; y < GAME_H; y += 2)
      for (let x = 0; x < GAME_W; x += 2) {
        c.fillStyle = grass[Math.floor(r() * r() * 4)];
        c.fillRect(x, y, 2, 2);
      }
    // крупные пятна светлой/тёмной травы — пол не выглядит однотонным
    for (let i = 0; i < 16; i++) {
      const cx = r() * GAME_W, cy = r() * GAME_H, rad = 18 + r() * 40;
      const light = r() > 0.5;
      for (let y = -rad; y < rad; y += 2)
        for (let x = -rad; x < rad; x += 2) {
          const d = Math.hypot(x, y) / rad;
          if (d > 1 || r() < d * 0.9) continue;
          c.fillStyle = light ? 'rgba(170,220,110,0.10)' : 'rgba(20,50,20,0.13)';
          c.fillRect(Math.round((cx + x) / 2) * 2, Math.round((cy + y) / 2) * 2, 2, 2);
        }
    }
    // тропа
    const pathCol = ['#8a6a44', '#7d5f3c', '#94744c'];
    let py = GAME_H * (0.45 + r() * 0.2);
    for (let x = 0; x < GAME_W; x += 2) {
      py += (r() - 0.5) * 3;
      const w = 10 + Math.sin(x / 30) * 4 + (boss ? 10 : 0);
      for (let y = -w; y < w; y += 2) {
        if (Math.abs(y) > w - 3 && r() > 0.5) continue;
        c.fillStyle = pathCol[Math.floor(r() * 3)];
        c.fillRect(x, Math.round(py + y), 2, 2);
      }
    }
    // кустики травы
    for (let i = 0; i < 260; i++) {
      const x = Math.floor(r() * GAME_W), y = Math.floor(r() * GAME_H);
      c.fillStyle = '#365a26'; c.fillRect(x, y, 1, 2); c.fillRect(x + 2, y, 1, 2);
      c.fillStyle = '#7aa856'; c.fillRect(x + 1, y - 1, 1, 2);
    }
    // тюльпаны (Казахстан — родина тюльпанов)
    for (let i = 0; i < (boss ? 30 : 55); i++) {
      const x = Math.floor(r() * GAME_W), y = Math.floor(r() * GAME_H);
      c.fillStyle = '#2e5a22'; c.fillRect(x + 1, y + 2, 1, 2);
      c.fillStyle = r() > 0.3 ? '#e03848' : '#f2c14e';
      c.fillRect(x, y, 3, 2); c.fillRect(x + 1, y - 1, 1, 1);
      c.fillStyle = 'rgba(255,255,255,0.35)'; c.fillRect(x, y, 1, 1);
    }
    // камешки
    for (let i = 0; i < 60; i++) {
      const x = Math.floor(r() * GAME_W), y = Math.floor(r() * GAME_H);
      c.fillStyle = '#8a8a96'; c.fillRect(x, y, 2, 1);
      c.fillStyle = '#5a5a66'; c.fillRect(x, y + 1, 2, 1);
    }
    // скальная стена ущелья сверху
    for (let x = 0; x < GAME_W; x++) {
      const top = 30 + Math.round(Math.sin(x / 17 + seed) * 2 + Math.sin(x / 5) * 1);
      for (let y = 0; y < top; y++) {
        const strata = (y + Math.floor(x / 9)) % 7 === 0;
        c.fillStyle = y < 3 ? '#4a7a3a' : strata ? '#3a2e44' : y > top - 4 ? '#2a2034' : (x + y) % 11 === 0 ? '#6a5a76' : '#544660';
        c.fillRect(x, y, 1, 1);
      }
      c.fillStyle = 'rgba(10,4,20,0.35)'; c.fillRect(x, top, 1, 6);
    }
    // нижний край и бока
    c.fillStyle = '#2a2034'; c.fillRect(0, GAME_H - 10, GAME_W, 10);
    c.fillStyle = '#3e3250'; c.fillRect(0, GAME_H - 10, GAME_W, 2);
    c.fillStyle = '#2a2034'; c.fillRect(0, 0, 8, GAME_H); c.fillRect(GAME_W - 8, 0, 8, GAME_H);
    c.fillStyle = '#3e3250'; c.fillRect(7, 30, 1, GAME_H - 40); c.fillRect(GAME_W - 8, 30, 1, GAME_H - 40);
    // окоп в зале босса
    if (boss) {
      const x0 = 132;
      for (let y = 36; y < GAME_H - 10; y++) {
        const w = 10 + Math.round(Math.sin(y / 9) * 2);
        c.fillStyle = '#2a1a10'; c.fillRect(x0, y, w, 1);
        c.fillStyle = '#1a0e08'; c.fillRect(x0 + 2, y, w - 4, 1);
        c.fillStyle = '#6a4a2a'; c.fillRect(x0 - 1, y, 1, 1);
      }
    }
  });
}
