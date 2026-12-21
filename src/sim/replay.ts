/**
 * Battle replays. The simulation has no randomness, so a battle is kept as
 * where it started plus what came into it from outside, step by step: the
 * player's moves, and in base mode the wall clock (builders), the treasury and
 * the base's building jobs. Played back on a fresh game, it gives the same
 * battle, shot for shot, without storing any pictures.
 *
 * Guns, fences and traps are named by their cell, not by id, so a move still
 * finds its target when ids are handed out in another order.
 */
import { TICK, type Targeting, type TowerId } from './content';
import { BASE_MAP, type BaseState } from './base';
import { Game, type BaseSetup, type BattleSave, type GameOptions, type Structure } from './game';
import type { CommanderSkill } from './commander';
import { buildArcMap, buildPathMap, type Mode } from './maps';
import { levelArcMap, levelMap } from './levels';
import type { Upgrades } from './research';
import type { TrapId } from './traps';
import type { ChallengeId } from './challenges';

export const REPLAY_VERSION = 1;

const copy = <T>(v: T): T => JSON.parse(JSON.stringify(v)) as T;

/** Everything needed to set up the battle as it began. */
export interface ReplayStart {
  mode: Mode;
  level: number;
  upgrades: Upgrades | null;
  aimPrefs: Partial<Record<TowerId, Targeting>>;
  trapAuto: boolean;
  /** Outside the base: the headquarters' level (traps, the strike). */
  hqLevel?: number;
  /** Outside the base: the muster's level (the second bugle). */
  musterLevel?: number;
  /** A challenge on a won map. */
  challenge?: ChallengeId | null;
  /** The break between waves counts down (the app's battles). */
  waveTimer?: boolean;
  /** The Войвода as he came out (level, skills); none when he stayed home. */
  commander?: GameOptions['commander'];
  /** A battle picked up after the app was closed: where it stood then. */
  battle?: BattleSave;
  /** Base mode: the base as it stood (guns, fences and traps included), the treasury, the clock. */
  base?: { state: BaseState; gold: number; speed: number; clock: number };
}

/**
 * One thing that came in from outside, before the given step: [step, kind, ...args].
 * Kinds: build def x y · up x y · sell x y · aim x y mode · fence x y · fup x y ·
 * fsell x y · trap kind x y · tsell x y · tre x y · wave · provoke ·
 * repair what x y · repairAll · rebuild x y · upg upgrades · hq level ·
 * auto on · gold delta · clock ms · job x y endsAt · base state ·
 * branch x y · cmd x y · skill id · reserve on · volley x y · bugle x y.
 * `up` may carry the branch picked.
 */
export type ReplayEntry = [number, string, ...unknown[]];

/** How the battle stood when it ended: a replay that ends otherwise has gone astray. */
export interface ReplayEnd {
  phase: string;
  wave: number;
  lives: number;
  earned: number;
  towers: number;
  hp: number;
}

export interface Replay {
  v: number;
  id: string;
  /** ms when the battle ended. */
  when: number;
  mode: Mode;
  level: number;
  won: boolean;
  /** Base mode: the battle won back the occupied headquarters. */
  retake?: boolean;
  /** Picked up after the app was closed: the replay starts there. */
  resumed?: boolean;
  start: ReplayStart;
  log: ReplayEntry[];
  /** Steps the battle took. */
  steps: number;
  /** Steps at which each wave started (index 0 = wave 1). */
  waves: number[];
  end: ReplayEnd;
}

/** A game set up from a start (base mode: with the hooks given). */
export function gameFromStart(start: ReplayStart, base?: BaseSetup): Game {
  const opts: GameOptions = {
    level: start.level,
    aimPrefs: { ...start.aimPrefs },
    trapAuto: start.trapAuto,
    ...(start.upgrades ? { upgrades: start.upgrades } : {}),
    ...(start.waveTimer ? { waveTimer: true } : {}),
    ...(start.commander ? { commander: copy(start.commander) } : {}),
  };
  if (start.mode === 'siege') return new Game(buildArcMap(BASE_MAP, 'siege'), { ...opts, ...(base ? { base } : {}) });
  const map = start.mode === 'path' ? buildPathMap(levelMap(start.level)) : buildArcMap(levelArcMap(start.level), start.mode);
  const g = new Game(map, {
    ...opts,
    ...(start.hqLevel !== undefined ? { hqLevel: start.hqLevel } : {}),
    ...(start.musterLevel !== undefined ? { musterLevel: start.musterLevel } : {}),
    ...(start.challenge ? { challenge: start.challenge } : {}),
  });
  if (start.battle) g.restoreBattle(JSON.parse(JSON.stringify(start.battle)));
  return g;
}

