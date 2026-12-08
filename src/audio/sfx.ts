import { audio, sfxBus } from './engine';

type Wave = OscillatorType;

function tone(freq: number, dur: number, type: Wave = 'square', vol = 0.2, slideTo?: number, delay = 0) {
  const ac = audio();
  const t = ac.currentTime + delay;
  const o = ac.createOscillator();
  const g = ac.createGain();
  o.type = type;
  o.frequency.setValueAtTime(freq, t);
  if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, t + dur);
  g.gain.setValueAtTime(vol, t);
  g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(g).connect(sfxBus!);
  o.start(t);
  o.stop(t + dur + 0.02);
}

function noise(dur: number, vol = 0.2, filterFreq = 2000, delay = 0, type: BiquadFilterType = 'lowpass') {
  const ac = audio();
  const t = ac.currentTime + delay;
  const len = Math.floor(ac.sampleRate * dur);
  const buf = ac.createBuffer(1, len, ac.sampleRate);
  const d = buf.getChannelData(0);
  for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / len);
  const src = ac.createBufferSource();
  src.buffer = buf;
  const f = ac.createBiquadFilter();
  f.type = type;
  f.frequency.value = filterFreq;
  const g = ac.createGain();
  g.gain.value = vol;
  src.connect(f).connect(g).connect(sfxBus!);
  src.start(t);
}

export const sfx = {
  shoot() {
    noise(0.08, 0.18, 3500, 0, 'highpass');
    tone(900, 0.07, 'triangle', 0.08, 300);
  },
  hit() {
    tone(220, 0.08, 'square', 0.12, 90);
    noise(0.05, 0.15, 1200);
  },
  enemyDie() {
    tone(500, 0.25, 'sawtooth', 0.1, 60);
    noise(0.25, 0.18, 800);
  },
  hurt() {
    tone(160, 0.25, 'sawtooth', 0.2, 50);
    noise(0.2, 0.25, 600);
  },
  dash() {
    noise(0.15, 0.2, 1500, 0, 'bandpass');
  },
  enemyShot() {
    tone(320, 0.18, 'sine', 0.1, 180);
  },
  gate() {
    [523, 659, 784, 1046].forEach((f, i) => tone(f, 0.5, 'triangle', 0.1, undefined, i * 0.09));
  },
  correct() {
    [587, 740, 880, 1175].forEach((f, i) => tone(f, 0.45, 'triangle', 0.14, undefined, i * 0.07));
    tone(1760, 0.6, 'sine', 0.05, undefined, 0.3);
  },
  wrong() {
    tone(300, 0.5, 'sawtooth', 0.14, 70);
    tone(310, 0.5, 'square', 0.06, 75);
    noise(0.4, 0.15, 400);
  },
  blip(pitch = 1) {
    tone(600 * pitch + Math.random() * 40, 0.03, 'square', 0.03);
  },
  ui() {
    tone(880, 0.06, 'triangle', 0.08, 1320);
  },
  dwellTick() {
    tone(1200, 0.03, 'sine', 0.03);
  },
  bossRoar() {
    tone(90, 1.2, 'sawtooth', 0.25, 40);
    tone(95, 1.2, 'square', 0.1, 45);
    noise(1.0, 0.25, 300);
  },
  whoosh() {
    noise(0.5, 0.2, 900, 0, 'bandpass');
  },
  impact() {
    tone(70, 0.5, 'sine', 0.4, 35);
    noise(0.3, 0.3, 500);
  },
};
