import { LAB_LEVELS } from './base';
import { DAY, roundTime, STAGE_DAYS, STAGE_SPLIT } from './stages';
import type { Targeting, TowerId } from './content';
import { TRAP_IDS, type TrapId } from './traps';

/**
 * Research tree: gold banked from battles buys guns, boosts and effects. Each
 * item costs gold and takes real time. The laboratory in the player's base
 * decides how many run at once, and the deeper items need it raised (it never
 * makes research faster); while it lies destroyed, research stands still. The state is plain
 * data (saved by the app) and every function here is pure, so the timing and
 * effects are testable without a clock or storage.
 */

/** Guns the player has from the very first battle (the first headquarters brings them). */
export const START_GUNS: readonly TowerId[] = ['crossbow', 'zis3'];

/** What finished research does to a battle. Multipliers are 1 and additions 0 when nothing is researched. */
export interface GunMods {
  damage: number;
  /** Multiplies the time between shots (lower is faster). */
  reload: number;
  range: number;
  splash: number;
  pierce: number;
  passThrough: number;
  /** Multiplies how long a flame takes to reach full heat. */
  rampTime: number;
  /** Flash: multiplies how long it stuns. */
  stun: number;
  /** Flash: radians added to the cone's half-angle. */
  cone: number;
  /** Flash: damage the big flash deals (at level 1; it grows with the level). */
  flashDamage: number;
  /** Flash: every this many flashes is a big one (0: the gun's own, every third). */
  bigEvery: number;
  /** Disc: more bounces. */
  bounces: number;
  /** Disc: added to the share lost per bounce (negative: less lost). */
  bounceLoss: number;
  /** Share more gold for every kill the gun makes. */
  killGold: number;
  /** Lens: seconds between moving on to the healthiest (0: the gun's own). */
  retarget: number;
  /** Harpoon: the hook slows its target (1 when researched). */
  spool: number;
  /** Darts: more per burst. */
  darts: number;
}

export interface Upgrades {
  /** Guns the headquarters has brought (every gun when it is not known). */
  guns: readonly TowerId[];
  /** Highest gun level (1-based) research allows each gun in battle; the headquarters caps it too (hqGunCap). */
  maxLevel: Record<TowerId, number>;
  startGold: number;
  lives: number;
  /** Per gun, boosts for every gun already folded in. */
  gun: Record<TowerId, GunMods>;
  /** Share added to the gold a battle banks (the full Fortress set). */
  goldBonus: number;
  /** Targeting modes research opened per gun, on top of the gun's own. */
  aims: Record<TowerId, Targeting[]>;
  /** Per trap, what its action is multiplied by (its levels, and the full set). */
  traps: Record<TrapId, number>;
  /** Per trap, the level research has raised it to (1 with none); it picks the trap's look. */
  trapLevels: Record<TrapId, number>;
  /** Greek fire lights tar patches. */
  burningTar: boolean;
  /** Seconds research takes off the reload of the headquarters' strike and of the second bugle. */
  volleyCut: number;
  bugleCut: number;
}

type ItemEffect =
  | { kind: 'damage'; add: number }
  | { kind: 'reload'; mul: number }
  | { kind: 'startGold'; add: number }
  | { kind: 'lives'; add: number }
  | { kind: 'gunMod'; gun: TowerId; mods: Partial<GunMods> }
  | { kind: 'maxLevel'; gun: TowerId; level: number }
  | { kind: 'aim'; gun: TowerId; mode: Targeting }
  | { kind: 'trap'; trap: TrapId; level: number; add: number }
  | { kind: 'burningTar' }
  | { kind: 'cooldown'; ability: 'volley' | 'bugle'; cut: number };

export type Branch = 'levels' | 'boosts' | 'effects' | 'traps';

/** Gun levels the headquarters opens without research; the ones above it are researched. */
export const FREE_LEVELS = 3;

export interface ResearchItem {
  id: string;
  branch: Branch;
  cost: number;
  /** Real seconds it takes. */
  seconds: number;
  /** Items that must be finished first. */
  requires: readonly string[];
  effect: ItemEffect;
  /**
   * Headquarters level (1-based) at which it joins the tree, when above 1;
   * the laboratory must stand at least as high to research it. Raising the
   * headquarters widens the tree and lets the laboratory rise further.
   */
  hq?: number;
}

type Effect = ResearchItem['effect'];

/**
 * The tree comes in eleven acts, one per headquarters level: an item joins the
 * tree with its act's headquarters, and the laboratory must stand at least as
 * high to research it.
 */
export const ACTS = 11;

/**
 * The headquarters level (1-based) that opens each level of each gun, I to
 * VII. The headquarters alone opens levels I–III (the gun itself comes with
 * its level I); levels IV and up are researched in the laboratory, in the act
 * of that headquarters. The same table caps a gun's level in battle.
 */
