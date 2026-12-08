// Копирует wasm-файлы MediaPipe в public/ и скачивает модель лица (один раз).
// Так камера работает с нашего хостинга без внешних CDN во время игры.
import { cpSync, existsSync, mkdirSync, writeFileSync, statSync } from 'node:fs';
import { resolve } from 'node:path';

const root = resolve(import.meta.dirname, '..');
const outDir = resolve(root, 'public/mediapipe');
const wasmSrc = resolve(root, 'node_modules/@mediapipe/tasks-vision/wasm');
const modelPath = resolve(outDir, 'face_landmarker.task');
const MODEL_URL =
  'https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task';

mkdirSync(outDir, { recursive: true });
cpSync(wasmSrc, resolve(outDir, 'wasm'), { recursive: true });

if (!existsSync(modelPath) || statSync(modelPath).size < 1_000_000) {
  try {
    console.log('[mediapipe] downloading face model…');
    const res = await fetch(MODEL_URL);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    writeFileSync(modelPath, Buffer.from(await res.arrayBuffer()));
    console.log('[mediapipe] model saved');
  } catch (e) {
    // Не роняем сборку: в игре есть фолбэк на загрузку модели с CDN
    console.warn('[mediapipe] model download failed, runtime CDN fallback will be used:', e.message);
  }
}
