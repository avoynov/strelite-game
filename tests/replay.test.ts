import { describe, expect, it } from 'vitest';
import { TICK, TOWER_IDS } from '../src/sim/content';
import { baseStart, gameFromStart, Recorder, ReplayRunner, type Replay, type ReplayStart } from '../src/sim/replay';
import { upgrades } from '../src/sim/research';
import { spend } from './helpers/bot';
import { Campaign } from './helpers/baseBot';
import type { Game } from '../src/sim/game';

/** What two games that ran the same way share, to the last digit. */
const state = (g: Game) => ({
  lives: g.lives,
  wave: g.wave,
  phase: g.phase,
  money: g.money,
  earned: g.goldEarned,
  enemies: g.enemies.map((e) => [e.def, e.hp, e.x, e.y]),
  towers: g.towers.map((t) => [t.def, t.cx, t.cy, t.level, t.hp, t.stats.dealt, t.stats.kills]),
  fences: g.fences.map((f) => [f.cx, f.cy, f.hp]),
  buildings: g.buildings.map((b) => [b.kind, b.hp]),
  branches: g.towers.map((t) => t.branch ?? -1),
  commander: g.commander ? [g.commander.x, g.commander.y, g.commander.hp, g.commander.kills] : null,
  reserve: g.reserve,
});

/** Play a replay back, checking the state at every step against the one kept from the battle. */
function check(r: Replay, seen: Map<number, ReturnType<typeof state>>): void {
  const run = new ReplayRunner(JSON.parse(JSON.stringify(r)) as Replay);
  while (!run.done) {
    run.advance();
    const want = seen.get(run.step);
    if (want) expect(state(run.game), `step ${run.step}`).toEqual(want);
  }
  expect(run.matches()).toBe(true);
}

