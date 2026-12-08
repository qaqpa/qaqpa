// Кинематографичная заставка главы / босса.
import { sfx } from '../audio/sfx';
import { el, wait } from '../ui/dom';

export async function titleCard(parent: HTMLElement, opts: { kicker: string; title: string; sub?: string; boss?: boolean }) {
  const card = el('div', `title-card${opts.boss ? ' boss' : ''}`);
  card.innerHTML = `
    <div class="tc-slash"></div>
    <div class="tc-kicker">${opts.kicker}</div>
    <div class="tc-title">${opts.title}</div>
    ${opts.sub ? `<div class="tc-sub">${opts.sub}</div>` : ''}
    <div class="tc-orn"></div>`;
  parent.appendChild(card);
  requestAnimationFrame(() => card.classList.add('go'));
  if (opts.boss) sfx.bossRoar();
  else sfx.impact();
  await wait(2600);
  card.classList.add('out');
  await wait(600);
  card.remove();
}
