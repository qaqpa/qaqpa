// Экраны меню (DOM). Все кнопки крупные и нажимаются задержкой взгляда.
import { L, LANG_LABEL, t } from '../i18n';
import { progress, saveSettings, settings, type ControlMode, type Lang } from '../save/state';
import { orbulak } from '../content';
import { tracker } from '../face/FaceTracker';
import { sfx } from '../audio/sfx';
import { setMusic } from '../audio/music';
import { button, el, escapeHtml, wait } from './dom';
import { setPointerUI } from './dwell';
import { attachPreview, detachToMini } from './camPreview';
import type { QuizStats } from '../cutscene/Cutscene';

let layer: HTMLElement;
let current: HTMLElement | null = null;

export function initScreens(parent: HTMLElement) {
  layer = el('div', 'screens');
  parent.appendChild(layer);
}

function show(screen: HTMLElement) {
  setPointerUI(true);
  const old = current;
  current = screen;
  layer.appendChild(screen);
  requestAnimationFrame(() => screen.classList.add('in'));
  if (old) {
    old.classList.remove('in');
    setTimeout(() => old.remove(), 350);
  }
}

export function hideScreens() {
  if (current) {
    const old = current;
    old.classList.remove('in');
    setTimeout(() => old.remove(), 350);
    current = null;
  }
}

const withSfx = (fn: () => void) => () => {
  sfx.ui();
  fn();
};

// ───────────── Главное меню ─────────────
export function showMenu(actions: { play: () => void }) {
  setMusic('calm');
  const s = el('div', 'screen menu');
  s.innerHTML = `
    <div class="menu-portal"><div class="ring r1"></div><div class="ring r2"></div><div class="ring r3"></div></div>
    <div class="logo">
      <div class="logo-q" data-text="QAQPA">QAQPA</div>
      <div class="logo-sub">${t('title_sub')}</div>
    </div>
    <div class="tagline">${t('tagline')}</div>`;
  const btns = el('div', 'menu-buttons');
  btns.append(
    button(`⚔ ${t('play')}`, withSfx(actions.play), 'btn btn-primary btn-big'),
    button(`⚙ ${t('settings')}`, withSfx(() => showSettings(() => showMenu(actions))), 'btn'),
    button(`📜 ${t('shezhire')}`, withSfx(() => showShezhire(() => showMenu(actions))), 'btn'),
  );
  const langs = el('div', 'lang-row');
  (['kk', 'ru', 'en'] as Lang[]).forEach((lg) => {
    const b = button(LANG_LABEL[lg], withSfx(() => {
      saveSettings({ lang: lg });
      showMenu(actions);
    }), `btn btn-chip${settings.lang === lg ? ' selected' : ''}`);
    langs.appendChild(b);
  });
  s.append(btns, langs, el('div', 'beta', t('beta_note')));
  show(s);
}

// ───────────── Настройки ─────────────
export function showSettings(back: () => void) {
  const s = el('div', 'screen settings');
  s.innerHTML = `<h2 class="screen-title">${t('settings')}</h2>`;
  const grid = el('div', 'settings-grid');

  const row = <V>(label: string, options: [V, string][], get: () => V, set: (v: V) => void) => {
    const r = el('div', 'set-row');
    r.innerHTML = `<div class="set-label">${label}</div>`;
    const opts = el('div', 'set-opts');
    options.forEach(([v, text]) => {
      const b = button(text, withSfx(() => {
        set(v);
        showSettings(back);
      }), `btn btn-opt${get() === v ? ' selected' : ''}`);
      opts.appendChild(b);
    });
    r.appendChild(opts);
    grid.appendChild(r);
  };

  row<Lang>(t('language'), [['kk', LANG_LABEL.kk], ['ru', LANG_LABEL.ru], ['en', LANG_LABEL.en]], () => settings.lang, (v) => saveSettings({ lang: v }));
  row<ControlMode>(t('control'), [['keyboard', t('control_keyboard')], ['head', t('control_head')], ['headEyes', t('control_headEyes')]], () => settings.control, (v) => saveSettings({ control: v }));
  row<boolean>(t('auto_attack'), [[true, t('on')], [false, t('off')]], () => settings.autoAttack, (v) => saveSettings({ autoAttack: v }));
  row<number>(t('speed'), [[0.5, '50%'], [0.75, '75%'], [1, '100%']], () => settings.speed, (v) => saveSettings({ speed: v }));
  row<'low' | 'mid' | 'high'>(t('sensitivity'), [['low', t('low')], ['mid', t('mid')], ['high', t('high')]], () => settings.sensitivity, (v) => saveSettings({ sensitivity: v }));
  row<boolean>(t('voice'), [[true, t('on')], [false, t('off')]], () => settings.voice, (v) => saveSettings({ voice: v }));
  row<boolean>(t('music'), [[true, t('on')], [false, t('off')]], () => settings.music, (v) => {
    saveSettings({ music: v });
    setMusic(v ? 'calm' : 'off');
  });

  s.append(grid, button(`← ${t('back')}`, withSfx(back), 'btn btn-primary'));
  show(s);
}

