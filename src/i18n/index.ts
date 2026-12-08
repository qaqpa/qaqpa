import kk from './kk.json';
import ru from './ru.json';
import en from './en.json';
import { settings, type Lang } from '../save/state';

export type Key = keyof typeof ru;
export type Localized = Record<Lang, string>;

const dict: Record<Lang, Record<Key, string>> = { kk, ru, en };

/** Строка интерфейса на текущем языке */
export function t(key: Key): string {
  return dict[settings.lang][key] ?? dict.ru[key] ?? key;
}

/** Текст контента ({kk, ru, en}) на текущем языке */
export function L(text: Localized): string {
  return text[settings.lang] || text.ru;
}

export const LANG_LABEL: Record<Lang, string> = { kk: 'Қазақша', ru: 'Русский', en: 'English' };
