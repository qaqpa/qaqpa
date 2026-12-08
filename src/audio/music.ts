// Процедурная музыка: «домбра» (алгоритм Карплуса–Стронга) + бубен + низкий бурдон.
// Никаких внешних файлов — всё синтезируется в браузере.
import { audio, musicBus } from './engine';
import { settings } from '../save/state';

export type MusicMode = 'off' | 'calm' | 'battle' | 'boss';

const NOTE: Record<string, number> = {
  D2: 73.42, A2: 110, D3: 146.83, F3: 174.61, G3: 196, A3: 220, C4: 261.63, D4: 293.66, F4: 349.23, G4: 392, A4: 440, C5: 523.25, D5: 587.33,
};

const plucks = new Map<number, AudioBuffer>();
function pluckBuffer(freq: number): AudioBuffer {
  const cached = plucks.get(freq);
  if (cached) return cached;
  const ac = audio();
  const len = Math.floor(ac.sampleRate * 1.6);
  const buf = ac.createBuffer(1, len, ac.sampleRate);
  const d = buf.getChannelData(0);
  const period = Math.floor(ac.sampleRate / freq);
  const ring = new Float32Array(period);
  for (let i = 0; i < period; i++) ring[i] = Math.random() * 2 - 1;
  let idx = 0;
  for (let i = 0; i < len; i++) {
    const next = (idx + 1) % period;
    const v = (ring[idx] + ring[next]) * 0.4985;
    d[i] = ring[idx];
    ring[idx] = v;
    idx = next;
  }
  plucks.set(freq, buf);
  return buf;
}

function pluck(freq: number, t: number, vol: number) {
  const ac = audio();
  const src = ac.createBufferSource();
  src.buffer = pluckBuffer(freq);
  const g = ac.createGain();
  g.gain.value = vol;
  const f = ac.createBiquadFilter();
  f.type = 'lowpass';
  f.frequency.value = 2600;
  src.connect(f).connect(g).connect(musicBus!);
  src.start(t);
}

function drum(t: number, vol: number, low = true) {
  const ac = audio();
  const o = ac.createOscillator();
  const g = ac.createGain();
  o.frequency.setValueAtTime(low ? 110 : 220, t);
  o.frequency.exponentialRampToValueAtTime(low ? 45 : 90, t + 0.18);
  g.gain.setValueAtTime(vol, t);
  g.gain.exponentialRampToValueAtTime(0.0001, t + 0.25);
  o.connect(g).connect(musicBus!);
  o.start(t);
  o.stop(t + 0.3);
}

// Мелодические фразы (минорная пентатоника от D) — по одной на такт
const PHRASES = [
  ['A3', 'C4', 'D4', 'C4', 'A3', 'G3', 'A3', '-'],
  ['D4', 'F4', 'G4', 'F4', 'D4', 'C4', 'D4', '-'],
  ['A4', 'G4', 'F4', 'D4', 'F4', 'D4', 'C4', 'A3'],
  ['G3', 'A3', 'C4', 'D4', 'C4', 'A3', 'D4', '-'],
];
// Ритм домбры «тым-тыра-тым»
const STRUM = [1, 0, 0.6, 0.7, 1, 0, 0.6, 0.7];

let mode: MusicMode = 'off';
let timer: number | undefined;
let nextTime = 0;
let step = 0;
let pad: { osc: OscillatorNode[]; gain: GainNode } | null = null;

function startPad() {
  const ac = audio();
  const gain = ac.createGain();
  gain.gain.value = 0;
  gain.gain.linearRampToValueAtTime(0.06, ac.currentTime + 2);
  const f = ac.createBiquadFilter();
  f.type = 'lowpass';
  f.frequency.value = 400;
  const osc = [NOTE.D2, NOTE.A2, NOTE.D2 * 1.005].map((fr) => {
    const o = ac.createOscillator();
    o.type = 'sawtooth';
    o.frequency.value = fr;
    o.connect(f);
    o.start();
    return o;
  });
  f.connect(gain).connect(musicBus!);
  pad = { osc, gain };
}

function stopPad() {
  if (!pad) return;
  const ac = audio();
  const p = pad;
  p.gain.gain.linearRampToValueAtTime(0, ac.currentTime + 0.8);
  setTimeout(() => p.osc.forEach((o) => o.stop()), 900);
  pad = null;
}

function schedule() {
  const ac = audio();
  const bpm = mode === 'boss' ? 150 : mode === 'battle' ? 128 : 92;
  const stepDur = 60 / bpm / 2; // восьмые
  while (nextTime < ac.currentTime + 0.15) {
    const bar = Math.floor(step / 8);
    const s = step % 8;
    const phrase = PHRASES[(bar + (mode === 'boss' ? 2 : 0)) % PHRASES.length];
    const accent = STRUM[s];
    if (accent > 0) {
      // бурдон двух струн
      pluck(NOTE.D3, nextTime, 0.18 * accent);
      pluck(NOTE.A3, nextTime + 0.012, 0.12 * accent);
    }
    const note = phrase[s];
    const melodyOn = mode !== 'calm' || bar % 2 === 1;
    if (note !== '-' && melodyOn) pluck(NOTE[note] * (mode === 'boss' ? 1 : 1), nextTime + 0.02, 0.22);
    if (mode !== 'calm') {
      if (s === 0 || s === 4) drum(nextTime, mode === 'boss' ? 0.5 : 0.35, true);
      if (mode === 'boss' && (s === 2 || s === 6)) drum(nextTime, 0.18, false);
    }
    nextTime += stepDur;
    step++;
  }
}

export function setMusic(next: MusicMode) {
  if (!settings.music) next = 'off';
  if (next === mode) return;
  mode = next;
  if (timer) clearInterval(timer);
  timer = undefined;
  if (mode === 'off') {
    stopPad();
    return;
  }
  const ac = audio();
  nextTime = ac.currentTime + 0.1;
  step = 0;
  if (!pad) startPad();
  timer = window.setInterval(schedule, 40);
}

export function currentMusic() {
  return mode;
}

/** Приглушить музыку на время реплики */
export function duckMusic(on: boolean) {
  if (!musicBus) return;
  const ac = audio();
  musicBus.gain.cancelScheduledValues(ac.currentTime);
  musicBus.gain.linearRampToValueAtTime(on ? 0.22 : 0.55, ac.currentTime + 0.25);
}