// ───────────── Калибровка камеры ─────────────
/** Возвращает true, если камера готова; false — играем с клавиатуры */
export function showCalibration(): Promise<boolean> {
  return new Promise((resolve) => {
    const s = el('div', 'screen calib');
    s.innerHTML = `
      <h2 class="screen-title">${t('calib_title')}</h2>
      <div class="calib-stage"><div class="calib-dot"><svg viewBox="0 0 40 40"><circle class="calib-ring" cx="20" cy="20" r="17"/></svg></div></div>
      <div class="calib-status">${t('calib_loading')}</div>
      <div class="privacy">🔒 ${t('calib_privacy')}</div>
      <div class="calib-buttons"></div>
      <div class="calib-skip"></div>`;
    show(s);
    const stage = s.querySelector<HTMLElement>('.calib-stage')!;
    const status = s.querySelector<HTMLElement>('.calib-status')!;
    const ring = s.querySelector<SVGCircleElement>('.calib-ring')!;
    const btns = s.querySelector<HTMLElement>('.calib-buttons')!;
    attachPreview(stage);

    let finished = false;
    const finish = (ok: boolean) => {
      if (finished) return;
      finished = true;
      detachToMini();
      resolve(ok);
    };
    // Запасной выход: лицо не распознаётся — играем с клавиатуры
    s.querySelector('.calib-skip')!.appendChild(
      button(t('calib_skip'), withSfx(() => {
        saveSettings({ control: 'keyboard' });
        finish(false);
      }), 'btn btn-chip'),
    );

    const run = async () => {
      btns.innerHTML = '';
      const ok = await tracker.start();
      if (!ok) {
        status.textContent = t('calib_error');
        saveSettings({ control: 'keyboard' });
        btns.appendChild(button(t('continue'), withSfx(() => finish(false)), 'btn btn-primary'));
        return;
      }
      stage.classList.add('live');
      status.textContent = t('calib_look');
      await wait(900);
      while (!tracker.hasFace && !finished) {
        status.textContent = t('calib_noface');
        await wait(300);
      }
      if (finished) return;
      status.textContent = t('calib_hold');
      stage.classList.add('measuring');
      const good = await tracker.calibrate(undefined, (p) => ring.style.setProperty('--p', String(p)));
      stage.classList.remove('measuring');
      if (!good) {
        status.textContent = t('calib_noface');
        btns.appendChild(button(t('calib_again'), withSfx(run), 'btn'));
        return;
      }
      sfx.correct();
      status.textContent = t('calib_done');
      btns.append(
        button(t('calib_again'), withSfx(run), 'btn'),
        button(`${t('continue')} →`, withSfx(() => finish(true)), 'btn btn-primary'),
      );
    };
    void run();
  });
}

// ───────────── Шежіре (блокнот ошибок) ─────────────
export function showShezhire(back: () => void) {
  const s = el('div', 'screen shezhire');
  s.innerHTML = `<h2 class="screen-title">${t('shezhire_title')}</h2>`;
  const list = el('div', 'shz-list');
  if (!progress.shezhire.length) list.innerHTML = `<div class="shz-empty">${t('shezhire_empty')}</div>`;
  for (const m of progress.shezhire) {
    const q = orbulak.questions[m.questionId];
    if (!q) continue;
    const card = el('div', 'shz-card');
    card.innerHTML = `
      <div class="shz-q">${escapeHtml(L(q.prompt))}</div>
      <div class="shz-a">✓ ${escapeHtml(L(q.options[q.correct]))}</div>
      <div class="shz-e">${escapeHtml(L(q.explanation))}</div>
      <div class="shz-count">×${m.count}</div>`;
    list.appendChild(card);
  }
  s.append(list, button(`← ${t('back')}`, withSfx(back), 'btn btn-primary'));
  show(s);
}

// ───────────── Результаты главы ─────────────
export function showResults(stats: QuizStats, actions: { again: () => void; menu: () => void }) {
  const ratio = stats.total ? stats.firstTry / stats.total : 0;
  const stars = ratio >= 0.83 ? 3 : ratio >= 0.5 ? 2 : 1;
  const prev = progress.chaptersDone[orbulak.id];
  progress.chaptersDone[orbulak.id] = {
    stars: Math.max(stars, prev?.stars ?? 0),
    best: Math.max(stats.firstTry, prev?.best ?? 0),
    total: stats.total,
  };
  localStorage.setItem('qaqpa.progress.v1', JSON.stringify(progress));

  const s = el('div', 'screen results');
  const facts = Object.values(orbulak.questions)
    .map((q) => `<li><span class="fact-topic">${escapeHtml(L(q.entTopic))}</span>${escapeHtml(L(q.fact))}</li>`)
    .join('');
  s.innerHTML = `
    <div class="res-kicker">${escapeHtml(L(orbulak.title))} · ${orbulak.year}</div>
    <h2 class="screen-title">${t('res_title')}</h2>
    <div class="stars">${[1, 2, 3].map((i) => `<span class="star ${i <= stars ? 'on' : ''}" style="--i:${i}">★</span>`).join('')}</div>
    <div class="res-stats">
      <div class="res-stat"><b>${stats.firstTry}/${stats.total}</b><span>${t('res_correct')}</span></div>
      <div class="res-stat"><b>✦ ${stats.firstTry}</b><span>${t('res_rukh')}</span></div>
    </div>
    <div class="res-learned"><h3>${t('res_learned')}:</h3><ul>${facts}</ul></div>
    <div class="res-next">🔒 ${t('res_next')} — <i>${t('res_soon')}</i></div>`;
  const btns = el('div', 'res-buttons');
  btns.append(
    button(`↻ ${t('play')}`, withSfx(actions.again), 'btn'),
    button(t('main_menu'), withSfx(actions.menu), 'btn btn-primary'),
  );
  s.appendChild(btns);
  show(s);
  sfx.correct();
}
