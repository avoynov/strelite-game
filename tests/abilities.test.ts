import { describe, expect, it } from 'vitest';
import { ENEMIES, TICK, TOWER_IDS } from '../src/sim/content';
import { RESEARCH, upgrades } from '../src/sim/research';
import { Game, type GameEvent } from '../src/sim/game';
import { buildArcMap, buildPathMap, MEADOW } from '../src/sim/maps';
import { BASE_MAP, buildingHp, newBase } from '../src/sim/base';
import { BUGLE, bugleSquad, earlyGold, VOLLEY, volleyRounds, WAVE_BREAK } from '../src/sim/abilities';
import { challengeGold } from '../src/sim/challenges';
import type { EnemyId } from '../src/sim/content';
import type { WaveGroup } from '../src/sim/waves';

function scenario(groups: Partial<WaveGroup>[], opts: { hqLevel?: number; musterLevel?: number; done?: string[]; waveTimer?: boolean; challenge?: 'fast' | 'armor' | 'three' | 'notraps' } = {}): Game {
  const g = new Game(buildPathMap(MEADOW), {
    level: 8,
    hqLevel: opts.hqLevel ?? 0,
    musterLevel: opts.musterLevel ?? -1,
    waveTimer: opts.waveTimer,
    challenge: opts.challenge,
    ...(opts.done ? { upgrades: upgrades(opts.done, TOWER_IDS) } : {}),
    waves: () => ({
      groups: groups.map((gr) => ({ enemy: 'infantry' as EnemyId, count: 1, hp: ENEMIES[gr.enemy ?? 'infantry'].baseHp, interval: 1, delay: 0, reward: 1, ...gr })),
      clearBonus: 40,
    }),
    totalWaves: 3,
  });
  g.money = 1e5;
  return g;
}

/** Step until `done` holds (or `max` seconds pass). */
function until(g: Game, done: () => boolean, max = 120): void {
  for (let i = 0; i < max / TICK && !done(); i++) {
    g.step(TICK);
    g.drainEvents();
  }
}

function play(g: Game, seconds: number): GameEvent[] {
  const ev: GameEvent[] = [];
  for (let i = 0; i < seconds / TICK && g.phase !== 'lost' && g.phase !== 'won'; i++) {
    g.step(TICK);
    ev.push(...g.drainEvents());
  }
  return ev;
}

describe('next wave and the break', () => {
  it('shows the next wave unit by unit, flyers and bosses marked', () => {
    const g = scenario([{ enemy: 'infantry', count: 5 }, { enemy: 'infantry', count: 3 }, { enemy: 'drone', count: 2 }, { enemy: 'fortress', count: 1 }]);
    const p = g.wavePreview();
    expect(p.find((r) => r.enemy === 'infantry')?.count).toBe(8);
    expect(p.find((r) => r.enemy === 'drone')?.air).toBe(true);
    expect(p.find((r) => r.enemy === 'fortress')?.boss).toBe(true);
    g.startWave();
    expect(g.wavePreview()).toEqual([]);
  });

  it('counts the break down, pays for calling early, and starts the wave itself when it runs out', () => {
    const g = scenario([{ count: 1, hp: 1 }], { waveTimer: true });
    g.build('crossbow', 3, 3);
    // No countdown before the first wave.
    expect(g.breakLeft).toBeNull();
    g.startWave();
    until(g, () => g.phase === 'build');
    expect(g.breakLeft).toBe(WAVE_BREAK.seconds);
    // Called at once: half the next wave's clear bonus.
    const money = g.money;
    const gold = g.earlyGoldNow();
    expect(gold).toBe(earlyGold(40, g.breakLeft!));
    expect(gold).toBeGreaterThan(0);
    const ev: GameEvent[] = [];
    g.startWave();
    ev.push(...g.drainEvents());
    expect(g.money).toBe(money + gold);
    expect(ev.find((e) => e.type === 'waveStart')).toMatchObject({ early: gold });
    // Left alone, the third wave comes by itself after the break, with no gold for it.
    until(g, () => g.phase === 'build');
    expect(g.wave).toBe(2);
    const left = g.money;
    play(g, WAVE_BREAK.seconds + TICK * 2);
    expect(g.wave).toBe(3);
    expect(g.money).toBeLessThanOrEqual(left + 1);
  });

  it('runs no countdown when the timer is off (tests, the balance bot)', () => {
    const g = scenario([{ count: 1, hp: 1 }]);
    g.build('crossbow', 3, 3);
    g.startWave();
    play(g, 40);
    expect(g.breakLeft).toBeNull();
    expect(g.earlyGoldNow()).toBe(0);
  });
});

