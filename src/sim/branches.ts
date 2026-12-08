/**
 * Branch upgrades (user 2026-12-07): raising a gun to level V the player picks
 * one of two branches for it. The branch holds for V–VII and can be switched
 * later for gold. Names live in i18n as `branch.<gun>.<0|1>`.
 *
 * A branch is a set of changes on top of the level's numbers. Most use what a
 * gun already has (damage, reload, range, blast, pierce, bounces, share of
 * health, cone, stun); a few add a small effect of their own on a hit:
 * `hold` (the rope or bolt pins a ground unit in place), `hitStun` (a stun,
 * bosses take half and wait), `airDamage` (more against flyers), `shots`
 * (more rounds a volley, each at its own target), `fragments` (a stone that
 * bursts into more blasts around), `spill` (flame or lens reaches others too).
 */
import type { TowerId, TowerLevel } from './content';

export interface BranchMod {
  /** Multiplies damage (for a share-of-health gun its share). */
  damage?: number;
  /** Multiplies the time between shots. */
  fireInterval?: number;
  /** Tiles added to range. */
  range?: number;
  /** Multiplies the blast radius. */
  splash?: number;
  /** Added to the share of armour it ignores (up to 1). */
  pierce?: number;
  /** More enemies a bolt goes on into. */
  passThrough?: number;
  /** More bounces for a disc. */
  bounces?: number;
  /** Sets the share a disc loses on each bounce. */
  bounceLoss?: number;
  /** Radians added to a flash's cone (half-angle). */
  cone?: number;
  /** Multiplies a flash's stun. */
  stun?: number;
  /** Multiplies the hit on a flyer. */
  airDamage?: number;
  /** Seconds a ground unit it strikes is held in place. */
  hold?: number;
  /** Seconds a unit it strikes is stunned (bosses half, and a guard after). */
  hitStun?: number;
  /** Rounds a volley holds (1 when absent), each at its own target. */
  shots?: number;
  /** A shell bursts into this many smaller blasts around where it lands. */
  fragments?: number;
  /** Flame or lens: this share of the burn also reaches up to `max` others within `reach` tiles of the target. */
  spill?: { share: number; reach: number; max: number };
}

/** The gun level (0-based) at which a branch is chosen: V. */
export const BRANCH_LEVEL = 4;

/** Switching branch costs this share of the gun's level-V price; at once, never in an attack. */
export const BRANCH_SWITCH_SHARE = 0.5;

/** A fragment hits for this share of the stone and over this share of its blast. */
export const FRAGMENT = { damage: 0.4, splash: 0.6, spread: 1.4 };

const deg = (d: number) => (d * Math.PI) / 180;

/**
 * Two branches a gun. Each pair trades one strength for another, so neither is
 * the plain better pick; each adds at most about a tenth to the gun's raw
 * damage a second, so the act balance holds (tests/balance.test.ts).
 */
export const BRANCHES: Readonly<Record<TowerId, readonly [BranchMod, BranchMod]>> = {
  // Град: more bolts / Бронебой: fewer, through armour.
  crossbow: [{ fireInterval: 0.8, damage: 0.84 }, { pierce: 0.4, damage: 1.2, fireInterval: 1.15 }],
  // Небесен ловец: hits flyers harder / Прикован: the bolt pins a ground unit.
  scorpion: [{ airDamage: 1.35, damage: 0.9 }, { hold: 0.6, damage: 1.05 }],
  // Внезапомерник: faster / Олово: through armour.
  zis3: [{ fireInterval: 0.85, damage: 0.95 }, { pierce: 0.35, damage: 1.05 }],
  // Градушка: wide blast / Средопер: narrow, much heavier.
  howitzer: [{ splash: 1.4, damage: 0.9 }, { splash: 0.7, damage: 1.45 }],
  // Огнена стена: the flame reaches those beside the target / Струя: reaches further.
  greekfire: [{ spill: { share: 0.5, reach: 1.2, max: 4 } }, { range: 1.5, damage: 1.05 }],
  // Скален дъжд: the stone bursts into three / Канара: stuns what it strikes, bosses too.
  trebuchet: [{ fragments: 2, damage: 0.9 }, { hitStun: 1, damage: 1.05 }],
  // Пронизване: a longer line / Свръхзаряд: twice the hit, slower charge.
  railgun: [{ range: 2.5, damage: 1.05 }, { damage: 1.8, fireInterval: 1.6 }],
  // Опашка: reaches further back / Двоен: two spears a throw.
  zadnoper: [{ range: 2, damage: 1.1 }, { shots: 2, damage: 0.55 }],
  // Ветрило: a wider cone / Теснопес: a longer, narrower beam.
  flasher: [{ cone: deg(15) }, { range: 2, cone: -deg(5), stun: 1.1 }],
  // Рояк: two rockets a volley / Тежка глава: a bigger burst.
  rockets: [{ shots: 2, damage: 0.55 }, { splash: 1.5, damage: 1.2, fireInterval: 1.15 }],
  // Багатур: three balls a volley / Кавхан: further and harder.
  tarkan: [{ shots: 3, damage: 0.37 }, { range: 2, damage: 1.1 }],
  // Верига: more bounces / Тежък диск: loses nothing on a bounce.
  ricochet: [{ bounces: 2 }, { bounceLoss: 0, damage: 1.05 }],
  // Фокус: a higher share / Разсейване: burns a second target too.
  glass: [{ damage: 1.2 }, { spill: { share: 0.6, reach: 2.5, max: 1 } }],
  // Влачене: the rope holds what it strikes / Кит: a bigger share, slower.
  harpoon: [{ hold: 1.2 }, { damage: 1.4, fireInterval: 1.25 }],
  // Рояк: bees come back faster / Жило: harder, through armour.
  bees: [{ fireInterval: 0.85, damage: 0.95 }, { pierce: 0.5, damage: 1.2, fireInterval: 1.1 }],
};

/** The branch at work on a gun now (null below level V or with none picked). */
export function branchMod(def: TowerId, level: number, branch: number | undefined): BranchMod | null {
  if (level < BRANCH_LEVEL || (branch !== 0 && branch !== 1)) return null;
  return BRANCHES[def][branch];
}

/** A level's numbers with a branch on top. */
export function withBranch(l: TowerLevel, mod: BranchMod): TowerLevel {
  const k = mod.damage ?? 1;
  return {
    ...l,
    damage: Math.round(l.damage * k * 10) / 10,
    ...(l.pct !== undefined ? { pct: l.pct * k } : {}),
    fireInterval: Math.round(l.fireInterval * (mod.fireInterval ?? 1) * 1000) / 1000,
    range: l.range + (mod.range ?? 0),
    ...(l.splash ? { splash: Math.round(l.splash * (mod.splash ?? 1) * 100) / 100 } : {}),
    ...(l.bounces !== undefined || mod.bounces ? { bounces: (l.bounces ?? 0) + (mod.bounces ?? 0) } : {}),
    ...(l.cone !== undefined || mod.cone ? { cone: (l.cone ?? 0) + (mod.cone ?? 0) } : {}),
    ...(l.stun !== undefined ? { stun: l.stun * (mod.stun ?? 1) } : {}),
  };
}
