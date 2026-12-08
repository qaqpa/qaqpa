// Трекинг лица через MediaPipe FaceLandmarker. Всё считается локально в браузере.
// Основной сигнал — поза головы (надёжно на любой веб-камере), дополнительный — положение зрачков.
import { FaceLandmarker, FilesetResolver, type NormalizedLandmark } from '@mediapipe/tasks-vision';
import { FACE, SENSITIVITY } from '../config';
import { settings } from '../save/state';

const BASE = import.meta.env.BASE_URL;
const CDN_WASM = 'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@latest/wasm';
const CDN_MODEL =
  'https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task';

export type TrackerState = 'idle' | 'loading' | 'ready' | 'error';

interface Raw {
  yaw: number;
  pitch: number;
  irisX: number;
  lookY: number;
}

class FaceTracker {
  state: TrackerState = 'idle';
  readonly video: HTMLVideoElement;
  hasFace = false;
  /** последние точки — для превью */
  landmarks: NormalizedLandmark[] | null = null;

  private landmarker: FaceLandmarker | null = null;
  private raw: Raw = { yaw: 0, pitch: 0, irisX: 0, lookY: 0 };
  private neutral: Raw = { yaw: 0, pitch: 0, irisX: 0, lookY: 0 };
  private smooth = { x: 0, y: 0 };
  private lastVideoTime = -1;
  private jawSince = 0;
  private jawFired = false;
  private confirmListeners: (() => void)[] = [];
  private startPromise: Promise<boolean> | null = null;

  constructor() {
    this.video = document.createElement('video');
    this.video.playsInline = true;
    this.video.muted = true;
  }

  start(): Promise<boolean> {
    if (!this.startPromise) this.startPromise = this.doStart();
    return this.startPromise;
  }

