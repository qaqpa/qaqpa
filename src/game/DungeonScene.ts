// Боевая часть: залы-рогалик, волны Искажений, қақпа между залами, босс.
import Phaser from 'phaser';
import { ENEMIES, GAME_H, GAME_W, PLAYER, RUKH } from '../config';
import { input } from '../input/InputManager';
import { settings } from '../save/state';
import { sfx } from '../audio/sfx';
import { hud } from '../ui/hud';
import { t } from '../i18n';
import { makeFloor, makeTextures, rng } from './textures';

type Kind = 'wisp' | 'archer' | 'boss';
interface Wave { wisp?: number; archer?: number }
interface RoomDef { seed: number; waves: Wave[] }

export const ROOMS: RoomDef[] = [
  { seed: 11, waves: [{ wisp: 3 }, { wisp: 4 }] },
  { seed: 23, waves: [{ wisp: 3, archer: 1 }, { wisp: 2, archer: 2 }] },
  { seed: 37, waves: [{ wisp: 4, archer: 1 }, { wisp: 3, archer: 2 }, { wisp: 4, archer: 2 }] },
];

/** Приведение типов в колбэках Arcade-физики (там объединение тел/тайлов) */
const as = <T>(o: unknown) => o as T;

const ARENA = { x0: 14, y0: 40, x1: GAME_W - 14, y1: GAME_H - 14 };

class Enemy extends Phaser.Physics.Arcade.Sprite {
  hp: number;
  maxHp: number;
  knockT = 0;
  fireT: number;
  t = Math.random() * 10;
  shadow: Phaser.GameObjects.Image;
  glow: Phaser.GameObjects.Image;
  // босс
  burstT = 2;
  spiralT = 0;
  spiralA = 0;
  summonT = 6;
  aimT = 3;
  phase = 1;

  constructor(scene: Phaser.Scene, x: number, y: number, public kind: Kind, hpMul = 1) {
    super(scene, x, y, `${kind}0`);
    const base = kind === 'boss' ? ENEMIES.boss.hp : ENEMIES[kind].hp;
    this.hp = this.maxHp = Math.round(base * hpMul);
    this.fireT = 1 + Math.random() * 1.5;
    this.shadow = scene.add.image(x, y, 'shadow').setScale(kind === 'boss' ? 3.4 : 1);
    this.glow = scene.add
      .image(x, y, 'soft')
      .setBlendMode(Phaser.BlendModes.ADD)
      .setTint(kind === 'archer' ? 0xff7a30 : kind === 'boss' ? 0xff2050 : 0xb040ff)
      .setAlpha(0.35)
      .setScale(kind === 'boss' ? 3.2 : 1);
  }

  cleanup() {
    this.shadow.destroy();
    this.glow.destroy();
    this.destroy();
  }
}

export class DungeonScene extends Phaser.Scene {
  private player!: Phaser.Physics.Arcade.Sprite;
  private bow!: Phaser.GameObjects.Image;
  private pShadow!: Phaser.GameObjects.Image;
  private enemies!: Phaser.Physics.Arcade.Group;
  private arrows!: Phaser.Physics.Arcade.Group;
  private bullets!: Phaser.Physics.Arcade.Group;
  private pickups!: Phaser.Physics.Arcade.Group;
  private obstacles!: Phaser.Physics.Arcade.StaticGroup;
  private deco: Phaser.GameObjects.GameObject[] = [];
  private floor?: Phaser.GameObjects.Image;
  private sparks!: Phaser.GameObjects.Particles.ParticleEmitter;
  private dust!: Phaser.GameObjects.Particles.ParticleEmitter;
  private gate!: { frame: Phaser.GameObjects.Image; portal: Phaser.GameObjects.Image; barrier: Phaser.GameObjects.Image; glow: Phaser.GameObjects.Image; zone: Phaser.GameObjects.Zone; open: boolean };

