// Частицы поверх фона катсцены: угольки (ущелье) и пылинки в луче света (юрта).
type Mode = 'embers' | 'dust';

interface P {
  x: number; y: number; vx: number; vy: number; r: number; life: number; max: number; hue: number;
}

export class Particles {
  private ctx: CanvasRenderingContext2D;
  private ps: P[] = [];
  private mode: Mode | null = null;
  private raf = 0;

  constructor(private canvas: HTMLCanvasElement) {
    this.ctx = canvas.getContext('2d')!;
  }

  start(mode: Mode) {
    this.mode = mode;
    this.ps = [];
    if (!this.raf) this.raf = requestAnimationFrame(this.tick);
  }

  stop() {
    this.mode = null;
    cancelAnimationFrame(this.raf);
    this.raf = 0;
    this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
  }

  private spawn(w: number, h: number): P {
    if (this.mode === 'embers')
      return { x: Math.random() * w, y: h + 10, vx: (Math.random() - 0.5) * 30, vy: -40 - Math.random() * 70, r: 1 + Math.random() * 2.5, life: 0, max: 4 + Math.random() * 4, hue: 20 + Math.random() * 25 };
    return { x: w * (0.3 + Math.random() * 0.4), y: Math.random() * h, vx: (Math.random() - 0.5) * 8, vy: -3 + Math.random() * 8, r: 0.8 + Math.random() * 1.8, life: 0, max: 6 + Math.random() * 6, hue: 40 };
  }

  private last = performance.now();
  private tick = () => {
    const now = performance.now();
    const dt = Math.min(0.05, (now - this.last) / 1000);
    this.last = now;
    const c = this.canvas;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const w = c.clientWidth, h = c.clientHeight;
    if (c.width !== w * dpr) { c.width = w * dpr; c.height = h * dpr; }
    const ctx = this.ctx;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    const target = this.mode === 'embers' ? 70 : 90;
    while (this.mode && this.ps.length < target) this.ps.push(this.spawn(w, h));
    ctx.globalCompositeOperation = 'lighter';
    this.ps = this.ps.filter((p) => {
      p.life += dt;
      p.x += (p.vx + Math.sin(p.life * 2 + p.r) * 12) * dt;
      p.y += p.vy * dt;
      const k = Math.sin((p.life / p.max) * Math.PI);
      const flick = this.mode === 'embers' ? 0.6 + Math.random() * 0.4 : 1;
      const g = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.r * 4);
      g.addColorStop(0, `hsla(${p.hue},100%,75%,${0.9 * k * flick})`);
      g.addColorStop(1, `hsla(${p.hue},100%,50%,0)`);
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r * 4, 0, Math.PI * 2);
      ctx.fill();
      return p.life < p.max && p.y > -20;
    });
    ctx.globalCompositeOperation = 'source-over';
    this.raf = requestAnimationFrame(this.tick);
  };
}
