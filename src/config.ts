// Все игровые константы и параметры доступности — только здесь.

export const GAME_W = 480;
export const GAME_H = 270;
export const TILE = 16;

export const PLAYER = {
  speed: 92,
  maxHp: 6,
  fireCooldown: 0.3, // c
  arrowSpeed: 270,
  arrowDamage: 1,
  dashSpeed: 260,
  dashTime: 0.16,
  dashCooldown: 0.7,
  invulnTime: 0.9,
  autoAimRange: 230,
};

export const ENEMIES = {
  wisp: { hp: 3, speed: 46, damage: 1 },
  archer: { hp: 3, speed: 38, keepDistance: 110, fireEvery: 2.1, bulletSpeed: 95 },
  boss: { hp: 90, speed: 26, burstEvery: 2.6, bulletSpeed: 85 },
};

/** «Рух»: бонусы за ответы с первой попытки */
export const RUKH = {
  damagePerPoint: 0.12, // +12% урона за каждый пункт
  heartsPerTwoPoints: 1, // +1 сердце за каждые 2 пункта
};

export const FACE = {
  calibrationMs: 2500,
  /** мёртвая зона джойстика головой (доли от полного отклонения) */
  deadZone: 0.22,
  /** сглаживание (0..1, больше = плавнее, но медленнее) */
  smoothing: 0.6,
  /** отклонение головы, дающее полный ход; умножается на чувствительность */
  yawRange: 0.16,
  pitchRange: 0.1,
  /** режим «голова + глаза»: смещение зрачка (доли ширины глаза) и blendshape взгляда вверх/вниз, дающие полный ход */
  eyeRangeX: 0.07,
  eyeRangeY: 0.35,
  /** выбор задержкой взгляда */
  dwellMs: 1400,
  dwellCooldownMs: 900,
  /** жест «открыть рот» = подтвердить */
  jawOpenThreshold: 0.45,
  jawHoldMs: 350,
};

export const SENSITIVITY: Record<'low' | 'mid' | 'high', number> = { low: 0.7, mid: 1, high: 1.45 };

export const DIALOGUE = {
  charsPerSecond: 42,
  autoAdvanceDelayMs: 1700,
};
