import { describe, expect, it } from 'vitest';
import { BASE_MAP, newBase } from '../src/sim/base';
import { TOWER_IDS, TOWERS } from '../src/sim/content';
import { Game } from '../src/sim/game';
import { buildArcMap, buildPathMap, MEADOW } from '../src/sim/maps';
import { upgrades } from '../src/sim/research';

const base = () => {
  const g = new Game(buildArcMap(BASE_MAP, 'siege'), { level: 1, upgrades: upgrades([], TOWER_IDS), base: { state: newBase(), wallet: { gold: 1e6 }, now: () => 0 } });
  return g;
};

describe('build mode', () => {
  it('offers a new gun on the free spot nearest the front of the headquarters, where it can be built', () => {
    const g = base();
    const c = g.buildSpot('crossbow')!;
    expect(c).not.toBeNull();
    expect(g.canBuildAt('crossbow', c.x, c.y)).toBe(true);
    const hq = g.buildCentre(); // in front of the headquarters
    const h = TOWERS.crossbow.size / 2;
    const d = Math.hypot(c.x + h - hq.x, c.y + h - hq.y);
    // Nothing free is closer.
    const { grid } = g.map;
    for (let y = 0; y < grid.rows; y++) for (let x = 0; x < grid.cols; x++) {
      if (g.canBuildAt('crossbow', x, y)) expect(Math.hypot(x + h - hq.x, y + h - hq.y)).toBeGreaterThanOrEqual(d - 1e-9);
    }
  });

  it('offers fences and traps on free tiles, and the next one moves on once one is built', () => {
    const g = base();
    g.money = 1e6;
    const a = g.buildSpot('fence')!;
    expect(g.buildFence(a.x, a.y).ok).toBe(true);
    const b = g.buildSpot('fence')!;
    expect(b).not.toEqual(a);
    expect(g.fenceError(b.x, b.y)).toBeNull();
    const t = g.buildSpot('mine');
    if (t) expect(g.trapError('mine', t.x, t.y)).toBeNull();
  });

  it('a mission map offers guns near the middle of its build tiles', () => {
    const g = new Game(buildPathMap(MEADOW), { level: 1 });
    const c = g.buildSpot('zis3')!;
    expect(g.canBuildAt('zis3', c.x, c.y)).toBe(true);
  });

  it('"whole row" picks the straight run of same-level fences', () => {
    const g = base();
    g.money = 1e6;
    const s = g.buildSpot('fence')!;
    const row: number[] = [];
    for (let k = 0; k < 6; k++) {
      const x = s.x + k;
      if (g.fenceError(x, s.y) !== null) break;
      expect(g.buildFence(x, s.y).ok).toBe(true);
      row.push(g.fenceAt(x, s.y)!.id);
    }
    expect(row.length).toBeGreaterThan(1);
    const picked = g.fenceRow(row[0]!).map((f) => f.id).sort();
    expect(picked).toEqual([...row].sort());
    // A fence of another level ends the run.
    g.upgradeFence(row[row.length - 1]!);
    expect(g.fenceRow(row[0]!).length).toBe(row.length - 1);
  });
});