export const GUN_LEVEL_HQ: Readonly<Record<TowerId, readonly number[]>> = {
  crossbow: [1, 1, 2, 3, 6, 8, 9],
  zis3: [1, 1, 2, 3, 6, 8, 9],
  howitzer: [2, 2, 2, 3, 6, 8, 9],
  scorpion: [3, 3, 4, 4, 6, 8, 9],
  zadnoper: [4, 4, 4, 4, 7, 8, 9],
  trebuchet: [4, 5, 5, 6, 7, 8, 9],
  flasher: [5, 5, 5, 6, 7, 8, 9],
  rockets: [5, 5, 5, 6, 7, 8, 9],
  tarkan: [5, 6, 6, 7, 8, 9, 9],
  greekfire: [6, 6, 6, 7, 8, 9, 9],
  ricochet: [6, 6, 6, 7, 8, 9, 9],
  railgun: [7, 7, 8, 8, 9, 9, 10],
  glass: [8, 8, 8, 9, 10, 10, 11],
  harpoon: [9, 9, 9, 10, 10, 11, 11],
  bees: [9, 9, 9, 10, 10, 11, 11],
};

/** Headquarters level (1-based) that opens a gun's level (1-based); Infinity past the last. */
export const levelHq = (g: TowerId, level: number): number => GUN_LEVEL_HQ[g][level - 1] ?? Infinity;

/** Whether the headquarters (0-based level) has brought the gun. */
export const gunOpen = (g: TowerId, hq: number): boolean => levelHq(g, 1) <= hq + 1;

/** The gun levels (1-based) a headquarters level (1-based) opens without research, gun by gun. */
export function hqBrings(hq: number): { gun: TowerId; levels: number[] }[] {
  const out: { gun: TowerId; levels: number[] }[] = [];
  for (const [g, row] of Object.entries(GUN_LEVEL_HQ) as [TowerId, readonly number[]][]) {
    const levels = row.slice(0, FREE_LEVELS).flatMap((h, i) => (h === hq ? [i + 1] : []));
    if (levels.length) out.push({ gun: g, levels });
  }
  return out;
}

/** Levels as Roman numerals: "I–III", "III". */
export function roman(levels: readonly number[]): string {
  const R = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII'];
  const a = levels[0]!;
  const b = levels[levels.length - 1]!;
  return a === b ? R[a]! : `${R[a]}–${R[b]}`;
}

/**
 * Highest gun level (1-based) the headquarters (0-based) allows: every level
 * whose headquarters stands. 0 when it has not brought the gun yet.
 */
export function hqGunCap(g: TowerId, hq: number): number {
  let n = 0;
  while (levelHq(g, n + 1) <= hq + 1) n++;
  return n;
}

/**
 * An item before its time is set: the time comes from its act (see `timed`),
 * shared out by cost.
 */
type Draft = Omit<ResearchItem, 'seconds'>;

const item = (id: string, branch: Branch, act: number, cost: number, requires: string[], effect: Effect): Draft => ({
  id,
  branch,
  cost,
  requires,
  effect,
  ...(act > 1 ? { hq: act } : {}),
});
const lvl = (g: TowerId, level: number): Effect => ({ kind: 'maxLevel', gun: g, level });
const mod = (g: TowerId, mods: Partial<GunMods>): Effect => ({ kind: 'gunMod', gun: g, mods });
/** A gun's level IV and up: in the act of its headquarters (GUN_LEVEL_HQ), after the level before. */
const lvlN = (g: TowerId, level: number, cost: number) => item(`lvl${level}.${g}`, 'levels', levelHq(g, level), cost, level > 4 ? [`lvl${level - 1}.${g}`] : [], lvl(g, level));
/** Gold floor of levels VI and VII by act: cheap early guns still cost what that act pays. */
const DEEP_FLOOR: Readonly<Record<number, number>> = { 8: 8000, 9: 10000, 10: 12500, 11: 15000 };
const round500 = (v: number) => Math.round(v / 500) * 500;
/** Levels IV–VII of a gun: IV and V at the given gold; VI and VII ×1.3 and ×1.6 of V, never under the act's floor (VII +20%). */
function gunLevels(g: TowerId, iv: number, v: number): Draft[] {
  const floor = (level: number) => DEEP_FLOOR[levelHq(g, level)] ?? 0;
  return [lvlN(g, 4, iv), lvlN(g, 5, v), lvlN(g, 6, round500(Math.max(v * 1.3, floor(6)))), lvlN(g, 7, round500(Math.max(v * 1.6, floor(7) * 1.2)))];
}
/** A gun's effect: in its act, and never before the headquarters brings the gun. */
const fx = (id: string, g: TowerId, act: number, cost: number, requires: string[], mods: Partial<GunMods>) => item(id, 'effects', Math.max(act, levelHq(g, 1)), cost, requires, mod(g, mods));
/** A trap's level II or III: +60% to what it does, in the act its headquarters brings it. */
const TRAP_STEP = 0.6;
const trapLvl = (tr: TrapId, act: number, level: 2 | 3 | 4, cost: number) =>
  item(`trap.${tr}.${level}`, 'traps', act, cost, level > 2 ? [`trap.${tr}.${level - 1}`] : [], { kind: 'trap', trap: tr, level, add: TRAP_STEP });

/**
 * The tree, without times. Guns come with the headquarters (GUN_LEVEL_HQ);
 * research raises them from level IV. Each boost and effect leans on the one
 * before it. Prices follow what battles pay at the map levels where an item
 * is needed (see tests/balance.test.ts STAGES).
 */