  private mode: 'attract' | 'room' | 'boss' | 'idle' = 'idle';
  private hp: number = PLAYER.maxHp;
  private maxHp: number = PLAYER.maxHp;
  private invuln = 0;
  private fireT = 0;
  private dashT = 0;
  private dashCd = 0;
  private dashDir = { x: 1, y: 0 };
  private aim = 0;
  private waves: Wave[] = [];
  private waveIdx = 0;
  private pendingSpawns = 0;
  private roomIdx = 0;
  private rukh = 0;
  private dead = false;
  private exiting = false;
  private resolveRun: (() => void) | null = null;
  private readyResolve!: () => void;
  readonly ready = new Promise<void>((r) => (this.readyResolve = r));

  constructor() {
    super('dungeon');
  }

  create() {
    makeTextures(this);
    this.anims.create({ key: 'walk', frames: [{ key: 'player1' }, { key: 'player2' }], frameRate: 8, repeat: -1 });
    (['wisp', 'archer', 'boss'] as Kind[]).forEach((k) =>
      this.anims.create({ key: `${k}-float`, frames: [{ key: `${k}0` }, { key: `${k}1` }], frameRate: 4, repeat: -1 }),
    );

    this.obstacles = this.physics.add.staticGroup();
    this.enemies = this.physics.add.group();
    this.arrows = this.physics.add.group();
    this.bullets = this.physics.add.group();
    this.pickups = this.physics.add.group();

    this.pShadow = this.add.image(0, 0, 'shadow');
    this.player = this.physics.add.sprite(60, GAME_H / 2, 'player0');
    (this.player.body as Phaser.Physics.Arcade.Body).setSize(8, 6).setOffset(4, 10);
    this.player.setCollideWorldBounds(true);
    this.bow = this.add.image(0, 0, 'bow').setOrigin(0.2, 0.5);
    this.physics.world.setBounds(ARENA.x0, ARENA.y0 - 8, ARENA.x1 - ARENA.x0, ARENA.y1 - ARENA.y0 + 8);

    this.physics.add.collider(this.player, this.obstacles);
    this.physics.add.collider(this.enemies, this.obstacles);
    this.physics.add.collider(this.enemies, this.enemies);
    this.physics.add.collider(this.arrows, this.obstacles, (a) => this.arrowBurst(as<Phaser.Physics.Arcade.Image>(a)));
    this.physics.add.collider(this.bullets, this.obstacles, (b) => as<Phaser.GameObjects.GameObject>(b).destroy());
    this.physics.add.overlap(this.arrows, this.enemies, (a, e) => this.onArrowHit(as<Phaser.Physics.Arcade.Image>(a), as<Enemy>(e)));
    this.physics.add.overlap(this.player, this.enemies, (_p, e) => this.hurtPlayer(as<Enemy>(e).x, as<Enemy>(e).y));
    this.physics.add.overlap(this.player, this.bullets, (_p, b) => {
      const bb = as<Phaser.Physics.Arcade.Image>(b);
      if (this.hurtPlayer(bb.x, bb.y)) bb.destroy();
    });
    this.physics.add.overlap(this.player, this.pickups, (_p, h) => {
      as<Phaser.GameObjects.GameObject>(h).destroy();
      this.hp = Math.min(this.maxHp, this.hp + 1);
      hud.setHp(this.hp, this.maxHp);
      sfx.gate();
    });

    // Қақпа
    const gx = GAME_W - 22, gy = GAME_H / 2 + 6;
    this.gate = {
      glow: this.add.image(gx, gy, 'soft').setBlendMode(Phaser.BlendModes.ADD).setScale(2.2, 3).setTint(0xff3080).setAlpha(0.35),
      barrier: this.add.image(gx, gy + 4, 'barrier'),
      portal: this.add.image(gx, gy + 4, 'portal').setBlendMode(Phaser.BlendModes.ADD).setVisible(false),
      frame: this.add.image(gx, gy, 'gate'),
      zone: this.add.zone(gx - 4, gy + 4, 16, 34),
      open: false,
    };
    this.physics.add.existing(this.gate.zone, true);
    this.tweens.add({ targets: this.gate.barrier, alpha: { from: 0.6, to: 1 }, duration: 500, yoyo: true, repeat: -1 });
    this.tweens.add({ targets: this.gate.portal, scaleX: { from: 0.9, to: 1.1 }, duration: 700, yoyo: true, repeat: -1 });
    this.physics.add.overlap(this.player, this.gate.zone, () => this.enterGate());

    // Частицы
    this.sparks = this.add.particles(0, 0, 'px', {
      speed: { min: 30, max: 110 }, lifespan: { min: 250, max: 600 }, scale: { start: 1, end: 0 },
      blendMode: 'ADD', emitting: false,
    });
    this.sparks.setDepth(9000);
    this.dust = this.add.particles(0, 0, 'px', {
      x: { min: 0, max: GAME_W }, y: { min: 30, max: GAME_H }, lifespan: 6000, speedX: { min: -6, max: 6 }, speedY: { min: -8, max: -2 },
      scale: { start: 0.5, end: 0.2 }, alpha: { start: 0, end: 0.7, ease: 'Sine.easeInOut' }, tint: [0xffe0a0, 0xfff4d0, 0xffb070],
      frequency: 140, blendMode: 'ADD',
    });
    this.dust.setDepth(9500);

    this.add.image(0, 0, 'sunlight').setOrigin(0).setBlendMode(Phaser.BlendModes.ADD).setDepth(9600).setAlpha(0.8);
    this.add.image(0, 0, 'vignette').setOrigin(0).setDepth(9700);

    this.buildRoom(ROOMS[0].seed, false);
    this.setMode('attract');
    for (let i = 0; i < 4; i++) this.spawnEnemy(i % 3 === 2 ? 'archer' : 'wisp', 160 + i * 60, 80 + (i % 2) * 100, true);
    this.readyResolve();
  }

