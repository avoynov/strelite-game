import { afterArmor, applyDamage } from './damage';
import { gunOpen, hqGunCap, levelHq, type Upgrades } from './research';
import { BASE_ROLES, DAMAGE_GROWTH, ECONOMY, ENEMIES, FENCE_LEVELS, gunHp, PUSH_DPS, TOWERS, type Assault, type BaseRole, type EnemyDef, type EnemyId, type Targeting, type TowerDef, type TowerId, type TowerLevel } from './content';
import { FlowField } from './flowField';
import type { Cell } from './grid';
import type { BuiltMap } from './maps';
import { arcHalfWidth, arcHpFactor, levelWaves, siegeHpFactor } from './levels';
import {
  BASE_RULES,
  BUILDING_KINDS,
  BUILDING_SIZE,
  BUILDING_SPOTS,
  buildingHp,
  buildingValue,
  builders,
  gunJobSeconds,
  HQ_LEVELS,
  hqThreat,
  inBuildArea,
  baseHpFactor,
  repairCost,
  takesBuilder,
  type BaseBuilding,
  type BaseState,
  type BuildingKind,
  type GunJob,
  type Occupier,
  arsenalGuns,
} from './base';
import { BUGLE, bugleSquad, earlyGold, HIDDEN_GUN_HQ, refHp, VOLLEY, VOLLEY_ROUNDS, volleyRounds, WAVE_BREAK, type AbilityId, type VolleyKind } from './abilities';
import { CHALLENGE_RULES, isChallengeId, type ChallengeId } from './challenges';
import { goldBefore, RESERVE, reserveGroups, waveSpec, waveStrength, type WaveSpec } from './waves';
import { demoted, rankOf, RANKS } from './progress';
import { COMMANDER, commanderDamage, commanderHp, SKILL_IDS, SKILLS, type CommanderSkill } from './commander';
import { BRANCH_LEVEL, BRANCH_SWITCH_SHARE, branchMod, FRAGMENT, withBranch, type BranchMod } from './branches';
import { isTrapId, TAR_BURN, trapCap, trapOpen, TRAPS, type TrapId } from './traps';

export type Phase = 'build' | 'wave' | 'won' | 'lost';

const BATTLE_SAVE_VERSION = 1;

/** A running path or arc battle, as saved between visits. */
export interface BattleSave {
  v: number;
  mode: 'path' | 'arc' | 'siege';
  level: number;
  totalWaves: number;
  lives: number;
  wave: number;
  phase: Phase;
  time: number;
  goldEarned: number;
  money: number;
  nextId: number;
  spawned: number;
  spawnState: Array<{ left: number; timer: number }>;
  towers: Tower[];
  enemies: Enemy[];
  projectiles: Projectile[];
  traps?: Trap[];
  commander?: Commander | null;
  reserve?: boolean;
  /** Seconds of the break between waves still to run. */
  breakLeft?: number | null;
  /** Seconds until the headquarters' strike and the second bugle are ready. */
  volleyIn?: number;
  bugleIn?: number;
  /** The challenge this battle is fought under. */
  challenge?: ChallengeId | null;
}

/** The headquarters' strike in flight (see abilities.ts). */
export interface Volley {
  id: number;
  kind: VolleyKind;
  /** Where it was fired from and where it lands. */
  ox: number;
  oy: number;
  x: number;
  y: number;
  /** Seconds since it was fired (below 0 while it waits its turn in a salvo), and seconds it flies. */
  t: number;
  flight: number;
  damage: number;
  /** Fired by the headquarters' hidden gun straight up: it falls on the target from above. */
  drop?: boolean;
  /** The salvo's first round: says when the hidden gun fires (the 'volleyFire' event). */
  cue?: boolean;
}

/** Greek fire from the strike, burning on the ground. */
export interface GroundFire {
  x: number;
  y: number;
  radius: number;
  dps: number;
  left: number;
}

/** A rider of the second bugle: rides to its spot, then holds the enemy there. */
export interface Ally {
  id: number;
  x: number;
  y: number;
  tx: number;
  ty: number;
  hp: number;
  maxHp: number;
  /** Seconds it still holds, counted from its first meeting with the enemy or from reaching its spot. */
  hold: number;
  /** It has met the enemy or reached its spot. */
  engaged?: boolean;
  heading: number;
}

export interface Enemy {
  id: number;
  def: EnemyId;
  hp: number;
  maxHp: number;
  reward: number;
  x: number;
  y: number;
  /** Position at the start of the last step, for render interpolation. */
  px: number;
  py: number;
  /** Direction of travel, radians: atan2(dy, dx) in grid cells. */
  heading: number;
  /** Cell the enemy is currently walking towards. */
  target: Cell;
  /** Remaining path length to the goal in cells; lower means further along. */
  remaining: number;
  alive: boolean;
  /** Flying: goes straight to the goal and only some guns can hit it. */
  air: boolean;
  /** Phase of a weaving unit's swing from side to side. */
  phase: number;
  /** Weaving units: how far off its way it is now (added to x, y), in tiles. */
  wx?: number;
  wy?: number;
  /** Weaving units: smoothed direction of travel, and how hard it is turning (0..1, slows it a little). */
  dir?: number;
  corner?: number;
  /** Base mode: id of the building, gun or fence it is going for; 0 for none yet. */
  goal?: number;
  /** Siege mode: index of the cell of the fence or gun it stands stopped at, -1 when walking. */
  wall: number;
  /** Siege mode: seconds until it can strike again. */
  attackCooldown: number;
  /** Seconds it still stands stunned (a flash); it neither moves nor strikes. */
  stun: number;
  /** Bosses: seconds before a flash can stun it again. */
  stunGuard: number;
  /** Seconds a harpoon's hook still drags on it (slower). */
  hooked: number;
  /** Seconds a leg trap still holds it (it stands, but can still strike). */
  held?: number;
  /** Seconds it is still in tar (slower). */
  tarred?: number;
  /** Repair wagon: seconds to its next mending. */
  healIn?: number;
  /** Base mode: blows struck (units with only so many charges). */
  blows?: number;
  /** Boss: escorts already let out. */
  escorted?: number;
}

/** A trap on the enemy's way. A spent one stays where it is until it is re-armed. */
export interface Trap {
  id: number;
  kind: TrapId;
  cx: number;
  cy: number;
  x: number;
  y: number;
  armed: boolean;
  /** Tar: seconds the patch still lies, and seconds it still burns. */
  patch: number;
  burning: number;
  /** Tar: enemies it already wounded. */
  tarred: number[];
  /** Seconds of a sapper's work on it so far. */
  disarm?: number;
}

export interface TowerStats {
  dealt: number;
  wasted: number;
  kills: number;
  invested: number;
}

export interface Tower {
  id: number;
  def: TowerId;
  /** 0-based index into the def's levels. */
  level: number;
  /** Top-left cell of the footprint. */
  cx: number;
  cy: number;
  /** Footprint side in tiles. */
  size: number;
  /** Ground centre in grid cells: the point the gun turns about. */
  x: number;
  y: number;
  cooldown: number;
  /** Direction the gun points, radians: atan2(dy, dx) in grid cells. */
  aim: number;
  /** Enemy the gun is on; kept until it dies or leaves range. 0 for none. */
  targetId: number;
  /** A targeting mode the player set (research opens them); the gun's own when absent. */
  aimMode?: Targeting;
  /** Flame: seconds spent on the current target (the flame heats up). */
  heat: number;
  /** Flame and lens: true while it is burning a target this step. */
  firing: boolean;
  /** Rear: how far its target still had to go when the gun took it, in cells. */
  lockRemaining: number;
  /** Flash: flashes so far (every third is a big one). */
  flashes: number;
  /** Lens: seconds until it looks again for the enemy with most health now. */
  retargetIn: number;
  /** Lens: enemies it gave up on (too little health left to be worth it). */
  dropped?: number[];
  /** Darts: bees in the phiale, ready to fly. */
  burst: number;
  /** Darts: one entry per empty socket, oldest first: seconds until a new bee fills it. */
  refills?: number[];
  /** Siege mode: health; the gun is wrecked at 0 (in the base it stays as a wreck to rebuild). Unused elsewhere. */
  hp: number;
  maxHp: number;
  stats: TowerStats;
  /** Base mode: a builder at work on it (a gun being built does not fire). */
  job?: GunJob;
  /** Base mode: kills in the base's battles, all time; they give the gun its veteran rank. */
  vet?: number;
  /** Branch picked on the way to level V (0 or 1, see branches.ts); counts from level V. */
  branch?: number;
}

/** Base mode: one of the base's buildings; at 0 health it lies in ruins. */
export interface Building {
  id: number;
  kind: BuildingKind;
  cx: number;
  cy: number;
  size: number;
  x: number;
  y: number;
  /** 0-based. */
  level: number;
  hp: number;
  maxHp: number;
}

/** Base mode: where the gold comes from and goes to (the treasury). */
export interface Wallet {
  gold: number;
}

export interface BaseSetup {
  state: BaseState;
  wallet: Wallet;
  /** Wall clock in ms (builders work in real time). */
  now?: () => number;
  /** Building timers run this many times faster (testing builds). */
  speed?: number;
}

/** Siege mode: one tile of fence. Level 0 wood, 1 stone, 2 steel. */
export interface Fence {
  id: number;
  kind: 'fence';
  cx: number;
  cy: number;
  /** Centre in grid cells. */
  x: number;
  y: number;
  level: number;
  hp: number;
  maxHp: number;
  invested: number;
}

/** Something siege enemies can stop at and break: a gun, a fence or a building of the base. */
export type Structure = Tower | Fence | Building;
const isFence = (s: Structure): s is Fence => 'kind' in s && s.kind === 'fence';
const isBuilding = (s: Structure): s is Building => 'kind' in s && s.kind !== 'fence';
/** A gun the attackers destroyed (in the base it stays on the field as a wreck). */
export const isWreck = (t: Tower): boolean => t.hp <= 0;

export interface Projectile {
  id: number;
  towerId: number;
  /** `rocket`, `disc` and `dart` follow their target like a direct round (see ProjectileKind). */
  kind: 'direct' | 'shell' | 'rocket' | 'disc' | 'dart';
  /** Enemy a direct round follows; 0 for shells. */
  targetId: number;
  damage: number;
  /** Fraction of armour the round ignores. */
  pierce: number;
  /** More enemies a direct round goes on into after its target. */
  passThrough: number;
  speed: number;
  splash: number;
  /** Where it was fired from and where it is going (shells: fixed burst point). */
  ox: number;
  oy: number;
  tx: number;
  ty: number;
  x: number;
  y: number;
  px: number;
  py: number;
  /** Flight progress 0..1, and its value at the start of the last step. */
  t: number;
  pt: number;
  /** Disc: bounces left; enemies it already struck. */
  bounces?: number;
  hit?: number[];
  /** Dart: seconds of its loop before it heads in, and seconds it has circled with nothing to strike. */
  loop?: number;
  idle?: number;
  /** Dart: seconds until it looks again whether its target is still worth it. */
  recheck?: number;
  /** Harpoon: the hook slows what it strikes. */
  hook?: boolean;
  /** Branch: seconds a ground unit it strikes is held, or stunned. */
  hold?: number;
  hitStun?: number;
  /** Branch: a shell that bursts into this many smaller blasts around. */
  fragments?: number;
}

export type GameEvent =
  | { type: 'shot'; towerId: number; projectileId: number }
  | { type: 'hit'; enemyId: number; dealt: number; overkill: number; x: number; y: number }
  | { type: 'burst'; x: number; y: number; radius: number }
  /** A direct round struck its target. */
  /** A direct round struck; `air` when the target flies (the hit is up where it is). */
  | { type: 'impact'; x: number; y: number; air?: boolean }
  | { type: 'fizzle'; projectileId: number; x: number; y: number }
  /** A flash lamp blazed over its cone; `big` for every third (longer) one. */
  | { type: 'flash'; towerId: number; x: number; y: number; aim: number; cone: number; range: number; big: boolean }
  /** A disc bounced on from one enemy to the next. */
  | { type: 'bounce'; x1: number; y1: number; x2: number; y2: number }
  /** A railgun fired: everything on the segment was hit. */
  | { type: 'rail'; towerId: number; x1: number; y1: number; x2: number; y2: number }
  | { type: 'kill'; enemyId: number; def: EnemyId; reward: number; x: number; y: number }
  | { type: 'leak'; enemyId: number; def: EnemyId }
  /** Siege mode: a unit shot at or rammed a gun or fence. */
  | { type: 'strike'; kind: Assault['kind']; enemyId: number; x1: number; y1: number; x2: number; y2: number }
  /** Siege mode: a gun, fence or building was destroyed. */
  | { type: 'wrecked'; fence: boolean; building?: BuildingKind; x: number; y: number; size: number }
  /** Base mode: a builder finished a gun or raised it. */
  | { type: 'built'; towerId: number; kind: GunJob['kind'] }
  | { type: 'rankUp'; towerId: number; rank: number }
  /** Base mode: sappers blew up their charge. */
  | { type: 'blast'; x: number; y: number; radius: number }
  /** A repair wagon mended a machine. */
  | { type: 'heal'; enemyId: number; x: number; y: number }
  /** Sappers disarmed a trap. */
  | { type: 'disarmed'; trapId: number; x: number; y: number }
  /** A trap went off. */
  | { type: 'trap'; trapId: number; kind: TrapId; x: number; y: number }
  /** The Войвода fired, used a skill, or fell. */
  | { type: 'commanderShot'; x1: number; y1: number; x2: number; y2: number }
  | { type: 'commanderSkill'; skill: CommanderSkill; x: number; y: number }
  | { type: 'commanderDown'; x: number; y: number }
  | { type: 'waveStart'; wave: number; early?: number }
  /** The headquarters fired its strike: the rounds, where from, and whether its own hidden gun fired (else the signal fire called the battery). */
  | { type: 'volley'; kinds: VolleyKind[]; ox: number; oy: number; hx: number; hy: number; x: number; y: number; hidden: boolean; clip: boolean }
  | { type: 'volleyFire'; kinds: VolleyKind[]; x: number; y: number }
  /** A round of the strike landed. */
  | { type: 'volleyHit'; kind: VolleyKind; ox: number; oy: number; x: number; y: number; radius: number; drop: boolean }
  /** The second bugle sounded: riders ride out from here. */
  | { type: 'bugle'; x: number; y: number; riders: number }
  | { type: 'waveClear'; wave: number; bonus: number }
  | { type: 'won' }
  | { type: 'lost' };

export type ActionResult = { ok: true } | { ok: false; reason: 'noMoney' | 'notBuildable' | 'occupied' | 'maxLevel' | 'notFound' | 'busy' | 'locked' | 'levelLocked' | 'blocks' | 'noBuilder' | 'noArsenal' | 'wreck' | 'trapCap' | 'trapHq' | 'armed' | 'gunCap' | 'inBattle' | 'challenge' | 'notReady' };

export interface GameOptions {
  /** Map level, 1-based: decides which guns can be built and which enemies attack. */
  level?: number;
  /** Waves to clear to win; the level's own number when absent. */
  totalWaves?: number;
  /** Wave plan to use instead of the standard one (for tests and scenarios). */
  waves?: (n: number, level: number, hq?: number, total?: number) => WaveSpec;
  /** Finished research: which guns can be built, and the boosts. Without it every gun is open and nothing is boosted. */
  upgrades?: Upgrades;
  /** Siege mode with the player's base: what stands, the treasury, the builders. */
  base?: BaseSetup;
  /** Targeting modes the player set on each gun kind before (see Game.setAim). */
  aimPrefs?: Partial<Record<TowerId, Targeting>>;
  /** Headquarters level (0-based) outside base mode: which traps, and how many. The highest when absent. */
  hqLevel?: number;
  /** Re-arm spent traps between waves by themselves while there is gold (default on). */
  trapAuto?: boolean;
  /** The muster's level (0-based) outside base mode: the second bugle. None when absent. */
  musterLevel?: number;
  /** A challenge on a map already won (see challenges.ts). */
  challenge?: ChallengeId | null;
  /** Count down the break between waves and pay for calling the next early (the app turns it on; off for tests and the balance bot). */
  waveTimer?: boolean;
  /** The Войвода steps onto the field: his level (1-based) and the skills he has. None when absent (or wounded). */
  commander?: { level: number; skills: readonly CommanderSkill[] };
}

/** The Войвода on the field. */
export interface Commander {
  level: number;
  skills: readonly CommanderSkill[];
  x: number;
  y: number;
  px: number;
  py: number;
  /** Where he was sent. */
  tx: number;
  ty: number;
  heading: number;
  hp: number;
  maxHp: number;
  /** Seconds to his next shot. */
  cooldown: number;
  /** Seconds before each skill is ready again. */
  ready: Record<CommanderSkill, number>;
  /** Напред!: seconds it still runs. */
  forwardLeft: number;
  /** Kills of his own this battle. */
  kills: number;
  /** Felled this battle: off the field until his wounds heal. */
  down: boolean;
}

const ARRIVE_EPS = 1e-6;
/** A gun fires once it points within this angle of its aim point. */
const AIM_TOLERANCE = (4 * Math.PI) / 180;
const TWO_PI = Math.PI * 2;
/** No smoke hides anything from a gun this close (the shortest `seen` of any smoke). */
const SMOKE_SEEN_MIN = Math.min(...Object.values(ENEMIES).map((d: EnemyDef) => d.smoke?.seen ?? Infinity));
/** A flame counts as this many hits a second against armour. */
const BEAM_HITS_PER_SECOND = 2;
/** Half-width of a railgun slug's path, in tiles (added to each enemy's radius). */
const RAIL_HALF_WIDTH = 0.35;
/** A round passing through looks for its next victim this far from the impact. */
const PASS_THROUGH_REACH = 1.2;
/** Bosses take this share of a share-of-health hit (lens, harpoon) and of a stun. */
const BOSS_PCT = 0.5;
/** Every this many flashes is a big one, twice as long. */
const BIG_FLASH_EVERY = 3;
/** Flyers count this many tiles further from a flash than they are (they are up high). */
const FLASH_AIR_EXTRA = 1.5;
/** Seconds a stunned boss (or any other unit) cannot be stunned again, after the stun, so flashes never hold one for good. */
const BOSS_STUN_GUARD = 3;
const STUN_GUARD = 1.5;
/** Darts: seconds between darts of a burst; seconds of the loop each makes before heading in; seconds one circles with nothing to strike before it drops. */
const DART_GAP = 0.07;
/** Darts: a whole burst leaves within this many seconds, however many bees the phiale holds. */
const DART_BURST = 1.5;
const DART_LOOP = 0.6;   // long enough for the bees' figures in the air (render: beeFigure)
const DART_IDLE = 2;
/**
 * Darts: a bee passes over an enemy when more than this share of its damage
 * would be overkill by the forecast (1: only enemies that will be dead before
 * it strikes). With DART_TURN, bees in flight look again every DART_RECHECK
 * seconds and turn away from such a target. Tested 2026-12-06 over 54 battles:
 * a 0.5 rule and turning in flight cost ~2% of kills (wounded enemies left
 * alive), so both are off; the forecast alone gains a little.
 */
const DART_WASTE = 1;
const DART_TURN = false;
const DART_RECHECK = 0.2;
/** Rockets: a rocket whose target is gone bursts where it is. */
/** Harpoon: the hook (research) slows its target by this share, for this many seconds. */
const HOOK_SLOW = 0.4;
const HOOK_SECONDS = 1.5;
/** Shield-bearer: the cover it gives and how far behind it a column keeps its place. */
const SHIELD = ENEMIES.shield.aura;
/** A repair wagon keeps behind a machine this close ahead of it (tiles). */
const WAGON_FOLLOW = 2;
/** A trap goes off under a unit this close to its tile's centre (plus half the unit's length). */
const TRAP_REACH = 0.45;
/** Tar: seconds a unit stays slowed after it leaves the patch. */
const TAR_STICK = 0.25;
/** Rear: a gun's way through range, in cells, is taken as this many times its range. */
const REAR_PATH = 1.5;

/** An enemy's definition with every optional field visible. */
const edef = (id: EnemyId): EnemyDef => ENEMIES[id];

/** Bosses: the fortress and the dreadnought. */
export function isBoss(def: EnemyId): boolean {
  const d = ENEMIES[def];
  return 'boss' in d && d.boss === true;
}

/** Siege mode: what stepping into a wall costs a unit that never breaks one (it goes round any way there is). */
const NO_BREAK = 1000;

/** Weaving riders swing from side to side this fast (radians a second). */
const WEAVE_RATE = 3.4;
/** A weaving rider's direction of travel follows its way this slowly (seconds), so the zigzag of grid steps is not a turn. */
const WEAVE_SMOOTH = 0.9;
/** Turning faster than this (radians a second) counts as a bend; a full bend slows a rider by CORNER_SLOW. */
const CORNER_RATE = 1.0;
const CORNER_SLOW = 0.2;

/** The raid that provokes an attack on the base: riders this fast, this many of them. */
export const RAID = { speed: 7, riders: 3 };
/** Base mode, retaking the headquarters: seconds between the occupiers coming out. */
const ARMY_INTERVAL = 0.45;