export function endOf(g: Game): ReplayEnd {
  return {
    phase: g.phase,
    wave: g.wave,
    lives: g.lives,
    earned: Math.round(g.goldEarned),
    towers: g.towers.length,
    hp: Math.round(g.towers.reduce((a, t) => a + Math.max(0, t.hp), 0) + g.buildings.reduce((a, b) => a + Math.max(0, b.hp), 0)),
  };
}

/** The part of the saved base the game reads while it runs (building jobs, levels); guns and the rest come from the field. */
function baseKey(st: BaseState): string {
  return JSON.stringify({ ...st, guns: [], fences: [], traps: [] });
}

type Patched = Record<string, (...a: never[]) => unknown>;

/**
 * Keeps a running battle's replay. Hooks into the game's moves (only those the
 * player makes count; the game's own inner calls do not) and its step.
 */
export class Recorder {
  readonly log: ReplayEntry[] = [];
  readonly waves: number[] = [];
  steps = 0;
  private busy = 0;
  private gold: number;
  private trapAuto: boolean;
  private jobs = new Map<string, number>();
  private baseRef: BaseState | null = null;
  private baseSeen = '';
  private frozen: number | null = null;
  private lastClock: number | null = null;
  private done = false;

  constructor(
    readonly game: Game,
    readonly start: ReplayStart,
    /** Called once, when the battle ends. */
    private readonly onEnd: (r: Replay) => void,
    private readonly resumed = false,
  ) {
    this.gold = game.money;
    this.trapAuto = game.trapAuto;
    const base = game.base;
    if (base) {
      const real = base.now ?? (() => Date.now());
      base.now = () => this.frozen ?? real();
      this.baseRef = base.state;
      this.baseSeen = baseKey(base.state);
      this.lastClock = start.base?.clock ?? null;
    }
    this.noteJobs();
    this.patch();
  }

  /** ms now on the game's clock (base mode). */
  private clockNow(): number {
    this.frozen = null;
    return this.game.base?.now?.() ?? Date.now();
  }

  private add(...e: [string, ...unknown[]]): void {
    this.log.push([this.steps, ...e]);
  }

  private noteJobs(): void {
    this.jobs.clear();
    for (const t of this.game.towers) if (t.job) this.jobs.set(`${t.cx},${t.cy}`, t.job.endsAt);
  }

  /** What changed from outside since the game last moved: the treasury, trap re-arming, the base's jobs, gun timers. */
  private sync(): void {
    const g = this.game;
    if (g.money !== this.gold) this.add('gold', g.money - this.gold);
    if (g.trapAuto !== this.trapAuto) this.add('auto', g.trapAuto);
    for (const t of g.towers) {
      if (!t.job) continue;
      const was = this.jobs.get(`${t.cx},${t.cy}`);
      if (was !== t.job.endsAt) this.add('job', t.cx, t.cy, t.job.endsAt);
    }
    const base = g.base;
    if (base && base.state !== this.baseRef) {
      this.baseRef = base.state;
      const key = baseKey(base.state);
      if (key !== this.baseSeen) {
        this.baseSeen = key;
        this.add('base', JSON.parse(key));
      }
    }
  }

  /** After the game moved: what it is now. */
  private settle(): void {
    while (this.waves.length < this.game.wave) this.waves.push(this.steps);
    this.gold = this.game.money;
    this.trapAuto = this.game.trapAuto;
    this.noteJobs();
  }

  private clock(ms: number): void {
    if (ms === this.lastClock) return;
    this.lastClock = ms;
    this.add('clock', ms);
  }

  private wrap<A extends unknown[], R>(name: string, entry: (...a: A) => unknown[] | null, ok: (r: R) => boolean = () => true): void {
    const g = this.game as unknown as Patched;
    const orig = (g[name] as unknown as (...a: A) => R).bind(this.game);
    (g as unknown as Record<string, (...a: A) => R>)[name] = (...a: A): R => {
      if (this.busy || this.done) return orig(...a);
      this.sync();
      const e = entry(...a);
      if (this.game.base) {
        const now = this.clockNow();
        this.frozen = now;
        this.clock(now);
      }
      this.busy++;
      let r: R;
      try {
        r = orig(...a);
      } finally {
        this.busy--;
        this.frozen = null;
      }
      if (e && ok(r)) this.add(...(e as [string, ...unknown[]]));
      this.settle();
      return r;
    };
  }