const DRAFT: readonly Draft[] = [
  // Gun levels IV to VII (I–III come with the headquarters).
  ...gunLevels('crossbow', 400, 1200),
  ...gunLevels('zis3', 450, 1300),
  ...gunLevels('howitzer', 900, 2800),
  ...gunLevels('scorpion', 1800, 3800),
  ...gunLevels('zadnoper', 2000, 3600),
  ...gunLevels('trebuchet', 2600, 5000),
  ...gunLevels('flasher', 3000, 4800),
  ...gunLevels('rockets', 3400, 5200),
  ...gunLevels('tarkan', 3800, 5600),
  ...gunLevels('greekfire', 4500, 6500),
  ...gunLevels('ricochet', 5000, 7000),
  ...gunLevels('railgun', 6000, 8000),
  ...gunLevels('glass', 7000, 9000),
  ...gunLevels('harpoon', 8000, 10000),
  // The bees are the deepest and dearest research in the game.
  ...gunLevels('bees', 14000, 18000),

  // Boosts: for every gun.
  item('boost.gold1', 'boosts', 1, 200, [], { kind: 'startGold', add: 100 }),
  item('boost.damage1', 'boosts', 1, 350, ['boost.gold1'], { kind: 'damage', add: 0.1 }),
  item('boost.lives1', 'boosts', 1, 600, ['boost.damage1'], { kind: 'lives', add: 5 }),
  item('boost.damage2', 'boosts', 2, 1000, ['boost.lives1'], { kind: 'damage', add: 0.1 }),
  item('boost.reload1', 'boosts', 3, 1600, ['boost.damage2'], { kind: 'reload', mul: 0.85 }),
  item('boost.gold2', 'boosts', 3, 2000, ['boost.reload1'], { kind: 'startGold', add: 300 }),
  item('boost.damage3', 'boosts', 4, 3000, ['boost.gold2'], { kind: 'damage', add: 0.3 }),
  // One for every later headquarters too: what a new act opens is mostly levels the battles have yet to pay for.
  item('boost.gold3', 'boosts', 5, 4000, ['boost.damage3'], { kind: 'startGold', add: 250 }),
  item('boost.damage4', 'boosts', 6, 5500, ['boost.gold3'], { kind: 'damage', add: 0.4 }),
  item('boost.reload2', 'boosts', 7, 7000, ['boost.damage4'], { kind: 'reload', mul: 0.9 }),
  item('boost.damage5', 'boosts', 8, 9000, ['boost.reload2'], { kind: 'damage', add: 0.25 }),
  item('boost.lives2', 'boosts', 9, 11000, ['boost.damage5'], { kind: 'lives', add: 5 }),
  item('boost.damage6', 'boosts', 10, 13500, ['boost.lives2'], { kind: 'damage', add: 0.5 }),
  item('boost.reload3', 'boosts', 11, 16000, ['boost.damage6'], { kind: 'reload', mul: 0.75 }),
  // The headquarters' strike and the second bugle reload quicker (user 2026-12-07): 120 → 100 → 85 → 70 s and 180 → 150 → 125 → 100 s.
  item('cd.volley1', 'boosts', 3, 1800, [], { kind: 'cooldown', ability: 'volley', cut: 20 }),
  item('cd.volley2', 'boosts', 5, 4200, ['cd.volley1'], { kind: 'cooldown', ability: 'volley', cut: 15 }),
  item('cd.volley3', 'boosts', 7, 7500, ['cd.volley2'], { kind: 'cooldown', ability: 'volley', cut: 15 }),
  item('cd.bugle1', 'boosts', 4, 2800, [], { kind: 'cooldown', ability: 'bugle', cut: 30 }),
  item('cd.bugle2', 'boosts', 6, 6000, ['cd.bugle1'], { kind: 'cooldown', ability: 'bugle', cut: 25 }),
  item('cd.bugle3', 'boosts', 8, 9500, ['cd.bugle2'], { kind: 'cooldown', ability: 'bugle', cut: 25 }),

  // Effects: one per gun (the flash lamp has four), once the gun is there.
  fx('fx.crossbow', 'crossbow', 1, 300, [], { pierce: 0.25 }),
  fx('fx.zis3', 'zis3', 1, 600, ['fx.crossbow'], { range: 1, reload: 0.85 }),
  fx('fx.howitzer', 'howitzer', 1, 900, ['fx.zis3'], { splash: 0.4 }),
  fx('fx.scorpion', 'scorpion', 2, 1800, ['fx.howitzer'], { passThrough: 1, pierce: 0.2 }),
  fx('fx.trebuchet', 'trebuchet', 3, 2600, ['fx.scorpion'], { splash: 0.5, pierce: 0.3 }),
  fx('fx.greekfire', 'greekfire', 5, 4500, ['fx.trebuchet'], { rampTime: 0.5, range: 0.5 }),
  fx('fx.railgun', 'railgun', 7, 6000, ['fx.greekfire'], { reload: 0.8 }),
  fx('fx.zadnoper', 'zadnoper', 2, 2000, [], { pierce: 0.3, range: 1 }),
  fx('fx.flasher', 'flasher', 3, 2400, [], { cone: (15 * Math.PI) / 180 }),
  fx('fx.flasher.stun', 'flasher', 3, 3000, ['fx.flasher'], { stun: 1.4 }),
  fx('fx.flasher.fire', 'flasher', 3, 3600, ['fx.flasher.stun'], { flashDamage: 40 }),
  fx('fx.flasher.rhythm', 'flasher', 3, 4800, ['fx.flasher.fire'], { bigEvery: 2 }),
  fx('fx.rockets', 'rockets', 4, 3400, [], { splash: 0.4, pierce: 0.2 }),
  fx('fx.tarkan', 'tarkan', 5, 3800, [], { killGold: 0.2 }),
  fx('fx.ricochet', 'ricochet', 6, 5000, [], { bounces: 1, bounceLoss: -0.05 }),
  fx('fx.glass', 'glass', 7, 7000, [], { retarget: 8 }),
  fx('fx.glass.2', 'glass', 7, 9000, ['fx.glass'], { retarget: 6 }),
  fx('fx.harpoon', 'harpoon', 8, 8000, [], { spool: 1 }),
  fx('fx.bees', 'bees', 9, 10000, [], { damage: 1.2, reload: 0.85 }),   // not more darts: the phiale holds exactly the burst

  // Traps: each kind's levels II and III, then the set's effect.
  trapLvl('mine', 2, 2, 900),
  trapLvl('mine', 2, 3, 2000),
  trapLvl('mine', 4, 4, 3000),
  trapLvl('pit', 4, 2, 1800),
  trapLvl('pit', 4, 3, 3200),
  trapLvl('leg', 6, 2, 3000),
  trapLvl('leg', 6, 3, 4600),
  trapLvl('tar', 8, 2, 4500),
  trapLvl('tar', 8, 3, 6500),
  item('fx.tar', 'traps', 8, 5500, ['trap.tar.2'], { kind: 'burningTar' }),
  // Aiming: targeting modes the player can set on a gun.
  item('aim.crossbow', 'effects', 3, 700, ['lvl4.crossbow'], { kind: 'aim', gun: 'crossbow', mode: 'weakest' }),
];