/** Deterministic pseudo-random number in [0, 1) from an integer. */
/** One enemy's forecast (see Game.buildForecast). */
interface Forecast {
  /** Rounds in flight at it: [seconds to strike, damage after armour, round id] triples. */
  arr: number[];
  /** Flame damage per second after armour. */
  dps: number;
  /** Lens: share of its health burnt each second, from `lensAt` seconds on. */
  lensK: number;
  lensAt: number;
  /** Guns locked on it: [first strike in s, seconds between shots, damage after armour] triples. */
  shots: number[];
}

function fcFor(m: Map<number, Forecast>, id: number): Forecast {
  let f = m.get(id);
  if (!f) m.set(id, (f = { arr: [], dps: 0, lensK: 0, lensAt: 0, shots: [] }));
  return f;
}

function hash01(n: number): number {
  let h = n | 0;
  h = Math.imul(h ^ (h >>> 16), 0x45d9f3b);
  h = Math.imul(h ^ (h >>> 16), 0x45d9f3b);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
}

/** Smallest signed difference b - a, in (-π, π]. */
export function angleDelta(a: number, b: number): number {
  let d = (b - a) % TWO_PI;
  if (d > Math.PI) d -= TWO_PI;
  else if (d <= -Math.PI) d += TWO_PI;
  return d;
}

interface SpawnState {
  left: number;
  timer: number;
}

/** Gold at the start of a map level. */
export function startMoney(level: number): number {
  const perLevel = ECONOMY.startMoneyPerLevel * (Math.min(level, ECONOMY.startMoneyLevelCap) - 1);
  return ECONOMY.startMoney + perLevel + Math.round((ECONOMY.headStart * goldBefore(level)) / 5) * 5;
}

export class Game {
  /** Distance field to the goal; rebuilt in arc mode whenever a gun is built or sold. */
  flow: FlowField;
  lives = ECONOMY.startLives;
  /** Lives the battle began with (research adds some): the stars measure against it. */
  readonly startLives: number;
  /** Gun kinds built in this battle (the daily order may allow only two). */
  readonly builtKinds = new Set<TowerId>();
  /** Number of the current or last started wave, 0 before the first. */
  wave = 0;
  totalWaves: number;
  readonly level: number;
  /** Gold taken in this battle (kills and wave bonuses), whatever was spent. */
  goldEarned = 0;
  phase: Phase = 'build';
  time = 0;

  enemies: Enemy[] = [];
  towers: Tower[] = [];
  /** Siege mode only. */
  fences: Fence[] = [];
  /** Base mode: the base's buildings, ruins included. */
  buildings: Building[] = [];
  /** Base mode, or null. */
  readonly base: BaseSetup | null;
  /** Base mode: the headquarters is held by the enemy and this battle wins it back. */
  readonly retake: boolean = false;
  /** Base mode: the headquarters fell in this battle. */
  hqFell = false;
  /** Base mode: buildings destroyed in this battle. */
  readonly ruined = new Set<BuildingKind>();
  /** Base mode: the base's value (buildings and guns) when the attack began, and how much of it was destroyed since. */
  private startValue = 0;
  private lostValue = 0;
  /** Base mode, retaking the headquarters: the army still inside, coming out one by one. */
  private army: Occupier[] = [];
  private armyTimer = 0;
  /** Base mode: seconds into the raid that provokes the attack, or null when there is none. */
  raidTime: number | null = null;
  projectiles: Projectile[] = [];
  /** Traps laid on the map. */
  traps: Trap[] = [];
  /** Shield-bearers alive this step (their cover and their column). */
  private shields: Enemy[] = [];
  /** Banner-bearers and smoke carts on the field this step. */
  private banners: Enemy[] = [];
  private smokes: Enemy[] = [];
  /** The reserve was called on for this battle (more enemies, more gold; see RESERVE). */
  reserve = false;
  /** Re-arm spent traps between waves by themselves while there is gold. */
  trapAuto = true;
  private hqOutside: number;
  private musterOutside: number;
  /** The challenge this battle is fought under, or null. */
  challenge: ChallengeId | null;
  private readonly waveTimer: boolean;
  /** Seconds of the break before the next wave comes by itself; null when no countdown runs. */
  breakLeft: number | null = null;
  /** Seconds until the headquarters' strike and the second bugle are ready again (0: ready). */
  volleyIn = 0;
  bugleIn = 0;
  /** The strike's rounds in flight, its fire on the ground, the bugle's riders. */
  volleys: Volley[] = [];
  fires: GroundFire[] = [];
  allies: Ally[] = [];

  private nextId = 1;
  private currentWave: WaveSpec | null = null;
  private spawnState: SpawnState[] = [];
  private spawned = 0;
  private events: GameEvent[] = [];
  /** Units dropped during this step (by destroyed APCs); join after it. */
  private dropped: Enemy[] = [];
  private readonly waves: (n: number, level: number, hq?: number, total?: number) => WaveSpec;
  private upgrades: Upgrades | null;
  /** Targeting mode the player last set per gun kind; new guns of that kind take it. */
  aimPrefs: Partial<Record<TowerId, Targeting>> = {};
  /** Kill gold not yet paid out as a whole coin (stronger attackers pay fractions more). */
  private rewardCarry = 0;
  /** Gun stats with research applied, per gun and level. */
  private readonly levelCache = new Map<string, TowerLevel>();
  private readonly defCache = new Map<TowerId, TowerDef>();
  private readonly branchDefCache = new Map<string, TowerDef>();
  /** Tower id per cell, 0 where free. */
  private readonly occupied: Int32Array;
  /** Siege mode: fence id per cell, 0 where none. */
  private readonly fenceGrid: Int32Array;
  /** Siege mode: one field per detour length, built when first needed after the walls change. */
  private readonly fields = new Map<string, FlowField>();
  /** Siege mode: the open-ground distance, walls ignored; orders the enemies along the way. */
  private readonly ground: FlowField | null;
  /** Siege mode: cells enemies come in from; nothing can be built there. */
  private readonly entry: Set<number>;
  /** Base mode: cells of wrecked guns and ruined buildings (nothing new goes there; walkers pass). */
  private readonly rubble: Int32Array;
  /** Base mode: every building, gun and fence by id. */
  private readonly structs = new Map<number, Structure>();
  /** Gold outside base mode. */
  private purse = 0;

  constructor(
    readonly map: BuiltMap,
    opts: GameOptions = {},
  ) {
    this.level = Math.max(1, Math.floor(opts.level ?? 1));
    this.totalWaves = opts.totalWaves ?? levelWaves(this.level);
    this.upgrades = opts.upgrades ?? null;
    this.aimPrefs = { ...opts.aimPrefs };
    this.hqOutside = opts.hqLevel ?? HQ_LEVELS.length - 1;
    this.trapAuto = opts.trapAuto ?? true;
    this.musterOutside = opts.musterLevel ?? -1;
    this.challenge = opts.challenge ?? null;
    this.waveTimer = opts.waveTimer ?? false;
    this.base = map.mode === 'siege' ? (opts.base ?? null) : null;
    if (!this.base) this.money = startMoney(this.level) + (this.upgrades?.startGold ?? 0);
    this.lives += this.upgrades?.lives ?? 0;
    this.startLives = this.lives;
    this.waves = opts.waves ?? waveSpec;
    this.occupied = new Int32Array(map.grid.cols * map.grid.rows);
    this.fenceGrid = new Int32Array(map.grid.cols * map.grid.rows);
    this.rubble = new Int32Array(map.grid.cols * map.grid.rows);
    const { grid } = map;
    this.ground = map.mode === 'siege' ? new FlowField(grid, map.goals, (x, y) => grid.get(x, y) !== 'blocked') : null;
    this.entry = new Set(map.mode === 'siege' ? (map.arcSpawns ?? []).map((c) => grid.index(c.x, c.y)) : []);
    if (this.base) {
      this.retake = !!this.base.state.occupied;
      if (this.retake) this.totalWaves = 1;
      this.loadBase(this.base.state);
    }
    this.flow = this.makeFlow(this.occupied);
    if (opts.commander) this.commander = this.newCommander(opts.commander.level, opts.commander.skills);
  }

  /** Wave n's plan, with the reserve's units on top when it was called on. */
  private waveWithReserve(n: number): WaveSpec {
    const hq = this.base ? (this.hq?.level ?? 0) : 0;
    const w = this.waves(n, this.level, hq, this.totalWaves);
    if (!this.reserve) return w;
    return { ...w, groups: [...w.groups, ...reserveGroups(waveStrength(n, this.level), this.level, hq)] };
  }

  /** Headquarters level (0-based) that decides whether the reserve can be called. */
  get reserveOpen(): boolean {
    return (this.base ? (this.hq?.level ?? 0) : this.hqOutside) >= RESERVE.hq;
  }

  /** Before the first wave (from headquarters III): call the reserve on, or off. */
  setReserve(on: boolean): ActionResult {
    if (this.wave > 0 || this.raidTime !== null || this.retake) return { ok: false, reason: 'busy' };
    if (on && !this.reserveOpen) return { ok: false, reason: 'locked' };
    this.reserve = on;
    return { ok: true };
  }

  /** The Войвода on the field; null when he is not in this battle. */
  commander: Commander | null = null;

  /** He comes out by the Военен съвет in the base, elsewhere in the middle of where guns go. */
  private newCommander(level: number, skills: readonly CommanderSkill[]): Commander {
    const m = this.building('muster');
    const at = m ? { x: m.x, y: m.y + m.size / 2 + 0.6 } : this.buildCentre();
    const hp = commanderHp(level);
    return { level, skills: [...skills], x: at.x, y: at.y, px: at.x, py: at.y, tx: at.x, ty: at.y, heading: Math.PI / 2, hp, maxHp: hp, cooldown: 0, ready: { forward: 0, strike: 0 }, forwardLeft: 0, kills: 0, down: false };
  }

  /** Send the Войвода to a point on the map. */
  moveCommander(x: number, y: number): ActionResult {
    const c = this.commander;
    if (!c || c.down) return { ok: false, reason: 'notFound' };
    const { cols, rows } = this.map.grid;
    c.tx = Math.max(0.5, Math.min(cols - 0.5, x));
    c.ty = Math.max(0.5, Math.min(rows - 0.5, y));
    return { ok: true };
  }

  /** The Войвода uses a skill he has, when it is ready (only while a wave runs). */
  useSkill(skill: CommanderSkill): ActionResult {
    const c = this.commander;
    if (!c || c.down) return { ok: false, reason: 'notFound' };
    if (!c.skills.includes(skill)) return { ok: false, reason: 'locked' };
    if (c.ready[skill] > 0 || this.phase !== 'wave') return { ok: false, reason: 'busy' };
    if (skill === 'strike') {
      const reach = COMMANDER.range * 2;
      let pick: Enemy | undefined;
      for (const e of this.enemies) if (e.alive && Math.hypot(e.x - c.x, e.y - c.y) <= reach && (!pick || e.hp > pick.hp)) pick = e;
      if (!pick) return { ok: false, reason: 'notFound' };
      this.events.push({ type: 'commanderSkill', skill, x: pick.x, y: pick.y });
      this.commanderHit(pick, commanderDamage(c.level) * SKILLS.strike.shots, SKILLS.strike.pierce);
    } else {
      c.forwardLeft = SKILLS.forward.seconds;
      this.events.push({ type: 'commanderSkill', skill, x: c.x, y: c.y });
    }
    c.ready[skill] = SKILLS[skill].cooldown;
    return { ok: true };
  }

  /** Guns within reach of the Войвода while Напред! runs fire this many times as fast. */
  private rateNear(t: Tower): number {
    const c = this.commander;
    if (!c || c.down || c.forwardLeft <= 0) return 1;
    return Math.hypot(t.x - c.x, t.y - c.y) <= SKILLS.forward.reach + t.size / 2 ? SKILLS.forward.rate : 1;
  }

  private commanderHit(e: Enemy, damage: number, pierce: number): void {
    const c = this.commander!;
    this.damageEnemy(e, damage, undefined, this.armorOf(e), pierce);
    if (!e.alive) c.kills++;
  }

  /** The Войвода walks to where he was sent, shoots the nearest enemy in reach, and takes blows from those near him. */
  private stepCommander(dt: number): void {
    const c = this.commander;
    if (!c) return;
    c.px = c.x;
    c.py = c.y;
    if (c.down) return;
    for (const s of SKILL_IDS) c.ready[s] = Math.max(0, c.ready[s] - dt);
    c.forwardLeft = Math.max(0, c.forwardLeft - dt);
    const dx = c.tx - c.x;
    const dy = c.ty - c.y;
    const d = Math.hypot(dx, dy);
    if (d > 1e-3) {
      const m = Math.min(d, COMMANDER.speed * dt);
      c.x += (dx / d) * m;
      c.y += (dy / d) * m;
      c.heading = Math.atan2(dy, dx);
    }
    c.cooldown = Math.max(0, c.cooldown - dt);
    let near: Enemy | undefined;
    let nd = Infinity;
    for (const e of this.enemies) {
      if (!e.alive) continue;
      const ed = Math.hypot(e.x - c.x, e.y - c.y);
      if (ed <= COMMANDER.range && ed < nd) {
        near = e;
        nd = ed;
      }
      // Those close enough strike at him (a stunned one does not).
      const a = this.base ? BASE_ROLES[e.def].assault : edef(e.def).assault;
      if (a && e.stun <= 0 && ed <= a.range + COMMANDER.threat + ENEMIES[e.def].radius) c.hp -= (a.damage / a.interval) * COMMANDER.threat * dt;
    }
    if (c.hp <= 0) {
      c.hp = 0;
      c.down = true;
      c.forwardLeft = 0;
      this.events.push({ type: 'commanderDown', x: c.x, y: c.y });
      return;
    }
    if (near && c.cooldown <= 0) {
      if (d <= 1e-3) c.heading = Math.atan2(near.y - c.y, near.x - c.x);
      c.cooldown = COMMANDER.interval;
      this.events.push({ type: 'commanderShot', x1: c.x, y1: c.y, x2: near.x, y2: near.y });
      this.commanderHit(near, commanderDamage(c.level), 0);
    }
  }

  /** Base mode: a building by kind (ruins included). */
  building(kind: BuildingKind): Building | null {
    return this.buildings.find((b) => b.kind === kind) ?? null;
  }

  /** Base mode: whether a building stands (ruins do not work). */
  stands(kind: BuildingKind): boolean {
    return (this.building(kind)?.hp ?? 0) > 0;
  }

  /** Base mode: the headquarters (also while it is held by the enemy); null elsewhere. */
  get hq(): Building | null {
    return this.building('hq');
  }

  /** Base mode: the laboratory while it stands. */
  get lab(): Building | null {
    const b = this.building('lab');
    return b && b.hp > 0 ? b : null;
  }

  /** Gold to spend: the battle's own, or in base mode the treasury. */
  get money(): number {
    return this.base ? this.base.wallet.gold : this.purse;
  }

  set money(v: number) {
    if (this.base) this.base.wallet.gold = v;
    else this.purse = v;
  }

  private now(): number {
    return this.base?.now?.() ?? Date.now();
  }

  /** Base mode: put the saved base on the field. */
  private loadBase(b: BaseState): void {
    for (const kind of BUILDING_KINDS) {
      const [cx, cy] = BUILDING_SPOTS[kind];
      const saved: BaseBuilding = b.buildings[kind];
      const maxHp = buildingHp(kind, saved.level);
      const bl: Building = { id: this.nextId++, kind, cx, cy, size: BUILDING_SIZE, x: cx + 1, y: cy + 1, level: saved.level, hp: Math.min(saved.hp, maxHp), maxHp };
      this.buildings.push(bl);
      this.structs.set(bl.id, bl);
      this.markCells(bl.cx, bl.cy, bl.size, bl.hp > 0 ? this.occupied : this.rubble, bl.id);
    }
    for (const g of b.guns) {
      if (this.placementError(g.def, g.cx, g.cy, true)) continue;
      const t = this.newTower(g.def, g.cx, g.cy, g.level, g.invested);
      if (g.branch !== undefined) t.branch = g.branch;
      if (g.kills) this.setVet(t, g.kills);
      if (g.aim) t.aimMode = g.aim;
      t.hp = Math.min(g.hp, t.maxHp);
      if (g.job) t.job = { ...g.job };
      if (isWreck(t)) {
        this.markFootprint(t, 0);
        this.markCells(t.cx, t.cy, t.size, this.rubble, t.id);
      }
    }
    for (const f of b.fences) {
      if (this.fenceError(f.cx, f.cy, true)) continue;
      const fence = this.newFence(f.cx, f.cy, f.level, f.invested);
      fence.hp = Math.min(f.hp, fence.maxHp);
    }
    for (const tr of b.traps ?? []) {
      if (this.trapError(tr.kind, tr.cx, tr.cy, true)) continue;
      this.newTrap(tr.kind, tr.cx, tr.cy).armed = tr.armed;
    }
    if (b.occupied) this.army = b.occupied.map((o) => ({ ...o }));
    this.settleJobs();
  }

  private markCells(cx: number, cy: number, size: number, grid: Int32Array, value: number): void {
    for (let y = cy; y < cy + size; y++) for (let x = cx; x < cx + size; x++) grid[this.map.grid.index(x, y)] = value;
  }

  /** Base mode: what the attack is measured against: standing buildings and guns, not fences. */
  private baseValue(): number {
    let v = 0;
    for (const b of this.buildings) if (b.hp > 0) v += this.worth(b);
    for (const t of this.towers) if (!isWreck(t)) v += this.worth(t);
    return v;
  }

  /** Base mode: share of the base destroyed in this battle (the battle is lost at BASE_RULES.lossShare). */
  lostShare(): number {
    return this.startValue > 0 ? this.lostValue / this.startValue : 0;
  }

  /** Base mode, retaking the headquarters: the units still holding it (on the field and inside). */
  survivors(): Occupier[] {
    const out: Occupier[] = this.enemies.filter((e) => e.alive).map((e) => ({ def: e.def, hp: e.hp, maxHp: e.maxHp, reward: e.reward }));
    // Units of the running wave that never came out are still with the army.
    const w = this.currentWave;
    if (w && !this.retake) {
      w.groups.forEach((g, i) => {
        const left = this.spawnState[i]?.left ?? 0;
        const hp = Math.round(g.hp * arcHpFactor(this.level) * baseHpFactor(this.level));
        for (let n = 0; n < left; n++) out.push({ def: g.enemy, hp, maxHp: hp, reward: g.reward });
      });
    }
    return [...out, ...this.army.map((o) => ({ ...o }))];
  }

  /**
   * Path and arc modes: the whole running battle as plain data, so a closed
   * game picks up where it left off. Null in base mode (the base saves itself)
   * and once the battle is over.
   */
  saveBattle(): BattleSave | null {
    if (this.base || this.mode === 'siege' || this.phase === 'won' || this.phase === 'lost') return null;
    const copy = <T>(v: T): T => JSON.parse(JSON.stringify(v)) as T;
    return {
      v: BATTLE_SAVE_VERSION,
      mode: this.mode,
      level: this.level,
      totalWaves: this.totalWaves,
      lives: this.lives,
      wave: this.wave,
      phase: this.phase,
      time: this.time,
      goldEarned: this.goldEarned,
      money: this.purse,
      nextId: this.nextId,
      spawned: this.spawned,
      spawnState: copy(this.spawnState),
      towers: copy(this.towers),
      enemies: copy(this.enemies),
      projectiles: copy(this.projectiles),
      traps: copy(this.traps),
      breakLeft: this.breakLeft,
      volleyIn: this.volleyIn,
      bugleIn: this.bugleIn,
      challenge: this.challenge,
      commander: copy(this.commander),
      reserve: this.reserve,
    };
  }

  /** Put a saved battle back on this (fresh, same map and level) game; false when it does not fit. */
  restoreBattle(s: unknown): boolean {
    const b = s as Partial<BattleSave> | null;
    if (!b || b.v !== BATTLE_SAVE_VERSION || b.mode !== this.mode || b.level !== this.level || b.totalWaves !== this.totalWaves) return false;
    if (this.base || this.towers.length || this.wave || (b.phase !== 'build' && b.phase !== 'wave')) return false;
    if (!Array.isArray(b.towers) || !Array.isArray(b.enemies) || !Array.isArray(b.projectiles) || !Array.isArray(b.spawnState)) return false;
    const { grid } = this.map;
    for (const t of b.towers) {
      if (!(t.def in TOWERS) || !grid.inBounds(t.cx, t.cy) || !grid.inBounds(t.cx + t.size - 1, t.cy + t.size - 1)) return false;
    }
    if (b.enemies.some((e) => !(e.def in ENEMIES))) return false;
    // Older saves: riders surged instead of weaving.
    for (const e of b.enemies) {
      e.wx ??= 0;
      e.wy ??= 0;
    }
    this.lives = Number(b.lives) || 0;
    this.wave = Number(b.wave) || 0;
    this.time = Number(b.time) || 0;
    this.goldEarned = Number(b.goldEarned) || 0;
    this.purse = Number(b.money) || 0;
    this.nextId = Math.max(1, Number(b.nextId) || 1);
    this.spawned = Number(b.spawned) || 0;
    this.towers = b.towers;
    for (const t of this.towers) {
      this.markFootprint(t, t.id);
      this.builtKinds.add(t.def);
    }
    this.enemies = b.enemies;
    this.projectiles = b.projectiles;
    this.traps = Array.isArray(b.traps) ? b.traps.filter((tr) => isTrapId(tr.kind) && grid.inBounds(tr.cx, tr.cy)) : [];
    // The Войвода as he stood, when he was in that battle and is in this one.
    if (this.commander && b.commander && typeof b.commander === 'object' && Number.isFinite(b.commander.x) && Number.isFinite(b.commander.hp)) {
      this.commander = { ...this.commander, ...b.commander, level: this.commander.level, skills: this.commander.skills };
    }
    this.phase = b.phase;
    this.reserve = !!b.reserve;
    this.currentWave = b.phase === 'wave' ? this.waveWithReserve(this.wave) : null;
    this.spawnState = b.phase === 'wave' ? b.spawnState : [];
    this.breakLeft = b.phase === 'build' && typeof b.breakLeft === 'number' ? Math.max(0, b.breakLeft) : null;
    this.volleyIn = Math.max(0, Number(b.volleyIn) || 0);
    this.bugleIn = Math.max(0, Number(b.bugleIn) || 0);
    this.challenge = isChallengeId(b.challenge) ? b.challenge : null;
    this.rebuildFlow();
    return true;
  }

