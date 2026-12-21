import { timingFor, timingPos, timingTimeTo } from './fireTiming';
/**
 * Rendered tower art (style В, photoreal): manifest types and the few numbers the
 * game needs to place it. The files live in public/art and are produced by
 * art/pipeline (see art/README.md). Nothing here depends on the renderer.
 */

export interface TowerArtLevel {
  level: number;
  /** Spritesheet path without the "@1x.json" / "@2x.json" suffix, relative to the art folder. */
  sheet: string;
  /** Frame name of the static layer: ground patch, fortifications, crates. */
  base: string;
  /** Prefix of the aim frames: `${aim}_00` … `${aim}_31`. */
  aim: string;
  /** All static art stays inside this radius (metres) around the tower's ground point. */
  footprintRadiusM: number;
  /** The gun turns inside this radius (metres). */
  sweepRadiusM: number;
  /** Per aim frame: muzzle offset from the ground point in @1x pixels (x right, y down). */
  muzzlePx: [number, number][];
  /** Per aim frame: muzzle in metres: grid x, grid y, height above the ground. */
  muzzleM: [number, number, number][];
  /** The shot itself, rendered per direction; loaded only for the way the gun faces. */
  fire?: TowerFireArt;
  /** Siege mode: the gun destroyed, one frame drawn alone (no aim layer), anchored like `base`. */
  states?: { wreck?: { sheet: string; frame: string } };
  /** Little clips played now and then while the gun stands (steel bees), drawn over it. */
  idle?: TowerIdleArt;
  /** Steel bees: the sockets every bee of a burst leaves empty, and the new bees rising in them. */
  gone?: TowerGoneArt;
  /** The base without its soil patch, drawn instead of `base` on paved ground (same anchor). */
  baseBare?: { sheet: string; frame: string };
}

/**
 * Idle clips: every `everyS` seconds (a random time in the range, start to
 * start) one clip plays once at `fps`, a random one (`random`) or the next in
 * turn (`inTurn`); or the first clip plays without end (`loop`). Each clip is its own sheet, frames `names` with `FF` the
 * two-digit frame; the frames hold only what moves and share the base's anchor.
 */
export interface TowerIdleArt {
  fps: number;
  everyS: [number, number];
  /** `loop`: the one clip plays over and over with no gap (its last frame is the base frame). */
  play: 'random' | 'inTurn' | 'loop';
  clips: { id: string; sheet: string; frames: number; names: string }[];
}

/**
 * Steel bees: every bee of the phiale flies in each burst (`count` = the level's
 * darts). Dart FF leaves from `socketsM[FF]` (grid x, y, height in metres from
 * the tower, like `muzzleM`); from then patch `names` (FF the two-digit dart) is
 * drawn over the base: its socket is empty. `riseBeforeS` before the reload each
 * empty socket plays `rise.names` (FF the dart, KK the frame) once, and only the
 * base shows again. All patches are in one sheet and share the base's anchor.
 */
export interface TowerGoneArt {
  sheet: string;
  names: string;
  count: number;
  riseBeforeS: number;
  rise: { names: string; frames: number; fps: number };
  socketsM: [number, number, number][];
}

/**
 * A shot animation. Each direction is its own small sheet (`sheet` and
 * `animation` with `<DD>` replaced by the two-digit direction); frames are
 * `${animation}_01` … `${animation}_NN`, drawn instead of the aim layer.
 * Frames before `releaseFrame` are the wind-up, the round leaves at
 * `releaseFrame`, and from `reloadFrom` on the frames are spread over the
 * reload. A `loop` animation is one shot per loop (or a stream, held).
 */
export interface TowerFireArt {
  sheet: string;
  animation: string;
  dirs: number;
  frames: number;
  fps: number;
  releaseFrame: number;
  reloadFrom: number;
  loop?: boolean;
}

/** Sheet and frame prefix of a fire animation for one direction. */
export function fireSheet(fire: TowerFireArt, dir: number): { sheet: string; animation: string } {
  const dd = String(dir).padStart(2, '0');
  return { sheet: fire.sheet.replace('<DD>', dd), animation: fire.animation.replace('<DD>', dd) };
}

/**
 * Where the shot animation is `age` seconds after a shot: a fractional frame
 * (1-based; 3.4 is frame 3 blending 40% into frame 4; frames + 1 is the aim
 * frame), or 0 once it is over. The pace is the gun's own (FIRE_TIMING).
 */