  private patch(): void {
    const g = this.game;
    const okR = (r: { ok: boolean }) => r.ok;
    const tower = (id: number) => g.towerById(id);
    const fence = (id: number) => g.fenceById(id);
    const trap = (id: number) => g.trapById(id);
    this.wrap('build', (def: TowerId, x: number, y: number) => ['build', def, x, y], okR);
    this.wrap('upgrade', (id: number, branch?: number) => {
      const e = cellOf('up', tower(id));
      return e && branch !== undefined ? [...e, branch] : e;
    }, okR);
    this.wrap('switchBranch', (id: number) => cellOf('branch', tower(id)), okR);
    this.wrap('moveCommander', (x: number, y: number) => ['cmd', x, y], okR);
    this.wrap('useSkill', (skill: CommanderSkill) => ['skill', skill], okR);
    this.wrap('setReserve', (on: boolean) => ['reserve', on], okR);
    this.wrap('sell', (id: number) => cellOf('sell', tower(id)), okR);
    this.wrap('setAim', (id: number, mode: Targeting) => [...(cellOf('aim', tower(id)) ?? []), mode], okR);
    this.wrap('buildFence', (x: number, y: number) => ['fence', x, y], okR);
    this.wrap('upgradeFence', (id: number) => cellOf('fup', fence(id)), okR);
    this.wrap('sellFence', (id: number) => cellOf('fsell', fence(id)), okR);
    this.wrap('buildTrap', (kind: TrapId, x: number, y: number) => ['trap', kind, x, y], okR);
    this.wrap('sellTrap', (id: number) => cellOf('tsell', trap(id)), okR);
    this.wrap('rechargeTrap', (id: number) => cellOf('tre', trap(id)), okR);
    this.wrap('startWave', () => ['wave'], okR);
    this.wrap('provoke', () => ['provoke'], okR);
    this.wrap('volley', (x: number, y: number) => ['volley', x, y], okR);
    this.wrap('bugle', (x: number, y: number) => ['bugle', x, y], okR);
    this.wrap('repair', (s: Structure) => ['repair', 'kind' in s && s.kind !== 'fence' ? 'building' : 'def' in s ? 'tower' : 'fence', s.cx, s.cy], okR);
    this.wrap('repairAll', () => ['repairAll'], okR);
    this.wrap('rebuildGun', (id: number) => cellOf('rebuild', tower(id)), okR);
    this.wrap('setUpgrades', (u: Upgrades) => ['upg', copy(u)]);
    this.wrap('setHqOutside', (n: number) => ['hq', n]);
    // The step: what came from outside first, the clock when a builder finishes, then the step itself.
    const step = g.step.bind(g);
    g.step = (dt: number): void => {
      if (this.done) return step(dt);
      this.sync();
      if (g.base) {
        const now = this.clockNow();
        if (g.towers.some((t) => t.job && t.job.endsAt <= now)) this.clock(now);
        this.frozen = this.lastClock ?? now;
      }
      this.busy++;
      try {
        step(dt);
      } finally {
        this.busy--;
        this.frozen = null;
      }
      this.steps++;
      this.settle();
      if (g.phase === 'won' || g.phase === 'lost') this.finish();
    };
  }

  private finish(): void {
    if (this.done) return;
    this.done = true;
    const g = this.game;
    const r: Replay = {
      v: REPLAY_VERSION,
      id: `${Date.now().toString(36)}${Math.floor(Math.random() * 1e6).toString(36)}`,
      when: Date.now(),
      mode: this.start.mode,
      level: this.start.level,
      won: g.phase === 'won',
      ...(g.retake ? { retake: true } : {}),
      ...(this.resumed ? { resumed: true } : {}),
      start: this.start,
      log: this.log,
      steps: this.steps,
      waves: this.waves,
      end: endOf(g),
    };
    this.onEnd(r);
  }
}

function cellOf(kind: string, s: { cx: number; cy: number } | undefined): unknown[] | null {
  return s ? [kind, s.cx, s.cy] : null;
}