  /** Base mode: the base as it stands now, to be saved (attack number, building jobs and the occupation are the caller's). */
  snapshot(): Pick<BaseState, 'buildings' | 'guns' | 'fences' | 'traps'> {
    const buildings = {} as BaseState['buildings'];
    for (const b of this.buildings) buildings[b.kind] = { level: b.level, hp: Math.max(0, b.hp) };
    return {
      buildings,
      guns: this.towers.map((t) => ({ def: t.def, level: t.level, cx: t.cx, cy: t.cy, hp: Math.max(0, t.hp), invested: t.stats.invested, ...(t.job ? { job: { ...t.job } } : {}), ...(t.vet ? { kills: t.vet } : {}), ...(t.aimMode ? { aim: t.aimMode } : {}), ...(t.branch !== undefined ? { branch: t.branch } : {}) })),
      fences: this.fences.map((f) => ({ cx: f.cx, cy: f.cy, level: f.level, hp: f.hp, invested: f.invested })),
      traps: this.traps.map((tr) => ({ kind: tr.kind, cx: tr.cx, cy: tr.cy, armed: tr.armed })),
    };
  }

  /** Base mode: builders free now (the buildings' jobs count, as do the guns'). */
  freeBuilders(): number {
    if (!this.base) return Infinity;
    const st = this.base.state;
    const total = builders({ ...st, buildings: { ...st.buildings, lab: { level: st.buildings.lab.level, hp: this.lab ? this.lab.hp : 0 } } });
    return total - st.jobs.filter(takesBuilder).length - this.towers.filter((t) => t.job).length;
  }

  /** Base mode: finish the guns whose builders are done. */
  private settleJobs(): void {
    const now = this.now();
    for (const t of this.towers) {
      if (!t.job || t.job.endsAt > now) continue;
      const kind = t.job.kind;
      delete t.job;
      if (kind === 'upgrade') this.raise(t);
      if (kind === 'repair') {
        // Rebuilt from a wreck: the crew is new, one rank down.
        if (t.vet) this.setVet(t, demoted(t.vet));
        t.hp = t.maxHp;
        this.markCells(t.cx, t.cy, t.size, this.rubble, 0);
        this.markFootprint(t, t.id);
        this.rebuildFlow();
      }
      this.events.push({ type: 'built', towerId: t.id, kind });
    }
  }

  /** Base mode: may footprints go here (the headquarters' level sets how far out)? */
  inArea(cx: number, cy: number, size: number): boolean {
    const hq = this.hq;
    return !this.base || !hq || inBuildArea(hq.level, cx, cy, size);
  }

  /**
   * The middle of the build area: the headquarters in the base, else the
   * middle of the tiles guns may stand on. New guns, fences and traps are
   * first offered as close to it as there is room.
   */
  buildCentre(): { x: number; y: number } {
    const hq = this.hq;
    // Just in front of the headquarters (towards the camera), so a new piece is not hidden behind it.
    if (this.base && hq) return { x: hq.cx + hq.size + 1, y: hq.cy + hq.size + 1 };
    const { grid } = this.map;
    let sx = 0;
    let sy = 0;
    let n = 0;
    for (let y = 0; y < grid.rows; y++) {
      for (let x = 0; x < grid.cols; x++) {
        if (grid.get(x, y) !== 'build') continue;
        sx += x + 0.5;
        sy += y + 0.5;
        n++;
      }
    }
    return n ? { x: sx / n, y: sy / n } : { x: grid.cols / 2, y: grid.rows / 2 };
  }

  /**
   * The free spot nearest `near` (the build area's middle by default) where a
   * gun, a fence or a trap could go now: its top-left cell, or null when
   * there is no room.
   */
  buildSpot(what: TowerId | TrapId | 'fence', near = this.buildCentre()): Cell | null {
    const { grid } = this.map;
    const size = what === 'fence' || isTrapId(what) ? 1 : TOWERS[what].size;
    const cells: Array<{ x: number; y: number; d: number }> = [];
    for (let y = 0; y + size <= grid.rows; y++) {
      for (let x = 0; x + size <= grid.cols; x++) {
        cells.push({ x, y, d: Math.hypot(x + size / 2 - near.x, y + size / 2 - near.y) });
      }
    }
    cells.sort((a, b) => a.d - b.d);
    for (const c of cells) {
      const ok = what === 'fence' ? this.fenceError(c.x, c.y) === null : isTrapId(what) ? this.trapError(what, c.x, c.y) === null : this.canBuildAt(what, c.x, c.y);
      if (ok) return { x: c.x, y: c.y };
    }
    return null;
  }

  /**
   * The straight run of fences of the same level through this one (the longer
   * of its row and its column), as in "select the whole row".
   */
  fenceRow(id: number): Fence[] {
    const f = this.fenceById(id);
    if (!f) return [];
    const run = (dx: number, dy: number): Fence[] => {
      const out: Fence[] = [f];
      for (const s of [1, -1]) {
        for (let k = 1; ; k++) {
          const o = this.fenceAt(f.cx + s * dx * k, f.cy + s * dy * k);
          if (!o || o.level !== f.level) break;
          out.push(o);
        }
      }
      return out;
    };
    const a = run(1, 0);
    const b = run(0, 1);
    return a.length >= b.length ? a : b;
  }

  /** Base mode: the building on a cell (ruins too). */
  buildingAt(cx: number, cy: number): Building | undefined {
    for (const b of this.buildings) if (cx >= b.cx && cx < b.cx + b.size && cy >= b.cy && cy < b.cy + b.size) return b;
    return undefined;
  }

  /** Gold a part is worth: guns and fences what was paid, buildings the price of their levels. */
  private worth(s: Structure): number {
    if (isFence(s)) return s.invested;
    if (isBuilding(s)) return buildingValue(s.kind, s.level);
    return s.stats.invested;
  }

  /** Base mode: gold to mend a damaged part fully (ruins and wrecks are rebuilt instead). */
  repairCost(s: Structure): number {
    if (!this.base || s.hp <= 0) return 0;
    return repairCost(s.hp, s.maxHp, this.worth(s));
  }

  private parts(): Structure[] {
    const out: Structure[] = [...this.towers, ...this.fences];
    // The headquarters while the enemy holds it is not the player's to mend.
    for (const b of this.buildings) if (b.hp > 0) out.push(b);
    return out;
  }

  /** Base mode: gold to mend everything. */
  repairAllCost(): number {
    return this.parts().reduce((sum, s) => sum + this.repairCost(s), 0);
  }

  /** Base mode: mend one part at once. */
  repair(s: Structure): ActionResult {
    if (!this.base || this.phase === 'won' || this.phase === 'lost') return { ok: false, reason: 'busy' };
    const cost = this.repairCost(s);
    if (cost <= 0) return { ok: false, reason: 'maxLevel' };
    if (this.money < cost) return { ok: false, reason: 'noMoney' };
    this.money -= cost;
    s.hp = s.maxHp;
    return { ok: true };
  }

  /** Base mode: mend everything that the treasury can pay for: the headquarters first, then the cheapest. */
  repairAll(): ActionResult {
    const rank = (s: Structure) => (s === this.hq ? -1e9 : this.repairCost(s));
    const broken = this.parts().filter((s) => this.repairCost(s) > 0).sort((a, b) => rank(a) - rank(b));
    if (!broken.length) return { ok: false, reason: 'maxLevel' };
    let any = false;
    for (const s of broken) if (this.repair(s).ok) any = true;
    return any ? { ok: true } : { ok: false, reason: 'noMoney' };
  }

  /** Base mode: what rebuilding a wrecked gun costs (a builder and the time its level took). */
  rebuildCost(t: Tower): number {
    return Math.ceil(t.stats.invested * BASE_RULES.repairShare);
  }

  /** Base mode: put a builder on a wrecked gun. */
  rebuildGun(id: number): ActionResult {
    const t = this.towerById(id);
    if (!t || !this.base) return { ok: false, reason: 'notFound' };
    if (!isWreck(t) || t.job) return { ok: false, reason: 'busy' };
    if (this.phase === 'won' || this.phase === 'lost') return { ok: false, reason: 'busy' };
    if (this.walkerOn(t.cx, t.cy, t.size)) return { ok: false, reason: 'occupied' };
    const cost = this.rebuildCost(t);
    if (this.money < cost) return { ok: false, reason: 'noMoney' };
    if (this.freeBuilders() <= 0) return { ok: false, reason: 'noBuilder' };
    this.money -= cost;
    t.job = { kind: 'repair', endsAt: this.now() + (gunJobSeconds(t.def, t.level) * 1000) / (this.base.speed ?? 1) };
    return { ok: true };
  }

  // ---- queries -------------------------------------------------------------

  get mode(): 'path' | 'arc' | 'siege' {
    return this.map.mode;
  }

  /** Arc and siege modes: enemies cross open ground from a widening arc. */
  get openField(): boolean {
    return this.map.mode !== 'path';
  }

  /** Arc mode: half-width (radians) of the sector the running or next wave comes from. */
  arcWidth(): number {
    const n = this.phase === 'wave' ? this.wave : Math.min(this.wave + 1, this.totalWaves);
    return arcHalfWidth(n, this.totalWaves, this.level);
  }

  /** Arc mode: the edge cells the running or next wave comes in from. */
  activeSpawns(): Cell[] {
    const w = this.arcWidth();
    return (this.map.arcSpawns ?? []).filter((s) => Math.abs(s.off) <= w);
  }

  /** The tower whose footprint covers this cell. */
  towerAt(cx: number, cy: number): Tower | undefined {
    if (!this.map.grid.inBounds(cx, cy)) return undefined;
    const i = this.map.grid.index(cx, cy);
    const id = this.occupied[i] || this.rubble[i];
    return id ? this.towerById(id) : undefined;
  }

  towerById(id: number): Tower | undefined {
    return this.towers.find((t) => t.id === id);
  }

  fenceAt(cx: number, cy: number): Fence | undefined {
    if (!this.map.grid.inBounds(cx, cy)) return undefined;
    const id = this.fenceGrid[this.map.grid.index(cx, cy)];
    return id ? this.fenceById(id) : undefined;
  }

  fenceById(id: number): Fence | undefined {
    return this.fences.find((f) => f.id === id);
  }

  /** Cost to put up a wooden fence. */
  fenceCost(): number {
    return FENCE_LEVELS[0].cost;
  }

  /** Cost to build a gun (level 1). */
  buildCost(def: TowerId): number {
    return TOWERS[def].levels[0].cost;
  }

  /** Cost to raise a fence to its next level, or null at steel. */
  fenceUpgradeCost(f: Fence): number | null {
    return FENCE_LEVELS[f.level + 1]?.cost ?? null;
  }

  fenceSellValue(f: Fence): number {
    return Math.floor(f.invested * ECONOMY.sellRefund);
  }

  /** Why a fence cannot go on this cell, or null when it can. */
  fenceError(cx: number, cy: number, loading = false): 'notBuildable' | 'occupied' | null {
    const { grid } = this.map;
    if (this.mode !== 'siege' || grid.get(cx, cy) !== 'build' || this.entry.has(grid.index(cx, cy))) return 'notBuildable';
    if (!loading && !this.inArea(cx, cy, 1)) return 'notBuildable';
    const i = grid.index(cx, cy);
    if (this.occupied[i] || this.fenceGrid[i] || this.rubble[i] || this.walkerOn(cx, cy, 1)) return 'occupied';
    return null;
  }

  levelOf(tower: Tower): TowerLevel {
    const base = this.levelStats(tower.def, tower.level);
    const rank = this.rank(tower);
    const mod = branchMod(tower.def, tower.level, tower.branch);
    if (!rank && !mod) return base;
    const key = `${tower.def}:${tower.level}:r${rank}:b${mod ? tower.branch : '-'}`;
    let l = this.levelCache.get(key);
    if (!l) {
      l = { ...base, damage: Math.round(base.damage * (1 + (RANKS[rank]?.damage ?? 0)) * 10) / 10 };
      if (mod) l = withBranch(l, mod);
      this.levelCache.set(key, l);
    }
    return l;
  }

  /** A gun's definition with research and its branch applied. */
  towerDef(tower: Pick<Tower, 'def' | 'level' | 'branch'>): TowerDef {
    const d = this.defOf(tower.def);
    const mod = branchMod(tower.def, tower.level, tower.branch);
    if (!mod || (mod.pierce === undefined && mod.passThrough === undefined && mod.bounceLoss === undefined)) return d;
    const key = `${tower.def}:b${tower.branch}`;
    let b = this.branchDefCache.get(key);
    if (!b) {
      b = {
        ...d,
        pierce: Math.min(1, d.pierce + (mod.pierce ?? 0)),
        ...(mod.passThrough ? { passThrough: (d.passThrough ?? 0) + mod.passThrough } : {}),
        ...(mod.bounceLoss !== undefined ? { bounceLoss: mod.bounceLoss } : {}),
      };
      this.branchDefCache.set(key, b);
    }
    return b;
  }

  /** The branch at work on a gun now, or null. */
  branchOf(tower: Pick<Tower, 'def' | 'level' | 'branch'>): BranchMod | null {
    return branchMod(tower.def, tower.level, tower.branch);
  }

  /** Base mode: a gun's veteran rank (0 for a fresh one, and always outside the base). */
  rank(tower: Tower): number {
    return this.base && tower.vet ? rankOf(tower.vet) : 0;
  }

  /** A gun's full health: its level's, plus its rank's share. */
  private gunMaxHp(t: Pick<Tower, 'size' | 'level' | 'vet'>): number {
    const hp = gunHp(t.size, t.level);
    const rank = this.base && t.vet ? rankOf(t.vet) : 0;
    return rank ? Math.round(hp * (1 + RANKS[rank]!.hp)) : hp;
  }

  /** Base mode: set a gun's kill count; a new rank makes it sturdier by the difference (damage taken stays). */
  private setVet(t: Tower, kills: number): void {
    t.vet = kills;
    const maxHp = this.gunMaxHp(t);
    if (t.hp > 0) t.hp = Math.max(1, t.hp + maxHp - t.maxHp);
    t.maxHp = maxHp;
  }

  /** A gun level's numbers with research applied (level is 0-based). */
  levelStats(def: TowerId, level: number): TowerLevel {
    const key = `${def}:${level}`;
    let l = this.levelCache.get(key);
    if (!l) {
      const base: TowerLevel = TOWERS[def].levels[level]!;
      const m = this.upgrades?.gun[def];
      l = m
        ? {
            ...base,
            damage: Math.round((base.damage + m.flashDamage * (DAMAGE_GROWTH[level] ?? 1)) * m.damage * 10) / 10,
            ...(base.pct !== undefined ? { pct: base.pct * m.damage } : {}),
            fireInterval: Math.round(base.fireInterval * m.reload * 1000) / 1000,
            range: base.range + m.range,
            ...(base.splash ? { splash: Math.round((base.splash + m.splash) * 100) / 100 } : {}),
          }
        : base;
      this.levelCache.set(key, l);
    }
    return l;
  }

  /** A gun's definition with research applied (armour pierce, pass-through, flame heat-up). */
  defOf(id: TowerId): TowerDef {
    let d = this.defCache.get(id);
    if (!d) {
      const base: TowerDef = TOWERS[id];
      const m = this.upgrades?.gun[id];
      d = m
        ? {
            ...base,
            pierce: Math.min(1, base.pierce + m.pierce),
            ...(base.passThrough !== undefined || m.passThrough ? { passThrough: (base.passThrough ?? 0) + m.passThrough } : {}),
            ...(base.rampTime !== undefined ? { rampTime: base.rampTime * m.rampTime } : {}),
          }
        : base;
      this.defCache.set(id, d);
    }
    return d;
  }

  /** Cost of the next level, or null at max level. During an attack in the base it costs more (BASE_RULES.battleUpgrade). */
  upgradeCost(tower: Tower): number | null {
    const cost = TOWERS[tower.def].levels[tower.level + 1]?.cost;
    if (cost === undefined) return null;
    return this.inBattle ? Math.round((cost * BASE_RULES.battleUpgrade) / 5) * 5 : cost;
  }

  /**
   * Base mode: an attack is on, from the raid that provokes it until it is won
   * or lost. Then nothing is raised but guns (at a higher price, at once).
   */
  get inBattle(): boolean {
    return !!this.base && (this.raidTime !== null || this.wave > 0) && this.phase !== 'won' && this.phase !== 'lost';
  }

  /** Research finished while the game runs: it counts at once (gun levels, effects, aims). */
  setUpgrades(u: Upgrades): void {
    this.upgrades = u;
    this.defCache.clear();
    this.branchDefCache.clear();
    this.levelCache.clear();
  }

  /** Outside the base: the headquarters rose while the battle ran; new levels open at once. */
  setHqOutside(hq: number): void {
    this.hqOutside = hq;
  }

  /**
   * Highest gun level (1-based) research and the headquarters allow: the
   * headquarters opens each level of each gun (GUN_LEVEL_HQ), and from level IV
   * research must have opened it too.
   */
  maxGunLevel(def: TowerId): number {
    const research = this.upgrades ? (this.upgrades.maxLevel[def] ?? Infinity) : Infinity;
    return Math.min(research, hqGunCap(def, this.hqLevelNow()), TOWERS[def].levels.length);
  }

  /** What holds a gun at its level: a higher headquarters, or research; null when nothing does (or at its top). */
  levelGate(tower: Tower): { kind: 'hq'; hq: number } | { kind: 'lab' } | null {
    const next = tower.level + 2;
    if (next > TOWERS[tower.def].levels.length || this.canRaise(tower)) return null;
    const hq = levelHq(tower.def, next);
    return hq > this.hqLevelNow() + 1 ? { kind: 'hq', hq } : { kind: 'lab' };
  }

  /** Whether research (and the headquarters) allow raising the gun to its next level. */
  canRaise(tower: Tower): boolean {
    return tower.level + 2 <= this.maxGunLevel(tower.def);
  }

  sellValue(tower: Tower): number {
    return Math.floor(tower.stats.invested * ECONOMY.sellRefund * (isWreck(tower) ? BASE_RULES.wreckSale : 1));
  }

  /** Why a gun cannot stand with its footprint's top-left cell at (cx, cy), or null when it can. */
  placementError(def: TowerId, cx: number, cy: number, loading = false): 'notBuildable' | 'occupied' | null {
    const { grid } = this.map;
    const size = TOWERS[def].size;
    if (!loading && !this.inArea(cx, cy, size)) return 'notBuildable';
    let occupied = false;
    for (let y = cy; y < cy + size; y++) {
      for (let x = cx; x < cx + size; x++) {
        if (grid.get(x, y) !== 'build' || this.entry.has(grid.index(x, y))) return 'notBuildable';
        const i = grid.index(x, y);
        if (this.occupied[i] || this.fenceGrid[i] || this.rubble[i]) occupied = true;
      }
    }
    return occupied ? 'occupied' : null;
  }

  /** Targeting modes a gun can be set to: its own first, then the ones research opened. */
  aimModes(def: TowerId): Targeting[] {
    const own = TOWERS[def].targeting;
    return [own, ...(this.upgrades?.aims[def] ?? []).filter((m) => m !== own)];
  }

  /** The targeting mode a gun uses now. */
  aimOf(tower: Tower): Targeting {
    const modes = this.aimModes(tower.def);
    return tower.aimMode && modes.includes(tower.aimMode) ? tower.aimMode : modes[0]!;
  }

  /**
   * Set a gun's targeting mode. New guns of the same kind take it too
   * (`aimPrefs`, which the app keeps between battles).
   */
  setAim(towerId: number, mode: Targeting): ActionResult {
    const t = this.towerById(towerId);
    if (!t) return { ok: false, reason: 'notFound' };
    if (!this.aimModes(t.def).includes(mode)) return { ok: false, reason: 'locked' };
    t.aimMode = mode;
    t.targetId = 0;
    this.aimPrefs[t.def] = mode;
    return { ok: true };
  }

  /** Whether the headquarters has brought the gun (and research, when the game has it, knows of it). */
  /** A challenge of three kinds: a new kind may join only while fewer have been built in this battle. */
  kindAllowed(def: TowerId): boolean {
    return this.challenge !== 'three' || this.builtKinds.has(def) || this.builtKinds.size < CHALLENGE_RULES.kinds;
  }

