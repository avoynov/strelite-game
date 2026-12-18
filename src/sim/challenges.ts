import { victoryBonus } from './research';

/**
 * Challenges on maps already won (user 2026-12-07): the same map again with
 * one rule that makes it harder, for gold and a mark on the level. They open
 * with headquarters 3. "No fences" from the first plan became "no traps":
 * path and arc maps have no fences (only the base has).
 */
export type ChallengeId = 'fast' | 'armor' | 'three' | 'notraps';

export const CHALLENGE_IDS: readonly ChallengeId[] = ['fast', 'armor', 'three', 'notraps'];

/** Every enemy this much faster (`fast`); armour this many times thicker (`armor`); gun kinds allowed (`three`). */
export const CHALLENGE_RULES = { speed: 1.3, armor: 2, kinds: 3 } as const;

/** Headquarters level (1-based) that opens challenges. */
export const CHALLENGE_HQ = 3;

/** Gold the first win of a challenge on a map pays: half the map's win reward. */
export function challengeGold(level: number): number {
  return Math.round(victoryBonus(level) * 0.5);
}

export const isChallengeId = (v: unknown): v is ChallengeId => typeof v === 'string' && (CHALLENGE_IDS as readonly string[]).includes(v);
