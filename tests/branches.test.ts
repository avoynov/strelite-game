import { describe, expect, it } from 'vitest';
import { TOWER_IDS, TOWERS } from '../src/sim/content';
import { Game } from '../src/sim/game';
import { buildPathMap, MEADOW } from '../src/sim/maps';
import { waveOfStrength } from '../src/sim/waves';
import { BRANCH_LEVEL, BRANCHES } from '../src/sim/branches';
import { bg } from '../src/i18n/bg';
import { run } from './helpers/bot';

const newGame = () => new Game(buildPathMap(MEADOW), { level: 40, totalWaves: 15, waves: (n, l) => waveOfStrength(n, l) });

/** A gun raised to level V on the branch given. */
function atFive(g: Game, id: (typeof TOWER_IDS)[number], branch: number) {
  g.money = 1e6;
  expect(g.build(id, 2, 2)).toEqual({ ok: true });
  const t = g.towers[g.towers.length - 1]!;
  while (t.level < BRANCH_LEVEL) expect(g.upgrade(t.id, branch).ok).toBe(true);
  return t;
}

describe('branches', () => {
  it('every gun has two named branches', () => {
    for (const id of TOWER_IDS) {
      expect(BRANCHES[id]).toHaveLength(2);
      for (const i of [0, 1]) expect(bg).toHaveProperty(`branch.${id}.${i}`);
    }
  });

  it('the branch is picked on the way to V and only counts from V', () => {
    const g = newGame();
    g.money = 1e6;
    g.build('howitzer', 2, 2);
    const t = g.towers[0]!;
    for (let i = 0; i < BRANCH_LEVEL - 1; i++) g.upgrade(t.id, 1);
    expect(t.branch).toBeUndefined();
    const before = g.levelOf(t).damage;
    g.upgrade(t.id, 1);
    expect(t.branch).toBe(1);
    expect(g.levelOf(t).damage).toBeCloseTo(TOWERS.howitzer.levels[BRANCH_LEVEL].damage * BRANCHES.howitzer[1].damage!, 0);
    expect(g.levelOf(t).splash!).toBeLessThan(TOWERS.howitzer.levels[BRANCH_LEVEL].splash!);
    expect(before).toBe(TOWERS.howitzer.levels[BRANCH_LEVEL - 1].damage);
  });

  it('switches branch for gold, never during an attack in the base', () => {
    const g = newGame();
    const t = atFive(g, 'crossbow', 0);
    const cost = g.branchSwitchCost(t)!;
    expect(cost).toBeGreaterThan(0);
    const money = g.money;
    expect(g.switchBranch(t.id)).toEqual({ ok: true });
    expect(t.branch).toBe(1);
    expect(g.money).toBe(money - cost);
    expect(g.towerDef(t).pierce).toBeGreaterThan(TOWERS.crossbow.pierce);
    const low = newGame();
    low.money = 1e6;
    low.build('crossbow', 2, 2);
    expect(low.switchBranch(low.towers[0]!.id)).toEqual({ ok: false, reason: 'locked' });
  });

  it.each(TOWER_IDS.flatMap((id) => [[id, 0], [id, 1]] as const))('%s on branch %i fights a wave', (id, branch) => {
    const g = newGame();
    atFive(g, id, branch);
    g.startWave();
    run(g, 40);
    const t = g.towers[0]!;
    expect(Number.isFinite(t.stats.dealt)).toBe(true);
    for (const e of g.enemies) expect(Number.isFinite(e.hp)).toBe(true);
  });
});