  isUnlocked(def: TowerId): boolean {
    return gunOpen(def, this.hqLevelNow()) && (this.upgrades ? this.upgrades.guns.includes(def) : true);
  }

  canBuildAt(def: TowerId, cx: number, cy: number): boolean {
    if (this.placementError(def, cx, cy) !== null) return false;
    if (this.mode === 'siege') return !this.walkerOn(cx, cy, TOWERS[def].size);
    return this.mode !== 'arc' || this.blockError(cx, cy, TOWERS[def].size) === null;
  }

  /** Enemies still to come in the running wave. */
  get spawnLeft(): number {
    return this.spawnState.reduce((s, g) => s + g.left, 0);
  }

  drainEvents(): GameEvent[] {
    const e = this.events;
    this.events = [];
    return e;
  }

  // ---- player actions ------------------------------------------------------

  /** Build a gun with its footprint's top-left cell at (cx, cy). */
  build(def: TowerId, cx: number, cy: number): ActionResult {
    if (this.phase === 'won' || this.phase === 'lost') return { ok: false, reason: 'busy' };
    if (!this.isUnlocked(def)) return { ok: false, reason: 'locked' };
    const err = this.placementError(def, cx, cy);
    if (err) return { ok: false, reason: err };
    const d = TOWERS[def];
    const cost = d.levels[0].cost;
    if (this.money < cost) return { ok: false, reason: 'noMoney' };
    if (this.mode === 'arc') {
      const block = this.blockError(cx, cy, d.size);
      if (block) return { ok: false, reason: block };
    }
    if (this.mode === 'siege' && this.walkerOn(cx, cy, d.size)) return { ok: false, reason: 'occupied' };
    // A ruined arsenal sends no new guns to the base.
    if (this.base && !this.stands('arsenal')) return { ok: false, reason: 'noArsenal' };
    if (this.gunLimit !== null && this.towers.length >= this.gunLimit) return { ok: false, reason: 'gunCap' };
    if (this.freeBuilders() <= 0) return { ok: false, reason: 'noBuilder' };
    if (!this.kindAllowed(def)) return { ok: false, reason: 'challenge' };
    this.money -= cost;
    const tower = this.newTower(def, cx, cy, 0, cost);
    if (this.base) tower.job = { kind: 'build', endsAt: this.now() + (gunJobSeconds(def, 0) * 1000) / (this.base.speed ?? 1) };
    this.rebuildFlow();
    return { ok: true };
  }

  private newTower(def: TowerId, cx: number, cy: number, level: number, invested: number): Tower {
    const d = TOWERS[def];
    const tower: Tower = {
      id: this.nextId++,
      def,
      level,
      cx,
      cy,
      size: d.size,
      x: cx + d.size / 2,
      y: cy + d.size / 2,
      cooldown: 0,
      aim: this.initialAim(cx + d.size / 2, cy + d.size / 2),
      targetId: 0,
      heat: 0,
      firing: false,
      lockRemaining: 0,
      flashes: 0,
      retargetIn: 0,
      burst: 0,
      hp: gunHp(d.size, level),
      maxHp: gunHp(d.size, level),
      stats: { dealt: 0, wasted: 0, kills: 0, invested },
    };
    const pref = this.aimPrefs[def];
    if (pref && pref !== d.targeting && this.aimModes(def).includes(pref)) tower.aimMode = pref;
    this.towers.push(tower);
    this.builtKinds.add(def);
    this.structs.set(tower.id, tower);
    this.markFootprint(tower, tower.id);
    return tower;
  }

  private newFence(cx: number, cy: number, level: number, invested: number): Fence {
    const { hp } = FENCE_LEVELS[level]!;
    const f: Fence = { id: this.nextId++, kind: 'fence', cx, cy, x: cx + 0.5, y: cy + 0.5, level, hp, maxHp: hp, invested };
    this.fences.push(f);
    this.structs.set(f.id, f);
    this.fenceGrid[this.map.grid.index(cx, cy)] = f.id;
    return f;
  }

  /**
   * Raise a gun one level. On the way to level V the player picks its branch
   * (`branch`, 0 or 1; the first when not given).
   */
  upgrade(towerId: number, branch?: number): ActionResult {
    const t = this.towerById(towerId);
    if (!t) return { ok: false, reason: 'notFound' };
    const cost = this.upgradeCost(t);
    if (cost === null) return { ok: false, reason: 'maxLevel' };
    if (isWreck(t)) return { ok: false, reason: 'wreck' };
    if (!this.canRaise(t)) return { ok: false, reason: 'levelLocked' };
    if (t.job) return { ok: false, reason: 'busy' };
    if (this.money < cost) return { ok: false, reason: 'noMoney' };
    const battle = this.inBattle;
    if (this.base && !battle && this.freeBuilders() <= 0) return { ok: false, reason: 'noBuilder' };
    this.money -= cost;
    t.stats.invested += cost;
    if (t.level + 1 === BRANCH_LEVEL) t.branch = branch === 1 ? 1 : branch === 0 ? 0 : (t.branch ?? 0);
    // In the base at peace a builder raises it in real time; it keeps firing at its old level meanwhile.
    // During an attack it is raised at once, at the higher price.
    if (this.base && !battle) t.job = { kind: 'upgrade', endsAt: this.now() + (gunJobSeconds(t.def, t.level + 1) * 1000) / (this.base.speed ?? 1) };
    else this.raise(t);
    return { ok: true };
  }

  /** Gold to switch a gun to its other branch; null when it has none to switch. */
  branchSwitchCost(tower: Tower): number | null {
    if (tower.level < BRANCH_LEVEL) return null;
    return Math.round((TOWERS[tower.def].levels[BRANCH_LEVEL]!.cost * BRANCH_SWITCH_SHARE) / 5) * 5;
  }

  /** Switch a gun at level V or above to its other branch, at once, for gold; never during an attack. */
  switchBranch(towerId: number): ActionResult {
    const t = this.towerById(towerId);
    if (!t) return { ok: false, reason: 'notFound' };
    const cost = this.branchSwitchCost(t);
    if (cost === null) return { ok: false, reason: 'locked' };
    if (isWreck(t)) return { ok: false, reason: 'wreck' };
    if (t.job) return { ok: false, reason: 'busy' };
    if (this.inBattle) return { ok: false, reason: 'inBattle' };
    if (this.money < cost) return { ok: false, reason: 'noMoney' };
    this.money -= cost;
    t.branch = (t.branch ?? 0) === 0 ? 1 : 0;
    t.cooldown = Math.max(t.cooldown, this.levelOf(t).fireInterval);
    return { ok: true };
  }

  private raise(t: Tower): void {
    t.level = Math.min(t.level + 1, TOWERS[t.def].levels.length - 1);
    // A bigger gun is sturdier by the difference; damage taken stays.
    const maxHp = this.gunMaxHp(t);
    t.hp += maxHp - t.maxHp;
    t.maxHp = maxHp;
  }

  sell(towerId: number): ActionResult {
    const t = this.towerById(towerId);
    if (!t) return { ok: false, reason: 'notFound' };
    this.money += this.sellValue(t);
    this.markFootprint(t, 0);
    this.markCells(t.cx, t.cy, t.size, this.rubble, 0);
    this.towers = this.towers.filter((o) => o !== t);
    this.structs.delete(t.id);
    this.rebuildFlow();
    return { ok: true };
  }

  /** Siege mode: put a wooden fence on one tile. */
  buildFence(cx: number, cy: number): ActionResult {
    if (this.phase === 'won' || this.phase === 'lost') return { ok: false, reason: 'busy' };
    const err = this.fenceError(cx, cy);
    if (err) return { ok: false, reason: err };
    const { cost } = FENCE_LEVELS[0];
    if (this.money < cost) return { ok: false, reason: 'noMoney' };
    this.money -= cost;
    this.newFence(cx, cy, 0, cost);
    this.rebuildFlow();
    return { ok: true };
  }

  /** Wood to stone, stone to steel; adds the difference in health. */
  upgradeFence(id: number): ActionResult {
    const f = this.fenceById(id);
    if (!f) return { ok: false, reason: 'notFound' };
    const cost = this.fenceUpgradeCost(f);
    if (cost === null) return { ok: false, reason: 'maxLevel' };
    if (this.inBattle) return { ok: false, reason: 'inBattle' };
    if (this.money < cost) return { ok: false, reason: 'noMoney' };
    this.money -= cost;
    f.level++;
    f.invested += cost;
    const maxHp = FENCE_LEVELS[f.level]!.hp;
    f.hp += maxHp - f.maxHp;
    f.maxHp = maxHp;
    return { ok: true };
  }

  sellFence(id: number): ActionResult {
    const f = this.fenceById(id);
    if (!f) return { ok: false, reason: 'notFound' };
    this.money += this.fenceSellValue(f);
    this.removeFence(f);
    return { ok: true };
  }

  // ---- traps ---------------------------------------------------------------

  /** Headquarters level (0-based) that decides which traps there are and how many. */
  get trapHq(): number {
    return this.hqLevelNow();
  }

  /** Headquarters level (0-based) the battle goes by: the base's own, or the one the game was given. */
  hqLevelNow(): number {
    return this.base ? (this.hq?.level ?? 0) : this.hqOutside;
  }

  /** Base mode: guns the base may hold (wrecks count), by the arsenal's level; null elsewhere. */
  get gunLimit(): number | null {
    return this.base ? arsenalGuns(this.building('arsenal')?.level ?? 0) : null;
  }

  /** Traps that may lie on this map now. */
  get trapLimit(): number {
    return trapCap(this.trapHq);
  }

  trapAt(cx: number, cy: number): Trap | undefined {
    return this.traps.find((tr) => tr.cx === cx && tr.cy === cy);
  }

  trapById(id: number): Trap | undefined {
    return this.traps.find((tr) => tr.id === id);
  }

  /** Why a trap cannot go here, or null. In path mode on the road; elsewhere on any empty tile. */
  trapError(kind: TrapId, cx: number, cy: number, loading = false): 'trapHq' | 'trapCap' | 'notBuildable' | 'occupied' | null {
    if (!trapOpen(kind, this.trapHq)) return 'trapHq';
    if (this.traps.length >= this.trapLimit) return 'trapCap';
    const { grid } = this.map;
    if (!grid.inBounds(cx, cy)) return 'notBuildable';
    const i = grid.index(cx, cy);
    if (this.mode === 'path') {
      if (grid.get(cx, cy) !== 'path') return 'notBuildable';
    } else {
      if (grid.get(cx, cy) !== 'build' || this.entry.has(i)) return 'notBuildable';
      if (!loading && !this.inArea(cx, cy, 1)) return 'notBuildable';
      if (this.occupied[i] || this.fenceGrid[i] || this.rubble[i]) return 'occupied';
    }
    if (this.trapAt(cx, cy)) return 'occupied';
    return null;
  }

  private newTrap(kind: TrapId, cx: number, cy: number): Trap {
    const tr: Trap = { id: this.nextId++, kind, cx, cy, x: cx + 0.5, y: cy + 0.5, armed: true, patch: 0, burning: 0, tarred: [] };
    this.traps.push(tr);
    return tr;
  }

  /** Lay a trap on one tile. */
  buildTrap(kind: TrapId, cx: number, cy: number): ActionResult {
    if (this.phase === 'won' || this.phase === 'lost') return { ok: false, reason: 'busy' };
    if (this.challenge === 'notraps') return { ok: false, reason: 'challenge' };
    const err = this.trapError(kind, cx, cy);
    if (err) return { ok: false, reason: err };
    if (this.money < TRAPS[kind].cost) return { ok: false, reason: 'noMoney' };
    this.money -= TRAPS[kind].cost;
    this.newTrap(kind, cx, cy);
    return { ok: true };
  }

  /** Gold back for lifting a trap: half its price while armed, nothing once spent. */
  trapSellValue(tr: Trap): number {
    return tr.armed ? Math.floor(TRAPS[tr.kind].cost / 2) : 0;
  }

  sellTrap(id: number): ActionResult {
    const tr = this.trapById(id);
    if (!tr) return { ok: false, reason: 'notFound' };
    this.money += this.trapSellValue(tr);
    this.traps = this.traps.filter((o) => o !== tr);
    return { ok: true };
  }

  /** Re-arm a spent trap (not while its tar still lies). */
  rechargeTrap(id: number): ActionResult {
    const tr = this.trapById(id);
    if (!tr) return { ok: false, reason: 'notFound' };
    if (tr.armed) return { ok: false, reason: 'armed' };
    if (tr.patch > 0) return { ok: false, reason: 'busy' };
    const cost = TRAPS[tr.kind].recharge;
    if (this.money < cost) return { ok: false, reason: 'noMoney' };
    this.money -= cost;
    tr.armed = true;
    return { ok: true };
  }

  /** The level a trap kind stands at (1 to 4), from its research; it picks the look. */
  trapLevel(kind: TrapId): number {
    return this.upgrades?.trapLevels[kind] ?? 1;
  }

  /** What a trap's action is multiplied by (its research). */
  private trapPower(kind: TrapId): number {
    return this.upgrades?.traps[kind] ?? 1;
  }

  /** Traps go off under ground units; tar lies, slows and (lit by greek fire) burns. */
  private stepTraps(dt: number): void {
    if (!this.traps.length) return;
    for (const tr of this.traps) {
      const def = TRAPS[tr.kind];
      const power = this.trapPower(tr.kind);
      if (tr.armed) {
        const near = (e: Enemy) => e.alive && !e.air && Math.hypot(e.x - tr.x, e.y - tr.y) <= TRAP_REACH + ENEMIES[e.def].radius * 0.5;
        // A sapper on it stops and disarms it; it never sets one off.
        const sapper = this.enemies.find((e) => near(e) && edef(e.def).disarm);
        if (sapper) {
          tr.disarm = (tr.disarm ?? 0) + dt;
          sapper.held = Math.max(sapper.held ?? 0, 2 * dt);
          if (tr.disarm >= (edef(sapper.def).disarm ?? 0)) {
            tr.armed = false;
            tr.disarm = 0;
            this.events.push({ type: 'disarmed', trapId: tr.id, x: tr.x, y: tr.y });
          }
          continue;
        }
        tr.disarm = 0;
        const proof = tr.kind === 'pit' || tr.kind === 'leg';
        const victim = this.enemies.find((e) => near(e) && !edef(e.def).disarm && !(proof && edef(e.def).trapProof));
        if (!victim) continue;
        tr.armed = false;
        this.events.push({ type: 'trap', trapId: tr.id, kind: tr.kind, x: tr.x, y: tr.y });
        if (tr.kind === 'mine') {
          const r = def.radius ?? 1;
          this.events.push({ type: 'burst', x: tr.x, y: tr.y, radius: r });
          for (const e of this.enemies) {
            if (e.alive && !e.air && Math.hypot(e.x - tr.x, e.y - tr.y) <= r + ENEMIES[e.def].radius) this.damageEnemy(e, def.damage * power, undefined, this.armorOf(e), def.pierce);
          }
        } else if (tr.kind === 'pit') {
          this.damageEnemy(victim, def.damage * power, undefined, this.armorOf(victim), def.pierce);
        } else if (tr.kind === 'leg') {
          this.damageEnemy(victim, def.damage * power, undefined, this.armorOf(victim), def.pierce);
          const hold = isBoss(victim.def) ? 0 : edef(victim.def).machine ? (def.hold ?? 0) / 2 : (def.hold ?? 0);
          victim.held = Math.max(victim.held ?? 0, hold);
        } else {
          tr.patch = (def.seconds ?? 0) * power;
          tr.tarred = [];
        }
      }
      if (tr.patch <= 0) continue;
      tr.patch = Math.max(0, tr.patch - dt);
      const r = def.radius ?? 1;
      const inPatch = (e: Enemy) => e.alive && !e.air && Math.hypot(e.x - tr.x, e.y - tr.y) <= r + ENEMIES[e.def].radius * 0.5;
      // Greek fire lights it (research): a flame reaching anyone in the patch.
      if (!tr.burning && this.upgrades?.burningTar) {
        const lit = this.towers.some((t) => t.def === 'greekfire' && t.firing && this.enemies.some((e) => e.id === t.targetId && inPatch(e)));
        if (lit) tr.burning = tr.patch;
      }
      if (tr.burning > 0) tr.burning = Math.max(0, tr.burning - dt);
      for (const e of this.enemies) {
        if (!inPatch(e)) continue;
        e.tarred = TAR_STICK;
        if (!tr.tarred.includes(e.id)) {
          tr.tarred.push(e.id);
          this.damageEnemy(e, def.damage * power, undefined, this.armorOf(e), def.pierce);
        }
        if (tr.burning > 0 && e.alive) this.damageEnemy(e, TAR_BURN.dps * power * dt, undefined, this.armorOf(e), TAR_BURN.pierce, false);
      }
    }
  }

  startWave(): ActionResult {
    if (this.phase !== 'build' || this.wave >= this.totalWaves) return { ok: false, reason: 'busy' };
    if (this.retake && !this.towers.some((t) => !isWreck(t) && t.job?.kind !== 'build')) return { ok: false, reason: 'busy' };
    // Called before the break ran out: gold for the time given up.
    const next = this.nextWave();
    const early = this.breakLeft !== null && next ? earlyGold(next.clearBonus, this.breakLeft) : 0;
    this.breakLeft = null;
    if (early > 0) {
      this.money += early;
      this.goldEarned += early;
    }
    this.wave++;
    this.currentWave = this.retake ? { groups: [], clearBonus: 0 } : this.waveWithReserve(this.wave);
    this.spawnState = this.currentWave.groups.map((g) => ({ left: g.count, timer: g.delay }));
    this.phase = 'wave';
    if (this.base && this.wave === 1) {
      this.startValue = this.baseValue();
      this.lostValue = 0;
    }
    this.events.push({ type: 'waveStart', wave: this.wave, ...(early > 0 ? { early } : {}) });
    return { ok: true };
  }

  /**
   * Base mode: provoke the next attack. A few riders dash out of the base to
   * the enemy, turn and race home with the whole army on their heels; the
   * first wave starts as they turn.
   */
  provoke(): ActionResult {
    if (!this.base || this.retake || this.phase !== 'build' || this.wave !== 0 || this.raidTime !== null || !this.stands('hq')) return { ok: false, reason: 'busy' };
    this.raidTime = 0;
    return { ok: true };
  }

  /** Where the raid rides to: the middle of the edge the first wave comes from. */
  private raidPoint(): { x: number; y: number } {
    const cells = this.activeSpawns() as Array<Cell & { off: number }>;
    const mid = cells.reduce<(Cell & { off: number }) | null>((best, c) => (!best || Math.abs(c.off) < Math.abs(best.off) ? c : best), null);
    return mid ? { x: mid.x + 0.5, y: mid.y + 0.5 } : { x: 2, y: 2 };
  }

  /** Seconds the raid takes to reach the enemy. */
  raidOut(): number {
    const hq = this.hq!;
    const p = this.raidPoint();
    return Math.hypot(p.x - hq.x, p.y - hq.y) / RAID.speed;
  }

  /** The raiding riders now (empty when there is no raid): where they are and which way they ride. */
  raiders(): Array<{ x: number; y: number; heading: number }> {
    const t = this.raidTime;
    const hq = this.hq;
    // The second bugle's riders ride with the same art.
    const allies = this.allies.map((a) => ({ x: a.x, y: a.y, heading: a.heading }));
    if (t === null || !hq) return allies;
    const p = this.raidPoint();
    const out = this.raidOut();
    const out2: Array<{ x: number; y: number; heading: number }> = [];
    for (let i = 0; i < RAID.riders; i++) {
      // Each rider a little behind the one before, spread across the way.
      const ti = t - i * 0.25;
      if (ti <= 0 || ti >= 2 * out) continue;
      const back = ti > out;
      const k = back ? 2 - ti / out : ti / out;
      const side = (i - (RAID.riders - 1) / 2) * 0.6;
      const dx = p.x - hq.x;
      const dy = p.y - hq.y;
      const len = Math.hypot(dx, dy) || 1;
      out2.push({ x: hq.x + dx * k - (dy / len) * side, y: hq.y + dy * k + (dx / len) * side, heading: Math.atan2(back ? -dy : dy, back ? -dx : dx) });
    }
    return [...out2, ...allies];
  }

  // ---- the player's moves: wave preview, the strike, the second bugle -------

  /** The next wave's plan while the player waits for it; null in a wave, after the last, or when retaking the headquarters. */
  nextWave(): WaveSpec | null {
    if (this.phase !== 'build' || this.retake || this.wave >= this.totalWaves) return null;
    if (this.nextCache?.wave !== this.wave + 1) {
      this.nextCache = { wave: this.wave + 1, spec: this.waves(this.wave + 1, this.level, this.base ? (this.hq?.level ?? 0) : 0, this.totalWaves) };
    }
    return this.nextCache.spec;
  }
  private nextCache: { wave: number; spec: WaveSpec } | null = null;

  /** The next wave unit by unit (each kind once, counted), flyers and bosses marked; empty when there is none. */
  wavePreview(): Array<{ enemy: EnemyId; count: number; air: boolean; boss: boolean }> {
    const w = this.nextWave();
    if (!w) return [];
    const out = new Map<EnemyId, { enemy: EnemyId; count: number; air: boolean; boss: boolean }>();
    for (const g of w.groups) {
      const row = out.get(g.enemy) ?? { enemy: g.enemy, count: 0, air: 'air' in ENEMIES[g.enemy], boss: isBoss(g.enemy) };
      row.count += g.count;
      out.set(g.enemy, row);
    }
    return [...out.values()];
  }