/** Research places the laboratory of an act runs at once (its level is the act's). */
const actSlots = (act: number): number => LAB_LEVELS[Math.min(act, LAB_LEVELS.length) - 1]?.slots ?? 1;

/** An item's time: to 5 minutes under 3 hours, to the hour under ten days, else to the half day (finer than a stage's, so close steps stay apart). */
function roundItem(seconds: number): number {
  if (seconds < 3 * 3600) return Math.max(300, Math.round(seconds / 300) * 300);
  return seconds < 10 * DAY ? Math.round(seconds / 3600) * 3600 : roundTime(seconds);
}

/** Each gun's level costs at least this much more than the same level of the gun unlocked before it. */
const NEWER_GUN_STEP = 1.06;
/** A deeper item takes at least this much longer than the one it needs (and a newer gun's level than an older gun's). */
const DEEPER_TIME = 1.04;
/** No item takes less than this share of its act's average item. */
const SHORTEST = 0.3;

/**
 * Gold: a newer gun's level never costs less than the same level of an older
 * gun (the drafts list the guns in the order they come).
 */
function laddered(draft: readonly Draft[]): Draft[] {
  const last = new Map<number, number>();
  return draft.map((d) => {
    if (d.effect.kind !== 'maxLevel') return d;
    const before = last.get(d.effect.level);
    const cost = before ? Math.max(d.cost, Math.ceil((before * NEWER_GUN_STEP) / 100) * 100) : d.cost;
    last.set(d.effect.level, cost);
    return cost === d.cost ? d : { ...d, cost };
  });
}

/**
 * Times: each act's research fills its stage's research share
 * (STAGE_DAYS × STAGE_SPLIT.research) with the laboratory's places all busy,
 * shared out between its items by their cost. Then, so a deeper step never
 * feels quicker, every item takes longer than what it needs in its own branch,
 * and a gun's level longer than the same level of the gun before it, and each
 * act is scaled back to its stage's length: the research with every place
 * busy, or its longest chain of items when that is longer (the last acts are
 * a few long chains).
 */
