import orbulakRaw from './orbulak.json';
import type { Chapter } from './types';

export const orbulak = orbulakRaw as unknown as Chapter;

// Простая проверка контента при запуске: ловим ошибки до того, как их увидит игрок
for (const [id, q] of Object.entries(orbulak.questions)) {
  if (q.options.length !== 4) console.error(`[content] ${id}: нужно ровно 4 варианта`);
  if (q.correct < 0 || q.correct > 3) console.error(`[content] ${id}: неверный индекс correct`);
  if (!q.source) console.error(`[content] ${id}: нет source`);
  if (!q.verified) console.warn(`[content] ${id}: не проверен по учебнику (verified:false)`);
}
for (const step of Object.values(orbulak.scenes).flat()) {
  if (step.type === 'question' && !orbulak.questions[step.q]) console.error(`[content] нет вопроса ${step.q}`);
}