  /** Gold for calling the next wave right now (0 when no countdown runs). */
  earlyGoldNow(): number {
    const next = this.nextWave();
    return this.breakLeft !== null && next ? earlyGold(next.clearBonus, this.breakLeft) : 0;
  }

  /** The muster's level now, 0-based (-1 when there is none). */
  musterLevelNow(): number {
    return this.base ? (this.building('muster')?.level ?? -1) : this.musterOutside;
  }

  /** Whether an ability is there at all: brought by its building's level, and the building standing. */
  abilityOpen(id: AbilityId): boolean {
    if (this.retake) return false;
    if (id === 'volley') return volleyRounds(this.hqLevelNow() + 1).length > 0 && (!this.base || this.stands('hq'));
    return bugleSquad(this.musterLevelNow() + 1) > 0 && (!this.base || this.stands('muster'));
  }

  /** Seconds an ability takes to reload, research included. */
  abilityCooldown(id: AbilityId): number {
    const cut = id === 'volley' ? (this.upgrades?.volleyCut ?? 0) : (this.upgrades?.bugleCut ?? 0);
    return Math.max(10, (id === 'volley' ? VOLLEY.cooldown : BUGLE.cooldown) - cut);
  }

  /** Seconds until an ability is ready (0: ready). */
  abilityLeft(id: AbilityId): number {
    return id === 'volley' ? this.volleyIn : this.bugleIn;
  }

  /** Whether an ability can be used this moment: open, reloaded, and enemies on the field. */
  canUse(id: AbilityId): boolean {
    return this.abilityOpen(id) && this.abilityLeft(id) <= 0 && this.phase === 'wave';
  }

  /** Enemy health in this battle relative to the wave plan (the mode, the base's threat). */
  private hpFactor(): number {
    if (this.mode === 'path') return 1;
    const siege = this.base ? baseHpFactor(this.level) : this.mode === 'siege' ? siegeHpFactor(this.level) : 1;
    const threat = this.base ? hqThreat(this.hq?.level ?? 0) : 1;
    return arcHpFactor(this.level) * siege * threat;
  }

  /** What the abilities measure against now: a tank's health in the current wave (see refHp). */
  private abilityRef(): number {
    return refHp(waveStrength(Math.max(1, this.wave), this.level), this.level) * this.hpFactor();
  }

  /** The point the headquarters (or, on a mission, the defended goal) stands on. */
  private homePoint(): { x: number; y: number } {
    const hq = this.hq;
    if (hq) return { x: hq.x, y: hq.y };
    const g = this.map.goals[0];
    return g ? { x: g.x + 0.5, y: g.y + 0.5 } : { x: this.map.grid.cols / 2, y: this.map.grid.rows / 2 };
  }

  /**
   * Fire the headquarters' strike at a point. Up to headquarters 7 the round
   * comes from the battery behind it (called by the signal fire); from 8 the
   * hidden gun fires from the headquarters itself.
   */
  volley(x: number, y: number): ActionResult {
    if (!this.abilityOpen('volley')) return { ok: false, reason: 'locked' };
    if (!this.canUse('volley')) return { ok: false, reason: 'notReady' };
    const hq1 = this.hqLevelNow() + 1;
    const kinds = volleyRounds(hq1);
    const hidden = hq1 >= HIDDEN_GUN_HQ;
    const home = this.homePoint();
    // The battery stands a few tiles behind the headquarters, away from the target.
    const dx = x - home.x;
    const dy = y - home.y;
    const d = Math.hypot(dx, dy) || 1;
    const back = hidden ? 0 : 3;
    const ox = home.x - (dx / d) * back;
    const oy = home.y - (dy / d) * back;
    const ref = this.abilityRef();
    // The hidden gun opens out of a whole headquarters (not one hit hard) first.
    const hq = this.hq;
    const clip = hidden && !!hq && hq.hp >= hq.maxHp / 2;
    const wait = clip ? VOLLEY.clipDelay : 0;
    kinds.forEach((kind, i) => {
      // A railgun bolt is all but instant; the rest arc over.
      const flight = kind === 'rail' ? 0.25 : VOLLEY.flight;
      this.volleys.push({ id: this.nextId++, kind, ox, oy, x, y, t: -wait - 0.3 * i, flight, damage: VOLLEY_ROUNDS[kind].damage * ref, drop: clip, cue: clip && i === 0 });
    });
    this.volleyIn = this.abilityCooldown('volley');
    this.events.push({ type: 'volley', kinds, ox, oy, hx: home.x, hy: home.y, x, y, hidden, clip });
    return { ok: true };
  }

  /** The strike's rounds fly and land; its Greek fire burns. */
  private stepVolleys(dt: number): void {
    const keep: Volley[] = [];
    for (const v of this.volleys) {
      const before = v.t;
      v.t += dt;
      if (v.cue && before < 0 && v.t >= 0) this.events.push({ type: 'volleyFire', kinds: this.volleys.filter((o) => o.x === v.x && o.y === v.y).map((o) => o.kind), x: v.x, y: v.y });
      if (v.t < v.flight) {
        keep.push(v);
        continue;
      }
      const r = VOLLEY_ROUNDS[v.kind];
      for (const e of this.enemies) {
        if (!e.alive || (e.air && !r.air)) continue;
        if (Math.hypot(e.x - v.x, e.y - v.y) > r.radius + ENEMIES[e.def].radius) continue;
        this.damageEnemy(e, v.damage, undefined, this.armorOf(e), r.pierce);
      }
      if (r.burn) this.fires.push({ x: v.x, y: v.y, radius: r.radius, dps: r.burn.dps * this.abilityRef(), left: r.burn.seconds });
      this.events.push({ type: 'volleyHit', kind: v.kind, ox: v.ox, oy: v.oy, x: v.x, y: v.y, radius: r.radius, drop: !!v.drop });
    }
    this.volleys = keep;
    for (const f of this.fires) {
      f.left -= dt;
      for (const e of this.enemies) {
        if (!e.alive || e.air || Math.hypot(e.x - f.x, e.y - f.y) > f.radius + ENEMIES[e.def].radius) continue;
        this.damageEnemy(e, f.dps * dt, undefined, this.armorOf(e), 0, false);
      }
    }
    this.fires = this.fires.filter((f) => f.left > 0);
  }

  /** Sound the second bugle: the muster's riders ride out to a point and hold the enemy there. */
  bugle(x: number, y: number): ActionResult {
    if (!this.abilityOpen('bugle')) return { ok: false, reason: 'locked' };
    if (!this.canUse('bugle')) return { ok: false, reason: 'notReady' };
    const n = bugleSquad(this.musterLevelNow() + 1);
    const m = this.building('muster');
    const from = m ? { x: m.x, y: m.y } : this.homePoint();
    const hp = BUGLE.hp * this.abilityRef();
    const dx = x - from.x;
    const dy = y - from.y;
    const d = Math.hypot(dx, dy) || 1;
    for (let i = 0; i < n; i++) {
      // A line across the way they ride.
      const side = (i - (n - 1) / 2) * 0.55;
      const tx = x - (dy / d) * side;
      const ty = y + (dx / d) * side;
      this.allies.push({ id: this.nextId++, x: from.x - (dy / d) * side * 0.3, y: from.y + (dx / d) * side * 0.3, tx, ty, hp, maxHp: hp, hold: BUGLE.hold, heading: Math.atan2(dy, dx) });
    }
    this.bugleIn = this.abilityCooldown('bugle');
    this.events.push({ type: 'bugle', x: from.x, y: from.y, riders: n });
    return { ok: true };
  }

  /**
   * The riders ride to their spot and hold the units they meet there or on
   * the way (bosses and flyers pass), cutting at the nearest. At the spot
   * with nobody near, they charge the closest unit within a few tiles. Their
   * time counts from the first meeting or from reaching the spot.
   */
  private stepAllies(dt: number): void {
    if (!this.allies.length) return;
    const ref = this.abilityRef();
    const near = (a: Ally, reach: number) =>
      this.enemies
        .filter((e) => e.alive && !e.air && !isBoss(e.def) && Math.hypot(e.x - a.x, e.y - a.y) <= reach + ENEMIES[e.def].radius)
        .sort((p, q) => Math.hypot(p.x - a.x, p.y - a.y) - Math.hypot(q.x - a.x, q.y - a.y));
    const ride = (a: Ally, tx: number, ty: number) => {
      const dx = tx - a.x;
      const dy = ty - a.y;
      const d = Math.hypot(dx, dy);
      if (d <= 0.05) return true;
      const m = Math.min(d, BUGLE.speed * dt);
      a.x += (dx / d) * m;
      a.y += (dy / d) * m;
      a.heading = Math.atan2(dy, dx);
      return m >= d;
    };
    for (const a of this.allies) {
      const held = near(a, BUGLE.reach).slice(0, BUGLE.holdMax);
      if (!held.length) {
        if (!a.engaged) {
          if (ride(a, a.tx, a.ty)) a.engaged = true;
        } else {
          a.hold -= dt;
          const prey = near(a, BUGLE.charge)[0];
          if (prey) ride(a, prey.x, prey.y);
        }
        continue;
      }
      a.engaged = true;
      a.hold -= dt;
      for (const e of held) {
        e.held = Math.max(e.held ?? 0, 2 * dt);
        a.hp -= BUGLE.hurt * ref * ENEMIES[e.def].leakDamage * dt;
      }
      const first = held[0]!;
      a.heading = Math.atan2(first.y - a.y, first.x - a.x);
      this.damageEnemy(first, BUGLE.dps * ref * dt, undefined, this.armorOf(first), 0, false);
    }
    this.allies = this.allies.filter((a) => a.hp > 0 && a.hold > 0);
  }

  // ---- simulation ----------------------------------------------------------

  /** Advance the world by one fixed step of `dt` seconds. */
  step(dt: number): void {
    if (this.phase === 'won' || this.phase === 'lost') return;
    this.time += dt;
    if (this.base) this.settleJobs();
    if (this.raidTime !== null) {
      this.raidTime += dt;
      const out = this.raidOut();
      if (this.wave === 0 && this.raidTime >= out) this.startWave();
      if (this.raidTime >= 2 * out + 0.5) this.raidTime = null;
    }
    for (const e of this.enemies) {
      e.px = e.x;
      e.py = e.y;
    }
    for (const p of this.projectiles) {
      p.px = p.x;
      p.py = p.y;
      p.pt = p.t;
    }
    this.volleyIn = Math.max(0, this.volleyIn - dt);
    this.bugleIn = Math.max(0, this.bugleIn - dt);
    if (this.phase === 'build' && this.breakLeft !== null) {
      this.breakLeft -= dt;
      if (this.breakLeft <= 0) {
        this.breakLeft = null;
        this.startWave();
      }
    }
    this.spawn(dt);
    this.shields = this.enemies.filter((e) => e.alive && e.def === 'shield');
    this.banners = this.enemies.filter((e) => e.alive && e.def === 'banner');
    this.smokes = this.enemies.filter((e) => e.alive && e.def === 'smokecart');
    this.moveEnemies(dt);
    this.stepAbilities(dt);
    this.stepAllies(dt);
    if (this.base) this.assaultInBase(dt);
    else if (this.mode === 'siege') this.assault(dt);
    this.stepTraps(dt);
    this.stepCommander(dt);
    this.fireTowers(dt);
    this.moveProjectiles(dt);
    this.stepVolleys(dt);
    this.enemies = this.enemies.filter((e) => e.alive);
    if (this.dropped.length) {
      this.enemies.push(...this.dropped);
      this.dropped = [];
    }
    this.checkWaveEnd();
  }

  private markFootprint(t: Tower, value: number): void {
    for (let y = t.cy; y < t.cy + t.size; y++) {
      for (let x = t.cx; x < t.cx + t.size; x++) this.occupied[this.map.grid.index(x, y)] = value;
    }
  }

  /**
   * Ground the walkers may use: the road in path mode; open, unbuilt ground in
   * arc mode. In siege mode the field of the units that never break through.
   */
  private makeFlow(occupied: Int32Array): FlowField {
    const { grid } = this.map;
    if (this.map.mode === 'path') return new FlowField(grid, this.map.goals, (x, y) => grid.get(x, y) === 'path');
    if (this.map.mode === 'siege') return this.field(NO_BREAK);
    return new FlowField(grid, this.map.goals, (x, y) => grid.get(x, y) !== 'blocked' && !occupied[grid.index(x, y)]);
  }

  /**
   * Siege mode: the way to the goal for a unit that would rather walk `detour`
   * tiles round to a gap than break through a wall. Walls are walkable at that
   * cost, so with no gap near it heads into the wall and breaks it.
   */
  private field(detour: number): FlowField {
    let f = this.fields.get(`${detour}`);
    if (!f) {
      const { grid } = this.map;
      const wall = (x: number, y: number) => this.occupied[grid.index(x, y)] !== 0 || this.fenceGrid[grid.index(x, y)] !== 0;
      f = new FlowField(grid, this.map.goals, (x, y) => grid.get(x, y) !== 'blocked', (x, y) => (wall(x, y) ? 1 + detour : 1));
      this.fields.set(`${detour}`, f);
    }
    return f;
  }

  /** Base mode: the way to one building, gun or fence for a unit with this detour (see `field`). */
  private fieldTo(s: Structure, detour: number): FlowField {
    const key = `${s.id}:${detour}`;
    let f = this.fields.get(key);
    if (!f) {
      const { grid } = this.map;
      const size = isFence(s) ? 1 : s.size;
      const goals: Cell[] = [];
      for (let y = s.cy; y < s.cy + size; y++) for (let x = s.cx; x < s.cx + size; x++) goals.push({ x, y });
      const wall = (x: number, y: number) => this.occupied[grid.index(x, y)] !== 0 || this.fenceGrid[grid.index(x, y)] !== 0;
      f = new FlowField(grid, goals, (x, y) => grid.get(x, y) !== 'blocked', (x, y) => (wall(x, y) ? 1 + detour : 1));
      this.fields.set(key, f);
    }
    return f;
  }

  /** The field a unit walks by: its own detour in siege mode, the shared one elsewhere. */
  private fieldOf(def: EnemyId): FlowField {
    if (this.mode !== 'siege') return this.flow;
    const d = ENEMIES[def];
    return this.field('assault' in d && 'detour' in d ? d.detour : NO_BREAK);
  }

  /** Siege mode: whether a fence or gun stands on the cell. */
  private isWall(x: number, y: number): boolean {
    const i = this.map.grid.index(x, y);
    return this.occupied[i] !== 0 || this.fenceGrid[i] !== 0;
  }

  /** Siege mode: the gun or fence on a cell, by index. */
  private structureAt(i: number): Structure | undefined {
    const tid = this.occupied[i];
    if (tid) return this.structs.get(tid);
    const fid = this.fenceGrid[i];
    return fid ? this.fenceById(fid) : undefined;
  }

  /** A walker stands on the square, or is about to step into it. */
  private walkerOn(cx: number, cy: number, size: number): boolean {
    const onIt = (x: number, y: number) => x >= cx && x < cx + size && y >= cy && y < cy + size;
    // The target may be some cells off (walkers aim down a straight line): check the cell just ahead.
    const ahead = (e: Enemy) => {
      const dx = e.target.x + 0.5 - e.x;
      const dy = e.target.y + 0.5 - e.y;
      const d = Math.hypot(dx, dy);
      return d <= 1 ? onIt(e.target.x, e.target.y) : onIt(Math.floor(e.x + dx / d), Math.floor(e.y + dy / d));
    };
    return this.enemies.some((e) => !e.air && (onIt(Math.floor(e.x), Math.floor(e.y)) || ahead(e)));
  }

  /** Arc mode: after the guns changed, walk around them; a walker whose next cell is now built on steps back to its own. */
  private rebuildFlow(): void {
    if (this.mode === 'siege') {
      this.fields.clear();
      this.flow = this.makeFlow(this.occupied);
    } else if (this.mode === 'arc') {
      this.flow = this.makeFlow(this.occupied);
    } else return;
    // Walkers aim for a cell some way off in a straight line; something new may stand on that line now.
    for (const e of this.enemies) {
      if (e.air) continue;
      const here = { x: Math.floor(e.x), y: Math.floor(e.y) };
      if (!this.fieldOf(e.def).clearLine(e.x, e.y, e.target.x + 0.5, e.target.y + 0.5)) e.target = here;
    }
  }

  /**
   * Arc mode: a gun may not stand on a walker, nor shut the goal off from any
   * edge enemies can come from or from any walker already on the field.
   */
  private blockError(cx: number, cy: number, size: number): 'occupied' | 'blocks' | null {
    if (this.walkerOn(cx, cy, size)) return 'occupied';
    const trial = this.occupied.slice();
    for (let y = cy; y < cy + size; y++) for (let x = cx; x < cx + size; x++) trial[this.map.grid.index(x, y)] = -1;
    const flow = this.makeFlow(trial);
    const cut = (c: Cell) => flow.distanceAt(c.x, c.y) < 0;
    if ((this.map.arcSpawns ?? []).some(cut)) return 'blocks';
    if (this.enemies.some((e) => !e.air && cut({ x: Math.floor(e.x), y: Math.floor(e.y) }))) return 'blocks';
    return null;
  }

  /** A new gun starts pointing at the nearest stretch of road (in arc mode: out towards the arc). */
  private initialAim(x: number, y: number): number {
    if (this.openField) {
      const g = this.map.goals[0]!;
      return Math.atan2(y - g.y - 1, x - g.x - 1);
    }
    const { grid } = this.map;
    let best = Infinity;
    let aim = -Math.PI / 2;
    for (let cy = 0; cy < grid.rows; cy++) {
      for (let cx = 0; cx < grid.cols; cx++) {
        if (grid.get(cx, cy) !== 'path') continue;
        const d = Math.hypot(cx + 0.5 - x, cy + 0.5 - y);
        if (d < best) {
          best = d;
          aim = Math.atan2(cy + 0.5 - y, cx + 0.5 - x);
        }
      }
    }
    return aim;
  }

  private spawn(dt: number): void {
    if (this.retake && this.phase === 'wave' && this.army.length) {
      // The occupiers come out of the headquarters one after another.
      this.armyTimer -= dt;
      const hq = this.hq!;
      while (this.army.length && this.armyTimer <= 0) {
        const o = this.army.shift()!;
        const n = this.spawned++;
        const cx = hq.cx + (n % 2);
        const cy = hq.cy + (Math.floor(n / 2) % 2);
        const e = this.makeEnemy(o.def, o.maxHp, o.reward, cx + 0.5, cy + 0.5, { x: cx, y: cy });
        e.hp = Math.min(o.hp, o.maxHp);
        this.enemies.push(e);
        this.armyTimer += ARMY_INTERVAL;
      }
    }
    const w = this.currentWave;
    if (!w) return;
    w.groups.forEach((g, i) => {
      const st = this.spawnState[i]!;
      if (st.left <= 0) return;
      st.timer -= dt;
      while (st.left > 0 && st.timer <= 0) {
        const s = this.spawnCell();
        // The player's base: a stronger headquarters draws stronger attackers, who pay more.
        const threat = this.base ? hqThreat(this.hq?.level ?? 0) : 1;
        const hp = this.mode === 'path' ? g.hp : Math.round(g.hp * this.hpFactor());
        // Kill gold stays whole: the fractions carry over to the next unit.
        this.rewardCarry += g.reward * threat;
        const reward = Math.floor(this.rewardCarry + 1e-9);
        this.rewardCarry -= reward;
        this.enemies.push(this.makeEnemy(g.enemy, hp, reward, s.x + 0.5, s.y + 0.5, { x: s.x, y: s.y }));
        st.left--;
        st.timer += g.interval;
      }
    });
  }

  /** Where the next enemy enters: the road's start, or (arc mode) a cell of the current arc, spread evenly over it. */
  private spawnCell(): Cell {
    const n = this.spawned++;
    if (!this.openField) return this.map.spawns[n % this.map.spawns.length]!;
    const cells = this.activeSpawns();
    return cells[Math.floor(hash01(n * 2654435761 + this.wave) * cells.length)] ?? this.map.arcSpawns![0]!;
  }

  private makeEnemy(def: EnemyId, hp: number, reward: number, x: number, y: number, target: Cell): Enemy {
    const id = this.nextId++;
    const air = 'air' in ENEMIES[def] && ENEMIES[def].air === true;
    const e: Enemy = {
      id,
      def,
      hp,
      maxHp: hp,
      reward,
      x,
      y,
      px: x,
      py: y,
      heading: 0,
      target,
      remaining: 0,
      alive: true,
      air,
      // Spread the surges of swerving riders so they do not move in step.
      phase: (id * 2.399963) % TWO_PI,
      wall: -1,
      attackCooldown: 0,
      stun: 0,
      stunGuard: 0,
      hooked: 0,
    };
    if (air) {
      // Flyers ignore the road and head straight for the goal.
      e.target = this.map.goals[0] ?? target;
      e.heading = Math.atan2(e.target.y + 0.5 - y, e.target.x + 0.5 - x);
      e.remaining = Math.hypot(e.target.x + 0.5 - x, e.target.y + 0.5 - y);
    } else {
      const next = this.fieldOf(def).next(target.x, target.y);
      e.heading = next ? Math.atan2(next.y - target.y, next.x - target.x) : 0;
      e.remaining = (this.ground ?? this.flow).distanceAt(target.x, target.y) + Math.hypot(target.x + 0.5 - x, target.y + 0.5 - y);
    }
    return e;
  }

