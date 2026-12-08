import './style.css';
import Phaser from 'phaser';
import { GAME_H, GAME_W } from './config';
import { DungeonScene } from './game/DungeonScene';
import { initFlow } from './flow';
import { hud } from './ui/hud';
import { initDwell } from './ui/dwell';
import { initScreens } from './ui/screens';
import { initCamPreview } from './ui/camPreview';
import { unlockAudioOnGesture } from './audio/engine';
import { settings, onSettingsChange } from './save/state';
import './content'; // проверка контента при старте

const dungeon = new DungeonScene();
// Только в режиме разработки: доступ к сцене из консоли для отладки и автотестов
if (import.meta.env.DEV) (window as unknown as Record<string, unknown>).__qaqpa = { dungeon };

new Phaser.Game({
  type: Phaser.AUTO,
  parent: 'game',
  width: GAME_W,
  height: GAME_H,
  pixelArt: true,
  backgroundColor: '#0a0414',
  physics: { default: 'arcade', arcade: { debug: false } },
  audio: { noAudio: true }, // звук — свой (src/audio), Phaser-аудио не нужно
  scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
  scene: [dungeon],
});

const ui = document.getElementById('ui')!;
document.documentElement.lang = settings.lang;
onSettingsChange(() => (document.documentElement.lang = settings.lang));

unlockAudioOnGesture();
hud.mount(ui);
initScreens(ui);
initCamPreview(ui);
initDwell();

void (async () => {
  await document.fonts.ready.catch(() => undefined);
  await dungeon.ready;
  document.getElementById('boot')?.classList.add('done');
  initFlow(dungeon, ui);
})();