function timed(draft: readonly Draft[]): ResearchItem[] {
  const actOf = (d: Draft) => d.hq ?? 1;
  const target = (act: number) => STAGE_DAYS[act - 1]! * DAY * STAGE_SPLIT.research * actSlots(act);
  const goldOf = new Map<number, number>();
  for (const d of draft) goldOf.set(actOf(d), (goldOf.get(actOf(d)) ?? 0) + d.cost);
  const t = draft.map((d) => (target(actOf(d)) * d.cost) / goldOf.get(actOf(d))!);
  // Pairs (shorter, longer): what an item needs in its branch, and the same level of the gun before.
  const index = new Map(draft.map((d, i) => [d.id, i]));
  const pairs: [number, number][] = [];
  /** Real order: an item that waits for another (the rest of `pairs` only ranks the guns). */
  const needs: [number, number][] = [];
  const lastOfLevel = new Map<number, number>();
  draft.forEach((d, i) => {
    for (const r of d.requires) {
      needs.push([index.get(r)!, i]);
      if (draft[index.get(r)!]!.branch === d.branch) pairs.push([index.get(r)!, i]);
    }
    if (d.effect.kind === 'maxLevel') {
      const before = lastOfLevel.get(d.effect.level);
      if (before !== undefined) pairs.push([before, i]);
      lastOfLevel.set(d.effect.level, i);
    }
  });
  const raise = () => {
    for (let pass = 0; pass < draft.length; pass++) {
      let moved = false;
      for (const [a, b] of pairs) {
        if (t[b]! < t[a]! * DEEPER_TIME) {
          t[b] = t[a]! * DEEPER_TIME;
          moved = true;
        }
      }
      if (!moved) return;
    }
  };
  // An act lasts as long as its research takes with every place busy, or as its longest chain of items, whichever is more.
  const acts = [...goldOf.keys()];
  const members = new Map(acts.map((act) => [act, draft.flatMap((d, i) => (actOf(d) === act ? [i] : []))]));
  const inAct = needs.filter(([a, b]) => actOf(draft[a]!) === actOf(draft[b]!));
  const length = (act: number) => {
    const ids = members.get(act)!;
    const chain = new Map(ids.map((i) => [i, t[i]!]));
    for (let pass = 0; pass < ids.length; pass++) for (const [a, b] of inAct) if (chain.has(b) && chain.get(b)! < chain.get(a)! + t[b]!) chain.set(b, chain.get(a)! + t[b]!);
    return Math.max(ids.reduce((sum, i) => sum + t[i]!, 0) / actSlots(act), ...chain.values());
  };
  // Pulls an item down to fit under what must take longer than it (lets a full act hand time to its neighbours).
  const lower = () => {
    for (let pass = 0; pass < draft.length; pass++) {
      let moved = false;
      for (const [a, b] of pairs) {
        if (t[a]! * DEEPER_TIME > t[b]!) {
          t[a] = t[b]! / DEEPER_TIME;
          moved = true;
        }
      }
      if (!moved) return;
    }
  };
  for (let round = 0; round < 400; round++) {
    raise();
    let worst = 0;
    for (const act of acts) {
      const k = (STAGE_DAYS[act - 1]! * DAY * STAGE_SPLIT.research) / length(act);
      worst = Math.max(worst, Math.abs(k - 1));
      const ids = members.get(act)!;
      const floor = (SHORTEST * STAGE_DAYS[act - 1]! * DAY * STAGE_SPLIT.research * actSlots(act)) / ids.length;
      // Too short: grow only what nothing longer holds down. Too long: shrink it all.
      const capped = (i: number) => pairs.some(([a, b]) => a === i && t[a]! * DEEPER_TIME >= t[b]! * 0.999);
      for (const i of ids) if (k < 1 || !capped(i)) t[i] = Math.max(floor, t[i]! * Math.sqrt(k));
    }
    lower();
    if (worst < 0.002) break;
  }
  raise();
  // Rounded, and each step still longer than the one before it.
  const out = draft.map((d, i): ResearchItem => ({ ...d, seconds: roundItem(t[i]!) }));
  for (let pass = 0; pass < draft.length; pass++) {
    let moved = false;
    for (const [a, b] of pairs) {
      if (out[b]!.seconds <= out[a]!.seconds) {
        out[b] = { ...out[b]!, seconds: roundItem(out[a]!.seconds * DEEPER_TIME + 1) };
        if (out[b]!.seconds <= out[a]!.seconds) out[b] = { ...out[b]!, seconds: out[a]!.seconds + (out[a]!.seconds < 3 * 3600 ? 300 : out[a]!.seconds < 10 * DAY ? 3600 : DAY / 2) };
        moved = true;
      }
    }
    if (!moved) break;
  }
  return out;
}

export const RESEARCH: readonly ResearchItem[] = timed(laddered(DRAFT));

const BY_ID = new Map(RESEARCH.map((r) => [r.id, r]));

export function researchItem(id: string): ResearchItem | undefined {
  return BY_ID.get(id);
}

export interface ActiveItem {
  id: string;
  /** ms since the epoch. */
  endsAt: number;
}

export interface ResearchState {
  /** The treasury: banked gold, spent on research and on the base. */
  gold: number;
  done: string[];
  /** Items in progress and when they finish. */
  active: ActiveItem[];
  /** When the laboratory was destroyed (clocks stand still), or null while it stands. */
  pausedAt: number | null;
  /** Items a destroyed laboratory lost: done again for half the gold and half the time. */
  halfPrice: string[];
}

/**
 * The base as research sees it: the laboratory's 0-based level and whether it
 * stands, and the headquarters' 0-based level (how far the tree reaches).
 */
export interface LabInfo {
  level: number;
  standing: boolean;
  /** Headquarters level, 0-based. Absent: the whole tree (tests, tools). */
  hq?: number;
}

export const FIRST_LAB: LabInfo = { level: 0, standing: true, hq: 0 };
/** Every item in the tree (pure tests and tools). */
export const WHOLE_TREE: LabInfo = { level: 0, standing: true };