describe('the headquarters’ strike', () => {
  it('opens with headquarters 2 and fires the era’s round', () => {
    expect(volleyRounds(1)).toEqual([]);
    expect(volleyRounds(2)).toEqual(['stone']);
    expect(volleyRounds(5)).toEqual(['fire']);
    expect(volleyRounds(7)).toEqual(['shell']);
    expect(volleyRounds(9)).toEqual(['rail']);
    expect(volleyRounds(11)).toEqual(['shell', 'fire', 'rail']);
    expect(scenario([]).abilityOpen('volley')).toBe(false);
    expect(scenario([], { hqLevel: 1 }).abilityOpen('volley')).toBe(true);
  });

  it('only fires in a wave, hits where tapped, then reloads two minutes', () => {
    const g = scenario([{ enemy: 'truck', count: 3, interval: 0.2 }], { hqLevel: 5 });
    expect(g.volley(5, 5)).toEqual({ ok: false, reason: 'notReady' });
    g.startWave();
    play(g, 3);
    const e = g.enemies[0]!;
    const hp = e.hp;
    expect(g.volley(e.x, e.y).ok).toBe(true);
    expect(g.abilityLeft('volley')).toBe(VOLLEY.cooldown);
    expect(g.volley(e.x, e.y)).toEqual({ ok: false, reason: 'notReady' });
    const ev = play(g, 3);
    expect(ev.some((x) => x.type === 'volleyHit')).toBe(true);
    const after = g.enemies.find((x) => x.id === e.id);
    expect(!after || after.hp < hp).toBe(true);
  });

  it('reloads quicker with research: 120, 100, 85, 70 seconds', () => {
    const ids = RESEARCH.filter((r) => r.effect.kind === 'cooldown' && r.effect.ability === 'volley').map((r) => r.id);
    expect(ids).toHaveLength(3);
    const cds = [0, 1, 2, 3].map((n) => scenario([], { hqLevel: 1, done: ids.slice(0, n) }).abilityCooldown('volley'));
    expect(cds).toEqual([120, 100, 85, 70]);
    const bugle = RESEARCH.filter((r) => r.effect.kind === 'cooldown' && r.effect.ability === 'bugle').map((r) => r.id);
    expect([0, 1, 2, 3].map((n) => scenario([], { musterLevel: 2, done: bugle.slice(0, n) }).abilityCooldown('bugle'))).toEqual([180, 150, 125, 100]);
  });
});

