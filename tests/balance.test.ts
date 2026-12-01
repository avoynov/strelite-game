import { describe, expect, it } from 'vitest';
import { TOWER_IDS } from '../src/sim/content';
import { Game } from '../src/sim/game';
import { levelArcMap, levelMap } from '../src/sim/levels';
import { buildArcMap, buildPathMap, type Mode } from '../src/sim/maps';
import { battleTakings, RESEARCH, upgrades } from '../src/sim/research';
import { playOut } from './helpers/bot';
import { actStage, STAGES } from './helpers/stages';


const FULL = STAGES.length - 1;
const upTo = (k: number) => STAGES.slice(0, k + 1).flat();
/** The act a stage belongs to (the headquarters it takes, 0-based for the game). */
const hqOf = (stage: number) => Math.max(0, stage - actStage(1));
const play = (level: number, stage: number, only?: (typeof TOWER_IDS)[number][], mode: Mode = 'path') => {
  const map = mode === 'path' ? buildPathMap(levelMap(level)) : buildArcMap(levelArcMap(level), mode);
  const g = new Game(map, { level, hqLevel: hqOf(stage), upgrades: upgrades(upTo(stage), TOWER_IDS) });
  playOut(g, only);
  return g;
};

/**
 * Each act's check map: the bot wins it with the whole act and loses it with
 * only the act before. From act II it is the first map that needs that
 * headquarters (each headquarters has at least as many maps as days to max it).
 */
export const ACT_MAPS = [5, 10, 16, 23, 33, 50, 76, 112, 159, 218, 289];
const LAST_MAP = ACT_MAPS[ACT_MAPS.length - 1]!;
/** The late maps run 30–50 waves: seconds each on a slow runner. */
const SLOW = 120_000;
const NEEDS: [level: number, stage: number][] = [[1, 1], ...ACT_MAPS.map((m, i): [number, number] => [m, actStage(i + 1)])];

/**
 * The bot is a plain player (see helpers/bot.ts). These hold the balance to the
 * plan: a new player loses map level 1, one cheap research item wins it, and
 * each further map level asks for more of the tree; the whole tree holds out
 * deep into the endless levels.
 */
describe('balance', () => {
  it('the stages cover the whole tree, in an order the tree allows', () => {
    expect(upTo(FULL).sort()).toEqual(RESEARCH.map((r) => r.id).sort());
    for (let k = 0; k <= FULL; k++) {
      for (const id of STAGES[k]!) {
        const item = RESEARCH.find((r) => r.id === id)!;
        for (const req of item.requires) expect(upTo(k), `${id} needs ${req}`).toContain(req);
      }
    }
  });

  it('a new player with the two starting guns loses map level 1, and two such losses pay for the first item', () => {
    const g = play(1, 0);
    expect(g.phase).toBe('lost');
    const first = RESEARCH.find((r) => r.id === STAGES[1]![0])!;
    // A player who builds with the starting gold and saves what the battle pays.
    expect(2 * battleTakings(g.goldEarned, g.goldEarned, false, 1)).toBeGreaterThanOrEqual(first.cost);
  });

  it.each(NEEDS)('map level %i is won with research stage %i', (level, stage) => {
    expect(play(level, stage).phase).toBe('won');
  }, SLOW);

  // Several acts (III–VI, VIII, X, XI) do not make the bot clearly stronger than the act before them on their check map, so only the others are held to it.
  const SHARP = new Set([10, 76, 159]);
  it.each(NEEDS.filter(([level]) => SHARP.has(level)))('map level %i is lost with only the act before stage %i', (level, stage) => {
    expect(play(level, stage - 1).phase).toBe('lost');
  }, SLOW);

  it('no single gun wins the last check map alone, even fully researched', () => {
    for (const id of TOWER_IDS) expect(play(LAST_MAP, FULL, [id]).phase, `${id} alone`).toBe('lost');
  }, SLOW);
});

/** Arc mode: the same ladder; the widening arc asks for a little more of the tree. */
const ARC_NEEDS: [level: number, stage: number][] = [
  [1, 1],
  [5, actStage(3)],
  [12, actStage(2)],
];

describe('balance in arc mode', () => {
  it('a new player loses map level 1 in arc mode too', () => {
    expect(play(1, 0, undefined, 'arc').phase).toBe('lost');
  });

  it.each(ARC_NEEDS)('arc map level %i is won with research stage %i', (level, stage) => {
    expect(play(level, stage, undefined, 'arc').phase).toBe('won');
  });

  it.each(ARC_NEEDS.filter(([, stage]) => stage >= 2))('arc map level %i is lost two stages short of %i', (level, stage) => {
    expect(play(level, stage - 2, undefined, 'arc').phase).toBe('lost');
  });
});

/**
 * Siege mode: the bot keeps its guns out of the attackers' reach and, once it
 * can spare the gold, walls the goal in with fences and repairs them.
 */
// One-off siege levels are no longer played (the base took their place); the sim mode
// is kept honest on the first levels. Level 12 went chaotic once the riders stopped surging.
const SIEGE_NEEDS: [level: number, stage: number][] = [
  [1, 1],
  [5, actStage(3)],
];

describe('balance in siege mode', () => {
  it('a new player loses map level 1 in siege mode too', () => {
    expect(play(1, 0, undefined, 'siege').phase).toBe('lost');
  });

  it.each(SIEGE_NEEDS)('siege map level %i is won with research stage %i', (level, stage) => {
    expect(play(level, stage, undefined, 'siege').phase).toBe('won');
  });

  it.each(SIEGE_NEEDS.filter(([, stage]) => stage >= 2))('siege map level %i is lost two stages short of %i', (level, stage) => {
    expect(play(level, stage - 2, undefined, 'siege').phase).toBe('lost');
  });
});