  // ───────────── публичное API для flow ─────────────

  /** Пройти зал: Promise завершается, когда игрок вошёл в открытую қақпа */
  runRoom(idx: number): Promise<void> {
    this.roomIdx = idx;
    if (idx === 0) this.rukh = 0;
    return new Promise((resolve) => {
      this.resolveRun = resolve;
      this.startRoom();
    });
  }

  /** Бой с боссом. rukh — ответы с первой попытки */
  runBoss(rukh: number): Promise<void> {
    this.rukh = rukh;
    return new Promise((resolve) => {
      this.resolveRun = resolve;
      this.startBoss();
    });
  }

  showAttract() {
    this.cameras.main.resetFX();
    this.cameras.main.fadeIn(500);
    this.clearActors();
    this.buildRoom(ROOMS[0].seed, false);
    this.setMode('attract');
    for (let i = 0; i < 4; i++) this.spawnEnemy(i % 3 === 2 ? 'archer' : 'wisp', 160 + i * 60, 80 + (i % 2) * 100, true);
  }

  // ───────────── залы ─────────────

  private setMode(m: typeof this.mode) {
    this.mode = m;
    const playing = m === 'room' || m === 'boss';
    this.player.setVisible(playing);
    this.bow.setVisible(playing);
    this.pShadow.setVisible(playing);
    (this.player.body as Phaser.Physics.Arcade.Body).enable = playing;
    this.applySpeed();
  }

  private applySpeed() {
    const s = settings.speed;
    this.physics.world.timeScale = 1 / s;
    this.time.timeScale = s;
    this.tweens.timeScale = s;
    this.anims.globalTimeScale = s;
  }

  private startRoom() {
    this.cameras.main.fadeOut(0);
    this.clearActors();
    const def = ROOMS[this.roomIdx];
    this.buildRoom(def.seed, false);
    this.maxHp = PLAYER.maxHp;
    this.resetPlayer();
    this.setMode('room');
    this.waves = def.waves;
    this.waveIdx = 0;
    this.gateOpen(false);
    hud.show(true);
    hud.setRoom(`${t('room')} ${this.roomIdx + 1}/${ROOMS.length}`);
    hud.setBoss(null);
    hud.setRukh(this.rukh);
    hud.setHint(input.faceActive ? t('hint_face') : t('hint_keyboard'));
    this.cameras.main.fadeIn(450);
    this.time.delayedCall(700, () => this.nextWave());
  }