describe('the second bugle', () => {
  it('opens with muster 3 and sends more riders as the muster grows', () => {
    expect(bugleSquad(2)).toBe(0);
    expect(bugleSquad(3)).toBe(3);
    expect(bugleSquad(5)).toBe(4);
    expect(bugleSquad(9)).toBe(6);
    expect(bugleSquad(11)).toBe(6);
    expect(scenario([], { musterLevel: 1 }).abilityOpen('bugle')).toBe(false);
    expect(scenario([], { musterLevel: 2 }).abilityOpen('bugle')).toBe(true);
  });

  it('riders hold the enemy where they stand, then ride home', () => {
    const g = scenario([{ enemy: 'infantry', count: 4, hp: 1e6, interval: 0.5 }], { musterLevel: 2 });
    g.startWave();
    play(g, 1);
    const lead = g.enemies[0]!;
    // Ahead of the column on its own road.
    const ahead = g.predict(lead, 4);
    expect(g.bugle(ahead.x, ahead.y).ok).toBe(true);
    expect(g.allies).toHaveLength(3);
    expect(g.raiders()).toHaveLength(3);
    // They meet the column and stop it.
    let held = 0;
    for (let i = 0; i < 8 / TICK; i++) {
      g.step(TICK);
      held = Math.max(held, g.enemies.filter((e) => (e.held ?? 0) > 0).length);
    }
    expect(held).toBeGreaterThan(0);
    const lead2 = g.enemies[0]!;
    expect(Math.hypot(lead2.x - ahead.x, lead2.y - ahead.y)).toBeLessThan(3);
    play(g, BUGLE.hold + 2);
    expect(g.allies).toHaveLength(0);
  });
});

describe('challenges', () => {
  it('fast enemies, double armour, three kinds, no traps', () => {
    const fast = scenario([{ enemy: 'truck', count: 1 }], { challenge: 'fast' });
    const plain = scenario([{ enemy: 'truck', count: 1 }]);
    for (const g of [fast, plain]) {
      g.startWave();
      play(g, 1);
    }
    expect(fast.speedOf(fast.enemies[0]!)).toBeCloseTo(plain.speedOf(plain.enemies[0]!) * 1.3, 5);
    const armor = scenario([{ enemy: 'truck', count: 1 }], { challenge: 'armor' });
    armor.startWave();
    play(armor, 1);
    expect(armor.armorOf(armor.enemies[0]!)).toBe(ENEMIES.truck.armor * 2);

    const three = scenario([], { challenge: 'three' });
    for (const k of ['zis3', 'howitzer', 'scorpion'] as const) three.builtKinds.add(k);
    expect(three.kindAllowed('zis3')).toBe(true);
    expect(three.kindAllowed('crossbow')).toBe(false);
    const spot = three.buildSpot('crossbow');
    expect(spot).not.toBeNull();
    expect(three.build('crossbow', spot!.x, spot!.y)).toEqual({ ok: false, reason: 'challenge' });
    expect(scenario([]).kindAllowed('scorpion')).toBe(true);

    const notraps = scenario([], { challenge: 'notraps', hqLevel: 5 });
    expect(notraps.buildTrap('mine', 2, 2)).toEqual({ ok: false, reason: 'challenge' });
  });

  it('pays half the win reward the first time', () => {
    expect(challengeGold(10)).toBe(250);
  });

  it('the hidden gun (HQ 8+) opens first: its rounds leave after the clip delay and come down on the target', () => {
    const state = newBase();
    state.buildings.hq = { level: 7, hp: buildingHp('hq', 7) };
    const g = new Game(buildArcMap(BASE_MAP, 'siege'), { level: 1, upgrades: upgrades([], TOWER_IDS), base: { state, wallet: { gold: 1e6 }, now: () => 0 } });
    g.startWave();
    expect(g.volley(g.hq!.x + 6, g.hq!.y).ok).toBe(true);
    const start = g.drainEvents().find((e) => e.type === 'volley');
    expect(start && start.type === 'volley' && start.clip).toBe(true);
    let fired = -1;
    let hit: GameEvent | undefined;
    for (let i = 0; i < 4 / TICK && !hit; i++) {
      g.step(TICK);
      for (const e of g.drainEvents()) {
        if (e.type === 'volleyFire' && fired < 0) fired = g.time;
        if (e.type === 'volleyHit') hit = e;
      }
    }
    expect(fired).toBeGreaterThanOrEqual(VOLLEY.clipDelay - TICK);
    expect(fired).toBeLessThan(VOLLEY.clipDelay + 2 * TICK);
    expect(hit && hit.type === 'volleyHit' && hit.drop).toBe(true);
  });
});