export function fireFramePos(fire: TowerFireArt, age: number, reload: number, tower = ''): number {
  return timingPos(timingFor(tower, fire), age, reload);
}

/** Which fire frame (1-based) shows `age` seconds after a shot, or 0 once the animation is over. */
export function fireFrameAt(fire: TowerFireArt, age: number, reload: number, tower = ''): number {
  return Math.floor(fireFramePos(fire, age, reload, tower));
}

/** Seconds from the start of a shot animation to the frame where the round leaves. */
export function releaseDelay(fire: TowerFireArt, reload: number, tower = ''): number {
  return timingTimeTo(timingFor(tower, fire), fire.releaseFrame, reload);
}

export interface TowerArtDef {
  name: { bg: string; en: string };
  /** True while the gun is a stand-in for the final roster. */
  placeholder: boolean;
  /**
   * What the game shows when the gun fires, by effect name. Powder guns flash
   * and smoke; torsion and counterweight engines release silently; the siphon
   * shows its fire stream; the rail cannon its charge, then its beam.
   */
  shotEffects?: string[];
  levels: TowerArtLevel[];
}

export interface GroundArtDef {
  /** Image path without the "@1x.webp" / "@2x.webp" suffix, relative to the art folder. */
  image: string;
  sizePx1x: [number, number];
  /** Side of the repeating square of ground, in metres. */
  metres: number;
}

/**
 * The ground of a headquarters tier: from headquarters level `fromHq`
 * (1-based) the field and road are the named entries of `ground`; on `paved`
 * tiers guns, buildings and traps are drawn without their soil patches.
 */
export interface GroundTier {
  tier: number;
  fromHq: number;
  field: string;
  road: string;
  paved: boolean;
}

/** The newest ground tier a headquarters level (0-based) has unlocked; 0 when the art has no tiers. */
export function newestGround(manifest: Pick<TowerArtManifest, 'ground'> | null | undefined, hqLevel: number): number {
  return Math.max(0, ...(manifest?.ground?.tiers ?? []).filter((t) => t.fromHq <= hqLevel + 1).map((t) => t.tier));
}

/**
 * The ground laid at a headquarters level (0-based, as in the game): the
 * headquarters unlocks tiers, the player picks one (`chosen`, a tier number).
 * With no pick, the newest unlocked; a pick the headquarters no longer reaches
 * (the base was lost) falls back to the highest it does. Null when the art has
 * no tiers.
 */
export function groundTier(manifest: Pick<TowerArtManifest, 'ground'> | null | undefined, hqLevel: number, chosen: number | null = null): GroundTier | null {
  const open = (manifest?.ground?.tiers ?? []).filter((t) => t.fromHq <= hqLevel + 1).sort((a, b) => a.tier - b.tier);
  if (!open.length) return null;
  if (chosen === null) return open.at(-1)!;
  return open.filter((t) => t.tier <= chosen).at(-1) ?? open[0]!;
}

/** A moving unit rendered in `directions` headings, frames `${frames}_NN`. */
export interface EnemyArtDef {
  name: { bg: string; en: string };
  placeholder: boolean;
  /** Spritesheet path without the "@1x.json" / "@2x.json" suffix. */
  sheet: string;
  /** Frame prefix: frame `${frames}_NN` faces angle NN * 2π / directions. */
  frames: string;
  directions: number;
  lengthM: number;
  radiusM: number;
  /** Flyers: drawn this high over their ground point, with a shadow on the ground. */
  flying?: boolean;
  flightHeightM?: number;
  /** Movement loop per heading; a unit standing still shows `${frames}_DD`. */
  move?: EnemyMoveArt;
}

/**
 * A movement loop: frames named by `names` with `DD` the heading and `FF` the
 * frame. With `cycleM` the loop follows distance travelled (feet, wheels,
 * tracks); with `fps` it follows time (an airship's propellers).
 */
export interface EnemyMoveArt {
  frames: number;
  kind?: string;
  cycleM?: number | null;
  fps?: number | null;
  names: string;
}

/**
 * Frame name of a movement loop for a heading frame. `phase` (0..1, random per
 * unit) keeps a squad from stepping in lockstep.
 */
