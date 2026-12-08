// Движок аниме-катсцен в стиле визуальной новеллы (DOM поверх игры).
import type { BgId, Chapter, Question, SpeakerId, Step } from '../content/types';
import { L, t } from '../i18n';
import { DIALOGUE } from '../config';
import { sfx } from '../audio/sfx';
import { speak, stopVoice } from '../audio/voice';
import { input } from '../input/InputManager';
import { setPointerUI } from '../ui/dwell';
import { recordMistake } from '../save/state';
import { el, escapeHtml, wait } from '../ui/dom';
import { portraitSvg } from './portraits';
import { backgroundSvg } from './backgrounds';
import { Particles } from './particles';

export interface QuizStats {
  firstTry: number;
  total: number;
  learned: string[]; // id вопросов, на которые ответили (все — после повтора)
  mistakes: string[];
}

const BASE = import.meta.env.BASE_URL;
const pngAvailable = new Map<SpeakerId, Promise<boolean>>();
function hasPng(id: SpeakerId): Promise<boolean> {
  if (!pngAvailable.has(id)) {
    pngAvailable.set(
      id,
      new Promise((res) => {
        const img = new Image();
        img.onload = () => res(true);
        img.onerror = () => res(false);
        img.src = `${BASE}assets/portraits/${id}.png`;
      }),
    );
  }
  return pngAvailable.get(id)!;
}

const SIDE: Record<SpeakerId, 'left' | 'right'> = { hero: 'left', aksakal: 'right', zhangir: 'right' };
const BLIP: Record<SpeakerId, number> = { hero: 1.2, aksakal: 0.7, zhangir: 0.85 };

export class Cutscene {
  private root = el('div', 'cutscene');
  private bgWrap = el('div', 'cs-bg');
  private particles: Particles;
  private slots = { left: el('div', 'cs-portrait left'), right: el('div', 'cs-portrait right') };
  private slotSpeaker: Record<'left' | 'right', SpeakerId | null> = { left: null, right: null };
  private speed = el('div', 'cs-speedlines');
  private dialog = el('div', 'cs-dialog');
  private nameEl = el('div', 'cs-name');
  private textEl = el('div', 'cs-text');
  private nextBtn = el('button', 'cs-next', `<span class="btn-label">▶</span><span class="dwell-fill"></span>`);
  private optionsEl = el('div', 'cs-options');
  private flash = el('div', 'cs-flash');
  private verdict = el('div', 'cs-verdict');
  private chip = el('div', 'cs-chip');
  private advanceResolve: (() => void) | null = null;
  private typing: { done: boolean; finish: () => void } | null = null;
  private currentBg: BgId | null = null;

  constructor(parent: HTMLElement) {
    const canvas = el('canvas', 'cs-particles');
    this.particles = new Particles(canvas);
    this.nextBtn.dataset.dwell = '';
    this.dialog.append(this.nameEl, this.textEl, this.nextBtn);
    this.root.append(
      this.bgWrap, canvas, this.slots.left, this.slots.right, this.speed,
      el('div', 'cs-letterbox top'), el('div', 'cs-letterbox bottom'),
      this.dialog, this.optionsEl, this.chip, this.verdict, this.flash,
    );
    parent.appendChild(this.root);

    const advance = () => this.advance();
    this.dialog.addEventListener('click', advance);
    window.addEventListener('keydown', (e) => {
      if (!this.root.classList.contains('active')) return;
      if (e.key === ' ' || e.key === 'Enter') {
        e.preventDefault();
        advance();
      }
    });
  }

  private advance() {
    if (this.typing && !this.typing.done) {
      this.typing.finish();
      return;
    }
    const r = this.advanceResolve;
    this.advanceResolve = null;
    r?.();
  }

  private waitAdvance(autoAfter?: Promise<void>): Promise<void> {
    this.nextBtn.classList.add('ready');
    return new Promise<void>((resolve) => {
      this.advanceResolve = resolve;
      // В режиме камеры реплики листаются сами — после окончания текста и озвучки
      if (input.faceActive && autoAfter) {
        void autoAfter.then(() => wait(DIALOGUE.autoAdvanceDelayMs)).then(() => {
          if (this.advanceResolve === resolve) this.advance();
        });
      }
    }).finally(() => this.nextBtn.classList.remove('ready'));
  }

