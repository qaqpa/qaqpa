// HUD поверх боя (DOM): сердца, Рух, зал, полоса босса, подсказки.
import { t } from '../i18n';
import { button, el } from './dom';
import { setPointerUI } from './dwell';

const HEART_SVG = (full: boolean) =>
  `<svg viewBox="0 0 7 6" class="heart ${full ? 'full' : 'empty'}"><path d="M1 0h2v1h1V0h2v1h1v2H6v1H5v1H4v1H3V5H2V4H1V3H0V1h1z"/></svg>`;

class Hud {
  root = el('div', 'hud');
  private hearts = el('div', 'hud-hearts');
  private rukh = el('div', 'hud-rukh');
  private room = el('div', 'hud-room');
  private boss = el('div', 'hud-boss');
  private hint = el('div', 'hud-hint');
  private toastEl = el('div', 'hud-toast');
  private death = el('div', 'death');

  mount(parent: HTMLElement) {
    const top = el('div', 'hud-top');
    top.append(this.hearts, this.rukh, this.room);
    this.boss.innerHTML = `<div class="hud-boss-name"></div><div class="hud-boss-bar"><div class="hud-boss-fill"></div></div>`;
    this.root.append(top, this.boss, this.hint, this.toastEl);
    parent.append(this.root, this.death);
  }

  show(on: boolean) {
    this.root.classList.toggle('show', on);
  }

  setHp(hp: number, max: number) {
    this.hearts.innerHTML = Array.from({ length: max }, (_, i) => HEART_SVG(i < hp)).join('');
  }

  setRukh(n: number) {
    this.rukh.innerHTML = n > 0 ? `<span class="flame">✦</span> ${t('rukh')} ×${n}` : '';
  }

  setRoom(text: string) {
    this.room.textContent = text;
  }

  setBoss(name: string | null, frac = 1) {
    this.boss.classList.toggle('show', name !== null);
    if (name) (this.boss.querySelector('.hud-boss-name') as HTMLElement).textContent = name;
    (this.boss.querySelector('.hud-boss-fill') as HTMLElement).style.width = `${Math.max(0, frac) * 100}%`;
  }

  setHint(text: string) {
    this.hint.textContent = text;
    this.hint.classList.remove('fade');
    void this.hint.offsetWidth;
    this.hint.classList.add('fade');
  }

  toast(text: string) {
    this.toastEl.textContent = text;
    this.toastEl.classList.remove('go');
    void this.toastEl.offsetWidth;
    this.toastEl.classList.add('go');
  }

  /** Экран «Ты пал…» — без game over, сразу новая попытка */
  showDeath(onRetry: () => void) {
    this.death.innerHTML = `<div class="death-title">${t('fell_title')}</div><div class="death-text">${t('fell_text')}</div>`;
    this.death.appendChild(
      button(t('retry'), () => {
        this.death.classList.remove('show');
        setPointerUI(false);
        onRetry();
      }, 'btn btn-primary'),
    );
    this.death.classList.add('show');
    setPointerUI(true);
  }
}

export const hud = new Hud();