  private startBoss() {
    this.cameras.main.fadeOut(0);
    this.clearActors();
    this.buildRoom(77, true);
    this.maxHp = PLAYER.maxHp + Math.floor(this.rukh / 2) * RUKH.heartsPerTwoPoints;
    this.resetPlayer();
    this.setMode('boss');
    this.gateOpen(false);
    this.gate.frame.setVisible(false);
    this.gate.barrier.setVisible(false);
    this.gate.glow.setVisible(false);
    hud.show(true);
    hud.setRoom('');
    hud.setRukh(this.rukh);
    this.cameras.main.fadeIn(600);
    this.time.delayedCall(800, () => {
      const b = this.spawnEnemy('boss', GAME_W - 90, GAME_H / 2, true);
      b.setScale(0);
      this.tweens.add({ targets: b, scale: 3, duration: 900, ease: 'Back.easeOut' });
      this.cameras.main.shake(600, 0.01);
      hud.setBoss(t('boss_name'), 1);
    });
  }

  private resetPlayer() {
    this.hp = this.maxHp;
    this.dead = false;
    this.exiting = false;
    this.invuln = 0;
    this.player.setPosition(48, GAME_H / 2 + 10).setVelocity(0).clearTint().setAlpha(1).setScale(1);
    hud.setHp(this.hp, this.maxHp);
  }

  private clearActors() {
    this.enemies.getChildren().slice().forEach((e) => (e as Enemy).cleanup());
    this.arrows.clear(true, true);
    this.bullets.clear(true, true);
    this.pickups.clear(true, true);
    this.pendingSpawns = 0;
  }

  private buildRoom(seed: number, boss: boolean) {
    this.deco.forEach((d) => d.destroy());
    this.deco = [];
    this.obstacles.clear(true, true);
    const key = `floor-${seed}`;
    if (!this.textures.exists(key)) makeFloor(this, key, seed, boss);
    this.floor?.destroy();
    this.floor = this.add.image(0, 0, key).setOrigin(0).setDepth(-1000);

    // ели на скале
    const r = rng(seed * 3);
    for (let x = 6; x < GAME_W; x += 14 + Math.floor(r() * 18)) {
      const tr = this.add.image(x, 12 + r() * 10, 'tree').setOrigin(0.5, 1).setScale(0.7 + r() * 0.3);
      tr.setDepth(-500 + tr.y);
      this.deco.push(tr);
    }

    if (boss) {
      // частокол у окопа с проходами
      for (let y = 46; y < GAME_H - 20; y += 16) {
        if (Math.abs(y - GAME_H / 2) < 22 || Math.abs(y - 70) < 8 || Math.abs(y - 205) < 8) continue;
        const s = this.obstacles.create(128, y, 'stake') as Phaser.Physics.Arcade.Sprite;
        s.setDepth(y + 8).refreshBody();
        (s.body as Phaser.Physics.Arcade.StaticBody).setSize(8, 8).setOffset(1, 10);
      }
      return;
    }
    // скалы и ели как укрытия
    let placed = 0, tries = 0;
    while (placed < 6 && tries++ < 80) {
      const x = 90 + r() * (GAME_W - 180), y = 64 + r() * (GAME_H - 100);
      if (Math.abs(y - GAME_H / 2) < 26 && x > GAME_W - 120) continue; // проход к қақпа
      const isTree = r() > 0.55;
      const o = this.obstacles.create(x, y, isTree ? 'tree' : 'rock') as Phaser.Physics.Arcade.Sprite;
      o.setOrigin(0.5, isTree ? 0.9 : 0.6).setDepth(y).refreshBody();
      const body = o.body as Phaser.Physics.Arcade.StaticBody;
      if (isTree) body.setSize(8, 6).setOffset(6, 26);
      else body.setSize(14, 7).setOffset(2, 5);
      placed++;
    }
  }

  private nextWave() {
    if (this.mode !== 'room') return;
    const w = this.waves[this.waveIdx++];
    if (!w) return;
    const list: Kind[] = [...Array(w.wisp ?? 0).fill('wisp'), ...Array(w.archer ?? 0).fill('archer')];
    list.forEach((k, i) => this.time.delayedCall(i * 220, () => this.telegraphSpawn(k)));
  }