  async play(ch: Chapter, sceneId: keyof Chapter['scenes']): Promise<QuizStats> {
    const stats: QuizStats = { firstTry: 0, total: 0, learned: [], mistakes: [] };
    setPointerUI(true);
    this.root.classList.add('active');
    this.root.classList.remove('leaving');
    this.slotSpeaker = { left: null, right: null };
    this.slots.left.innerHTML = this.slots.right.innerHTML = '';
    this.slots.left.className = 'cs-portrait left';
    this.slots.right.className = 'cs-portrait right';
    this.dialog.classList.remove('show');
    await wait(400);

    for (const step of ch.scenes[sceneId]) await this.runStep(ch, step, stats);

    stopVoice();
    this.root.classList.add('leaving');
    await wait(700);
    this.root.classList.remove('active', 'leaving');
    this.particles.stop();
    this.currentBg = null;
    this.bgWrap.innerHTML = '';
    return stats;
  }

  private async runStep(ch: Chapter, step: Step, stats: QuizStats) {
    switch (step.type) {
      case 'bg':
        this.setBg(step.bg);
        await wait(500);
        break;
      case 'fx':
        await this.fx(step.fx);
        break;
      case 'line': {
        await this.showSpeaker(ch, step.speaker);
        const text = L(step.text);
        const voice = speak(step.id, text, step.speaker);
        await this.type(text, step.speaker);
        await this.waitAdvance(voice);
        stopVoice();
        break;
      }
      case 'question':
        await this.ask(ch, step.q, ch.questions[step.q], stats);
        break;
    }
  }

  private setBg(id: BgId) {
    if (this.currentBg === id) return;
    this.currentBg = id;
    const layer = el('div', 'cs-bg-layer', backgroundSvg(id));
    this.bgWrap.appendChild(layer);
    requestAnimationFrame(() => layer.classList.add('in'));
    const old = Array.from(this.bgWrap.children).slice(0, -1);
    setTimeout(() => old.forEach((o) => o.remove()), 1200);
    this.particles.start(id === 'yurt' ? 'dust' : 'embers');
  }

  private async showSpeaker(ch: Chapter, id: SpeakerId) {
    const side = SIDE[id];
    const other = side === 'left' ? 'right' : 'left';
    const slot = this.slots[side];
    if (this.slotSpeaker[side] !== id) {
      this.slotSpeaker[side] = id;
      slot.classList.remove('enter');
      const usePng = await hasPng(id);
      slot.innerHTML = usePng ? `<img src="${BASE}assets/portraits/${id}.png" alt="">` : portraitSvg(id);
      void slot.offsetWidth;
      slot.classList.add('enter');
      sfx.whoosh();
    }
    slot.classList.add('active');
    slot.classList.remove('dim');
    if (this.slotSpeaker[other]) {
      this.slots[other].classList.add('dim');
      this.slots[other].classList.remove('active');
    }
    this.nameEl.textContent = L(ch.speakers[id]);
    this.nameEl.dataset.side = side;
    this.dialog.classList.add('show');
  }

  private type(text: string, speaker: SpeakerId): Promise<void> {
    const slot = this.slots[SIDE[speaker]];
    slot.classList.add('talking');
    this.textEl.textContent = '';
    return new Promise((resolve) => {
      let i = 0;
      const state = {
        done: false,
        finish: () => {
          clearInterval(timer);
          this.textEl.textContent = text;
          state.done = true;
          slot.classList.remove('talking');
          resolve();
        },
      };
      this.typing = state;
      const timer = setInterval(() => {
        i += 1;
        this.textEl.textContent = text.slice(0, i);
        if (i % 2 === 0 && text[i] !== ' ') sfx.blip(BLIP[speaker]);
        if (i >= text.length) state.finish();
      }, 1000 / DIALOGUE.charsPerSecond);
    });
  }

  private async fx(kind: 'flash' | 'speedlines' | 'shake') {
    if (kind === 'flash') {
      this.flash.className = 'cs-flash white go';
      sfx.impact();
      await wait(500);
      this.flash.className = 'cs-flash';
    } else if (kind === 'speedlines') {
      this.speed.classList.add('go');
      sfx.whoosh();
      await wait(900);
      this.speed.classList.remove('go');
    } else {
      this.root.classList.add('shake');
      await wait(500);
      this.root.classList.remove('shake');
    }
  }

