import type { Localized } from '../i18n';

export type SpeakerId = 'aksakal' | 'hero' | 'zhangir';
export type BgId = 'yurt' | 'gorge';

export type Step =
  | { type: 'line'; id: string; speaker: SpeakerId; text: Localized }
  | { type: 'question'; q: string }
  | { type: 'bg'; bg: BgId }
  | { type: 'fx'; fx: 'flash' | 'speedlines' | 'shake' };

export interface Question {
  speaker: SpeakerId;
  entTopic: Localized;
  prompt: Localized;
  options: Localized[]; // ровно 4
  correct: number;
  fact: Localized;
  explanation: Localized;
  source: string;
  verified: boolean;
}

export interface Chapter {
  id: string;
  title: Localized;
  year: string;
  speakers: Record<SpeakerId, Localized>;
  scenes: Record<'intro' | 'council' | 'outro', Step[]>;
  questions: Record<string, Question>;
}