  private async doStart(): Promise<boolean> {
    this.state = 'loading';
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'user' },
        audio: false,
      });
      this.video.srcObject = stream;
      await this.video.play();
      this.landmarker = await this.createLandmarker();
      this.state = 'ready';
      this.loop();
      return true;
    } catch (e) {
      console.warn('[face] camera/tracker failed', e);
      this.state = 'error';
      this.startPromise = null;
      return false;
    }
  }

  private async createLandmarker(): Promise<FaceLandmarker> {
    const opts = (wasm: Awaited<ReturnType<typeof FilesetResolver.forVisionTasks>>, model: string, delegate: 'GPU' | 'CPU') =>
      FaceLandmarker.createFromOptions(wasm, {
        baseOptions: { modelAssetPath: model, delegate },
        runningMode: 'VIDEO',
        numFaces: 1,
        outputFaceBlendshapes: true,
      });
    // 1) локальные файлы (public/mediapipe), 2) CDN; GPU, при ошибке CPU
    const attempts: [string, string, 'GPU' | 'CPU'][] = [
      [`${BASE}mediapipe/wasm`, `${BASE}mediapipe/face_landmarker.task`, 'GPU'],
      [`${BASE}mediapipe/wasm`, `${BASE}mediapipe/face_landmarker.task`, 'CPU'],
      [CDN_WASM, CDN_MODEL, 'GPU'],
      [CDN_WASM, CDN_MODEL, 'CPU'],
    ];
    let lastErr: unknown;
    for (const [wasmPath, model, delegate] of attempts) {
      try {
        const wasm = await FilesetResolver.forVisionTasks(wasmPath);
        return await opts(wasm, model, delegate);
      } catch (e) {
        lastErr = e;
      }
    }
    throw lastErr;
  }

  private loop = () => {
    if (this.state !== 'ready' || !this.landmarker) return;
    const v = this.video;
    if (v.readyState >= 2 && v.currentTime !== this.lastVideoTime) {
      this.lastVideoTime = v.currentTime;
      const res = this.landmarker.detectForVideo(v, performance.now());
      const lm = res.faceLandmarks[0];
      if (lm) {
        this.hasFace = true;
        this.landmarks = lm;
        this.process(lm, res.faceBlendshapes[0]?.categories ?? []);
      } else {
        this.hasFace = false;
        this.landmarks = null;
      }
    }
    requestAnimationFrame(this.loop);
  };

  private process(lm: NormalizedLandmark[], shapes: { categoryName: string; score: number }[]) {
    const bs = (name: string) => shapes.find((c) => c.categoryName === name)?.score ?? 0;
    // Поза головы по точкам: кончик носа относительно середины между глазами
    const eyeR = lm[33], eyeL = lm[263], nose = lm[1];
    const midX = (eyeR.x + eyeL.x) / 2;
    const midY = (eyeR.y + eyeL.y) / 2;
    const eyeDist = Math.hypot(eyeL.x - eyeR.x, eyeL.y - eyeR.y) || 1e-3;
    const yaw = (nose.x - midX) / eyeDist;
    const pitch = (nose.y - midY) / eyeDist;
    // Зрачки: центр радужки относительно уголков глаза (координаты изображения — без путаницы «лево/право»)
    const irisOffset = (iris: NormalizedLandmark, a: NormalizedLandmark, b: NormalizedLandmark) =>
      (iris.x - (a.x + b.x) / 2) / (Math.abs(b.x - a.x) || 1e-3);
    const irisX = lm.length > 473 ? (irisOffset(lm[468], lm[33], lm[133]) + irisOffset(lm[473], lm[362], lm[263])) / 2 : 0;
    const lookY = (bs('eyeLookDownLeft') + bs('eyeLookDownRight') - bs('eyeLookUpLeft') - bs('eyeLookUpRight')) / 2;
    this.raw = { yaw, pitch, irisX, lookY };

    // Сглаженный вектор в экранных координатах (-1..1)
    const sens = SENSITIVITY[settings.sensitivity];
    let x = (-(yaw - this.neutral.yaw) / FACE.yawRange) * sens;
    let y = ((pitch - this.neutral.pitch) / FACE.pitchRange) * sens;
    if (settings.control === 'headEyes') {
      x += (-(irisX - this.neutral.irisX) / FACE.eyeRangeX) * sens;
      y += ((lookY - this.neutral.lookY) / FACE.eyeRangeY) * sens;
    }
    const a = FACE.smoothing;
    this.smooth.x = this.smooth.x * a + clamp(x, -1.5, 1.5) * (1 - a);
    this.smooth.y = this.smooth.y * a + clamp(y, -1.5, 1.5) * (1 - a);

    // Жест «открыть рот» = подтвердить
    const now = performance.now();
    if (bs('jawOpen') > FACE.jawOpenThreshold) {
      if (!this.jawSince) this.jawSince = now;
      if (!this.jawFired && now - this.jawSince > FACE.jawHoldMs) {
        this.jawFired = true;
        this.confirmListeners.forEach((fn) => fn());
      }
    } else {
      this.jawSince = 0;
      this.jawFired = false;
    }
  }

  /** Калибровка: запоминаем нейтральное положение головы и глаз */
  async calibrate(ms = FACE.calibrationMs, onProgress?: (p: number) => void): Promise<boolean> {
    const samples: Raw[] = [];
    const t0 = performance.now();
    while (performance.now() - t0 < ms) {
      await new Promise((r) => setTimeout(r, 50));
      if (this.hasFace) samples.push({ ...this.raw });
      onProgress?.(Math.min(1, (performance.now() - t0) / ms));
    }
    if (samples.length < 8) return false;
    const avg = (k: keyof Raw) => samples.reduce((s, r) => s + r[k], 0) / samples.length;
    this.neutral = { yaw: avg('yaw'), pitch: avg('pitch'), irisX: avg('irisX'), lookY: avg('lookY') };
    this.smooth = { x: 0, y: 0 };
    return true;
  }

  /** Вектор движения с мёртвой зоной (-1..1) */
  get moveVector() {
    if (!this.hasFace) return { x: 0, y: 0 };
    const dz = FACE.deadZone;
    const f = (v: number) => {
      const s = Math.sign(v), m = Math.abs(v);
      return m < dz ? 0 : s * Math.min(1, (m - dz) / (1 - dz));
    };
    return { x: f(this.smooth.x), y: f(this.smooth.y) };
  }

  /** Позиция курсора на экране (0..1) */
  get pointer() {
    return { x: clamp(0.5 + this.smooth.x * 0.5, 0, 1), y: clamp(0.5 + this.smooth.y * 0.5, 0, 1) };
  }

  onConfirm(fn: () => void) {
    this.confirmListeners.push(fn);
  }
}

function clamp(v: number, a: number, b: number) {
  return Math.max(a, Math.min(b, v));
}

export const tracker = new FaceTracker();