/** Whether an item is part of the tree at this headquarters level; finished items always stay. */
export function inTree(id: string, lab: LabInfo, done: readonly string[] = []): boolean {
  const item = BY_ID.get(id);
  if (!item) return false;
  return lab.hq === undefined || (item.hq ?? 1) <= lab.hq + 1 || done.includes(id);
}

export function newResearch(): ResearchState {
  return { gold: 0, done: [], active: [], pausedAt: null, halfPrice: [] };
}

/** Repairs a state loaded from storage: unknown items and bad numbers are dropped. */
export function sanitize(raw: unknown): ResearchState {
  const s = newResearch();
  if (!raw || typeof raw !== 'object') return s;
  const r = raw as Partial<ResearchState>;
  if (typeof r.gold === 'number' && Number.isFinite(r.gold)) s.gold = Math.max(0, Math.floor(r.gold));
  if (Array.isArray(r.done)) s.done = [...new Set(r.done.filter((id): id is string => typeof id === 'string' && BY_ID.has(id)))];
  // Older saves kept a single item.
  const list: unknown[] = Array.isArray(r.active) ? r.active : r.active ? [r.active] : [];
  for (const a of list) {
    if (!a || typeof a !== 'object') continue;
    const { id, endsAt } = a as Partial<ActiveItem>;
    if (typeof id === 'string' && BY_ID.has(id) && typeof endsAt === 'number' && Number.isFinite(endsAt) && !s.done.includes(id) && !s.active.some((o) => o.id === id)) {
      s.active.push({ id, endsAt });
    }
  }
  if (typeof r.pausedAt === 'number' && Number.isFinite(r.pausedAt)) s.pausedAt = r.pausedAt;
  if (Array.isArray(r.halfPrice)) s.halfPrice = r.halfPrice.filter((id): id is string => typeof id === 'string' && BY_ID.has(id) && !s.done.includes(id));
  return s;
}

export type ResearchStatus = 'done' | 'active' | 'ready' | 'locked';

export function status(s: ResearchState, id: string): ResearchStatus {
  if (s.done.includes(id)) return 'done';
  if (s.active.some((a) => a.id === id)) return 'active';
  const item = BY_ID.get(id);
  return item && item.requires.every((r) => s.done.includes(r)) ? 'ready' : 'locked';
}

export type StartError = 'busy' | 'locked' | 'noGold' | 'done' | 'noLab' | 'hqLevel' | 'labLevel';

/** Items the laboratory runs at once. */
export const labSlots = (lab: LabInfo): number => LAB_LEVELS[lab.level]?.slots ?? 1;

/** Why `id` cannot be started now, or null when it can. */
export function startError(s: ResearchState, id: string, lab: LabInfo = FIRST_LAB): StartError | null {
  const st = status(s, id);
  if (st === 'done' || st === 'active') return 'done';
  if (st === 'locked') return 'locked';
  const item = BY_ID.get(id)!;
  if (!lab.standing) return 'noLab';
  if (!inTree(id, lab, s.done)) return 'hqLevel';
  // The deepest items also need a laboratory raised as far (and the headquarters caps the laboratory).
  if ((item.hq ?? 1) > lab.level + 1) return 'labLevel';
  if (s.active.length >= labSlots(lab)) return 'busy';
  if (s.gold < itemCost(item, s)) return 'noGold';
  return null;
}

/** Real seconds an item takes; `speed` > 1 shortens every timer (testing builds). */
export function itemSeconds(item: ResearchItem, speed = 1, s?: ResearchState): number {
  return (item.seconds * (s?.halfPrice.includes(item.id) ? 0.5 : 1)) / speed;
}

/** Gold an item costs: half for one a destroyed laboratory lost. */
export function itemCost(item: ResearchItem, s?: ResearchState): number {
  return s?.halfPrice.includes(item.id) ? Math.ceil(item.cost / 2) : item.cost;
}

/**
 * The laboratory was destroyed: the research running in it is lost, gold and
 * all. With nothing running, the last item finished is lost instead, but it
 * can be done again for half the gold and half the time. Guns it opened stay
 * on the field; new ones cannot be built until it is done again.
 */
export function labDestroyed(s: ResearchState): { state: ResearchState; lost: string[] } {
  if (s.active.length) return { state: { ...s, active: [] }, lost: s.active.map((a) => a.id) };
  const last = s.done[s.done.length - 1];
  if (!last) return { state: s, lost: [] };
  return { state: { ...s, done: s.done.slice(0, -1), halfPrice: [...s.halfPrice.filter((id) => id !== last), last] }, lost: [last] };
}

/** Pay for `id` and start its clock. */
export function start(s: ResearchState, id: string, now: number, speed = 1, lab: LabInfo = FIRST_LAB): ResearchState {
  if (startError(s, id, lab)) return s;
  const item = BY_ID.get(id)!;
  return {
    ...s,
    gold: s.gold - itemCost(item, s),
    active: [...s.active, { id, endsAt: now + itemSeconds(item, speed, s) * 1000 }],
    halfPrice: s.halfPrice.filter((h) => h !== id),
  };
}

/** Finish the running items whose time is up (nothing moves while the laboratory lies destroyed). */
export function settle(s: ResearchState, now: number): ResearchState {
  if (s.pausedAt !== null) return s;
  const done = s.active.filter((a) => a.endsAt <= now);
  if (!done.length) return s;
  return { ...s, done: [...s.done, ...done.map((a) => a.id)], active: s.active.filter((a) => a.endsAt > now) };
}