  /** Speed right now: weaving riders ease off a little in bends. */
  speedOf(e: Enemy): number {
    let v = this.ownSpeed(e);
    if (v <= 0 || e.air) return v;
    // Close behind a shield-bearer: it never passes it (a turtle).
    if (e.def !== 'shield') {
      for (const sh of this.shields) {
        if (!sh.alive || sh.remaining >= e.remaining || e.remaining - sh.remaining > SHIELD.reach) continue;
        if (Math.hypot(sh.x - e.x, sh.y - e.y) > SHIELD.reach + ENEMIES.shield.radius) continue;
        v = Math.min(v, this.ownSpeed(sh));
      }
    }
    // Near a banner-bearer: faster (once, however many).
    if (e.def !== 'banner') {
      for (const b of this.banners) {
        const r = edef(b.def).rally!;
        if (b.alive && Math.hypot(b.x - e.x, b.y - e.y) <= r.reach) {
          v *= 1 + r.speed;
          break;
        }
      }
    }
    // A repair wagon never drives faster than the machine ahead of it.
    if (edef(e.def).heal) {
      for (const m of this.enemies) {
        if (m === e || !m.alive || m.air || !('machine' in ENEMIES[m.def]) || m.remaining >= e.remaining || e.remaining - m.remaining > WAGON_FOLLOW) continue;
        if (Math.hypot(m.x - e.x, m.y - e.y) > WAGON_FOLLOW + ENEMIES[m.def].radius) continue;
        v = Math.min(v, this.ownSpeed(m));
      }
    }
    return v;
  }

  /** Walk a ground unit along a field; a weaving rider swings across its way as it goes. */
  private stepWalker(e: Enemy, dt: number, field: FlowField): boolean {
    const d = ENEMIES[e.def];
    const weave = 'weave' in d ? d.weave : 0;
    if (!weave) return this.walk(e, this.speedOf(e) * dt, field);
    e.x -= e.wx ?? 0;
    e.y -= e.wy ?? 0;
    const ok = this.walk(e, this.speedOf(e) * dt, field);
    const from = e.dir ?? e.heading;
    const dir = from + angleDelta(from, e.heading) * Math.min(1, dt / WEAVE_SMOOTH);
    const rate = dt > 0 ? Math.abs(angleDelta(from, dir)) / dt : 0;
    e.corner = Math.max(Math.min(1, Math.max(0, rate - CORNER_RATE) / CORNER_RATE), (e.corner ?? 0) - dt * 2);
    e.dir = dir;
    const swing = weave * Math.sin(this.time * WEAVE_RATE + e.phase);
    e.wx = -Math.sin(dir) * swing;
    e.wy = Math.cos(dir) * swing;
    e.x += e.wx;
    e.y += e.wy;
    return ok;
  }

  /** Move a flyer straight towards its goal; false once it arrives. */
  private fly(e: Enemy, budget: number): boolean {
    const tx = e.target.x + 0.5;
    const ty = e.target.y + 0.5;
    const d = Math.hypot(tx - e.x, ty - e.y);
    if (d <= budget) return false;
    e.x += ((tx - e.x) / d) * budget;
    e.y += ((ty - e.y) / d) * budget;
    e.remaining = d - budget;
    return true;
  }

  /**
   * Walk a point along a flow field for `budget` cells of distance.
   * Returns false when it runs off the end of the road (reached the goal).
   * In siege mode it stops at the middle of its cell when the next one is a
   * fence or gun, and `wall` says which.
   */
  private walk(pos: { x: number; y: number; target: Cell; heading?: number; wall?: number }, budget: number, flow = this.flow): boolean {
    if (pos.wall !== undefined) pos.wall = -1;
    while (budget > 0) {
      const tx = pos.target.x + 0.5;
      const ty = pos.target.y + 0.5;
      const dx = tx - pos.x;
      const dy = ty - pos.y;
      const d = Math.hypot(dx, dy);
      if (d > ARRIVE_EPS) {
        const m = Math.min(d, budget);
        pos.x += (dx / d) * m;
        pos.y += (dy / d) * m;
        if (pos.heading !== undefined) pos.heading = Math.atan2(dy, dx);
        budget -= m;
        if (m < d) break;
      }
      const next = flow.next(pos.target.x, pos.target.y);
      if (!next) return false;
      if (this.mode === 'siege' && this.isWall(next.x, next.y)) {
        if (pos.wall !== undefined) pos.wall = this.map.grid.index(next.x, next.y);
        break;
      }
      // Open field: aim for the farthest cell down the field in a straight line, not the next cell.
      pos.target = this.openField && flow.plain(next.x, next.y) ? flow.ahead(next, pos.x, pos.y) : next;
    }
    return true;
  }

  private moveEnemies(dt: number): void {
    for (const e of this.enemies) {
      if (!e.alive) continue;
      e.stunGuard = Math.max(0, e.stunGuard - dt);
      e.hooked = Math.max(0, e.hooked - dt);
      if (e.held) e.held = Math.max(0, e.held - dt);
      if (e.tarred) e.tarred = Math.max(0, e.tarred - dt);
      if (e.stun > 0) {
        // Stunned: it stands where it is.
        e.stun = Math.max(0, e.stun - dt);
        continue;
      }
      if (this.base) {
        this.moveInBase(e, dt);
        continue;
      }
      if (e.air) {
        if (!this.fly(e, this.speedOf(e) * dt)) this.leak(e);
        continue;
      }
      if (!this.stepWalker(e, dt, this.fieldOf(e.def))) {
        this.leak(e);
        continue;
      }
      const tdist = Math.hypot(e.target.x + 0.5 - e.x, e.target.y + 0.5 - e.y);
      e.remaining = (this.ground ?? this.flow).distanceAt(e.target.x, e.target.y) + tdist;
    }
  }

  /** Base mode: the building, gun or fence a unit is going for, picked again once it is gone. */
  private goalOf(e: Enemy): Structure | undefined {
    let s = e.goal ? this.structs.get(e.goal) : undefined;
    if (!s || s.hp <= 0) {
      s = this.pickGoal(e);
      e.goal = s?.id ?? 0;
    }
    return s;
  }

  /** Base mode: a unit's role; one whose charges are spent fights on as an infantryman. */
  private roleOf(e: Enemy): BaseRole {
    const r = BASE_ROLES[e.def];
    return r.charges && (e.blows ?? 0) >= r.charges ? BASE_ROLES.infantry : r;
  }

  /** Base mode: what a unit goes for (see BASE_ROLES): the nearest of its kind, else the nearest building or gun. */
  private pickGoal(e: Enemy): Structure | undefined {
    const standingTowers = this.towers.filter((t) => !isWreck(t));
    const standingBuildings = this.buildings.filter((b) => b.hp > 0);
    let pool: Structure[];
    switch (this.roleOf(e).goal) {
      case 'nearest':
        pool = [...standingBuildings, ...standingTowers, ...this.fences];
        break;
      case 'treasury':
      case 'hq':
        pool = standingBuildings.filter((b) => b.kind === this.roleOf(e).goal);
        break;
      case 'gun':
        pool = standingTowers;
        break;
      case 'fence':
        pool = this.fences;
        break;
    }
    if (!pool.length) pool = [...standingBuildings, ...standingTowers];
    let best: Structure | undefined;
    let bestD = Infinity;
    for (const s of pool) {
      const d = Math.hypot(s.x - e.x, s.y - e.y);
      if (d < bestD) {
        bestD = d;
        best = s;
      }
    }
    return best;
  }

  /** Base mode: walk (or fly) towards the goal; ground units stop at the first wall in the way. */
  private moveInBase(e: Enemy, dt: number): void {
    const goal = this.goalOf(e);
    const role = this.roleOf(e);
    const hq = this.hq!;
    if (e.air) {
      if (!goal) return;
      // Hover over the goal, close enough to bomb it.
      const stop = Math.max(0, role.assault.range * 0.6);
      const dx = goal.x - e.x;
      const dy = goal.y - e.y;
      const d = Math.hypot(dx, dy);
      e.target = { x: Math.floor(goal.x), y: Math.floor(goal.y) };
      if (d > stop) {
        const m = Math.min(d - stop, this.speedOf(e) * dt);
        e.x += (dx / d) * m;
        e.y += (dy / d) * m;
        e.heading = Math.atan2(dy, dx);
      } else if (edef(e.def).lands) {
        // A glider lands by its goal and lets its soldier out (no bounty: it was not shot down).
        this.land(e, edef(e.def).lands as EnemyId);
        return;
      }
      e.remaining = Math.hypot(hq.x - e.x, hq.y - e.y);
      return;
    }
    const field = goal ? this.fieldTo(goal, role.detour) : this.field(role.detour);
    // At the goal (or with nothing left to go for) it holds where it is.
    this.stepWalker(e, dt, field);
    const tdist = Math.hypot(e.target.x + 0.5 - e.x, e.target.y + 0.5 - e.y);
    e.remaining = Math.max(0, (this.ground ?? this.flow).distanceAt(e.target.x, e.target.y)) + tdist;
  }

  /**
   * Where an enemy will be after `seconds` at its nominal speed. Guns lead their
   * targets with this, so units that surge and brake make them miss.
   */
  predict(e: Enemy, seconds: number): { x: number; y: number } {
    const budget = ENEMIES[e.def].speed * seconds;
    if (e.air) {
      const tx = e.target.x + 0.5;
      const ty = e.target.y + 0.5;
      const d = Math.hypot(tx - e.x, ty - e.y);
      const k = d > 0 ? Math.min(1, budget / d) : 0;
      return { x: e.x + (tx - e.x) * k, y: e.y + (ty - e.y) * k };
    }
    const p = { x: e.x, y: e.y, target: e.target };
    this.walk(p, budget, this.fieldOf(e.def));
    return p;
  }

  /**
   * Siege mode: every unit with an assault strikes the wall it stands at, or
   * else a gun within its reach; one that only passes by leans on the wall it
   * is stuck at.
   */
  private assault(dt: number): void {
    for (const e of this.enemies) {
      if (!e.alive || e.air || e.stun > 0) continue;
      const d = ENEMIES[e.def];
      // Blows grow with the unit: the square root of how much its wave raised its health.
      const power = Math.sqrt(e.maxHp / d.baseHp);
      const wall = e.wall >= 0 ? this.structureAt(e.wall) : undefined;
      if (!('assault' in d)) {
        if (wall) this.hitStructure(wall, PUSH_DPS * power * dt);
        continue;
      }
      e.attackCooldown = Math.max(0, e.attackCooldown - dt);
      if (e.attackCooldown > 0) continue;
      const a: Assault = d.assault;
      const reach = a.kind === 'ram' ? a.range + d.radius : a.range;
      let target: Structure | undefined = wall;
      if (!target) {
        let best = Infinity;
        for (const t of this.targetsInBase()) {
          const dist = Math.hypot(Math.max(t.cx - e.x, 0, e.x - t.cx - t.size), Math.max(t.cy - e.y, 0, e.y - t.cy - t.size));
          if (dist <= reach && dist < best) {
            best = dist;
            target = t;
          }
        }
      }
      if (!target) continue;
      e.attackCooldown = a.interval;
      this.events.push({ type: 'strike', kind: a.kind, enemyId: e.id, x1: e.x, y1: e.y, x2: target.x, y2: target.y });
      this.hitStructure(target, a.damage * power);
    }
  }

  /** What attackers may shoot at when nearby (the one-off siege levels): the guns. */
  private targetsInBase(): Tower[] {
    return this.towers;
  }

  /** Tiles from a point to the nearest edge of a part. */
  private edgeDistance(s: Structure, x: number, y: number): number {
    const size = isFence(s) ? 1 : s.size;
    return Math.hypot(Math.max(s.cx - x, 0, x - s.cx - size), Math.max(s.cy - y, 0, y - s.cy - size));
  }

  /**
   * Base mode: every unit strikes the wall it is stuck at, else its goal once
   * in reach; riflemen and guns also fire at any building or gun they pass.
   * Airships bomb what they hover over; sappers blow their charge (and
   * themselves) at the first fence or their goal.
   */
  private assaultInBase(dt: number): void {
    for (const e of this.enemies) {
      // A stunned unit strikes nothing.
      if (!e.alive || e.stun > 0) continue;
      const d = ENEMIES[e.def];
      const role = this.roleOf(e);
      const a = role.assault;
      e.attackCooldown = Math.max(0, e.attackCooldown - dt);
      if (e.attackCooldown > 0) continue;
      const power = Math.sqrt(e.maxHp / d.baseHp);
      const goal = e.goal ? this.structs.get(e.goal) : undefined;
      const wall = !e.air && e.wall >= 0 ? this.structureAt(e.wall) : undefined;
      const reach = a.kind === 'ram' ? a.range + d.radius : a.kind === 'bomb' ? a.range + 0.5 : a.range;
      const inReach = (s: Structure | undefined) => !!s && s.hp > 0 && this.edgeDistance(s, e.x, e.y) <= reach;
      let target: Structure | undefined = wall ?? (inReach(goal) ? goal : undefined);
      if (!target && a.kind === 'shoot') {
        let best = Infinity;
        for (const s of [...this.buildings, ...this.towers]) {
          if (s.hp <= 0) continue;
          const dist = this.edgeDistance(s, e.x, e.y);
          if (dist <= reach && dist < best) {
            best = dist;
            target = s;
          }
        }
      }
      if (!target) continue;
      if (a.kind === 'blast') {
        this.blast(e, a.damage * power, role.splash ?? 1);
        continue;
      }
      e.attackCooldown = a.interval;
      this.events.push({ type: 'strike', kind: a.kind, enemyId: e.id, x1: e.x, y1: e.y, x2: target.x, y2: target.y });
      this.hitStructure(target, a.damage * power);
      if (role.charges) {
        e.blows = (e.blows ?? 0) + 1;
        // Its last charge laid: on as a soldier, after whatever is nearest.
        if (e.blows >= role.charges) e.goal = 0;
      }
    }
  }

  /** Base mode: sappers blow up their charge: everything within `radius` is hit, and the truck is gone. */
  private blast(e: Enemy, damage: number, radius: number): void {
    e.alive = false;
    this.events.push({ type: 'blast', x: e.x, y: e.y, radius });
    const hit = this.parts().filter((s) => s.hp > 0 && this.edgeDistance(s, e.x, e.y) <= radius);
    for (const s of hit) this.hitStructure(s, damage);
  }

  private hitStructure(s: Structure, damage: number): void {
    if (this.phase === 'lost' || this.phase === 'won' || s.hp <= 0) return;
    s.hp -= damage;
    if (s.hp > 0) return;
    if (isBuilding(s)) {
      // The building lies in ruins until it is rebuilt; walkers cross the rubble.
      s.hp = 0;
      this.markCells(s.cx, s.cy, s.size, this.occupied, 0);
      this.markCells(s.cx, s.cy, s.size, this.rubble, s.id);
      this.ruined.add(s.kind);
      this.lostValue += this.worth(s);
      this.events.push({ type: 'wrecked', fence: false, building: s.kind, x: s.x, y: s.y, size: s.size });
      this.rebuildFlow();
      if (s.kind === 'hq') this.hqFell = true;
      this.checkLoss();
      return;
    }
    if (isFence(s)) {
      this.removeFence(s);
      this.events.push({ type: 'wrecked', fence: true, x: s.x, y: s.y, size: 1 });
      return;
    }
    if (!this.towerById(s.id)) return;
    this.markFootprint(s, 0);
    this.events.push({ type: 'wrecked', fence: false, x: s.x, y: s.y, size: s.size });
    if (this.base) {
      // In the base the wreck stays, to be rebuilt.
      s.hp = 0;
      delete s.job;
      s.targetId = 0;
      s.firing = false;
      this.markCells(s.cx, s.cy, s.size, this.rubble, s.id);
      this.lostValue += this.worth(s);
      this.rebuildFlow();
      this.checkLoss();
      return;
    }
    this.towers = this.towers.filter((o) => o !== s);
    this.structs.delete(s.id);
    this.rebuildFlow();
  }

  /**
   * Base mode: the battle is lost when the headquarters falls or half the
   * base's value lies destroyed; retaking the headquarters, also once no gun
   * stands.
   */
  private checkLoss(): void {
    if (this.phase === 'lost' || this.phase === 'won') return;
    const noGuns = this.retake && !this.towers.some((t) => !isWreck(t));
    if (this.hqFell || noGuns || this.lostShare() >= BASE_RULES.lossShare) {
      this.phase = 'lost';
      this.raidTime = null;
      this.events.push({ type: 'lost' });
    }
  }

  private removeFence(f: Fence): void {
    if (!this.fenceById(f.id)) return;
    this.fenceGrid[this.map.grid.index(f.cx, f.cy)] = 0;
    this.fences = this.fences.filter((o) => o !== f);
    this.structs.delete(f.id);
    this.rebuildFlow();
  }

  private leak(e: Enemy): void {
    e.alive = false;
    this.lives = Math.max(0, this.lives - ENEMIES[e.def].leakDamage);
    this.events.push({ type: 'leak', enemyId: e.id, def: e.def });
    if (this.lives <= 0) {
      this.phase = 'lost';
      this.events.push({ type: 'lost' });
    }
  }

  private fireTowers(dt: number): void {
    this.forecast = null;
    this.dartReach.clear();
    const darts: Tower[] = [];
    for (const t of this.towers) {
      t.cooldown = Math.max(0, t.cooldown - dt * this.rateNear(t));
      t.firing = false;
      // A gun still being built (or rebuilt from a wreck) does not fire.
      if (t.job?.kind === 'build' || isWreck(t)) continue;
      const def: TowerDef = this.towerDef(t);
      const lvl = this.levelOf(t);
      // Darts go last, once every other gun has fired this tick (their forecast counts those rounds).
      if (def.projectile === 'darts') {
        darts.push(t);
        continue;
      }
      const target = this.pickTarget(t);
      if (!target) {
        t.targetId = 0;
        t.heat = 0;
        continue;
      }
      if (target.id !== t.targetId) {
        t.targetId = target.id;
        t.heat = 0;
        t.lockRemaining = target.remaining;
      }

      // Aim point: the target itself, or for a lobbed shell the place it will have reached.
      let ax = target.x;
      let ay = target.y;
      if (def.projectile === 'shell') {
        for (let i = 0; i < 2; i++) {
          const p = this.predict(target, Math.hypot(ax - t.x, ay - t.y) / lvl.projectileSpeed);
          ax = p.x;
          ay = p.y;
        }
      }

      const want = Math.atan2(ay - t.y, ax - t.x);
      const off = angleDelta(t.aim, want);
      const turn = def.turnRate * dt;
      t.aim = Math.abs(off) <= turn ? want : t.aim + Math.sign(off) * turn;
      const aimed = Math.abs(angleDelta(t.aim, want)) <= AIM_TOLERANCE;

      if (def.projectile === 'beam') {
        if (aimed) this.burn(t, def, lvl, target, dt);
        continue;
      }
      if (def.projectile === 'lens') {
        if (t.retargetIn <= 0) t.retargetIn = this.retargetSeconds(t.def);
        if (t.dropped && t.dropped.length > 40) t.dropped = t.dropped.filter((id) => this.enemies.some((e) => e.id === id && e.alive));
        if (aimed) this.lens(t, def, lvl, target, dt);
        continue;
      }
      if (t.cooldown > 0 || !aimed) continue;
      t.cooldown += lvl.fireInterval;

      if (def.projectile === 'rail') {
        this.fireRail(t, def, lvl);
        continue;
      }
      if (def.projectile === 'flash') {
        this.flash(t, def, lvl);
        continue;
      }
      const mod = this.branchOf(t);
      this.shoot(t, def, lvl, mod, target, ax, ay);
      // A branch with more rounds a volley: each of the others at its own target, the next ones by the gun's priority.
      if (mod?.shots && mod.shots > 1) {
        const others = this.candidates(t).filter((e) => e !== target).sort((a, b) => a.remaining - b.remaining);
        for (let i = 0; i < mod.shots - 1; i++) {
          const e = others[i];
          if (!e) break;
          let ex = e.x;
          let ey = e.y;
          if (def.projectile === 'shell') ({ x: ex, y: ey } = this.predict(e, Math.hypot(ex - t.x, ey - t.y) / lvl.projectileSpeed));
          this.shoot(t, def, lvl, mod, e, ex, ey);
        }
      }
    }
    for (const t of darts) this.fireDarts(t, this.towerDef(t), this.levelOf(t), dt);
  }