describe('battle replays', () => {
  it('plays back the break between waves, early calls, the strike, the second bugle and a challenge', () => {
    const start: ReplayStart = { mode: 'path', level: 6, upgrades: null, aimPrefs: {}, trapAuto: true, hqLevel: 5, musterLevel: 4, challenge: 'fast', waveTimer: true };
    const g = gameFromStart(start);
    let replay: Replay | null = null;
    const rec = new Recorder(g, start, (r) => (replay = r));
    const seen = new Map<number, ReturnType<typeof state>>();
    g.money += 3000;
    spend(g);
    g.startWave();
    let early = false;
    for (let i = 0; i < 60000 && g.phase !== 'won' && g.phase !== 'lost'; i++) {
      // Call one break short, sit the others out; strike and sound the bugle whenever they are ready.
      if (g.phase === 'build' && g.breakLeft !== null && !early) {
        early = true;
        spend(g);
        g.startWave();
      }
      const e = g.enemies[0];
      if (e && g.canUse('volley')) g.volley(e.x, e.y);
      if (e && g.canUse('bugle')) {
        const a = g.predict(e, 2);
        g.bugle(a.x, a.y);
      }
      g.step(TICK);
      if (rec.steps % 50 === 0) seen.set(rec.steps, state(g));
    }
    expect(replay).not.toBeNull();
    expect(replay!.log.some((x) => x[1] === 'volley')).toBe(true);
    expect(replay!.log.some((x) => x[1] === 'bugle')).toBe(true);
    check(replay!, seen);
  });

  for (const mode of ['path', 'arc'] as const) {
    it(`${mode}: the replay plays the battle back exactly, moves, research and gold from outside included`, () => {
      const start: ReplayStart = { mode, level: 4, upgrades: null, aimPrefs: {}, trapAuto: true };
      const g = gameFromStart(start);
      let replay: Replay | null = null;
      const rec = new Recorder(g, start, (r) => (replay = r));
      const seen = new Map<number, ReturnType<typeof state>>();
      g.money += 3000;
      spend(g);
      for (let n = 0; n < 40 && g.phase === 'build'; n++) {
        if (n === 1) g.setUpgrades(upgrades([], TOWER_IDS));
        if (n === 2 && g.towers[0]) g.sell(g.towers[0].id);
        if (n === 2) g.money += 777;
        spend(g);
        g.startWave();
        for (let i = 0; i < 20000 && g.phase === 'wave'; i++) {
          g.step(TICK);
          if (i === 200 && g.towers[1]) g.upgrade(g.towers[1].id);
          if (rec.steps % 50 === 0) seen.set(rec.steps, state(g));
        }
      }
      expect(replay).not.toBeNull();
      const r = replay!;
      expect(r.steps).toBe(rec.steps);
      expect(r.waves.length).toBe(g.wave);
      check(r, seen);
    });
  }

  it('branches, the Войвода and the reserve play back exactly', () => {
    const start: ReplayStart = { mode: 'path', level: 40, upgrades: null, aimPrefs: {}, trapAuto: true, hqLevel: 9, commander: { level: 4, skills: ['forward', 'strike'] } };
    const g = gameFromStart(start);
    let replay: Replay | null = null;
    const rec = new Recorder(g, start, (r) => (replay = r));
    const seen = new Map<number, ReturnType<typeof state>>();
    expect(g.setReserve(true).ok).toBe(true);
    g.money += 20000;
    spend(g);
    let picked = 0;
    for (let n = 0; n < 40 && g.phase === 'build'; n++) {
      spend(g);
      for (const t of g.towers) for (let k = 0; k < 6; k++) g.upgrade(t.id, t.id % 2);
      picked = Math.max(picked, g.towers.filter((t) => t.branch !== undefined).length);
      const tb = g.towers.find((t) => t.branch !== undefined);
      if (n === 0 && tb) {
        g.money += 5000;
        expect(g.switchBranch(tb.id)).toEqual({ ok: true });
      }
      g.startWave();
      for (let i = 0; i < 20000 && g.phase === 'wave'; i++) {
        g.step(TICK);
        if (i % 300 === 100 && g.commander && g.enemies[0]) g.moveCommander(Math.round(g.enemies[0].x), Math.round(g.enemies[0].y));
        if (i % 400 === 0) g.useSkill(i % 800 ? 'forward' : 'strike');
        if (rec.steps % 50 === 0) seen.set(rec.steps, state(g));
      }
    }
    expect(picked).toBeGreaterThan(0);
    expect(replay).not.toBeNull();
    const r = replay!;
    for (const kind of ['reserve', 'cmd', 'skill', 'branch']) expect(r.log.some((e) => e[1] === kind), kind).toBe(true);
    check(r, seen);
  }, 30_000);

  it('base: an attack plays back exactly, with builders finishing on the clock mid-battle', () => {
    const c = new Campaign();
    c.wallet.gold = 4000;
    c.prepare();
    c.save();
    const g = c.open();
    const start = baseStart(g, { upgrades: null, aimPrefs: {}, trapAuto: true, speed: 1, clock: g.base!.now!() });
    let replay: Replay | null = null;
    const rec = new Recorder(g, start, (r) => (replay = r));
    const seen = new Map<number, ReturnType<typeof state>>();
    let rebuilt: [number, number] | null = null;
    c.wallet.gold += 2500;
    expect(g.provoke().ok).toBe(true);
    for (let i = 0; i < 60000 && g.phase !== 'won' && g.phase !== 'lost'; i++) {
      if (g.phase === 'build') {
        g.repairAll();
        spend(g);
        g.startWave();
      }
      if (i === 300) {
        // A gun sold and put back mid-attack: a builder sets it up on the clock.
        const t = g.towers.find((x) => x.def === 'crossbow' && x.hp > 0)!;
        const [def, cx, cy] = [t.def, t.cx, t.cy];
        g.sell(t.id);
        expect(g.build(def, cx, cy).ok).toBe(true);
        rebuilt = [cx, cy];
      }
      g.step(TICK);
      if (rec.steps % 40 === 0) seen.set(rec.steps, state(g));
    }
    expect(replay).not.toBeNull();
    // Builders were at work during the attack (gun jobs started in battle finish by the clock).
    expect(replay!.log.some((e) => e[1] === 'build')).toBe(true);
    expect(g.towerAt(...rebuilt!)?.job).toBeUndefined();
    check(replay!, seen);
  });
});