/** The laboratory was destroyed: the clocks stop. */
export function pause(s: ResearchState, now: number): ResearchState {
  return s.pausedAt !== null ? s : { ...settle(s, now), pausedAt: now };
}

/** The laboratory stands again: the clocks go on from where they stopped. */
export function resume(s: ResearchState, now: number): ResearchState {
  if (s.pausedAt === null) return s;
  const gap = Math.max(0, now - s.pausedAt);
  return { ...s, pausedAt: null, active: s.active.map((a) => ({ ...a, endsAt: a.endsAt + gap })) };
}

/** Take gold out of the treasury (the base's spending); never below zero. */
export function setGold(s: ResearchState, gold: number): ResearchState {
  const g = Math.max(0, Math.floor(gold));
  return g === s.gold ? s : { ...s, gold: g };
}

export function bank(s: ResearchState, gold: number): ResearchState {
  return gold > 0 ? { ...s, gold: s.gold + Math.floor(gold) } : s;
}

/** Gold banked on top of the battle's takings for winning a map level. */
export function victoryBonus(level: number): number {
  return 100 + 40 * level;
}

/**
 * What a finished battle puts in the treasury: the gold it earned and did not
 * spend (spent is spent; the starting gold is not the battle's to give), and a
 * bonus for a win.
 */
export function battleTakings(moneyLeft: number, earned: number, won: boolean, level: number): number {
  return Math.max(0, Math.min(moneyLeft, earned)) + (won ? victoryBonus(level) : 0);
}

const NO_MODS: GunMods = { damage: 1, reload: 1, range: 0, splash: 0, pierce: 0, passThrough: 0, rampTime: 1, stun: 1, cone: 0, flashDamage: 0, bigEvery: 0, bounces: 0, bounceLoss: 0, killGold: 0, retarget: 0, spool: 0, darts: 0 };

/** The upgrades a set of finished items gives. */
export function upgrades(done: readonly string[], gunIds: readonly TowerId[], lab: LabInfo = WHOLE_TREE): Upgrades {
  let damage = 1;
  let reload = 1;
  let startGold = 0;
  let lives = 0;
  const per = Object.fromEntries(gunIds.map((id) => [id, { ...NO_MODS }])) as Record<TowerId, GunMods>;
  const maxLevel = Object.fromEntries(gunIds.map((id) => [id, FREE_LEVELS])) as Record<TowerId, number>;
  const aims = Object.fromEntries(gunIds.map((id) => [id, [] as Targeting[]])) as Record<TowerId, Targeting[]>;
  const traps = Object.fromEntries(TRAP_IDS.map((id) => [id, 1])) as Record<TrapId, number>;
  const trapLevels = Object.fromEntries(TRAP_IDS.map((id) => [id, 1])) as Record<TrapId, number>;
  let burningTar = false;
  let volleyCut = 0;
  let bugleCut = 0;
  for (const id of done) {
    const e = BY_ID.get(id)?.effect;
    if (!e) continue;
    if (e.kind === 'damage') damage += e.add;
    else if (e.kind === 'reload') reload *= e.mul;
    else if (e.kind === 'startGold') startGold += e.add;
    else if (e.kind === 'lives') lives += e.add;
    else if (e.kind === 'maxLevel') maxLevel[e.gun] = Math.max(maxLevel[e.gun] ?? FREE_LEVELS, e.level);
    else if (e.kind === 'aim') {
      if (aims[e.gun] && !aims[e.gun]!.includes(e.mode)) aims[e.gun]!.push(e.mode);
    }
    else if (e.kind === 'trap') {
      traps[e.trap] += e.add;
      trapLevels[e.trap] = Math.max(trapLevels[e.trap], e.level);
    }
    else if (e.kind === 'burningTar') burningTar = true;
    else if (e.kind === 'cooldown') {
      if (e.ability === 'volley') volleyCut += e.cut;
      else bugleCut += e.cut;
    }
    else {
      const m = per[e.gun];
      if (!m) continue;
      m.damage *= e.mods.damage ?? 1;
      m.reload *= e.mods.reload ?? 1;
      m.range += e.mods.range ?? 0;
      m.splash += e.mods.splash ?? 0;
      m.pierce += e.mods.pierce ?? 0;
      m.passThrough += e.mods.passThrough ?? 0;
      m.rampTime *= e.mods.rampTime ?? 1;
      m.stun *= e.mods.stun ?? 1;
      m.cone += e.mods.cone ?? 0;
      m.flashDamage += e.mods.flashDamage ?? 0;
      if (e.mods.bigEvery) m.bigEvery = m.bigEvery ? Math.min(m.bigEvery, e.mods.bigEvery) : e.mods.bigEvery;
      m.bounces += e.mods.bounces ?? 0;
      m.bounceLoss += e.mods.bounceLoss ?? 0;
      m.killGold += e.mods.killGold ?? 0;
      if (e.mods.retarget) m.retarget = m.retarget ? Math.min(m.retarget, e.mods.retarget) : e.mods.retarget;
      m.spool += e.mods.spool ?? 0;
      m.darts += e.mods.darts ?? 0;
    }
  }
  for (const m of Object.values(per)) {
    m.damage *= damage;
    m.reload *= reload;
  }
  // A full set: a small bonus on top (see RESEARCH_SETS).
  const full = new Set(completeSets(done, lab));
  for (const id of gunIds) if (full.has(id)) per[id]!.damage *= 1 + MASTERY_DAMAGE;
  if (full.has('traps')) for (const id of TRAP_IDS) traps[id] *= 1 + MASTERY_DAMAGE;
  return { guns: gunIds.filter((id) => lab.hq === undefined || gunOpen(id, lab.hq)), maxLevel, startGold, lives, gun: per, goldBonus: full.has('fortress') ? MASTERY_GOLD : 0, aims, traps, trapLevels, burningTar, volleyCut, bugleCut };
}