  /** One round from a gun at a target (aim point ax, ay), with its branch's effects. */
  private shoot(t: Tower, def: TowerDef, lvl: TowerLevel, mod: BranchMod | null, target: Enemy, ax: number, ay: number): void {
    // A harpoon's hit is a share of its target's full health (bosses take half).
    let damage = lvl.pct !== undefined ? lvl.pct * target.maxHp * this.pctFactor(target) : lvl.damage;
    if (mod?.airDamage && target.air) damage *= mod.airDamage;
    const kind = def.projectile === 'rocket' || def.projectile === 'disc' ? def.projectile : def.projectile === 'shell' ? 'shell' : 'direct';
    const p = this.launch(t, kind, kind === 'shell' ? 0 : target.id, damage, def, lvl, ax, ay);
    if (kind === 'disc') {
      p.bounces = (lvl.bounces ?? 0) + (this.upgrades?.gun[t.def].bounces ?? 0);
      p.hit = [];
    }
    if (lvl.pct !== undefined && (this.upgrades?.gun[t.def].spool ?? 0) > 0) p.hook = true;
    if (mod?.hold) p.hold = mod.hold;
    if (mod?.hitStun) p.hitStun = mod.hitStun;
    if (mod?.fragments && kind === 'shell') p.fragments = mod.fragments;
  }

  /** A branch's effect on a unit a round struck: held in place, or stunned. */
  private onHit(p: Projectile, e: Enemy): void {
    if (!e.alive || e.air) return;
    if (p.hold) e.held = Math.max(e.held ?? 0, p.hold);
    if (p.hitStun) this.stunFor(e, p.hitStun);
  }

  /** Stun a unit for `secs` (bosses half); a stunned one cannot be stunned again until a moment after it wakes. */
  private stunFor(e: Enemy, secs: number): void {
    if (e.stunGuard > 0) return;
    if (isBoss(e.def)) secs *= 0.5;
    e.stunGuard = secs + (isBoss(e.def) ? BOSS_STUN_GUARD : STUN_GUARD);
    e.stun = Math.max(e.stun, secs);
  }

  /** Put a round in flight from a gun. */
  private launch(t: Tower, kind: Projectile['kind'], targetId: number, damage: number, def: TowerDef, lvl: TowerLevel, tx: number, ty: number): Projectile {
    const id = this.nextId++;
    const p: Projectile = {
      id,
      towerId: t.id,
      kind,
      targetId,
      damage,
      pierce: def.pierce,
      passThrough: def.passThrough ?? 0,
      speed: lvl.projectileSpeed,
      splash: lvl.splash ?? 0,
      ox: t.x,
      oy: t.y,
      tx,
      ty,
      x: t.x,
      y: t.y,
      px: t.x,
      py: t.y,
      t: 0,
      pt: 0,
    };
    this.projectiles.push(p);
    this.events.push({ type: 'shot', towerId: t.id, projectileId: id });
    return p;
  }

  /** Bosses take half of any share-of-health hit (lens, harpoon). */
  private pctFactor(e: Enemy): number {
    return isBoss(e.def) ? BOSS_PCT : 1;
  }

  /**
   * What will happen to each enemy over the next few seconds, for the bees:
   * rounds in flight, flame and lens burning it, and the next shots of guns
   * locked on it. Built once a tick, only when a bee asks (see buildForecast).
   */
  private forecast: Map<number, Forecast> | null = null;

  private forecastOf(e: Enemy): Forecast | undefined {
    return (this.forecast ??= this.buildForecast()).get(e.id);
  }

  private buildForecast(): Map<number, Forecast> {
    const m = new Map<number, Forecast>();
    this.forecast = m;
    for (const p of this.projectiles) this.addForecast(p);
    for (const t of this.towers) {
      if (!t.targetId || t.job?.kind === 'build' || isWreck(t)) continue;
      const def: TowerDef = this.towerDef(t);
      const kind = def.projectile;
      if (kind === 'darts' || kind === 'flash') continue;
      const e = this.enemies.find((o) => o.id === t.targetId && o.alive);
      if (!e) continue;
      const lvl = this.levelOf(t);
      const f = fcFor(m, e.id);
      if (kind === 'beam') {
        if (t.heat <= 0) continue;
        const full = lvl.damage;
        const from = (def.rampFrom ?? full) * (full / def.levels[0]!.damage);
        const dps = from + (full - from) * (def.rampTime ? Math.min(1, t.heat / def.rampTime) : 1);
        f.dps += afterArmor(dps / BEAM_HITS_PER_SECOND, this.armorOf(e), def.pierce) * BEAM_HITS_PER_SECOND;
      } else if (kind === 'lens') {
        f.lensK += (lvl.pct ?? 0) * this.pctFactor(e);
        f.lensAt = Math.max(f.lensAt, (def.focus ?? 0) - t.heat);
      } else {
        const raw = lvl.pct !== undefined ? lvl.pct * e.maxHp * this.pctFactor(e) : lvl.damage;
        const travel = kind === 'rail' ? 0 : Math.hypot(e.x - t.x, e.y - t.y) / lvl.projectileSpeed;
        f.shots.push(t.cooldown + travel, lvl.fireInterval, afterArmor(raw, this.armorOf(e), def.pierce));
      }
    }
    return m;
  }

  /** Seconds until a round in flight strikes, by where it is now. */
  private etaOf(p: Projectile, x: number, y: number): number {
    return (p.kind === 'dart' ? Math.max(0, p.loop ?? 0) : 0) + Math.hypot(x - p.x, y - p.y) / p.speed;
  }

  /** Count a round in flight in the forecast (shells: every enemy in the blast). */
  private addForecast(p: Projectile): void {
    const m = this.forecast;
    if (!m) return;
    if (p.kind === 'shell') {
      const eta = this.etaOf(p, p.tx, p.ty);
      for (const e of this.enemies) {
        if (!e.alive || e.air || Math.hypot(e.x - p.tx, e.y - p.ty) > p.splash + ENEMIES[e.def].radius) continue;
        fcFor(m, e.id).arr.push(eta, afterArmor(p.damage, this.armorOf(e), p.pierce), p.id);
      }
      return;
    }
    const e = this.enemies.find((o) => o.id === p.targetId && o.alive);
    if (e) fcFor(m, e.id).arr.push(this.etaOf(p, e.x, e.y), afterArmor(p.damage, this.armorOf(e), p.pierce), p.id);
  }

  /** A dart turned to another enemy: move it in the forecast. */
  private moveForecast(p: Projectile, from: number): void {
    const f = this.forecast?.get(from);
    if (f) {
      for (let i = 0; i < f.arr.length; i += 3) {
        if (f.arr[i + 2] === p.id) {
          f.arr.splice(i, 3);
          break;
        }
      }
    }
    this.addForecast(p);
  }

  /**
   * Health an enemy is expected to have `T` seconds from now, by the forecast,
   * leaving out the round `skip` (a bee asking about its own target). Rounds
   * in flight count only if they strike by then, or with `all` every one of
   * them (they are on their way and will strike, whoever comes first).
   */
  private hpAt(e: Enemy, T: number, skip = 0, all = false): number {
    const f = this.forecastOf(e);
    if (!f) return e.hp;
    let hp = e.hp - f.dps * T;
    const a = f.arr;
    for (let i = 0; i < a.length; i += 3) if ((all || a[i]! <= T) && a[i + 2] !== skip) hp -= a[i + 1]!;
    const s = f.shots;
    for (let i = 0; i < s.length; i += 3) {
      const step = Math.max(0.05, s[i + 1]!);
      for (let at = s[i]!; at <= T; at += step) hp -= s[i + 2]!;
    }
    if (f.lensK > 0 && T > f.lensAt && hp > 0) hp *= Math.exp(-f.lensK * (T - f.lensAt));
    return hp;
  }

  /** Share of a bee's damage (after armour) that would be overkill on `e`, striking `T` seconds from now; 1 when `e` will be dead by then. */
  private dartWaste(e: Enemy, damage: number, pierce: number, T: number, skip = 0, all = false): number {
    const left = this.hpAt(e, T, skip, all);
    if (left <= 0) return 1;
    const d = afterArmor(damage, this.armorOf(e), pierce);
    return d > left ? (d - left) / d : 0;
  }

  /** Lens: seconds between looks for the healthiest. */
  private retargetSeconds(def: TowerId): number {
    return this.upgrades?.gun[def].retarget || this.defOf(def).retarget || 10;
  }

  /**
   * Flash: everything in the cone in front stands stunned, the nearer the
   * longer (the furthest half as long); flyers count further off, being high.
   * Every third flash (with research every second) is a big one, twice as long,
   * and with research it also burns a little. A stunned unit cannot be stunned
   * again until a moment after it wakes; bosses take half, and wait longer.
   */
  private flash(t: Tower, def: TowerDef, lvl: TowerLevel): void {
    const m = this.upgrades?.gun[t.def];
    t.flashes++;
    const every = m?.bigEvery || BIG_FLASH_EVERY;
    const big = t.flashes % every === 0;
    const cone = (def.cone ?? 0) + (lvl.cone ?? 0) + (m?.cone ?? 0);
    const full = (lvl.stun ?? 0) * (m?.stun ?? 1) * (big ? 2 : 1);
    this.events.push({ type: 'flash', towerId: t.id, x: t.x, y: t.y, aim: t.aim, cone, range: lvl.range, big });
    let hitAny = false;
    for (const e of this.enemies) {
      if (!e.alive || (e.air && !def.hitsAir)) continue;
      const d = Math.hypot(e.x - t.x, e.y - t.y);
      if (d > lvl.range + ENEMIES[e.def].radius) continue;
      if (Math.abs(angleDelta(t.aim, Math.atan2(e.y - t.y, e.x - t.x))) > cone) continue;
      hitAny = true;
      const far = Math.min(1, (d + (e.air ? FLASH_AIR_EXTRA : 0)) / lvl.range);
      let secs = full * (1 - 0.5 * far);
      if (e.stunGuard > 0) secs = 0;
      else {
        if (isBoss(e.def)) secs *= 0.5;
        e.stunGuard = secs + (isBoss(e.def) ? BOSS_STUN_GUARD : STUN_GUARD);
      }
      e.stun = Math.max(e.stun, secs);
      if (big && lvl.damage > 0) t.stats.wasted += this.damageEnemy(e, lvl.damage, t, this.armorOf(e), def.pierce);
    }
    if (!hitAny && big && lvl.damage > 0) t.stats.wasted += lvl.damage;
  }

  /**
   * Lens: after focusing on a new target, burns a share of the health it has
   * now each second, through any armour. It gives up a target that has too
   * little left to be worth it, and every so often moves on to the enemy with
   * most health now.
   */
  private lens(t: Tower, def: TowerDef, lvl: TowerLevel, target: Enemy, dt: number): void {
    t.firing = true;
    t.heat += dt;
    t.retargetIn -= dt;
    if (t.heat < (def.focus ?? 0)) return;
    const dps = (lvl.pct ?? 0) * target.hp * this.pctFactor(target);
    if (dps < (def.plateau ?? 0)) {
      (t.dropped ??= []).push(target.id);
      t.targetId = 0;
      return;
    }
    t.stats.wasted += this.damageEnemy(target, dps * dt, t, 0, 1, false);
    // A branch that splits the light: a second target burns too, at a share.
    const spill = this.branchOf(t)?.spill;
    if (spill) {
      for (const e of this.spillTo(def, target, spill)) {
        t.stats.wasted += this.damageEnemy(e, (lvl.pct ?? 0) * spill.share * e.hp * this.pctFactor(e) * dt, t, 0, 1, false);
      }
    }
  }

  /**
   * Darts: the phiale holds `darts` bees, ready to fly. While there are bees
   * and enemies the forecast does not see dead by the time a bee would
   * strike, they leave one after another, each picking its own target (see pickDart) and making a loop or two before it
   * heads in. Bees with nothing to fly at wait, ready. Each bee reloads on its
   * own (user 2026-12-06): a new one fills its socket the level's fire
   * interval after it left.
   */
  private fireDarts(t: Tower, def: TowerDef, lvl: TowerLevel, dt: number): void {
    const full = (lvl.darts ?? 1) + (this.upgrades?.gun[t.def].darts ?? 0);
    const refills = (t.refills ??= []);
    for (let i = 0; i < refills.length; i++) refills[i]! -= dt;
    while (refills.length && refills[0]! <= 0) {
      refills.shift();
      t.burst++;
    }
    // A new gun, or a level that holds more bees: the sockets that are not waiting for a bee are full.
    if (t.burst + refills.length < full) t.burst = full - refills.length;
    t.heat -= dt;
    while (t.burst > 0 && t.heat <= 0) {
      const target = this.pickDart(t);
      if (!target) break;
      t.aim = Math.atan2(target.y - t.y, target.x - t.x);
      const p = this.launch(t, 'dart', target.id, lvl.damage, def, lvl, target.x, target.y);
      p.loop = DART_LOOP * (0.6 + 0.8 * hash01(p.id * 7919));
      p.idle = 0;
      p.recheck = DART_RECHECK * hash01(p.id * 31);
      this.addForecast(p);
      t.burst--;
      refills.push(lvl.fireInterval);
      t.heat += Math.min(DART_GAP, DART_BURST / Math.max(1, full));
    }
    if (t.heat < 0) t.heat = 0;                 // waiting for a target banks no time
  }

  /** Enemies in reach of each bee gun this tick (dead ones drop out by the forecast: hpAt <= 0). */
  private dartReach = new Map<number, Enemy[]>();

  /**
   * A dart's target. Each enemy in range is weighed by what will have happened
   * to it by the time this bee strikes (see hpAt): enemies the forecast sees
   * dead by then, or (DART_WASTE < 1) where more of the bee's damage would be
   * overkill, are left out. Of the rest one is picked at random, nearer ones
   * likelier and armoured ones less. When none is left but some would still
   * take part of the hit, the bee takes the one that wastes least; when all of
   * them will be dead by then, none (a bee in the phiale waits, ready).
   * `p`: a bee already in flight.
   */
  private pickDart(t: Tower, from: { x: number; y: number } = t, salt = 0, p?: Projectile): Enemy | undefined {
    const def: TowerDef = this.towerDef(t);
    const lvl = this.levelOf(t);
    const damage = p ? p.damage : lvl.damage;
    const speed = p ? p.speed : lvl.projectileSpeed;
    const loop = p ? Math.max(0, p.loop ?? 0) : DART_LOOP * (0.6 + 0.8 * hash01(this.nextId * 7919));
    const skip = p ? p.id : 0;
    const good: Enemy[] = [];
    const w: number[] = [];
    let best: Enemy | undefined;
    let bestWaste = 1;
    let bestD = Infinity;
    let reach = this.dartReach.get(t.id);
    if (!reach) this.dartReach.set(t.id, (reach = this.candidates(t)));
    for (const e of reach) {
      const d = Math.hypot(e.x - from.x, e.y - from.y);
      // Its own target: only rounds that beat it there count (the later of two bees turns away, not both);
      // any other: every round on its way counts, so a new bee never piles onto a strike already made.
      const all = !p || e.id !== p.targetId;
      const waste = this.dartWaste(e, damage, def.pierce, loop + d / speed, skip, all);
      if (waste < 1 && waste <= DART_WASTE) {
        good.push(e);
        w.push(1 / (1 + d) / (1 + 0.15 * this.armorOf(e)));
      } else if (waste < bestWaste || (waste === bestWaste && waste < 1 && d < bestD)) {
        best = e;
        bestWaste = waste;
        bestD = d;
      }
    }
    if (!good.length) return best;
    let r = hash01(this.nextId * 2654435761 + t.id * 97 + salt) * w.reduce((a, b) => a + b, 0);
    for (let i = 0; i < good.length; i++) {
      r -= w[i]!;
      if (r <= 0) return good[i];
    }
    return good[good.length - 1];
  }

  /**
   * Bees in flight look again every DART_RECHECK seconds. One circling with
   * nothing to strike looks for a target. With DART_TURN, one whose target the
   * forecast sees dead before it strikes (other rounds, fire, lens, the next
   * shots of guns locked on it), or past DART_WASTE, turns to a better enemy.
   * Runs before anything moves this tick, so the forecast still matches.
   */
  private recheckDarts(dt: number): void {
    let byId: Map<number, Enemy> | undefined;
    for (const p of this.projectiles) {
      if (p.kind !== 'dart') continue;
      p.recheck = (p.recheck ?? 0) - dt;
      if (p.recheck > 0) continue;
      p.recheck = Math.max(p.recheck + DART_RECHECK, DART_RECHECK * 0.5);
      if (!byId) {
        byId = new Map();
        for (const e of this.enemies) if (e.alive) byId.set(e.id, e);
      }
      const target = byId.get(p.targetId);
      const tower = this.towerById(p.towerId);
      if (!tower) continue;
      if (!target) {
        // A bee circling with nothing to strike looks for a new target only this often (one that just lost its target looks at once, as it moves).
        if (!p.idle) continue;
        const next = this.pickDart(tower, p, p.id, p);
        if (next) {
          p.targetId = next.id;
          this.addForecast(p);
        }
        continue;
      }
      if (!DART_TURN) continue;
      const waste = this.dartWaste(target, p.damage, p.pierce, this.etaOf(p, target.x, target.y), p.id);
      if (waste < 1 && waste <= DART_WASTE) continue;
      const next = this.pickDart(tower, p, p.id, p);
      if (!next || next === target) continue;
      const from = p.targetId;
      p.targetId = next.id;
      this.moveForecast(p, from);
    }
  }

  /** Flame: damage per second ramps from `rampFrom` to full while it stays on one target. */
  private burn(t: Tower, def: TowerDef, lvl: TowerLevel, target: Enemy, dt: number): void {
    const full = lvl.damage;
    // The starting heat grows with the level just like the top heat.
    const from = (def.rampFrom ?? full) * (full / def.levels[0]!.damage);
    const k = def.rampTime ? Math.min(1, t.heat / def.rampTime) : 1;
    const dps = from + (full - from) * k;
    t.heat += dt;
    t.firing = true;
    const per = dps / BEAM_HITS_PER_SECOND;
    const through = afterArmor(per, this.armorOf(target), def.pierce) * BEAM_HITS_PER_SECOND;
    t.stats.wasted += (dps - through) * dt;
    t.stats.wasted += this.damageEnemy(target, through * dt, t, 0, 0, false);
    // A branch's wall of fire: those beside the target burn too, at a share.
    const spill = this.branchOf(t)?.spill;
    if (spill) {
      for (const e of this.spillTo(def, target, spill)) {
        const d = afterArmor((per * spill.share), this.armorOf(e), def.pierce) * BEAM_HITS_PER_SECOND;
        t.stats.wasted += this.damageEnemy(e, d * dt, t, 0, 0, false);
      }
    }
  }

  /** Up to `max` live enemies the gun can hit within `reach` tiles of its target, nearest first. */
  private spillTo(def: TowerDef, target: Enemy, spill: { reach: number; max: number }): Enemy[] {
    const out: Array<[number, Enemy]> = [];
    for (const e of this.enemies) {
      if (e === target || !e.alive || (e.air && !def.hitsAir)) continue;
      const d = Math.hypot(e.x - target.x, e.y - target.y);
      if (d <= spill.reach + ENEMIES[e.def].radius) out.push([d, e]);
    }
    return out.sort((a, b) => a[0] - b[0]).slice(0, spill.max).map(([, e]) => e);
  }

  /** Railgun: everything on the ground along the line, out to full range, takes the whole hit. */
  private fireRail(t: Tower, def: TowerDef, lvl: TowerLevel): void {
    const x2 = t.x + Math.cos(t.aim) * lvl.range;
    const y2 = t.y + Math.sin(t.aim) * lvl.range;
    this.events.push({ type: 'rail', towerId: t.id, x1: t.x, y1: t.y, x2, y2 });
    let hitAny = false;
    for (const e of this.onLine(t.x, t.y, x2, y2)) {
      hitAny = true;
      t.stats.wasted += this.damageEnemy(e, lvl.damage, t, this.armorOf(e), def.pierce);
    }
    if (!hitAny) t.stats.wasted += lvl.damage;
  }

  /** Live ground enemies whose body touches the segment (x1, y1)–(x2, y2). */
  private onLine(x1: number, y1: number, x2: number, y2: number): Enemy[] {
    const dx = x2 - x1;
    const dy = y2 - y1;
    const len2 = dx * dx + dy * dy || 1;
    return this.enemies.filter((e) => {
      if (!e.alive || e.air) return false;
      const k = Math.max(0, Math.min(1, ((e.x - x1) * dx + (e.y - y1) * dy) / len2));
      return Math.hypot(e.x - (x1 + dx * k), e.y - (y1 + dy * k)) <= RAIL_HALF_WIDTH + ENEMIES[e.def].radius;
    });
  }

  /** Whether a unit is hidden in a smoke cart's cloud from a gun `d` tiles off. */
  private inSmoke(e: Enemy, d: number): boolean {
    if (e.air) return false;
    for (const c of this.smokes) {
      const sm = edef(c.def).smoke!;
      if (c.alive && d > sm.seen && Math.hypot(c.x - e.x, c.y - e.y) <= sm.reach) return true;
    }
    return false;
  }

  /** Enemies this gun could shoot at now. */
  private candidates(t: Tower): Enemy[] {
    const def: TowerDef = this.towerDef(t);
    const range = this.levelOf(t).range;
    const min = def.minRange ?? 0;
    return this.enemies.filter((e) => {
      if (!e.alive || (e.air && !def.hitsAir) || (!e.air && def.airOnly)) return false;
      if (t.dropped?.includes(e.id)) return false;
      const d = Math.hypot(e.x - t.x, e.y - t.y);
      return d <= range && d >= min && !(d > SMOKE_SEEN_MIN && this.inSmoke(e, d));
    });
  }