export function moveFrameName(move: EnemyMoveArt, dir: number, distanceM: number, seconds: number, phase: number): string {
  const loop = move.cycleM ? distanceM / move.cycleM + phase : seconds * (move.fps ?? 0) / move.frames + phase;
  const n = ((Math.floor(loop * move.frames) % move.frames) + move.frames) % move.frames;
  return move.names.replace('DD', String(dir).padStart(2, '0')).replace('FF', String(n).padStart(2, '0'));
}

/** A base building: one frame per level (`levels[0]` is level 1), anchored at its ground centre. */
export interface BuildingArtDef {
  name?: { bg: string; en: string };
  sheet: string;
  levels: string[];
  tiles: number;
  /** Per level, like `levels`: hit hard (below half health), in ruins, and (headquarters) held by the enemy. */
  states?: { sheet: string; damaged?: string[]; rubble?: string[]; occupied?: string[] };
  /** Per level, like `levels`, without the soil patch: whole buildings on paved ground. */
  bare?: { sheet: string; levels: string[] };
  /** Headquarters 8-11 (keys are 1-based levels): the hidden gun's clip of the strike, drawn instead of the building. */
  strike?: Record<string, HqStrikeClip>;
  /** Headquarters 2-7: where the strike's signal fire burns (px from the anchor at @2x) and which effects it plays. */
  signal?: { firePx: Record<string, [number, number]>; fx: Record<string, string[]> };
}

/** A muzzle of the hidden gun: px from the building's anchor at @2x, and the screen angle it fires along. */
export interface StrikeMuzzle {
  px: [number, number];
  angle: number;
}

/**
 * The hidden gun's clip: frames 1..open open the building, the rest charge and
 * fire (the round leaves at 1-based frame `release`), then 1..open play backwards.
 */
export interface HqStrikeClip {
  sheet: string;
  frames: string[];
  fps: number;
  open: number;
  release: number;
  muzzles: StrikeMuzzle[];
  muzzlesByFrame?: Record<string, StrikeMuzzle[]>;
}

/**
 * A round in flight, per gun: `animation` with `<level>` replaced, frames
 * `${animation}_00` …. With `headings` the frame is the flight direction,
 * else the frames tumble at `fps`. The art has no shadow.
 */
export interface ProjectileArtDef {
  sheet: string;
  levels: number[];
  frames: number;
  fps: number;
  animation: string;
  headings: boolean;
  radiusM?: number | null;
}

/** A short animation: frames `${frames}_00` … played once at `fps`. */
export interface EffectArtDef {
  sheet: string;
  frames: string;
  count: number;
  fps: number;
  anchor: [number, number];
  blend: 'add' | 'normal';
  /** Plays over and over while held (fire stream, rail charge) instead of once. */
  loop?: boolean;
  /** Length in metres of a line effect drawn along +x (fire stream, rail beam). */
  lengthM?: number;
}

/**
 * Shot effects per gun when the manifest does not say (guns whose art is not
 * in yet). Same rule as the art pipeline's SHOT_FX: only powder guns flash.
 */
export const DEFAULT_SHOT_EFFECTS: Record<string, string[]> = {
  crossbow: [],
  scorpion: [],
  trebuchet: [],
  zis3: ['muzzle_flash', 'muzzle_smoke'],
  howitzer: ['muzzle_flash', 'muzzle_smoke'],
  greekfire: ['fire_stream'],
  railgun: ['rail_charge', 'rail_beam'],
  // The new guns: stand-in drawing (boardRenderer) until their art brings its own.
  zadnoper: [],
  flasher: [],
  rockets: ['muzzle_smoke'],
  tarkan: ['muzzle_flash', 'muzzle_smoke'],
  ricochet: ['muzzle_smoke'],
  glass: [],
  harpoon: ['muzzle_smoke'],
  bees: [],
};

/** The effects a gun shows when it fires: the manifest's word first, then the default above. */
export function shotEffects(manifest: Pick<TowerArtManifest, 'towers'> | null | undefined, tower: string): string[] {
  return manifest?.towers[tower]?.shotEffects ?? DEFAULT_SHOT_EFFECTS[tower] ?? [];
}

