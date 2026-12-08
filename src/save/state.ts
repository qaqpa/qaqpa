// Настройки и прогресс игрока (localStorage). Без бэкенда.

export type Lang = 'kk' | 'ru' | 'en';
export type ControlMode = 'keyboard' | 'head' | 'headEyes';

export interface Settings {
  lang: Lang;
  control: ControlMode;
  autoAttack: boolean;
  speed: number; // 0.5 | 0.75 | 1
  voice: boolean;
  music: boolean;
  sensitivity: 'low' | 'mid' | 'high';
}

export interface Mistake {
  questionId: string;
  chapter: string;
  count: number;
}

export interface Progress {
  chaptersDone: Record<string, { stars: number; best: number; total: number }>;
  shezhire: Mistake[]; // блокнот ошибок
}

const SETTINGS_KEY = 'qaqpa.settings.v1';
const PROGRESS_KEY = 'qaqpa.progress.v1';

const defaultSettings: Settings = {
  lang: 'kk',
  control: 'keyboard',
  autoAttack: false,
  speed: 1,
  voice: true,
  music: true,
  sensitivity: 'mid',
};

function load<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? { ...fallback, ...JSON.parse(raw) } : fallback;
  } catch {
    return fallback;
  }
}

export const settings: Settings = load(SETTINGS_KEY, defaultSettings);
export const progress: Progress = load(PROGRESS_KEY, { chaptersDone: {}, shezhire: [] });

type Listener = () => void;
const listeners: Listener[] = [];
export function onSettingsChange(fn: Listener) {
  listeners.push(fn);
}

export function saveSettings(patch: Partial<Settings> = {}) {
  Object.assign(settings, patch);
  localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings));
  listeners.forEach((fn) => fn());
}

export function saveProgress() {
  localStorage.setItem(PROGRESS_KEY, JSON.stringify(progress));
}

export function recordMistake(chapter: string, questionId: string) {
  const m = progress.shezhire.find((x) => x.questionId === questionId);
  if (m) m.count++;
  else progress.shezhire.push({ questionId, chapter, count: 1 });
  saveProgress();
}

export function usesCamera() {
  return settings.control !== 'keyboard';
}