/** A fresh start for a base battle: the base as it stands now. */
export function baseStart(g: Game, opts: { upgrades: Upgrades | null; aimPrefs: Partial<Record<TowerId, Targeting>>; trapAuto: boolean; speed: number; clock: number; waveTimer?: boolean; commander?: GameOptions['commander'] }): ReplayStart {
  const base = g.base!;
  return {
    mode: 'siege',
    level: g.level,
    upgrades: opts.upgrades ? copy(opts.upgrades) : null,
    aimPrefs: { ...opts.aimPrefs },
    trapAuto: opts.trapAuto,
    ...(opts.waveTimer ? { waveTimer: true } : {}),
    ...(opts.commander ? { commander: copy(opts.commander) } : {}),
    base: { state: copy({ ...base.state, ...g.snapshot() }), gold: g.money, speed: opts.speed, clock: opts.clock },
  };
}

/** Plays a replay back on a fresh game, a step at a time. */
export class ReplayRunner {
  readonly game: Game;
  step = 0;
  private i = 0;
  private clock: number;
  private baseState: BaseState | null;
  private readonly wallet: { gold: number };

  constructor(readonly replay: Replay) {
    const s = replay.start;
    this.clock = s.base?.clock ?? 0;
    this.baseState = s.base ? copy(s.base.state) : null;
    this.wallet = { gold: s.base?.gold ?? 0 };
    const state = () => this.baseState!;
    this.game = gameFromStart(
      s,
      s.base
        ? {
            get state() {
              return state();
            },
            wallet: this.wallet,
            now: () => this.clock,
            speed: s.base.speed,
          }
        : undefined,
    );
  }

  get done(): boolean {
    return this.step >= this.replay.steps;
  }

  /** One step, with what came in before it. */
  advance(): void {
    if (this.done) return;
    const log = this.replay.log;
    while (this.i < log.length && log[this.i]![0] <= this.step) this.apply(log[this.i++]!);
    this.game.step(TICK);
    this.step++;
  }

  /** Whether the battle ended as it did the first time. */
  matches(): boolean {
    return JSON.stringify(endOf(this.game)) === JSON.stringify(this.replay.end);
  }

  private apply(e: ReplayEntry): void {
    const g = this.game;
    const a = e.slice(2);
    const n = (k: number) => a[k] as number;
    const tw = () => g.towerAt(n(0), n(1));
    const fe = () => g.fenceAt(n(0), n(1));
    const tr = () => g.trapAt(n(0), n(1));
    switch (e[1]) {
      case 'build': g.build(a[0] as TowerId, n(1), n(2)); break;
      case 'up': { const t = tw(); if (t) g.upgrade(t.id, a[2] as number | undefined); break; }
      case 'branch': { const t = tw(); if (t) g.switchBranch(t.id); break; }
      case 'cmd': g.moveCommander(n(0), n(1)); break;
      case 'skill': g.useSkill(a[0] as CommanderSkill); break;
      case 'reserve': g.setReserve(!!a[0]); break;
      case 'sell': { const t = tw(); if (t) g.sell(t.id); break; }
      case 'aim': { const t = tw(); if (t) g.setAim(t.id, a[2] as Targeting); break; }
      case 'fence': g.buildFence(n(0), n(1)); break;
      case 'fup': { const f = fe(); if (f) g.upgradeFence(f.id); break; }
      case 'fsell': { const f = fe(); if (f) g.sellFence(f.id); break; }
      case 'trap': g.buildTrap(a[0] as TrapId, n(1), n(2)); break;
      case 'tsell': { const t = tr(); if (t) g.sellTrap(t.id); break; }
      case 'tre': { const t = tr(); if (t) g.rechargeTrap(t.id); break; }
      case 'wave': g.startWave(); break;
      case 'provoke': g.provoke(); break;
      case 'volley': g.volley(n(0), n(1)); break;
      case 'bugle': g.bugle(n(0), n(1)); break;
      case 'repair': {
        const [what, x, y] = a as unknown as [string, number, number];
        const s = what === 'building' ? g.buildingAt(x, y) : what === 'tower' ? g.towerAt(x, y) : g.fenceAt(x, y);
        if (s) g.repair(s);
        break;
      }
      case 'repairAll': g.repairAll(); break;
      case 'rebuild': { const t = tw(); if (t) g.rebuildGun(t.id); break; }
      case 'upg': g.setUpgrades(copy(a[0] as unknown as Upgrades)); break;
      case 'hq': g.setHqOutside(n(0)); break;
      case 'auto': g.trapAuto = !!a[0]; break;
      case 'gold': g.money += n(0); break;
      case 'clock': this.clock = n(0); break;
      case 'job': { const t = tw(); if (t?.job) t.job.endsAt = n(2); break; }
      case 'base': this.baseState = { ...(a[0] as unknown as BaseState) }; break;
    }
  }
}
