// Единый слой ввода: клавиатура/мышь и камера (FaceInput) дают одинаковые игровые команды.
// Сцены не читают клавиатуру или камеру напрямую — только через этот модуль.
import { tracker } from '../face/FaceTracker';
import { settings, usesCamera } from '../save/state';

class InputManager {
  private keys = new Set<string>();
  readonly mouse = { x: 0, y: 0, down: false };
  private dashQueued = false;

  constructor() {
    window.addEventListener('keydown', (e) => {
      const k = e.key.toLowerCase();
      this.keys.add(k);
      if (k === ' ' || k === 'shift') this.dashQueued = true;
    });
    window.addEventListener('keyup', (e) => this.keys.delete(e.key.toLowerCase()));
    window.addEventListener('blur', () => this.keys.clear());
    window.addEventListener('pointermove', (e) => {
      this.mouse.x = e.clientX;
      this.mouse.y = e.clientY;
    });
    window.addEventListener('pointerdown', (e) => {
      if (e.button === 0) this.mouse.down = true;
    });
    window.addEventListener('pointerup', () => (this.mouse.down = false));
  }

  /** Камера включена и работает */
  get faceActive() {
    return usesCamera() && tracker.state === 'ready';
  }

  /** Авто-прицел и авто-огонь (всегда в режиме камеры) */
  get autoCombat() {
    return this.faceActive || settings.autoAttack;
  }

  /** Вектор движения, длина ≤ 1 */
  move(): { x: number; y: number } {
    let x = 0, y = 0;
    const k = this.keys;
    if (k.has('a') || k.has('arrowleft') || k.has('ф')) x -= 1;
    if (k.has('d') || k.has('arrowright') || k.has('в')) x += 1;
    if (k.has('w') || k.has('arrowup') || k.has('ц')) y -= 1;
    if (k.has('s') || k.has('arrowdown') || k.has('ы')) y += 1;
    if (x === 0 && y === 0 && this.faceActive) {
      const v = tracker.moveVector;
      x = v.x;
      y = v.y;
    }
    const len = Math.hypot(x, y);
    return len > 1 ? { x: x / len, y: y / len } : { x, y };
  }

  /** Ручная стрельба (мышь / J) */
  get manualFire() {
    return this.mouse.down || this.keys.has('j');
  }

  consumeDash() {
    const d = this.dashQueued;
    this.dashQueued = false;
    return d;
  }
}

export const input = new InputManager();