  private telegraphSpawn(kind: Kind) {
    let x = 0, y = 0;
    for (let i = 0; i < 20; i++) {
      x = Phaser.Math.Between(150, ARENA.x1 - 40);
      y = Phaser.Math.Between(ARENA.y0 + 16, ARENA.y1 - 16);
      if (Phaser.Math.Distance.Between(x, y, this.player.x, this.player.y) > 100) break;
    }
    this.pendingSpawns++;
    const ring = this.add.image(x, y + 6, 'spawn').setScale(0.2).setDepth(y - 1);
    this.tweens.add({ targets: ring, scale: 1.4, alpha: { from: 1, to: 0.6 }, duration: 650 });
    this.time.delayedCall(700, () => {
      ring.destroy();
      this.pendingSpawns--;
      if (this.mode !== 'room' && this.mode !== 'boss') return;
      const e = this.spawnEnemy(kind, x, y);
      e.setScale(0.3);
      this.tweens.add({ targets: e, scale: 1, duration: 260, ease: 'Back.easeOut' });
      this.sparks.explode(10, x, y);
    });
  }

  private spawnEnemy(kind: Kind, x: number, y: number, immediate = false): Enemy {
    const e = new Enemy(this, x, y, kind);
    this.add.existing(e);
    this.enemies.add(e);
    e.play(`${kind}-float`);
    const body = e.body as Phaser.Physics.Arcade.Body;
    if (kind === 'boss') body.setCircle(7, 1, 6);
    else body.setCircle(5, 3, 4);
    body.setBounce(0.2);
    if (immediate) e.setScale(1);
    return e;
  }

  private gateOpen(open: boolean) {
    const g = this.gate;
    g.open = open;
    g.frame.setVisible(true);
    g.barrier.setVisible(!open);
    g.portal.setVisible(open);
    g.glow.setVisible(true).setTint(open ? 0x60b0ff : 0xff3080);
    if (open) {
      sfx.gate();
      hud.toast(t('gate_open'));
      this.sparks.explode(30, g.frame.x, g.frame.y);
    }
  }

  private enterGate() {
    if (!this.gate.open || this.exiting || this.mode !== 'room') return;
    this.exiting = true;
    sfx.whoosh();
    this.player.setVelocity(0);
    this.tweens.add({ targets: this.player, scale: 0, alpha: 0, duration: 380 });
    this.cameras.main.flash(250, 200, 230, 255);
    this.cameras.main.fadeOut(450, 10, 4, 20);
    this.time.delayedCall(500, () => {
      this.setMode('idle');
      hud.show(false);
      const r = this.resolveRun;
      this.resolveRun = null;
      r?.();
    });
  }

  // ───────────── бой ─────────────

  private shoot() {
    const a = this.physics.add.image(this.player.x + Math.cos(this.aim) * 8, this.player.y + Math.sin(this.aim) * 8, 'arrow');
    this.arrows.add(a);
    a.setRotation(this.aim).setDepth(9000);
    this.physics.velocityFromRotation(this.aim, PLAYER.arrowSpeed, a.body!.velocity);
    (a.body as Phaser.Physics.Arcade.Body).setSize(4, 3);
    this.time.delayedCall(1300, () => a.active && a.destroy());
    sfx.shoot();
    this.tweens.add({ targets: this.bow, scaleX: { from: 0.7, to: 1 }, duration: 120 });
  }

  private arrowBurst(a: Phaser.Physics.Arcade.Image) {
    this.sparks.explode(4, a.x, a.y);
    a.destroy();
  }

  private onArrowHit(a: Phaser.Physics.Arcade.Image, e: Enemy) {
    if (!a.active || !e.active) return;
    const dmg = PLAYER.arrowDamage * (1 + this.rukh * RUKH.damagePerPoint);
    const ang = a.rotation;
    a.destroy();
    e.hp -= dmg;
    sfx.hit();
    e.setTintFill(0xffffff);
    this.time.delayedCall(70, () => e.active && e.clearTint());
    this.sparks.explode(6, e.x, e.y);
    if (e.kind !== 'boss') {
      e.knockT = 0.12;
      e.setVelocity(Math.cos(ang) * 140, Math.sin(ang) * 140);
    } else {
      hud.setBoss(t('boss_name'), e.hp / e.maxHp);
    }
    if (e.hp <= 0) this.killEnemy(e);
  }