export interface TowerArtManifest {
  version: number;
  /** Pixels per metre along screen x; along screen y the ground is squashed to half. */
  pxPerMetre: { '@1x': number; '@2x': number };
  suggestedMetresPerTile: number;
  /** Number of aim frames per tower level. */
  directions: number;
  towers: Record<string, TowerArtDef>;
  /**
   * Seamless ground textures: `field` under everything, `road` cut to the
   * road's shape; with `tiers`, other entries (by name) take over as the
   * headquarters rises.
   */
  ground?: { field?: GroundArtDef; road?: GroundArtDef; tiers?: GroundTier[] } & { [name: string]: GroundArtDef | GroundTier[] | undefined };
  enemies?: Record<string, EnemyArtDef>;
  /** The player's own units, laid out like enemies (the raiders who provoke an attack). */
  allies?: Record<string, EnemyArtDef>;
  /** The base's buildings. */
  buildings?: Partial<Record<'hq' | 'lab' | 'muster' | 'arsenal' | 'treasury', BuildingArtDef>>;
  /** Rounds seen in flight (bolts, stones), by gun id. */
  projectiles?: Record<string, ProjectileArtDef>;
  effects?: Record<string, EffectArtDef>;
  /** Siege mode fences by material (wood, stone, steel). */
  fences?: Record<string, FenceArtDef>;
  /** Traps by id (mine, pit, leg, tar). */
  traps?: Record<string, TrapArtDef>;
}

/**
 * A trap: `armed[i]` is its look at trap level i+1, `spent` after it has gone
 * off, and (tar) `pool` the tar on the ground, without soil so it can be
 * stretched over its patch. Static frames anchored at the trap's centre.
 */
export interface TrapArtDef {
  name?: { bg: string; en: string };
  sheet: string;
  armed: string[];
  spent: string;
  pool?: string;
  /** Metres across each frame (its `sourceSize`), drawn at the towers' `pxPerMetre`. */
  frameM?: number;
  footprintM?: number;
  /** On paved ground: the same frames with a rim of torn setts instead of soil. */
  paved?: { sheet: string; armed: string[]; spent: string };
}

/**
 * One fence material: a sheet holding the pieces of a tile (`post`, and half
 * walls `px` `nx` `py` `ny` from the middle to each edge), each field naming
 * its frame; all anchored at the tile's centre on the ground.
 */
export interface FenceArtDef {
  name?: { bg: string; en: string };
  sheet: string;
  post: string;
  px: string;
  nx: string;
  py: string;
  ny: string;
  heightM: number;
  thicknessM?: number;
  /** Metres across each frame (its `sourceSize`), drawn at the towers' `pxPerMetre`. */
  frameM?: number;
}

/** Frame name `${prefix}_NN`. */
export function frameName(prefix: string, n: number): string {
  return `${prefix}_${String(n).padStart(2, '0')}`;
}

/**
 * Aim frame for a firing direction. `aim` is the angle the simulation already
 * uses: atan2(dy, dx) in grid cells (0 = +x). Frame 0 aims along +x.
 */
export function frameForAim(aim: number, directions: number): number {
  const step = (2 * Math.PI) / directions;
  return ((Math.round(aim / step) % directions) + directions) % directions;
}

/**
 * Like frameForAim, but keeps the current frame until the aim has moved
 * `margin` (a fraction of one step) past the boundary, so a target sitting on
 * the line between two frames does not make the gun flicker.
 */
export function stickyFrameForAim(aim: number, directions: number, current: number, margin = 0.15): number {
  const step = (2 * Math.PI) / directions;
  let off = (aim / step - current) % directions;
  if (off > directions / 2) off -= directions;
  else if (off < -directions / 2) off += directions;
  return Math.abs(off) <= 0.5 + margin ? current : frameForAim(aim, directions);
}

export function aimFrameName(level: TowerArtLevel, aim: number, directions: number): string {
  return `${level.aim}_${String(frameForAim(aim, directions)).padStart(2, '0')}`;
}

/**
 * Scale for a tower sprite (in @1x units) so that it matches the board.
 * `cellPx` is the width of one tile's diamond on screen, `metresPerTile` the
 * side of a tile in real metres: a tile is a diamond `metresPerTile * √2` wide.
 */
export function spriteScale(cellPx: number, metresPerTile: number, pxPerMetre1x: number): number {
  return cellPx / (metresPerTile * Math.SQRT2 * pxPerMetre1x);
}
