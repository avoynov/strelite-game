import { ENEMIES } from './content';
import { HP_GROWTH, levelHpScale } from './waves';

/**
 * The player's own moves in battle (user 2026-12-07), on top of the guns:
 *
 * - "Залп на щаба" (volley): the headquarters fires at a spot the player
 *   taps. Its round follows the headquarters' era: a trebuchet stone, a pot
 *   of Greek fire, a howitzer shell, a railgun bolt, then all of the last
 *   three at once. Up to headquarters 7 a signal fire on the tower calls a
 *   battery behind it; from 8 a hidden gun rises out of the headquarters
 *   (art to come; the signal stands in until then).
 * - "Втора тръба" (bugle): the muster's second bugle call sends a squad of
 *   the base's riders out to a spot; they hold the enemy there a while.
 *
 * Both reload slowly; research in the Fortress set makes it quicker.
 * Plus the break between waves: a countdown, and gold for calling the next
 * wave before it runs out.
 */

export type AbilityId = 'volley' | 'bugle';

/** Headquarters' strike: seconds to reload, the headquarters level (1-based) that brings it, seconds in flight. */
export const VOLLEY = { cooldown: 120, unlockHq: 2, flight: 1.6, clipDelay: 18 / 16 } as const;
// clipDelay: from headquarters 8 the hidden gun first opens and charges (the art's
// clip, buildings.hq.strike: release at frame 19 of 16 fps), so its rounds leave this
// many seconds after the call.

/**
 * Second bugle: seconds to reload, the muster level (1-based) that brings it,
 * how long the squad holds its spot, how fast it rides (tiles a second), how
 * close an enemy must come to be held (tiles), how far from its spot it
 * charges a unit when nobody comes (tiles), how many one rider holds at
 * once, each rider's health and blow (shares of the wave's reference health,
 * see refHp), and the hurt a held unit does to the riders a second (share of
 * the reference health per point of the unit's leak damage).
 */
export const BUGLE = {
  cooldown: 180,
  unlockMuster: 3,
  hold: 15,
  speed: 5,
  reach: 0.75,
  charge: 3,
  holdMax: 3,
  hp: 0.6,
  dps: 0.08,
  hurt: 0.04,
} as const;

/** Riders a muster level (1-based) sends: 3 at level 3, one more every second level, 6 at most. */
export function bugleSquad(muster: number): number {
  if (muster < BUGLE.unlockMuster) return 0;
  return Math.min(6, 3 + Math.floor((muster - BUGLE.unlockMuster) / 2));
}

export type VolleyKind = 'stone' | 'fire' | 'shell' | 'rail';

/**
 * Each round of the strike: damage (share of the wave's reference health),
 * blast radius (tiles), armour pierce, whether it reaches flyers, and the
 * fire it leaves on the ground (share of reference health a second, seconds).
 */
export const VOLLEY_ROUNDS: Readonly<Record<VolleyKind, { damage: number; radius: number; pierce: number; air: boolean; burn?: { dps: number; seconds: number } }>> = {
  stone: { damage: 0.8, radius: 1.3, pierce: 0.3, air: false },
  fire: { damage: 0.45, radius: 1.6, pierce: 0, air: false, burn: { dps: 0.16, seconds: 5 } },
  shell: { damage: 1.2, radius: 2, pierce: 0.35, air: false },
  rail: { damage: 2.5, radius: 0.9, pierce: 1, air: true },
};

/** The round(s) a headquarters level (1-based) fires; none below VOLLEY.unlockHq. */
export function volleyRounds(hq: number): VolleyKind[] {
  if (hq < VOLLEY.unlockHq) return [];
  if (hq <= 3) return ['stone'];
  if (hq <= 5) return ['fire'];
  if (hq <= 7) return ['shell'];
  if (hq <= 9) return ['rail'];
  return ['shell', 'fire', 'rail'];
}

/** From this headquarters level (1-based) a hidden gun fires from the headquarters itself; below it, a signal fire calls the battery. */
export const HIDDEN_GUN_HQ = 8;

/**
 * What the abilities measure against: the health a tank of a wave of
 * strength k has on a map level, before the mode's own factor. It grows with
 * the waves, so the strike stays worth it from the first act to the last.
 */
export function refHp(k: number, level: number): number {
  return ENEMIES.tank.baseHp * Math.pow(HP_GROWTH, Math.max(0, k - 1)) * levelHpScale(level);
}

/**
 * The break between waves: seconds before the next comes by itself, and the
 * share of the next wave's clear bonus paid for calling it at once (less the
 * longer the player waits). Before the first wave there is no countdown.
 */
export const WAVE_BREAK = { seconds: 20, earlyShare: 0.5 } as const;

/** Gold for calling a wave with `left` seconds of the break still to run. */
export function earlyGold(clearBonus: number, left: number): number {
  if (left <= 0) return 0;
  return Math.round(clearBonus * WAVE_BREAK.earlyShare * Math.min(1, left / WAVE_BREAK.seconds));
}
