import { describe, expect, it } from 'vitest';
import { ENEMIES, TICK, TOWER_IDS, TOWERS, type TowerId } from '../src/sim/content';
import { RESEARCH, RESEARCH_SETS, upgrades } from '../src/sim/research';
import { Game, type GameEvent } from '../src/sim/game';
import { buildPathMap, MEADOW } from '../src/sim/maps';
import type { WaveGroup } from '../src/sim/waves';

/** A game on a late map level (everything unlocked) whose first wave is exactly `groups`. */
function scenario(groups: Partial<WaveGroup>[], done?: string[]): Game {
  const g = new Game(buildPathMap(MEADOW), {
    level: 8,
    ...(done ? { upgrades: upgrades(done, TOWER_IDS) } : {}),
    waves: () => ({
      groups: groups.map((gr) => ({ enemy: 'infantry', count: 1, hp: ENEMIES[gr.enemy ?? 'infantry'].baseHp, interval: 1, delay: 0, reward: 1, ...gr })),
      clearBonus: 0,
    }),
  });
  g.money = 1e6;
  return g;
}

function buildNear(g: Game, def: TowerId, x: number, y: number): number {
  let best: [number, number] | null = null;
  for (let cy = 0; cy < 30; cy++) {
    for (let cx = 0; cx < 30; cx++) {
      if (!g.canBuildAt(def, cx, cy)) continue;
      if (!best || Math.hypot(cx - x, cy - y) < Math.hypot(best[0] - x, best[1] - y)) best = [cx, cy];
    }
  }
  expect(best).not.toBeNull();
  expect(g.build(def, best![0], best![1]).ok).toBe(true);
  return g.towers[g.towers.length - 1]!.id;
}

function play(g: Game, seconds: number, each?: () => void): GameEvent[] {
  const events: GameEvent[] = [];
  for (let i = 0; i < seconds / TICK && g.phase !== 'lost'; i++) {
    g.step(TICK);
    events.push(...g.drainEvents());
    each?.();
  }
  return events;
}

const hits = (ev: GameEvent[]) => ev.filter((e): e is Extract<GameEvent, { type: 'hit' }> => e.type === 'hit');

describe('new guns', () => {
  it('dazzle lamp: stuns what is in its cone and deals no damage at first', () => {
    const g = scenario([{ enemy: 'truck', count: 3, hp: 1e5, interval: 0.6 }]);
    buildNear(g, 'flasher', 4, 2);
    g.startWave();
    let stunned = 0;
    const ev = play(g, 40, () => {
      if (g.enemies.some((e) => e.alive && e.stun > 0)) stunned++;
    });
    expect(ev.some((e) => e.type === 'flash')).toBe(true);
    expect(stunned).toBeGreaterThan(0);
    expect(hits(ev)).toHaveLength(0);
  });

  it('rockets only shoot at flyers', () => {
    const ground = scenario([{ enemy: 'truck', count: 3, hp: 1e5 }]);
    buildNear(ground, 'rockets', 4, 2);
    ground.startWave();
    expect(play(ground, 30).some((e) => e.type === 'shot')).toBe(false);
    const air = scenario([{ enemy: 'drone', count: 3, hp: 1e5 }]);
    buildNear(air, 'rockets', 4, 2);
    air.startWave();
    expect(hits(play(air, 30)).length).toBeGreaterThan(0);
  });

  it('devil\'s glass and the soul-ripper cut through any armour by share of health', () => {
    for (const id of ['glass', 'harpoon'] as const) {
      const g = scenario([{ enemy: 'tank', hp: 20000 }]);
      buildNear(g, id, 4, 2);
      g.startWave();
      play(g, 40);
      const tank = g.enemies.find((e) => e.def === 'tank');
      // A plain gun barely scratches armour 14; these take a share of its health.
      expect(tank ? tank.hp : 0, id).toBeLessThan(20000 * 0.8);
    }
  });

  it('ricochet: a disc bounces on to further enemies', () => {
    const g = scenario([{ enemy: 'infantry', count: 8, hp: 1e5, interval: 0.3 }]);
    buildNear(g, 'ricochet', 4, 2);
    g.startWave();
    expect(play(g, 40).some((e) => e.type === 'bounce')).toBe(true);
  });

  it('steel bees: a burst of many darts, then a pause', () => {
    const g = scenario([{ enemy: 'infantry', count: 20, hp: 1e5, interval: 0.3 }]);
    const id = buildNear(g, 'bees', 4, 2);
    g.startWave();
    const shots = play(g, 3.5).filter((e) => e.type === 'shot' && e.towerId === id);
    expect(shots.length).toBeGreaterThanOrEqual(TOWERS.bees.levels[0].darts!);
    expect(shots.length).toBeLessThanOrEqual(2 * TOWERS.bees.levels[0].darts!);
  });

  it('steel bees: no bee flies at an enemy that other rounds will kill before it strikes', () => {
    const g = scenario([{ enemy: 'infantry', count: 6, hp: 1e5, interval: 0.4 }]);
    const id = buildNear(g, 'bees', 4, 2);
    const t = g.towerById(id)!;
    // Hold the bees back until the enemies are in range, then look at one of them.
    t.burst = 0;
    t.refills = Array(TOWERS.bees.levels[0].darts!).fill(1e9);
    g.startWave();
    const sim = g as unknown as {
      candidates(t: unknown): { id: number; hp: number; x: number; y: number }[];
      pickDart(t: unknown, from?: unknown, salt?: number, p?: unknown): { id: number } | undefined;
      launch(t: unknown, kind: string, targetId: number, damage: number, def: unknown, lvl: unknown, tx: number, ty: number): { id: number; loop?: number; targetId: number; recheck?: number };
      forecast: unknown;
    };
    for (let i = 0; i < 60 / TICK && sim.candidates(t).length < 3; i++) g.step(TICK);
    const near = sim.candidates(t);
    expect(near.length).toBeGreaterThanOrEqual(2);
    const [a] = near;
    const bee = TOWERS.bees.levels[0].damage;
    const def = TOWERS.bees;
    const lvl = TOWERS.bees.levels[0];
    const picks = (n: number) => {
      const seen = new Set<number>();
      for (let i = 0; i < n; i++) {
        sim.forecast = null;
        g.nextId += 1;
        const e = sim.pickDart(t);
        if (e) seen.add(e.id);
      }
      return seen;
    };
    // Another gun's round, striking first, will kill `a`: no bee goes there.
    a.hp = 1e5;
    const shot = sim.launch(t, 'direct', a.id, 1e5, def, lvl, a.x, a.y);
    (shot as { x: number; y: number }).x = a.x;
    (shot as { x: number; y: number }).y = a.y;
    expect(picks(200).has(a.id)).toBe(false);
    // With a fifth of a bee's damage left there, the bees still fly at it.
    (shot as { damage?: number }).damage = 1e5 - 0.2 * bee;
    expect(picks(200).has(a.id)).toBe(true);
  });

  it('tailspear locks on to the rearmost enemy in range', () => {
    const g = scenario([{ enemy: 'truck', count: 8, hp: 1e5, interval: 0.5 }]);
    const id = buildNear(g, 'zadnoper', 6, 2);
    g.startWave();
    let last = 0;
    let locks = 0;
    play(g, 40, () => {
      const t = g.towerById(id)!;
      if (!t.targetId || t.targetId === last) return;
      last = t.targetId;
      const target = g.enemies.find((e) => e.id === t.targetId)!;
      const inRange = g.enemies.filter((e) => e.alive && Math.hypot(e.x - t.x, e.y - t.y) <= g.levelOf(t).range);
      // A new lock: nothing in range is further from the goal than it (later trucks are further back).
      expect(inRange.every((e) => e.id <= target.id)).toBe(true);
      locks++;
    });
    expect(locks).toBeGreaterThan(1);
  });

  it('tarkan gun: every gun has a name and the sure-kill gun finishes what it starts', () => {
    for (const id of TOWER_IDS) expect(TOWERS[id].levels.length).toBeGreaterThanOrEqual(5);
    const g = scenario([{ enemy: 'infantry', count: 6, hp: 30, interval: 0.5 }]);
    buildNear(g, 'tarkan', 4, 2);
    g.startWave();
    const ev = play(g, 40);
    expect(ev.filter((e) => e.type === 'kill').length).toBeGreaterThan(3);
  });
});

