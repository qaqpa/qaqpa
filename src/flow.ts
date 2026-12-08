// Сценарий главы: меню → (калибровка) → интро → 3 зала → совет с Жангир ханом → босс → финал → результаты.
import type { DungeonScene } from './game/DungeonScene';
import { ROOMS } from './game/DungeonScene';
import { Cutscene } from './cutscene/Cutscene';
import { titleCard } from './cutscene/titleCard';
import { orbulak } from './content';
import { L, t } from './i18n';
import { setMusic } from './audio/music';
import { usesCamera } from './save/state';
import { tracker } from './face/FaceTracker';
import { setPointerUI } from './ui/dwell';
import { hideScreens, showCalibration, showMenu, showResults } from './ui/screens';

let dungeon: DungeonScene;
let cutscene: Cutscene;
let overlay: HTMLElement;
let running = false;

export function initFlow(scene: DungeonScene, ui: HTMLElement) {
  dungeon = scene;
  overlay = ui;
  cutscene = new Cutscene(ui);
  toMenu();
}

function toMenu() {
  running = false;
  dungeon.showAttract();
  showMenu({ play: () => void playChapter() });
}

async function playChapter() {
  if (running) return;
  running = true;

  if (usesCamera() && tracker.state !== 'ready') await showCalibration();
  hideScreens();

  setMusic('calm');
  await cutscene.play(orbulak, 'intro');
  await titleCard(overlay, { kicker: 'I · 1643', title: L(orbulak.title), sub: t('title_sub') });

  setMusic('battle');
  setPointerUI(false);
  for (let i = 0; i < ROOMS.length; i++) await dungeon.runRoom(i);

  setMusic('calm');
  const stats = await cutscene.play(orbulak, 'council');

  await titleCard(overlay, { kicker: '⚔', title: t('boss_name'), sub: `${t('rukh')} ×${stats.firstTry}`, boss: true });
  setMusic('boss');
  setPointerUI(false);
  await dungeon.runBoss(stats.firstTry);

  setMusic('calm');
  await cutscene.play(orbulak, 'outro');

  dungeon.showAttract();
  showResults(stats, {
    again: () => {
      running = false;
      void playChapter();
    },
    menu: toMenu,
  });
}