  private killEnemy(e: Enemy) {
    const { x, y, kind } = e;
    this.sparks.setParticleTint(kind === 'archer' ? 0xff8a40 : 0xc060ff);
    this.sparks.explode(kind === 'boss' ? 80 : 22, x, y);
    this.sparks.setParticleTint(0xffffff);
    sfx.enemyDie();
    this.cameras.main.shake(90, 0.004);
    if (kind !== 'boss' && Math.random() < 0.12 && this.hp < this.maxHp) {
      const h = this.physics.add.image(x, y, 'heart').setDepth(y);
      this.pickups.add(h);
      this.tweens.add({ targets: h, y: y - 4, duration: 500, yoyo: true, repeat: -1 });
    }
    e.cleanup();
    if (kind === 'boss') this.bossDefeated(x, y);
  }

  private bossDefeated(x: number, y: number) {
    hud.setBoss(null);
    this.bullets.clear(true, true);
    this.enemies.getChildren().slice().forEach((en) => (en as Enemy).cleanup());
    sfx.bossRoar();
    this.cameras.main.flash(600, 255, 240, 200);
    this.cameras.main.shake(800, 0.015);
    for (let i = 0; i < 5; i++) this.time.delayedCall(i * 160, () => this.sparks.explode(40, x + Phaser.Math.Between(-20, 20), y + Phaser.Math.Between(-20, 20)));
    this.time.delayedCall(2200, () => {
      this.cameras.main.fadeOut(600, 255, 245, 220);
      this.time.delayedCall(650, () => {
        this.setMode('idle');
        hud.show(false);
        const r = this.resolveRun;
        this.resolveRun = null;
        r?.();
      });
    });
  }

  private hurtPlayer(fromX: number, fromY: number): boolean {
    if (this.invuln > 0 || this.dead || this.dashT > 0 || this.exiting) return false;
    this.hp--;
    this.invuln = PLAYER.invulnTime;
    hud.setHp(this.hp, this.maxHp);
    sfx.hurt();
    this.cameras.main.shake(160, 0.008);
    this.cameras.main.flash(120, 255, 40, 60);
    const ang = Phaser.Math.Angle.Between(fromX, fromY, this.player.x, this.player.y);
    this.player.setVelocity(Math.cos(ang) * 180, Math.sin(ang) * 180);
    if (this.hp <= 0) this.die();
    return true;
  }

  private die() {
    this.dead = true;
    this.player.setVelocity(0).setTint(0x402040);
    this.physics.pause();
    hud.showDeath(() => {
      this.physics.resume();
      if (this.mode === 'boss') this.startBoss();
      else this.startRoom();
    });
  }

  private enemyShoot(e: Enemy, angle: number, speed: number, big = false) {
    const b = this.physics.add.image(e.x, e.y, big ? 'orbBoss' : 'orb').setBlendMode(Phaser.BlendModes.ADD).setDepth(9001);
    this.bullets.add(b);
    (b.body as Phaser.Physics.Arcade.Body).setCircle(big ? 3 : 2.5, big ? 2 : 1.5, big ? 2 : 1.5);
    this.physics.velocityFromRotation(angle, speed, b.body!.velocity);
    this.time.delayedCall(5000, () => b.active && b.destroy());
  }

  // ───────────── кадр ─────────────

