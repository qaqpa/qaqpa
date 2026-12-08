// Выбор задержкой взгляда: курсор-кольцо следует за головой; задержка на элементе [data-dwell] = нажатие.
// Жест «открыть рот» нажимает элемент под курсором сразу.
import { FACE } from '../config';
import { tracker } from '../face/FaceTracker';
import { input } from '../input/InputManager';
import { sfx } from '../audio/sfx';

let pointerUI = true;
let cursor: HTMLDivElement;
let target: HTMLElement | null = null;
let progress = 0;
let cooldownUntil = 0;
let last = performance.now();

/** Включить курсор взгляда (меню, катсцены) или выключить (во время боя голова управляет движением) */
export function setPointerUI(on: boolean) {
  pointerUI = on;
}

function findTarget(x: number, y: number): HTMLElement | null {
  const hit = document.elementFromPoint(x, y) as HTMLElement | null;
  const t = hit?.closest<HTMLElement>('[data-dwell]');
  if (!t || (t as HTMLButtonElement).disabled) return null;
  return t;
}

function setTarget(t: HTMLElement | null) {
  if (target === t) return;
  if (target) {
    target.classList.remove('dwell-hover');
    target.style.setProperty('--dwell', '0');
  }
  target = t;
  progress = 0;
  if (target) target.classList.add('dwell-hover');
}

function frame() {
  const now = performance.now();
  const dt = now - last;
  last = now;
  const active = pointerUI && input.faceActive;
  cursor.style.display = active ? 'block' : 'none';
  if (active) {
    const p = tracker.pointer;
    const x = p.x * window.innerWidth;
    const y = p.y * window.innerHeight;
    cursor.style.transform = `translate(${x}px, ${y}px)`;
    cursor.classList.toggle('lost', !tracker.hasFace);
    const t = tracker.hasFace && now > cooldownUntil ? findTarget(x, y) : null;
    setTarget(t);
    if (target) {
      const prev = progress;
      progress += dt / FACE.dwellMs;
      if (Math.floor(prev * 4) !== Math.floor(progress * 4)) sfx.dwellTick();
      target.style.setProperty('--dwell', String(Math.min(1, progress)));
      cursor.style.setProperty('--p', String(Math.min(1, progress)));
      if (progress >= 1) activate();
    } else {
      cursor.style.setProperty('--p', '0');
    }
  } else if (target) {
    setTarget(null);
  }
  requestAnimationFrame(frame);
}

function activate() {
  const t = target;
  setTarget(null);
  cooldownUntil = performance.now() + FACE.dwellCooldownMs;
  cursor.style.setProperty('--p', '0');
  t?.click();
}

export function initDwell() {
  cursor = document.createElement('div');
  cursor.id = 'face-cursor';
  document.body.appendChild(cursor);
  tracker.onConfirm(() => {
    if (pointerUI && target) activate();
  });
  requestAnimationFrame(frame);
}