describe('levels VI and VII', () => {
  it('open by research after level V, in the acts of their headquarters, and grow clearly', () => {
    const six = RESEARCH.find((r) => r.id === 'lvl6.harpoon')!;
    const seven = RESEARCH.find((r) => r.id === 'lvl7.harpoon')!;
    expect(six.requires).toEqual(['lvl5.harpoon']);
    expect(seven.requires).toEqual(['lvl6.harpoon']);
    expect(six.hq).toBe(11);
    expect(RESEARCH_SETS.find((s) => s.id === 'harpoon')!.items).toEqual(expect.arrayContaining(['lvl6.harpoon', 'lvl7.harpoon']));
    const all = upgrades(RESEARCH.map((r) => r.id), TOWER_IDS);
    expect(all.maxLevel.harpoon).toBe(7);
    expect(all.maxLevel.bees).toBe(7);
    const l = TOWERS.harpoon.levels;
    expect(l[6]!.pct! - l[5]!.pct!).toBeGreaterThan(0.01);
    expect(l[6]!.fireInterval).toBeLessThan(l[5]!.fireInterval);
    // Every gun: VI hits ×1.10 and fires faster than V, VII ×1.18 of VI; each reaches further.
    for (const id of TOWER_IDS) {
      const [v, vi, vii] = [TOWERS[id].levels[4]!, TOWERS[id].levels[5]!, TOWERS[id].levels[6]!];
      if (v.damage > 0) {
        expect(vi.damage / v.damage, id).toBeCloseTo(1.1, 1);
        expect(vii.damage / vi.damage, id).toBeCloseTo(1.18, 1);
      }
      expect(vi.fireInterval, id).toBeLessThan(v.fireInterval);
      expect(vii.fireInterval, id).toBeLessThan(vi.fireInterval);
      expect(vi.range, id).toBeGreaterThan(v.range);
      expect(vii.range, id).toBeGreaterThan(vi.range);
    }
    // The steel bees stay the strongest gun at VII: most damage a second of every gun that deals damage.
    const dps = (id: (typeof TOWER_IDS)[number]) => {
      const l = TOWERS[id].levels[6]!;
      return ((l.damage * (l.darts ?? 1)) / l.fireInterval) * (1 + (l.splash ?? 0));
    };
    for (const id of TOWER_IDS) if (id !== 'bees') expect(dps('bees'), id).toBeGreaterThan(dps(id));
  });
});
