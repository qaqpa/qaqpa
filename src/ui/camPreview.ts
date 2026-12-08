// Превью камеры с точками лица — видно, что трекинг работает (и это «вау» на демо).
import { tracker } from '../face/FaceTracker';
import { input } from '../input/InputManager';
import { el } from './dom';

const POINTS = [1, 33, 133, 263, 362, 468, 473, 10, 152, 61, 291, 159, 145, 386, 374];
let host: HTMLElement;
let canvas: HTMLCanvasElement;
let ctx: CanvasRenderingContext2D;
let mini: HTMLElement;

export function initCamPreview(parent: HTMLElement) {
  mini = el('div', 'cam-mini');
  parent.appendChild(mini);
  canvas = el('canvas', 'cam-canvas');
  ctx = canvas.getContext('2d')!;
  attachPreview(mini);
  requestAnimationFrame(draw);
}

/** Переместить превью в другой контейнер (большое — на калибровке, маленькое — в углу) */
export function attachPreview(target: HTMLElement) {
  host = target;
  target.append(tracker.video, canvas);
  tracker.video.classList.add('cam-video');
}

export function detachToMini() {
  attachPreview(mini);
}

function draw() {
  mini.classList.toggle('show', input.faceActive && host === mini);
  mini.classList.toggle('lost', !tracker.hasFace);
  const w = host.clientWidth, h = host.clientHeight;
  if (w && h) {
    if (canvas.width !== w) { canvas.width = w; canvas.height = h; }
    ctx.clearRect(0, 0, w, h);
    const lm = tracker.landmarks;
    if (lm) {
      // видео отзеркалено через CSS — зеркалим и точки
      const vw = tracker.video.videoWidth || 640, vh = tracker.video.videoHeight || 480;
      const scale = Math.max(w / vw, h / vh);
      const ox = (w - vw * scale) / 2, oy = (h - vh * scale) / 2;
      for (const i of POINTS) {
        const p = lm[i];
        if (!p) continue;
        const x = w - (ox + p.x * vw * scale), y = oy + p.y * vh * scale;
        ctx.fillStyle = i === 468 || i === 473 ? '#5ff6ff' : '#f2c14e';
        ctx.beginPath();
        ctx.arc(x, y, i === 468 || i === 473 ? 3 : 2, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }
  requestAnimationFrame(draw);
}