  /**
   * The gun keeps its target until it dies or leaves range; then it picks by
   * its priority (its own, or the mode the player set), and takes the first on
   * the path when nothing matches that priority.
   */
  private pickTarget(t: Tower): Enemy | undefined {
    const list = this.candidates(t);
    if (!list.length) return undefined;
    const mode = this.aimOf(t);
    const kept = t.targetId ? list.find((e) => e.id === t.targetId) : undefined;
    const def: TowerDef = this.towerDef(t);
    const lvl = this.levelOf(t);
    if (kept && this.keeps(t, def, lvl, mode, kept, list)) return kept;
    const first = (es: Enemy[]) => es.reduce<Enemy | undefined>((b, e) => (!b || e.remaining < b.remaining ? e : b), undefined);
    /** Highest score wins; ties go to the one closest to the goal. */
    const best = (score: (e: Enemy) => number) => {
      let pick: Enemy | undefined;
      let top = -Infinity;
      for (const e of list) {
        const s = score(e);
        if (s > top || (s === top && pick && e.remaining < pick.remaining)) {
          top = s;
          pick = e;
        }
      }
      return pick;
    };
    switch (mode) {
      case 'weakest':
        return best((e) => -e.hp);
      case 'airFast': {
        const air = list.filter((e) => e.air);
        if (air.length) return first(air);
        return best((e) => ENEMIES[e.def].speed);
      }
      case 'armored': {
        const max = def.maxArmor ?? Infinity;
        const fit = list.filter((e) => this.armorOf(e) > 0 && this.armorOf(e) <= max);
        if (!fit.length) return first(list);
        const top = Math.max(...fit.map((e) => this.armorOf(e)));
        return first(fit.filter((e) => this.armorOf(e) === top));
      }
      case 'crowd': {
        const r = this.levelOf(t).splash ?? 0;
        return best((e) => list.filter((o) => Math.hypot(o.x - e.x, o.y - e.y) <= r + ENEMIES[o.def].radius).length);
      }
      case 'strongest':
        return best((e) => e.hp);
      case 'rear':
        return best((e) => e.remaining);
      case 'cone': {
        const cone = (def.cone ?? 0) + (this.levelOf(t).cone ?? 0) + (this.upgrades?.gun[t.def].cone ?? 0);
        return best((e) => {
          const a = Math.atan2(e.y - t.y, e.x - t.x);
          return list.filter((o) => Math.abs(angleDelta(a, Math.atan2(o.y - t.y, o.x - t.x))) <= cone).length;
        });
      }
      case 'airCrowd': {
        const r = lvl.splash ?? 0;
        return best((e) => list.filter((o) => Math.hypot(o.x - e.x, o.y - e.y) <= r + ENEMIES[o.def].radius).length);
      }
      case 'sureKill': {
        // The toughest it can still kill before it leaves range; else the one it brings closest to death.
        let pick: Enemy | undefined;
        let top = -Infinity;
        let near: Enemy | undefined;
        let nearLeft = Infinity;
        for (const e of list) {
          const left = this.leftAfterShots(t, lvl, def, e);
          if (left === null) continue;
          if (left <= 0) {
            if (e.hp > top) {
              top = e.hp;
              pick = e;
            }
          } else if (left < nearLeft) {
            nearLeft = left;
            near = e;
          }
        }
        return pick ?? near ?? first(list);
      }
      case 'bounce': {
        const r = def.bounceReach ?? 0;
        return best((e) => list.filter((o) => o !== e && Math.hypot(o.x - e.x, o.y - e.y) <= r).length);
      }
      case 'lens':
        return kept ? best((e) => e.hp) : first(list);
      case 'biggest': {
        const worth = list.filter((e) => e.hp >= (lvl.pct ?? 0) * e.maxHp * this.pctFactor(e));
        let pick: Enemy | undefined;
        for (const e of worth.length ? worth : list) if (!pick || e.maxHp > pick.maxHp || (e.maxHp === pick.maxHp && e.remaining < pick.remaining)) pick = e;
        return pick;
      }
      case 'line': {
        const range = this.levelOf(t).range;
        return best((e) => {
          const a = Math.atan2(e.y - t.y, e.x - t.x);
          return this.onLine(t.x, t.y, t.x + Math.cos(a) * range, t.y + Math.sin(a) * range).reduce((s, o) => s + o.hp, 0);
        });
      }
      default:
        return first(list);
    }
  }

  /** Whether a gun stays on the target it has (each mode has its own rule for letting go). */
  private keeps(t: Tower, def: TowerDef, lvl: TowerLevel, mode: Targeting, kept: Enemy, list: Enemy[]): boolean {
    switch (mode) {
      // Set to the most vulnerable, a gun leaves its target for one in range with less health left.
      case 'weakest':
        return !list.some((e) => e.hp < kept.hp);
      // The tail: once its target is well through range, a newer one further back takes over.
      case 'rear': {
        const through = t.lockRemaining - kept.remaining;
        return through < (def.switchShare ?? 1) * REAR_PATH * lvl.range || !list.some((e) => e.remaining > kept.remaining);
      }
      case 'sureKill': {
        const left = this.leftAfterShots(t, lvl, def, kept);
        return left !== null && left <= 0;
      }
      case 'biggest':
        return kept.hp >= (lvl.pct ?? 0) * kept.maxHp * this.pctFactor(kept);
      // The lens moves on to the healthiest every so often.
      case 'lens':
        return t.retargetIn > 0;
      default:
        return true;
    }
  }

  /**
   * Таркански топ: health an enemy would have left after every ball the gun
   * can still put into it before it leaves range (its own balls in flight
   * counted); null when its own balls already kill it.
   */
  private leftAfterShots(t: Tower, lvl: TowerLevel, def: TowerDef, e: Enemy): number | null {
    let own = 0;
    for (const p of this.projectiles) if (p.towerId === t.id && p.targetId === e.id) own += afterArmor(p.damage, this.armorOf(e), p.pierce);
    const need = e.hp - own;
    if (need <= 0 && e.id !== t.targetId) return null;
    const per = afterArmor(lvl.damage, this.armorOf(e), def.pierce);
    const time = this.timeInRange(t, lvl.range, e);
    const shots = Math.floor(Math.max(0, time - t.cooldown) / lvl.fireInterval) + 1;
    return need - shots * per;
  }

  /** Seconds until an enemy, going straight on as it heads now, leaves a circle of `range` round a gun. */
  private timeInRange(t: Tower, range: number, e: Enemy): number {
    const v = e.stun > 0 ? 0 : this.speedOf(e);
    if (v <= 0) return 30;
    const px = e.x - t.x;
    const py = e.y - t.y;
    const hx = Math.cos(e.heading);
    const hy = Math.sin(e.heading);
    const b = px * hx + py * hy;
    const c = px * px + py * py - range * range;
    const disc = b * b - c;
    if (disc <= 0) return 0;
    return Math.max(0, -b + Math.sqrt(disc)) / v;
  }

  /** An enemy's armour now: its own, and a shield-bearer's cover when one is close (not stacking). */
  armorOf(e: Enemy): number {
    const own = ENEMIES[e.def].armor * (this.challenge === 'armor' ? CHALLENGE_RULES.armor : 1);
    if (e.air || !this.shields.length) return own;
    for (const sh of this.shields) {
      if (sh === e || !sh.alive) continue;
      if (Math.hypot(sh.x - e.x, sh.y - e.y) <= SHIELD.reach + ENEMIES.shield.radius) return own + SHIELD.armor;
    }
    return own;
  }

  /** A unit's own speed now (stun, traps, hooks, bends), before keeping its place in a column. */
  private ownSpeed(e: Enemy): number {
    if (e.stun > 0 || (e.held ?? 0) > 0) return 0;
    const tar = (e.tarred ?? 0) > 0 ? 1 - (TRAPS.tar.slow ?? 0) : 1;
    const rush = this.challenge === 'fast' ? CHALLENGE_RULES.speed : 1;
    return ENEMIES[e.def].speed * rush * (1 - CORNER_SLOW * (e.corner ?? 0)) * (e.hooked > 0 ? 1 - HOOK_SLOW : 1) * tar;
  }

  /** Repair wagons mend the machines round them; sappers keep to their trap work (see stepTraps). */
  private stepAbilities(dt: number): void {
    for (const w of this.enemies) {
      const heal = edef(w.def).heal;
      if (!heal || !w.alive || w.stun > 0) continue;
      w.healIn = (w.healIn ?? heal.every) - dt;
      if (w.healIn > 0) continue;
      w.healIn = heal.every;
      for (const m of this.enemies) {
        if (!m.alive || m === w || m.air || !('machine' in ENEMIES[m.def]) || m.hp >= m.maxHp) continue;
        if (Math.hypot(m.x - w.x, m.y - w.y) > heal.reach + ENEMIES[m.def].radius) continue;
        m.hp = Math.min(m.maxHp, m.hp + m.maxHp * heal.share * (isBoss(m.def) ? BOSS_PCT : 1));
        this.events.push({ type: 'heal', enemyId: m.id, x: m.x, y: m.y });
      }
    }
  }

  private moveProjectiles(dt: number): void {
    if (this.projectiles.some((p) => p.kind === 'dart')) this.recheckDarts(dt);
    const keep: Projectile[] = [];
    for (const p of this.projectiles) {
      const tower = this.towerById(p.towerId);
      if (p.kind !== 'shell') {
        let target = this.enemies.find((e) => e.id === p.targetId && e.alive);
        if (!target && (p.kind === 'disc' || (p.kind === 'dart' && !p.idle))) {
          // A disc picks the next by its bounce rule; a dart one nobody else will kill.
          target = p.kind === 'disc' ? this.nextBounce(p, p.x, p.y) : tower ? this.pickDart(tower, p, p.id, p) : undefined;
          if (target) {
            p.targetId = target.id;
            if (p.kind === 'dart') this.addForecast(p);
          }
        }
        if (!target) {
          if (p.kind === 'rocket') {
            // The rocket bursts where it is, among any flyers there.
            this.rocketBurst(p, tower, p.x, p.y);
            continue;
          }
          if (p.kind === 'dart' && (p.idle ?? 0) < DART_IDLE) {
            // Nothing to strike: it circles a while before it drops.
            p.idle = (p.idle ?? 0) + dt;
            const a = this.time * 9 + p.id;
            p.x += Math.cos(a) * p.speed * 0.4 * dt;
            p.y += Math.sin(a) * p.speed * 0.4 * dt;
            keep.push(p);
            continue;
          }
          // Target died or escaped before impact: the whole shot is wasted.
          if (tower) tower.stats.wasted += p.damage;
          this.events.push({ type: 'fizzle', projectileId: p.id, x: p.x, y: p.y });
          continue;
        }
        p.tx = target.x;
        p.ty = target.y;
        p.idle = 0;
      }
      if (p.kind === 'dart' && (p.loop ?? 0) > 0) {
        // A loop or two before it heads in.
        p.loop! -= dt;
        const a = Math.atan2(p.ty - p.y, p.tx - p.x) + Math.PI / 2;
        p.x += Math.cos(a) * p.speed * dt;
        p.y += Math.sin(a) * p.speed * dt;
        keep.push(p);
        continue;
      }
      const dx = p.tx - p.x;
      const dy = p.ty - p.y;
      const d = Math.hypot(dx, dy);
      const m = p.speed * dt;
      if (m < d) {
        p.x += (dx / d) * m;
        p.y += (dy / d) * m;
        const total = Math.hypot(p.x - p.ox, p.y - p.oy) + (d - m);
        p.t = Math.max(p.t, total > 0 ? 1 - (d - m) / total : 1);
        keep.push(p);
        continue;
      }
      if (p.kind === 'shell') {
        this.shellBurst(p, tower, p.tx, p.ty, p.splash, p.damage);
        // A branch's stone bursts into smaller blasts around where it lands, evenly round, turned by its id.
        const n = p.fragments ?? 0;
        for (let i = 0; i < n; i++) {
          const a = (i / n) * Math.PI * 2 + hash01(p.id) * Math.PI;
          const fx = p.tx + Math.cos(a) * FRAGMENT.spread;
          const fy = p.ty + Math.sin(a) * FRAGMENT.spread;
          this.shellBurst(p, tower, fx, fy, p.splash * FRAGMENT.splash, p.damage * FRAGMENT.damage);
        }
        continue;
      }
      const target = this.enemies.find((e) => e.id === p.targetId)!;
      if (p.kind === 'rocket') {
        this.rocketBurst(p, tower, target.x, target.y);
        continue;
      }
      this.events.push({ type: 'impact', x: target.x, y: target.y, ...(target.air ? { air: true } : {}) });
      let wasted = this.damageEnemy(target, p.damage, tower, this.armorOf(target), p.pierce);
      if (p.hook && target.alive) target.hooked = HOOK_SECONDS;
      this.onHit(p, target);
      if (p.kind === 'disc') {
        if (tower) tower.stats.wasted += wasted;
        (p.hit ??= []).push(target.id);
        // On to the next, losing a share of its force each time.
        const next = (p.bounces ?? 0) > 0 ? this.nextBounce(p, target.x, target.y) : undefined;
        if (!next) continue;
        const loss = Math.max(0, ((tower ? this.towerDef(tower) : this.defOf('ricochet')).bounceLoss ?? 0) + (tower ? (this.upgrades?.gun[tower.def].bounceLoss ?? 0) : 0));
        this.events.push({ type: 'bounce', x1: target.x, y1: target.y, x2: next.x, y2: next.y });
        p.bounces!--;
        p.damage *= 1 - loss;
        p.targetId = next.id;
        p.ox = p.x = target.x;
        p.oy = p.y = target.y;
        p.t = p.pt = 0;
        keep.push(p);
        continue;
      }
      // A bolt that goes through carries on into the nearest others behind its target.
      const hit = new Set([target.id]);
      for (let i = 0; i < p.passThrough; i++) {
        const next = this.enemies
          .filter((e) => e.alive && !hit.has(e.id) && e.air === target.air && Math.hypot(e.x - target.x, e.y - target.y) <= PASS_THROUGH_REACH + ENEMIES[e.def].radius)
          .sort((a, b) => Math.hypot(a.x - target.x, a.y - target.y) - Math.hypot(b.x - target.x, b.y - target.y))[0];
        if (!next) break;
        hit.add(next.id);
        wasted += this.damageEnemy(next, p.damage, tower, this.armorOf(next), p.pierce);
      }
      if (tower) tower.stats.wasted += wasted;
    }
    this.projectiles = keep;
  }

  /** A shell bursts on the ground (flyers are out of reach); overkill and armour count per target, a blast that hits nothing is wasted whole. */
  private shellBurst(p: Projectile, tower: Tower | undefined, x: number, y: number, splash: number, damage: number): void {
    this.events.push({ type: 'burst', x, y, radius: splash });
    let hitAny = false;
    let wasted = 0;
    for (const e of this.enemies) {
      if (!e.alive || e.air || Math.hypot(e.x - x, e.y - y) > splash + ENEMIES[e.def].radius) continue;
      hitAny = true;
      wasted += this.damageEnemy(e, damage, tower, this.armorOf(e), p.pierce);
      this.onHit(p, e);
    }
    if (tower) tower.stats.wasted += hitAny ? wasted : damage;
  }

  /** A rocket bursts: every flyer within its blast takes the hit. */
  private rocketBurst(p: Projectile, tower: Tower | undefined, x: number, y: number): void {
    this.events.push({ type: 'impact', x, y, air: true });
    let hitAny = false;
    let wasted = 0;
    for (const e of this.enemies) {
      if (!e.alive || !e.air || Math.hypot(e.x - x, e.y - y) > p.splash + ENEMIES[e.def].radius) continue;
      hitAny = true;
      wasted += this.damageEnemy(e, p.damage, tower, this.armorOf(e), p.pierce);
    }
    if (tower) tower.stats.wasted += hitAny ? wasted : p.damage;
  }

  /** A disc's next victim: the nearest on the ground it has not struck, within a bounce, ahead of it (no sharp turn back). */
  private nextBounce(p: Projectile, x: number, y: number): Enemy | undefined {
    const tower = this.towerById(p.towerId);
    const reach = this.defOf(tower?.def ?? 'ricochet').bounceReach ?? 0;
    const hx = x - p.ox;
    const hy = y - p.oy;
    let best: Enemy | undefined;
    let bestD = Infinity;
    for (const e of this.enemies) {
      if (!e.alive || e.air || p.hit?.includes(e.id)) continue;
      const dx = e.x - x;
      const dy = e.y - y;
      const d = Math.hypot(dx, dy);
      if (d > reach || d >= bestD) continue;
      if ((hx || hy) && dx * hx + dy * hy < 0) continue;
      best = e;
      bestD = d;
    }
    return best;
  }

  /**
   * Apply a hit through armour; returns the damage lost to overkill and armour.
   * `announce` is false for the many small ticks of a flame.
   */
  private damageEnemy(target: Enemy, damage: number, tower: Tower | undefined, armor = 0, pierce = 0, announce = true): number {
    const r = applyDamage(target.hp, damage, armor, pierce);
    target.hp = r.hpAfter;
    if (tower) tower.stats.dealt += r.dealt;
    if (announce) this.events.push({ type: 'hit', enemyId: target.id, dealt: r.dealt, overkill: r.overkill, x: target.x, y: target.y });
    if (target.hp > 0 && edef(target.def).escort) this.escortOut(target);
    if (target.hp <= 0) {
      target.alive = false;
      // A gun with the trophy research takes a share more gold for its kills.
      const extra = tower ? (this.upgrades?.gun[tower.def].killGold ?? 0) : 0;
      if (extra > 0) target.reward = Math.round(target.reward * (1 + extra));
      this.money += target.reward;
      this.goldEarned += target.reward;
      if (tower) {
        tower.stats.kills++;
        // In the base every kill counts towards the gun's rank.
        if (this.base) {
          const was = this.rank(tower);
          this.setVet(tower, (tower.vet ?? 0) + 1);
          const now = this.rank(tower);
          if (now > was) this.events.push({ type: 'rankUp', towerId: tower.id, rank: now });
        }
      }
      this.events.push({ type: 'kill', enemyId: target.id, def: target.def, reward: target.reward, x: target.x, y: target.y });
      this.dropUnits(target);
    }
    return r.overkill + r.blocked;
  }

  /** Base mode: a glider down: gone, and one unit on foot where it landed. */
  private land(e: Enemy, kind: EnemyId): void {
    e.alive = false;
    this.lets(e, kind, 1);
  }

  /** Units let out of another (an escort, a landed glider), grown like the unit they came from. */
  private lets(from: Enemy, kind: EnemyId, count: number): void {
    const k = from.maxHp / ENEMIES[from.def].baseHp;
    const hp = Math.max(1, Math.round(ENEMIES[kind].baseHp * k));
    for (let i = 0; i < count; i++) {
      const side = (i - (count - 1) / 2) * 0.35;
      const x = from.x - Math.sin(from.heading) * side - Math.cos(from.heading) * 0.3;
      const y = from.y + Math.cos(from.heading) * side - Math.sin(from.heading) * 0.3;
      this.dropped.push(this.makeEnemy(kind, hp, ENEMIES[kind].baseReward, x, y, from.target));
    }
  }

  /** A boss lets out its escort each time its health falls to the next share. */
  private escortOut(e: Enemy): void {
    const esc = edef(e.def).escort;
    if (!esc) return;
    while ((e.escorted ?? 0) < esc.at.length && e.hp <= e.maxHp * esc.at[e.escorted ?? 0]!) {
      e.escorted = (e.escorted ?? 0) + 1;
      for (const u of esc.units) this.lets(e, u.enemy as EnemyId, u.count);
    }
  }

  /** A destroyed APC unloads its squad where it stopped, at the same strength as its wave. */
  private dropUnits(from: Enemy): void {
    const def = ENEMIES[from.def];
    if (!('dropsOnDeath' in def)) return;
    const drop = def.dropsOnDeath;
    const kind = drop.enemy as EnemyId;
    const k = from.maxHp / def.baseHp;
    const hp = Math.max(1, Math.round(ENEMIES[kind].baseHp * k));
    for (let i = 0; i < drop.count; i++) {
      // A short file behind the wreck, all walking on towards the same cell.
      const back = 0.18 * i;
      const x = from.x - Math.cos(from.heading) * back;
      const y = from.y - Math.sin(from.heading) * back;
      const e = this.makeEnemy(kind, hp, ENEMIES[kind].baseReward, x, y, from.target);
      this.dropped.push(e);
    }
  }

  private checkWaveEnd(): void {
    if (this.phase !== 'wave' || this.spawnLeft > 0 || this.army.length) return;
    if (this.enemies.length > 0 || this.projectiles.length > 0) return;
    const bonus = this.currentWave?.clearBonus ?? 0;
    this.money += bonus;
    this.goldEarned += bonus;
    this.currentWave = null;
    this.spawnState = [];
    this.events.push({ type: 'waveClear', wave: this.wave, bonus });
    for (const tr of this.traps) {
      tr.patch = 0;
      tr.burning = 0;
      tr.tarred = [];
    }
    if (this.trapAuto) for (const tr of this.traps) if (!tr.armed && this.money >= TRAPS[tr.kind].recharge) this.rechargeTrap(tr.id);
    if (this.wave >= this.totalWaves) {
      this.phase = 'won';
      this.events.push({ type: 'won' });
    } else {
      this.phase = 'build';
      if (this.waveTimer && !this.retake) this.breakLeft = WAVE_BREAK.seconds;
    }
  }
}