// ------------------------------------------------------------------- sets

/** The guns in the order they are unlocked: the order of the sets on the research screen. */
export const GUN_ORDER: readonly TowerId[] = ['crossbow', 'zis3', 'howitzer', 'scorpion', 'zadnoper', 'trebuchet', 'flasher', 'rockets', 'tarkan', 'greekfire', 'ricochet', 'railgun', 'glass', 'harpoon', 'bees'];

export type SetId = TowerId | 'fortress' | 'traps';

/**
 * A set the player completes for a medal: each gun (its levels IV to VII,
 * its effects, any aiming modes; the gun itself comes with the headquarters),
 * the Fortress (every boost) and the traps.
 */
export interface ResearchSet {
  id: SetId;
  /** Research items, in the order they are shown. */
  items: readonly string[];
}

export const RESEARCH_SETS: readonly ResearchSet[] = [
  ...GUN_ORDER.map((g): ResearchSet => {
    const fx = RESEARCH.filter((r) => r.branch === 'effects' && 'gun' in r.effect && r.effect.gun === g).map((r) => r.id);
    const levels = RESEARCH.filter((r) => r.effect.kind === 'maxLevel' && r.effect.gun === g).map((r) => r.id);
    return { id: g, items: [...levels, ...fx] };
  }),
  { id: 'fortress', items: RESEARCH.filter((r) => r.branch === 'boosts').map((r) => r.id) },
  { id: 'traps', items: RESEARCH.filter((r) => r.branch === 'traps').map((r) => r.id) },
];

/** A full gun set: this much more damage for that gun. */
export const MASTERY_DAMAGE = 0.05;
/** The full Fortress set: this share more gold banked from every battle. */
export const MASTERY_GOLD = 0.05;

export interface Progress {
  done: number;
  total: number;
}

/** A set's pieces in the tree at this headquarters level. */
export function setItems(set: ResearchSet, lab: LabInfo = WHOLE_TREE, done: readonly string[] = []): string[] {
  return set.items.filter((id) => inTree(id, lab, done));
}

/** How far a set is, counting only the pieces in the tree now. */
export function setProgress(set: ResearchSet, done: readonly string[], lab: LabInfo = WHOLE_TREE): Progress {
  const items = setItems(set, lab, done);
  return { done: items.filter((id) => done.includes(id)).length, total: items.length };
}

/**
 * The sets with every piece in the tree done. A set can be full at one
 * headquarters level and open again at the next, when the tree has grown.
 */
export function completeSets(done: readonly string[], lab: LabInfo = WHOLE_TREE): SetId[] {
  return RESEARCH_SETS.filter((set) => {
    const items = setItems(set, lab, done);
    return items.length > 0 && items.every((id) => done.includes(id));
  }).map((set) => set.id);
}

/** The tree at this headquarters level: every set's pieces in it together. */
export function treeProgress(done: readonly string[], lab: LabInfo = WHOLE_TREE): Progress {
  let d = 0;
  let total = 0;
  for (const set of RESEARCH_SETS) {
    const p = setProgress(set, done, lab);
    d += p.done;
    total += p.total;
  }
  return { done: d, total };
}

/** The set an item belongs to. */
export function setOf(id: string): ResearchSet | undefined {
  return RESEARCH_SETS.find((set) => set.items.includes(id));
}

/**
 * What to research next: of the items that can start now, the one that brings
 * a set closest to its medal, then the cheapest. When none can start, the
 * cheapest item the laboratory could run once there is gold and a free place.
 * Null when there is none.
 */
export function suggestNext(s: ResearchState, lab: LabInfo = FIRST_LAB): string | null {
  const left = (id: string) => {
    const set = setOf(id);
    if (!set) return Infinity;
    const p = setProgress(set, s.done, lab);
    return p.total - p.done;
  };
  const byGoal = (a: ResearchItem, b: ResearchItem) => left(a.id) - left(b.id) || a.cost - b.cost;
  const now = RESEARCH.filter((r) => startError(s, r.id, lab) === null).sort(byGoal);
  if (now.length) return now[0]!.id;
  const later = RESEARCH.filter((r) => status(s, r.id) === 'ready' && inTree(r.id, lab, s.done) && (r.hq ?? 1) <= lab.level + 1).sort((a, b) => a.cost - b.cost);
  return later[0]?.id ?? null;
}