  private async showVerdict(text: string, kind: 'good' | 'bad') {
    this.verdict.textContent = text;
    this.verdict.dataset.text = text;
    this.verdict.className = `cs-verdict ${kind} go`;
    await wait(1300);
    this.verdict.className = 'cs-verdict';
  }

  private async ask(ch: Chapter, qid: string, q: Question, stats: QuizStats) {
    stats.total++;
    const order = shuffle([0, 1, 2, 3]);
    const disabled = new Set<number>();
    let attempts = 0;
    await this.showSpeaker(ch, q.speaker);

    for (;;) {
      const promptText = attempts === 0 ? L(q.prompt) : `${t('try_again')}: ${L(q.prompt)}`;
      const voice = speak(attempts === 0 ? qid : `${qid}_retry`, L(q.prompt), q.speaker);
      await this.type(promptText, q.speaker);
      void voice;
      const choice = await this.showOptions(q, order, disabled);
      attempts++;
      stopVoice();
      const card = this.optionsEl.querySelector<HTMLElement>(`[data-idx="${choice}"]`)!;

      if (choice === q.correct) {
        card.classList.add('correct');
        this.optionsEl.classList.add('resolved');
        sfx.correct();
        this.flash.className = 'cs-flash gold go';
        this.speed.classList.add('go', 'gold');
        if (attempts === 1) stats.firstTry++;
        stats.learned.push(qid);
        this.chip.innerHTML = `<span class="chip-rukh">${attempts === 1 ? `+1 ${t('rukh')}` : '✓'}</span> ${escapeHtml(L(q.fact))}`;
        this.chip.classList.add('show');
        await this.showVerdict(t('correct'), 'good');
        this.speed.classList.remove('go', 'gold');
        this.flash.className = 'cs-flash';
        await wait(900);
        this.chip.classList.remove('show');
        this.hideOptions();
        return;
      }

      // Ошибка → «искажение времени», объяснение Ақсақала, повтор
      card.classList.add('wrong');
      disabled.add(choice);
      if (attempts === 1) {
        stats.mistakes.push(qid);
        recordMistake(ch.id, qid);
      }
      sfx.wrong();
      this.root.classList.add('glitch');
      await this.showVerdict(t('wrong'), 'bad');
      this.root.classList.remove('glitch');
      this.hideOptions();
      await this.showSpeaker(ch, 'aksakal');
      const expl = L(q.explanation);
      const v = speak(`${qid}_expl`, expl, 'aksakal');
      await this.type(expl, 'aksakal');
      await this.waitAdvance(v);
      stopVoice();
      await this.showSpeaker(ch, q.speaker);
    }
  }

  private showOptions(q: Question, order: number[], disabled: Set<number>): Promise<number> {
    this.optionsEl.innerHTML = '';
    this.optionsEl.className = 'cs-options';
    const letters = ['A', 'B', 'C', 'D'];
    return new Promise((resolve) => {
      order.forEach((idx, pos) => {
        const b = el('button', 'cs-opt');
        b.dataset.idx = String(idx);
        b.style.setProperty('--i', String(pos));
        b.innerHTML = `<span class="cs-opt-letter">${letters[pos]}</span><span class="cs-opt-text">${escapeHtml(L(q.options[idx]))}</span><span class="dwell-fill"></span>`;
        if (disabled.has(idx)) {
          b.disabled = true;
          b.classList.add('wrong', 'old');
        } else {
          b.dataset.dwell = '';
          b.addEventListener('click', () => {
            if (this.optionsEl.classList.contains('locked')) return;
            this.optionsEl.classList.add('locked');
            sfx.ui();
            resolve(idx);
          });
        }
        this.optionsEl.appendChild(b);
      });
      requestAnimationFrame(() => this.optionsEl.classList.add('show'));
    });
  }

  private hideOptions() {
    this.optionsEl.classList.remove('show');
    setTimeout(() => {
      if (!this.optionsEl.classList.contains('show')) this.optionsEl.innerHTML = '';
    }, 400);
  }
}

function shuffle<T>(a: T[]): T[] {
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}