  update(_time: number, deltaMs: number) {
    const dt = (deltaMs / 1000) * settings.speed;
    if (this.physics.world.timeScale !== 1 / settings.speed) this.applySpeed();

    // ИИ врагов работает и в режиме заставки
    const px = this.mode === 'attract' ? GAME_W / 2 + Math.cos(_time / 1500) * 120 : this.player.x;
    const py = this.mode === 'attract' ? GAME_H / 2 + Math.sin(_time / 1100) * 50 : this.player.y;
    for (const obj of this.enemies.getChildren()) this.updateEnemy(obj as Enemy, dt, px, py);

    if (this.mode === 'room' || this.mode === 'boss') this.updatePlayer(dt);

    if (this.mode === 'room' && !this.gate.open && this.pendingSpawns === 0 && this.enemies.countActive() === 0) {
      if (this.waveIdx < this.waves.length) {
        this.pendingSpawns++;
        this.time.delayedCall(600, () => {
          this.pendingSpawns--;
          this.nextWave();
        });
      } else this.gateOpen(true);
    }
  }

  private nearestEnemy(range: number): Enemy | null {
    let best: Enemy | null = null, bd = range;
    for (const o of this.enemies.getChildren()) {
      const e = o as Enemy;
      if (!e.active || e.scale < 0.6) continue;
      const d = Phaser.Math.Distance.Between(this.player.x, this.player.y, e.x, e.y);
      if (d < bd) { bd = d; best = e; }
    }
    return best;
  }

  private updatePlayer(dt: number) {
    const p = this.player;
    this.pShadow.setPosition(p.x, p.y + 8).setDepth(p.y - 1);
    if (this.dead || this.exiting) return;

    this.invuln = Math.max(0, this.invuln - dt);
    this.fireT -= dt;
    this.dashCd -= dt;
    p.setAlpha(this.invuln > 0 ? (Math.floor(this.invuln * 14) % 2 ? 0.35 : 1) : 1);

    const mv = input.move();
    if (input.consumeDash() && this.dashCd <= 0 && (mv.x || mv.y)) {
      this.dashT = PLAYER.dashTime;
      this.dashCd = PLAYER.dashCooldown;
      this.dashDir = { ...mv };
      sfx.dash();
    }
    if (this.dashT > 0) {
      this.dashT -= dt;
      p.setVelocity(this.dashDir.x * PLAYER.dashSpeed, this.dashDir.y * PLAYER.dashSpeed);
      if (Math.random() < 0.6) this.sparks.explode(1, p.x, p.y + 4);
    } else if (this.invuln < PLAYER.invulnTime - 0.15) {
      p.setVelocity(mv.x * PLAYER.speed, mv.y * PLAYER.speed);
    }
    const moving = Math.hypot(mv.x, mv.y) > 0.1;
    if (moving) p.anims.play('walk', true);
    else {
      p.anims.stop();
      p.setTexture('player0');
    }

    // Прицел: авто (камера / настройка) или мышь
    const target = this.nearestEnemy(PLAYER.autoAimRange);
    let wantFire = false;
    if (input.autoCombat) {
      if (target) {
        this.aim = Phaser.Math.Angle.Between(p.x, p.y, target.x, target.y);
        wantFire = true;
      } else if (moving) this.aim = Math.atan2(mv.y, mv.x);
    } else {
      const rect = this.game.canvas.getBoundingClientRect();
      const mx = ((input.mouse.x - rect.left) / rect.width) * GAME_W;
      const my = ((input.mouse.y - rect.top) / rect.height) * GAME_H;
      this.aim = Phaser.Math.Angle.Between(p.x, p.y, mx, my);
      wantFire = input.manualFire;
    }
    if (wantFire && this.fireT <= 0) {
      this.fireT = PLAYER.fireCooldown;
      this.shoot();
    }
    const left = Math.cos(this.aim) < 0;
    p.setFlipX(left);
    p.setDepth(p.y);
    this.bow.setPosition(p.x + Math.cos(this.aim) * 5, p.y + 2 + Math.sin(this.aim) * 5).setRotation(this.aim).setFlipY(left).setDepth(p.y + 1);
  }

