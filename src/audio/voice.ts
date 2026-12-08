// Озвучка реплик. Цепочка: заранее записанный mp3 → Web Speech API → только субтитры.
import { settings, type Lang } from '../save/state';
import type { SpeakerId } from '../content/types';
import { duckMusic } from './music';

const BASE = import.meta.env.BASE_URL;
let manifest: Set<string> | null = null;
let current: HTMLAudioElement | null = null;

async function loadManifest() {
  if (manifest) return manifest;
  try {
    const res = await fetch(`${BASE}assets/audio/manifest.json`);
    const data = (await res.json()) as Record<string, string[]>;
    manifest = new Set(Object.entries(data).flatMap(([lang, ids]) => ids.map((id) => `${lang}/${id}`)));
  } catch {
    manifest = new Set();
  }
  return manifest;
}
void loadManifest();

const LANG_TAG: Record<Lang, string> = { kk: 'kk', ru: 'ru', en: 'en' };
const STYLE: Record<SpeakerId, { pitch: number; rate: number }> = {
  aksakal: { pitch: 0.7, rate: 0.88 },
  zhangir: { pitch: 0.8, rate: 0.95 },
  hero: { pitch: 1.15, rate: 1.05 },
};

function pickVoice(lang: Lang): SpeechSynthesisVoice | null {
  if (!('speechSynthesis' in window)) return null;
  const voices = speechSynthesis.getVoices();
  return voices.find((v) => v.lang.toLowerCase().startsWith(LANG_TAG[lang])) ?? null;
}

export function stopVoice() {
  if (current) {
    current.pause();
    current = null;
  }
  if ('speechSynthesis' in window) speechSynthesis.cancel();
  duckMusic(false);
}

/** Озвучить реплику. Promise завершается, когда озвучка закончилась (или её нет). */
export async function speak(lineId: string, text: string, speaker: SpeakerId): Promise<void> {
  stopVoice();
  if (!settings.voice) return;
  const lang = settings.lang;
  const m = await loadManifest();

  if (m.has(`${lang}/${lineId}`)) {
    return new Promise((resolve) => {
      const a = new Audio(`${BASE}assets/audio/${lang}/${lineId}.mp3`);
      current = a;
      duckMusic(true);
      a.onended = a.onerror = () => {
        duckMusic(false);
        resolve();
      };
      a.play().catch(() => resolve());
    });
  }

  const voice = pickVoice(lang);
  if (!voice) return; // нет голоса для языка — остаются субтитры
  return new Promise((resolve) => {
    const u = new SpeechSynthesisUtterance(text);
    u.voice = voice;
    u.lang = voice.lang;
    u.pitch = STYLE[speaker].pitch;
    u.rate = STYLE[speaker].rate;
    duckMusic(true);
    u.onend = u.onerror = () => {
      duckMusic(false);
      resolve();
    };
    speechSynthesis.speak(u);
  });
}

if ('speechSynthesis' in window) speechSynthesis.getVoices(); // прогрев списка голосов