  private updateEnemy(e: Enemy, dt: number, px: number, py: number) {
    if (!e.active) return;
    e.t += dt;
    e.shadow.setPosition(e.x, e.y + (e.kind === 'boss' ? 26 : 9) + Math.sin(e.t * 3) * 0.5).setDepth(e.y - 30);
    e.glow.setPosition(e.x, e.y).setDepth(e.y - 1);
    e.setDepth(e.y);
    if (e.scale < 0.6 && e.kind !== 'boss') return;
    if (this.dead) {
      e.setVelocity(0);
      return;
    }
    if (e.knockT > 0) {
      e.knockT -= dt;
      return;
    }
    const ang = Phaser.Math.Angle.Between(e.x, e.y, px, py);
    const dist = Phaser.Math.Distance.Between(e.x, e.y, px, py);
    const attract = this.mode === 'attract';

    if (e.kind === 'wisp') {
      const sp = ENEMIES.wisp.speed * (attract ? 0.6 : 1);
      const wob = Math.sin(e.t * 4) * 0.6;
      e.setVelocity(Math.cos(ang + wob) * sp, Math.sin(ang + wob) * sp);
    } else if (e.kind === 'archer') {
      const c = ENEMIES.archer;
      let dir = 0;
      if (dist > c.keepDistance + 20) dir = 1;
      else if (dist < c.keepDistance - 20) dir = -1;
      const strafe = ang + Math.PI / 2;
      e.setVelocity(Math.cos(ang) * c.speed * dir + Math.cos(strafe) * 18 * Math.sin(e.t), Math.sin(ang) * c.speed * dir + Math.sin(strafe) * 18 * Math.sin(e.t));
      if (!attract) {
        e.fireT -= dt;
        if (e.fireT < 0.35 && e.fireT + dt >= 0.35) e.glow.setAlpha(0.9);
        if (e.fireT <= 0) {
          e.fireT = c.fireEvery;
          e.glow.setAlpha(0.35);
          this.enemyShoot(e, ang, c.bulletSpeed);
          sfx.enemyShot();
        }
      }
    } else {
      this.updateBoss(e, dt, ang, dist);
    }
  }

  private updateBoss(e: Enemy, dt: number, ang: number, dist: number) {
    const c = ENEMIES.boss;
    const frac = e.hp / e.maxHp;
    e.phase = frac < 0.3 ? 3 : frac < 0.6 ? 2 : 1;
    const sp = c.speed * (e.phase === 3 ? 1.5 : 1);
    const dir = dist > 90 ? 1 : dist < 60 ? -1 : 0;
    e.setVelocity(Math.cos(ang) * sp * dir, Math.sin(ang) * sp * dir + Math.sin(e.t * 1.5) * 14);

    e.burstT -= dt;
    if (e.burstT < 0.45 && e.burstT + dt >= 0.45) {
      e.glow.setAlpha(1);
      this.tweens.add({ targets: e, scaleX: 3.3, scaleY: 2.8, duration: 200, yoyo: true });
    }
    if (e.burstT <= 0) {
      e.burstT = c.burstEvery * (e.phase === 3 ? 0.7 : 1);
      e.glow.setAlpha(0.35);
      const n = e.phase === 1 ? 12 : e.phase === 2 ? 14 : 18;
      const off = Math.random() * Math.PI;
      for (let i = 0; i < n; i++) this.enemyShoot(e, off + (i / n) * Math.PI * 2, c.bulletSpeed, true);
      sfx.enemyShot();
      this.cameras.main.shake(80, 0.003);
    }
    if (e.phase >= 2) {
      e.spiralT -= dt;
      if (e.spiralT <= 0) {
        e.spiralT = 0.16;
        e.spiralA += 0.42;
        if (Math.sin(e.t * 0.9) > 0.2) {
          this.enemyShoot(e, e.spiralA, c.bulletSpeed * 0.85, true);
          this.enemyShoot(e, e.spiralA + Math.PI, c.bulletSpeed * 0.85, true);
        }
      }
      e.summonT -= dt;
      if (e.summonT <= 0) {
        e.summonT = 8;
        this.telegraphSpawn('wisp');
        this.telegraphSpawn('wisp');
      }
    }
    if (e.phase === 3) {
      e.aimT -= dt;
      if (e.aimT <= 0) {
        e.aimT = 1.4;
        [-0.2, 0, 0.2].forEach((d) => this.enemyShoot(e, ang + d, c.bulletSpeed * 1.3, true));
      }
    }
  }
}
