import { COMMANDER } from '../sim/commander';
import { Assets, ColorMatrixFilter, Container, Graphics, Matrix, Sprite, Text, TilingSprite, type Texture } from 'pixi.js';
import { ENEMIES, METRES_PER_TILE, TOWERS, type TowerDef, type TowerId } from '../sim/content';
import { isWreck, type Building, type Fence, type Game, type Tower } from '../sim/game';
import { BUILDING_SIZE, gunJobSeconds, HQ_LEVELS, HQ_SPOT, type BuildingKind } from '../sim/base';
import { isTrapId, TRAPS, type TrapId } from '../sim/traps';
import { VOLLEY, VOLLEY_ROUNDS } from '../sim/abilities';
import { BUILDING_LOOK_SCALE, BuildingView, type BuildingState } from './buildingView';
import { Camera, type Rect } from './camera';
import { Effects } from './effects';
import { FENCE_HEIGHT, FenceView, NX, NY, PX, PY } from './fenceView';
import { FLY_HEIGHT, FLYER_Z, PlaceholderEnemyView, SpriteEnemyView, type EnemyView } from './enemyView';
import { depth, diamond, isoX, isoY, project, RISE, TILE_H, TILE_W, unproject } from './iso';
import { PALETTE } from './palette';
import { roadCentreLines, stripOutline } from './road';
import { PlaceholderTowerView } from './towers/placeholderTowerView';
import { SpriteTowerView, type Density, type TowerArt } from './towers/spriteTowerView';
import { readGroundTier } from '../groundPrefs';
import { frameForAim, groundTier, type HqStrikeClip, type StrikeMuzzle, newestGround, shotEffects, spriteScale, type GroundArtDef, type GroundTier, type ProjectileArtDef } from './towers/towerArt';
import type { TowerView } from './towers/towerView';

/** What the build menu has picked: a gun, fences (siege mode) or a kind of trap. */
export type Armed = TowerId | 'fence' | TrapId;

/** The picked gun, when a gun (not fences or a trap) is picked. */
export function armedGun(a: Armed | null): TowerId | null {
  return a && a !== 'fence' && !isTrapId(a) ? a : null;
}

export type Selection =
  /** An existing gun, by id. */
  | { kind: 'tower'; id: number }
  /** Siege mode: an existing fence, by id. */
  | { kind: 'fence'; id: number }
  /** A trap on the map, by id. */
  | { kind: 'trap'; id: number }
  /** Base mode: one of the base's buildings. */
  | { kind: 'building'; what: BuildingKind }
  /** A gun about to be built, footprint's top-left cell at (cx, cy). */
  | { kind: 'place'; def: TowerId; cx: number; cy: number }
  /** Siege mode: a whole row of fences, by id ("select row"). */
  | { kind: 'fences'; ids: number[] }
  /** The Войвода; a tap on the ground then sends him there. */
  | { kind: 'commander' };

/**
 * The half-grey, see-through picture of what is about to be built, standing
 * where it would go (like Clash of Clans when a new building is bought).
 */
export type Ghost =
  | { kind: 'gun'; def: TowerId; cx: number; cy: number; ok: boolean }
  | { kind: 'fence'; cx: number; cy: number }
  | { kind: 'trap'; trap: TrapId; cx: number; cy: number };

type PixiTowerView = TowerView & { node: Container };
type PixiEnemyView = EnemyView & { node: Container };

interface FloatText {
  node: Text;
  age: number;
  /** Ground position in grid cells and height above it, in tiles. */
  gx: number;
  gy: number;
  h: number;
}

interface Burst {
  gx: number;
  gy: number;
  radius: number;
  age: number;
}

/** Where a projectile visibly starts, relative to the point the simulation fired it from. */
interface ShotOrigin {
  dx: number;
  dy: number;
  /** Muzzle height in tiles. */
  h: number;
  /** Seconds before the round visibly leaves (a trebuchet's arm swings first), and seconds since the shot. */
  delay: number;
  age: number;
  /** Flight progress when the round visibly left. */
  t0: number;
  /** The round's own picture: sheet and frame prefix, when the art has one. */
  round?: { def: ProjectileArtDef; sheet: string; animation: string };
  /** Steel bees: the level, for the bee's trail and glow in flight. */
  bee?: number;
  /** Steel bees: where the bee was drawn last frame (grid cells, height in tiles), for its heading and trail. */
  last?: [number, number, number];
  /** Steel bees: screen point where the bee last left a puff of its trail. */
  puffAt?: [number, number];
}

/**
 * Steel bees in the air (user 2026-12-05): each bee flies its own random
 * figure on the way (a loop the loop, a corkscrew, a figure of eight, a swoop,
 * a weave, or straight), all smooth curves (no sharp turns, user 2026-12-06), drawn as an offset from the simulated path that fades
 * out before it strikes, so the hit lands where the game says.
 */
const BEE_FIGURES = ['loop', 'corkscrew', 'eight', 'swoop', 'weave', 'loop', 'loop'] as const;

function beeFigure(id: number, age: number, left: number): { side: number; ahead: number; up: number } {
  const r = (n: number) => {
    const v = Math.sin(id * 12.9898 + n * 78.233) * 43758.5453;
    return v - Math.floor(v);
  };
  const fig = BEE_FIGURES[Math.floor(r(1) * BEE_FIGURES.length)]!;
  const R = 0.28 + 0.2 * r(2);                       // tiles
  const P = 0.4 + 0.25 * r(3);                       // seconds per turn
  const turn = r(4) < 0.5 ? 1 : -1;
  // Figures all the way, easing out only in the last moment before the hit.
  const w = Math.min(1, Math.max(0, age / 0.12)) * Math.min(1, Math.max(0, left / 0.15));
  const th = (2 * Math.PI * Math.max(0, age - 0.05)) / P;
  let side = 0, ahead = 0, up = 0;
  if (fig === 'loop') {
    // Loops the loop again and again, a short straight run between them.
    const cyc = th % (2 * Math.PI * (1.5 + r(5)));
    const a = Math.min(cyc, 2 * Math.PI);
    ahead = R * Math.sin(a);
    up = R * (1 - Math.cos(a));
    side = 0.15 * R * Math.sin(a / 2) * turn;
  } else if (fig === 'corkscrew') {
    side = R * Math.sin(th) * turn;
    up = R * (1 - Math.cos(th)) * 0.8;
  } else if (fig === 'eight') {
    side = R * Math.sin(th) * turn;
    up = R * 0.5 * (1 + Math.sin(2 * th));
  } else if (fig === 'swoop') {
    // A wide rise and a sweep out to one side and back.
    side = R * 0.9 * Math.sin(th / 2) * turn;
    up = R * 0.9 * Math.sin(th / 2) ** 2;
  } else if (fig === 'weave') {
    side = R * Math.sin(th * 0.7) * turn;
    up = R * 0.4 * Math.sin(th * 1.4) + R * 0.3;
  }
  // Late in the flight (user 2026-12-06): one more loop the loop shortly before the hit, whatever the figure.
  const lateP = 0.45 + 0.15 * r(6);
  const into = (0.15 + lateP - left) / lateP;
  let lateAhead = 0, lateUp = 0;
  if (into > 0 && into < 1 && r(7) < 0.75) {
    const a = 2 * Math.PI * (into * into * (3 - 2 * into));   // eased in and out: no sharp turn
    const k = Math.min(1, age / 0.12);
    lateAhead = R * Math.sin(a) * k;
    lateUp = R * (1 - Math.cos(a)) * k;
  }
  return { side: side * w, ahead: ahead * w + lateAhead, up: up * w + lateUp };
}

/** Steel bees in flight, per level: trail colour, and the glow of the bees that glow on the phiale (4-7). */
const BEE_TRAIL = [0xdcdcd2, 0x8c8c8c, 0xc8d2e6, 0xffd873, 0xb873ff, 0xbf80ff, 0xd99cff];
const BEE_GLOW = [0, 0, 0, 0xffd873, 0xb066ff, 0xb873ff, 0xc98cff];
/** Steel bees: the faint see-through smoke ("burnt air") each bee leaves along its figures, per level. */
const BEE_SMOKE = [0xe6e2da, 0xb4b2ae, 0xd8d4cc, 0xffe9b8, 0xd9c2ff, 0xdccaff, 0xe6d4ff];
const PUFF_LIFE = 0.6;
const PUFF_STEP_PX = 5;
const PUFF_MAX = 1500;

const FLOAT_LIFE = 0.9;
const STRIKE_LIFE = 0.18;

const RAIL_LIFE = 0.35;
const FLASH_LIFE = 0.3;
const GLANCE_LIFE = 0.25;

/** Screen rotation of a direction on the ground (`a` = atan2(dy, dx) in grid cells). */
function screenAngle(a: number): number {
  return Math.atan2((Math.cos(a) + Math.sin(a)) / 2, Math.cos(a) - Math.sin(a));
}

/** World pixels on screen that `tiles` of ground span in direction `a`. */
function groundLengthPx(tiles: number, a: number): number {
  return Math.hypot(isoX(Math.cos(a), Math.sin(a)), isoY(Math.cos(a), Math.sin(a))) * tiles;
}
/** Size of the burst a destroyed vehicle goes up in; units not listed just fall. */
const VEHICLE_BURST: Record<string, number> = { drone: 0.6, truck: 0.65, apc: 0.75, tank: 0.85, fortress: 1.4, wagon: 0.6, glider: 0.4, armorcar: 0.65, shield: 0.85, boat: 1.1, dreadnought: 1.7 };
/** Units drawn up in the air: their hits and wrecks burst at flying height. */
const AIR_KINDS = new Set<string>(Object.values(ENEMIES).filter((e) => 'air' in e && e.air).map((e) => e.id));
const BURST_LIFE = 0.45;
/** Seconds before a railgun shot that its charge glow starts building. */
const RAIL_CHARGE = 0.9;
/** Height in tiles at which rounds arrive (roughly the middle of a vehicle). */
const HIT_HEIGHT = 0.2;
/** Closest zoom: one tile this many CSS pixels wide. */
const MAX_TILE_PX = 320;
/** Room above the top tile for tall objects, in tiles of width. */
const HEADROOM = 0.8;

/**
 * Draws the board: ground, road, guns, enemies, shots. The simulation does not
 * know how it is drawn. Guns and enemies are separate view objects behind small
 * interfaces (TowerView, EnemyView): rendered sprites today, replaceable later.
 */
/** Seconds the signal fire burns on the headquarters once the strike is called. */
const SIGNAL_SECONDS = VOLLEY.flight + 1.4;
/** Seconds the lighthouse takes to sweep its beam round to the target. */
const BEAM_SWEEP_SECONDS = 1.1;
/** Height (tiles) the hidden gun's rounds fall from. */
const DROP_TILES = 12;

export class BoardRenderer {
  /** Screen-space root: add this to the stage. */
  readonly root = new Container();
  readonly camera = new Camera();
  private readonly world = new Container();
  private readonly groundLayer = new Container();
  private readonly map = new Graphics();
  private readonly overlay = new Graphics();
  private readonly objects = new Container();
  private readonly shots = new Graphics();
  private readonly floats = new Container();
  private floatTexts: FloatText[] = [];
  private bursts: Burst[] = [];
  /** Railgun traces fading out: ends in grid cells. */
  /** The headquarters' strike on the building: the hidden gun's clip (8-11) or the signal fire (2-7), by game time. */
  private strike: { t0: number; level: number; x: number; y: number; clip: boolean } | null = null;
  private rails: { x1: number; y1: number; x2: number; y2: number; age: number }[] = [];
  /** Dazzle lamp flashes: a lit cone on the ground, fading. */
  private flashes: { x: number; y: number; aim: number; cone: number; range: number; big: boolean; age: number }[] = [];
  /** Ricochet discs glancing from one enemy to the next. */
  private glances: { x1: number; y1: number; x2: number; y2: number; age: number }[] = [];
  /** Siege mode: enemy shots at guns and fences, fading out. */
  private strikes: { x1: number; y1: number; x2: number; y2: number; age: number }[] = [];
  private readonly fenceViews = new Map<number, FenceView>();
  private readonly buildingViews = new Map<BuildingKind, BuildingView>();
    /** The raid that provokes an attack: friendly riders. */
  private readonly raiderViews: PixiEnemyView[] = [];
  /** The Войвода: his own art when there is any, else a soldier's in gold. */
  private commanderView: PixiEnemyView | null = null;
  /** Base mode: marks over the base: the sealed daily order over the muster, star medals by the headquarters. */
  marks = { envelope: false, medals: 0 };
  /** Base mode: the camera has been put on the base once. */
  private focused = false;
  private readonly towerViews = new Map<number, { view: PixiTowerView; level: number }>();
  private readonly enemyViews = new Map<number, { view: PixiEnemyView; kind: string; gx: number; gy: number }>();
  /** Rendered one-shot animations, when the art has them. */
  private readonly effects: Effects | null;
  private readonly shotOrigins = new Map<number, ShotOrigin>();
  /** Steel bees: puffs of their trails, in screen pixels, aging out over PUFF_LIFE. */
  private beeSmoke: { x: number; y: number; age: number; color: number }[] = [];
  /** Rendered rounds in flight, by projectile id. */
  private readonly rounds = new Container();
  private readonly roundSprites = new Map<number, Sprite>();
  private readonly shotFxCache = new Map<string, string[]>();
  private overlayKey = '';
  /** The build ghost now on the board, and what it shows. */
  private ghost: { key: string; node: Container; view: PixiTowerView | null; destroy(): void } | null = null;
  private ghostClock = 0;
  /** Traps and tar patches, on the ground under everything that stands. */
  private readonly trapLayer = new Graphics();
  /** Rendered traps (and tar pools) over the drawn stand-ins, by trap id. */
  private readonly trapArt = new Container();
  private readonly trapSprites = new Map<number, { trap: Sprite; pool: Sprite | null }>();
  private groundSprite: TilingSprite | null = null;
  private groundDensity: Density = 1;
  /** Field and road images the ground was last asked for, and the road's def. */
  private groundKey = '';
  private groundTierNow: GroundTier | null = null;
  private roadDef: GroundArtDef | undefined;
  private roadTexture: Texture | null = null;
  private readonly bounds: Rect;
  private screenW = 0;
  private screenH = 0;
  private resolution = 1;
  private readonly offArt: (() => void) | undefined;

  constructor(
    private readonly game: Game,
    /** Rendered tower art, or null to draw stand-ins. */
    private readonly art: TowerArt | null,
    private readonly artUrl: string,
  ) {
    this.objects.sortableChildren = true;
    this.world.addChild(this.groundLayer, this.map, this.overlay, this.trapLayer, this.trapArt, this.objects, this.shots, this.rounds);
    this.root.addChild(this.world, this.floats);
    this.bounds = this.mapBounds();
    this.offArt = art?.onChange(() => void this.loadGround());
    this.effects = art ? new Effects(art, this.objects, this.artScale()) : null;
  }

  /** Sprite scale that puts @1x art at real size on the board. */
  private artScale(): number {
    return this.art ? spriteScale(TILE_W, METRES_PER_TILE, this.art.manifest.pxPerMetre['@1x']) : 1;
  }

  destroy(): void {
    this.offArt?.();
    this.effects?.destroy();
    this.root.destroy({ children: true });
  }

  // ---- layout and camera ---------------------------------------------------

  /** Extent of the playable cells in world pixels. */
  private mapBounds(): Rect {
    const { grid } = this.game.map;
    let minX = Infinity;
    let maxX = -Infinity;
    let minY = Infinity;
    let maxY = -Infinity;
    for (let y = 0; y < grid.rows; y++) {
      for (let x = 0; x < grid.cols; x++) {
        if (grid.get(x, y) === 'blocked') continue;
        minX = Math.min(minX, isoX(x, y + 1));
        maxX = Math.max(maxX, isoX(x + 1, y));
        minY = Math.min(minY, isoY(x, y));
        maxY = Math.max(maxY, isoY(x + 1, y + 1));
      }
    }
    minY -= HEADROOM * TILE_W;
    return { x: minX, y: minY, w: maxX - minX, h: maxY - minY };
  }

  /**
   * Fit the map into the free screen rectangle (between the HUD bars); the
   * ground fills the whole screen.
   */
  layout(view: Rect, screenW: number, screenH: number, resolution: number): void {
    this.screenW = screenW;
    this.screenH = screenH;
    this.resolution = resolution;
    this.camera.configure(this.bounds, view, MAX_TILE_PX / TILE_W);
    // The base opens on the base: closer in, the headquarters low in the view and the way the enemy comes above it.
    if (this.game.hq && !this.focused) {
      this.focused = true;
      const p = project(HQ_SPOT[0] - 3, HQ_SPOT[1] - 3);
      this.camera.focus(p.x, p.y, this.camera.minScale * 1.45);
    }
    this.drawGround();
    this.drawMap();
    this.applyCamera();
  }

  private applyCamera(): void {
    this.world.scale.set(this.camera.scale);
    this.world.position.set(Math.round(this.camera.x), Math.round(this.camera.y));
    // Sharper atlases once a metre covers clearly more device pixels than @1x holds.
    if (this.art) {
      const pxPerMetre = this.art.manifest.pxPerMetre['@1x'];
      const need = spriteScale(TILE_W, METRES_PER_TILE, pxPerMetre) * this.camera.scale * this.resolution;
      if (this.art.density === 1 && need > 1.3) this.art.setDensity(2);
      else if (this.art.density === 2 && need < 1.05) this.art.setDensity(1);
    }
  }

  /** Screen point to (fractional) grid coordinates on the ground. */
  gridAt(sx: number, sy: number): { x: number; y: number } {
    const w = this.camera.toWorld(sx, sy);
    return unproject(w.x, w.y);
  }

  /** Screen point to grid cell, or null when outside the map. */
  cellAt(sx: number, sy: number): { x: number; y: number } | null {
    const g = this.gridAt(sx, sy);
    const x = Math.floor(g.x);
    const y = Math.floor(g.y);
    const { grid } = this.game.map;
    return grid.inBounds(x, y) && grid.get(x, y) !== 'blocked' ? { x, y } : null;
  }

  /** Screen point of a ground position given in grid cells. */
  gridToScreen(gx: number, gy: number, h = 0): { x: number; y: number } {
    const p = project(gx, gy, h);
    return this.camera.toScreen(p.x, p.y);
  }

  // ---- static layers -------------------------------------------------------

  /** World rectangle the camera can ever show: the map plus half a screen at the widest zoom. */
  private visibleWorld(): Rect {
    const mx = this.screenW / this.camera.minScale;
    const my = this.screenH / this.camera.minScale;
    return { x: this.bounds.x - mx, y: this.bounds.y - my, w: this.bounds.w + 2 * mx, h: this.bounds.h + 2 * my };
  }

  private drawGround(): void {
    const r = this.visibleWorld();
    if (this.groundSprite) {
      this.groundSprite.position.set(r.x, r.y);
      this.groundSprite.width = r.w;
      this.groundSprite.height = r.h;
      // Keep the pattern fixed to the world, not to the sprite's corner.
      this.groundSprite.tilePosition.set(-r.x, -r.y);
      return;
    }
    this.groundLayer.removeChildren().forEach((c) => c.destroy());
    this.groundLayer.addChild(new Graphics().rect(r.x, r.y, r.w, r.h).fill(PALETTE.field));
    void this.loadGround();
  }

  /** The ground tier the headquarters stands at (null: the art has one ground for all). */
  private tier(): GroundTier | null {
    const hq = this.game.hqLevelNow();
    return groundTier(this.art?.manifest, hq, readGroundTier(newestGround(this.art?.manifest, hq)));
  }

  /** Whether the ground is paved now (guns, buildings and traps then show without soil patches). */
  private paved(): boolean {
    return !!this.tier()?.paved;
  }

  /** A named ground texture of the art, or the plain field / road. */
  private groundDef(name: string | undefined, fallback: 'field' | 'road'): GroundArtDef | undefined {
    const ground = this.art?.manifest.ground;
    const def = name ? ground?.[name] : undefined;
    return def && !Array.isArray(def) ? def : ground?.[fallback];
  }

  /** Swap the flat stand-in ground and road for the rendered, seamless textures of the headquarters' tier once they exist. */
  private async loadGround(): Promise<void> {
    const tier = this.tier();
    const fieldDef = this.groundDef(tier?.field, 'field');
    const roadDef = this.groundDef(tier?.road, 'road');
    if (!this.art || !fieldDef) return;
    const density = this.art.density;
    const key = `${fieldDef.image} ${roadDef?.image}`;
    if (this.groundSprite && density === this.groundDensity && key === this.groundKey) return;
    this.groundKey = key;
    const load = async (image: string | undefined): Promise<Texture | null> => {
      if (!image) return null;
      try {
        const texture = await Assets.load<Texture>(`${this.artUrl}/${image}@${density}x.webp`);
        texture.source.addressMode = 'repeat';
        return texture;
      } catch {
        return null;
      }
    };
    const [field, road] = await Promise.all([load(fieldDef.image), load(roadDef?.image)]);
    // A newer request (another tier, or the zoom) has taken over.
    if (this.root.destroyed || density !== this.art.density || key !== this.groundKey || !field) return;
    this.roadDef = roadDef;
    this.groundDensity = density;
    this.roadTexture = road;
    if (this.groundSprite) {
      this.groundSprite.texture = field;
    } else {
      const scale = spriteScale(TILE_W, METRES_PER_TILE, fieldDef.sizePx1x[0] / fieldDef.metres);
      this.groundSprite = new TilingSprite({ texture: field, tileScale: { x: scale, y: scale } });
      this.groundLayer.removeChildren().forEach((c) => c.destroy());
      this.groundLayer.addChild(this.groundSprite);
      this.drawGround();
    }
    this.drawMap();
  }

  /**
   * The road, drawn over the ground: the rendered packed-earth texture cut to
   * the road's shape, with two wider, fainter copies underneath so the edge
   * fades into the field instead of ending in a hard line.
   */
  private drawMap(): void {
    const g = this.map;
    g.clear();
    const r = this.visibleWorld();
    const reach = Math.ceil(Math.max(r.w, r.h) / TILE_W) + 2;
    const def = this.roadDef;
    const scale = def ? spriteScale(TILE_W, METRES_PER_TILE, def.sizePx1x[0] / def.metres) : 1;
    const matrix = new Matrix().scale(scale, scale);
    for (const line of roadCentreLines(this.game, reach)) {
      for (const [half, alpha] of [[0.6, 0.3], [0.55, 0.55], [0.5, 1]] as const) {
        const pts = stripOutline(line, half).flatMap((p) => [isoX(p.x, p.y), isoY(p.x, p.y)]);
        if (this.roadTexture) g.poly(pts).fill({ texture: this.roadTexture, matrix, textureSpace: 'global', alpha });
        else g.poly(pts).fill({ color: PALETTE.path, alpha: alpha * 0.8 });
      }
    }
    if (this.game.openField) this.drawArcField(g);
  }

  /** Arc mode: rock outcrops inside the field and the fortified goal (drawn stand-ins until there is art). */
  private drawArcField(g: Graphics): void {
    const { grid } = this.game.map;
    const band = (x: number, y: number) => grid.inBounds(x, y) && Math.abs(x - y) <= 10;
    for (let y = 0; y < grid.rows; y++) {
      for (let x = 0; x < grid.cols; x++) {
        if (grid.get(x, y) !== 'blocked' || !band(x, y)) continue;
        const d = diamond(x, y, x + 1, y + 1);
        g.poly(d).fill({ color: PALETTE.rockShade, alpha: 0.95 });
        g.poly(diamond(x + 0.15, y + 0.15, x + 0.85, y + 0.85).map((v, i) => (i % 2 ? v - 6 : v))).fill({ color: PALETTE.rock });
      }
    }
    // The base draws its headquarters as a building of its own.
    if (this.game.hq) return;
    const goals = this.game.map.goals;
    const gx = Math.min(...goals.map((c) => c.x));
    const gy = Math.min(...goals.map((c) => c.y));
    const size = 2;
    // Earth rampart, a raised stone keep and a flag.
    g.poly(diamond(gx - 0.2, gy - 0.2, gx + size + 0.2, gy + size + 0.2)).fill({ color: PALETTE.pathEdge, alpha: 0.9 });
    const lift = 18;
    const top = diamond(gx + 0.3, gy + 0.3, gx + size - 0.3, gy + size - 0.3);
    const raised = top.map((v, i) => (i % 2 ? v - lift : v));
    // Side walls: the two lower faces of the keep.
    const [, , rx, ry, bx, by, lx, ly] = top as [number, number, number, number, number, number, number, number];
    g.poly([lx, ly, bx, by, bx, by - lift, lx, ly - lift]).fill({ color: PALETTE.rockShade });
    g.poly([bx, by, rx, ry, rx, ry - lift, bx, by - lift]).fill({ color: PALETTE.rock });
    g.poly(raised).fill({ color: PALETTE.towerBaseTop }).stroke({ width: 1, color: PALETTE.towerBaseSide });
    const cx = isoX(gx + size / 2, gy + size / 2);
    const cy = isoY(gx + size / 2, gy + size / 2) - lift;
    g.moveTo(cx, cy).lineTo(cx, cy - 34).stroke({ width: 2, color: PALETTE.towerGun });
    g.poly([cx, cy - 34, cx + 16, cy - 29, cx, cy - 24]).fill({ color: PALETTE.goal });
  }

  // ---- events from the simulation ------------------------------------------

  /** A rising number; `air` starts it up at flying height. */
  addFloat(text: string, gx: number, gy: number, color: number, air = false): void {
    const node = new Text({
      text,
      style: { fontFamily: 'system-ui, sans-serif', fontSize: 13, fontWeight: '700', fill: color, stroke: { color: 0x000000, width: 3 } },
    });
    node.anchor.set(0.5);
    this.floats.addChild(node);
    this.floatTexts.push({ node, age: 0, gx, gy, h: air ? this.flyHeight() + 0.6 : 0.6 });
  }

  /** A gun fired: flash and recoil on its view, and remember where the round visibly starts. */
  onShot(towerId: number, projectileId: number): void {
    const tower = this.game.towerById(towerId);
    const entry = this.towerViews.get(towerId);
    if (!tower || !entry) return;
    entry.view.setAim(tower.aim);
    const delay = entry.view.fire(this.game.levelOf(tower).fireInterval);
    const m = entry.view instanceof SpriteTowerView ? entry.view.shotFrom() : entry.view.muzzle();
    const bee = this.art?.level(tower.def, tower.level + 1)?.gone ? tower.level + 1 : undefined;
    this.shotOrigins.set(projectileId, {
      dx: m.gx - tower.x,
      dy: m.gy - tower.y,
      h: m.heightM / METRES_PER_TILE,
      delay,
      age: 0,
      t0: 0,
      round: this.roundArt(tower.def, tower.level + 1),
      bee,
    });
    if (bee) {
      // The bee lifts off its own socket: dust, smoke, sparks or magic, by level.
      this.effects?.play(`bee_launch_L${bee}`, m.gx, m.gy, { height: (m.heightM / METRES_PER_TILE) * RISE, zBias: depth(tower.x, tower.y) - depth(m.gx, m.gy) + 0.02 });
      return;
    }
    // Only what this gun's art asks for: powder guns flash and smoke, engines fire silently.
    const fx = this.effects;
    const wanted = this.shotFx(tower.def);
    if (!fx || !wanted.length) return;
    const a = entry.view instanceof SpriteTowerView ? entry.view.aimAngle() : tower.aim;
    const size = tower.size / 3;
    const opts = { height: (m.heightM / METRES_PER_TILE) * RISE, zBias: depth(tower.x, tower.y) - depth(m.gx, m.gy) + 0.01 };
    // Flame along the barrel as it lies on screen; drawn just over the gun it belongs to.
    if (wanted.includes('muzzle_flash')) fx.play('muzzle_flash', m.gx, m.gy, { ...opts, rotation: screenAngle(a), size: 0.5 + 0.5 * size });
    if (wanted.includes('muzzle_smoke')) fx.play('muzzle_smoke', m.gx, m.gy, { ...opts, zBias: opts.zBias + 0.01, size: 0.6 + 0.6 * size, lift: 10 });
  }

  /** The picture of a gun's round in flight at a level, if the art has one. */
  private roundArt(tower: string, level: number): ShotOrigin['round'] {
    const def = this.art?.manifest.projectiles?.[tower];
    if (!def?.levels.length) return undefined;
    const lv = def.levels.includes(level) ? level : Math.max(...def.levels.filter((l) => l <= level), def.levels[0]!);
    return { def, sheet: def.sheet, animation: def.animation.replace('<level>', String(lv)) };
  }

  /** Effects a gun shows when it fires (cached per gun id). */
  private shotFx(def: string): string[] {
    let list = this.shotFxCache.get(def);
    if (!list) {
      list = shotEffects(this.art?.manifest, def);
      this.shotFxCache.set(def, list);
    }
    return list;
  }

  onBurst(gx: number, gy: number, radius: number): void {
    // The rendered burst is made for a 1.3-tile blast; bigger shells get a bigger cloud.
    if (this.effects?.has('shell_burst')) this.effects.play('shell_burst', gx, gy, { size: radius / 1.3, zBias: 0.2 });
    else this.bursts.push({ gx, gy, radius, age: 0 });
  }

  /**
   * A direct round struck: a small spray of earth and smoke at the target. On
   * a flyer it strikes sparks up on its hull, drawn over it (earth would not
   * fly up there, and dust does not show on a grey hull).
   */
  onImpact(gx: number, gy: number, air = false): void {
    if (air) this.airHit(gx, gy, 1);
    else this.effects?.play('shell_burst', gx, gy, { size: 0.3, zBias: 0.2 });
  }

  /** Sparks and a puff of smoke at a flyer's height over a ground point; `size` 1 for a bolt. */
  private airHit(gx: number, gy: number, size: number): void {
    const fx = this.effects;
    if (!fx) return;
    // Not every bolt on the same spot of the hull.
    const jx = (Math.random() - 0.5) * 0.5;
    const jy = (Math.random() - 0.5) * 0.5;
    const height = this.flyHeight() * RISE + (Math.random() - 0.5) * 10;
    const a = Math.random() * Math.PI * 2;
    const opts = { height, zBias: FLYER_Z + 0.3 };
    fx.play('muzzle_flash', gx + jx, gy + jy, { ...opts, size: 0.4 * size, rotation: a });
    fx.play('muzzle_flash', gx + jx, gy + jy, { ...opts, size: 0.3 * size, rotation: a + Math.PI * (0.8 + Math.random() * 0.4) });
    fx.play('muzzle_smoke', gx + jx, gy + jy, { ...opts, zBias: FLYER_Z + 0.25, size: 0.3 * size, lift: 8 });
  }

  /** A unit was destroyed: vehicles go up in a burst of their own. */
  onKill(enemyId: number): void {
    const e = this.enemyViews.get(enemyId);
    if (!e || !VEHICLE_BURST[e.kind]) return;
    // A flyer goes up in the air where it was, not on the ground under it.
    const air = AIR_KINDS.has(e.kind);
    this.effects?.play('shell_burst', e.gx, e.gy, { size: VEHICLE_BURST[e.kind], zBias: air ? FLYER_Z + 0.2 : 0.2, height: air ? this.flyHeight() * RISE : 0 });
    if (air) this.airHit(e.gx, e.gy, 2.2);
  }

  /** A railgun slug: the rendered beam when the art has it, else a bright drawn line out to the end of its range. */
  onRail(towerId: number, x1: number, y1: number, x2: number, y2: number): void {
    const tower = this.game.towerById(towerId);
    const view = this.towerViews.get(towerId)?.view;
    if (tower && view) {
      view.setAim(tower.aim);
      view.fire(this.game.levelOf(tower).fireInterval);
    }
    const m = view?.muzzle();
    if (tower && m && this.shotFx(tower.def).includes('rail_beam') && this.effects?.has('rail_beam')) {
      const a = Math.atan2(y2 - y1, x2 - x1);
      const len = Math.hypot(x2 - m.gx, y2 - m.gy);
      this.effects.play('rail_beam', m.gx, m.gy, {
        height: (m.heightM / METRES_PER_TILE) * RISE,
        rotation: screenAngle(a),
        lengthPx: groundLengthPx(len, a),
        zBias: 0.5,
      });
      return;
    }
    this.rails.push({ x1, y1, x2, y2, age: 0 });
  }

  /**
   * The headquarters' strike was called on (x, y). Up to headquarters 7 the
   * signal fire burns on the headquarters and the battery behind it fires; from
   * 8 the headquarters opens and its hidden gun charges (see onVolleyFire).
   */
  onVolley(ox: number, oy: number, homeX: number, homeY: number, hidden: boolean, clip: boolean, x: number, y: number): void {
    const level = this.game.hqLevelNow() + 1;
    if (clip && this.strikeClip(level)) {
      this.strike = { t0: this.game.time, level, x, y, clip: true };
      return;
    }
    const fx = this.effects;
    if (!fx) return;
    const top = 2.2 * RISE;
    if (!hidden) {
      if (this.game.hq && this.signalOf(level)) this.strike = { t0: this.game.time, level, x, y, clip: false };
      else {
        fx.play('fire_burn', homeX, homeY, { height: top, size: 1.3, zBias: 0.6 });
        fx.play('muzzle_flash', homeX, homeY, { height: top, size: 1.2, zBias: 0.62 });
      }
    }
    if (clip) return; // no clip art: the flash comes when the gun fires
    fx.play('muzzle_flash', ox, oy, { height: hidden ? top : 0.6 * RISE, size: 1.4, zBias: 0.6, rotation: -Math.PI / 2 });
    fx.play('muzzle_smoke', ox, oy, { height: hidden ? top : 0.6 * RISE, size: 1.4, zBias: 0.61, lift: 14 });
  }

  /** The hidden gun fires (its rounds leave now): rail beams up from its muzzles, or a flash on the roof without the clip art. */
  onVolleyFire(): void {
    const hq = this.game.hq;
    const fx = this.effects;
    if (!hq || !fx) return;
    const clip = this.strike?.clip ? this.strikeClip(this.strike.level) : undefined;
    if (!clip) {
      const top = 2.2 * RISE;
      fx.play('muzzle_flash', hq.x, hq.y, { height: top, size: 1.4, zBias: 0.6, rotation: -Math.PI / 2 });
      fx.play('muzzle_smoke', hq.x, hq.y, { height: top, size: 1.4, zBias: 0.61, lift: 14 });
      return;
    }
    for (const m of clip.muzzles) {
      const at = this.onHq(m.px);
      fx.play('rail_beam', hq.x, hq.y, { dx: at.dx, height: at.height, rotation: m.angle, lengthPx: 900, zBias: 2 });
      fx.play('muzzle_smoke', hq.x, hq.y, { dx: at.dx, height: at.height, size: 1.1, zBias: 2.1, lift: 20 });
    }
  }

  private strikeClip(level: number): HqStrikeClip | undefined {
    return this.art?.manifest.buildings?.hq?.strike?.[String(level)];
  }

  private signalOf(level: number): { at: [number, number]; fx: string[] } | undefined {
    const s = this.art?.manifest.buildings?.hq?.signal;
    const at = s?.firePx[String(level)];
    const fx = s?.fx[String(level)];
    return at && fx?.length ? { at, fx } : undefined;
  }

  /** A point on the headquarters' sprite (px from its anchor at @2x) as a screen offset and height in world pixels. */
  private onHq(px: [number, number]): { dx: number; height: number } {
    const k = (this.artScale() * BUILDING_LOOK_SCALE.hq) / 2;
    return { dx: px[0] * k, height: -px[1] * k };
  }

  /** Plays the strike on the headquarters: the clip's frames instead of the building, its charge glow; or the signal fire. */
  private syncStrike(): void {
    const s = this.strike;
    const hq = this.game.hq;
    const view = this.buildingViews.get('hq');
    if (!s) return;
    const end = () => {
      this.strike = null;
      view?.setClip(null);
    };
    // A headquarters hit hard (or gone) stops showing it.
    if (!hq || !view || hq.hp < hq.maxHp / 2) return end();
    const e = this.game.time - s.t0;
    if (s.clip) {
      const clip = this.strikeClip(s.level);
      if (!clip) return end();
      const total = clip.frames.length;
      const n = Math.floor(e * clip.fps);
      // Open and fire (frames 1..N), then close (frames open..1 backwards).
      const i = n < total ? n : clip.open - 1 - (n - total);
      if (i < 0) return end();
      view.setClip({ sheet: clip.sheet, frame: clip.frames[i]! });
      const charge: StrikeMuzzle[] | undefined = n < total && i + 1 < clip.release ? clip.muzzlesByFrame?.[String(i + 1)] : undefined;
      charge?.forEach((m, j) => {
        const at = this.onHq(m.px);
        this.effects?.hold(`strike:charge:${j}`, 'rail_charge', hq.x, hq.y, { dx: at.dx, height: at.height, zBias: 2 });
      });
      return;
    }
    const sig = this.signalOf(s.level);
    if (!sig || e > SIGNAL_SECONDS) return end();
    const at = this.onHq(sig.at);
    for (const name of sig.fx) {
      if (name !== 'lighthouse_beam') {
        this.effects?.hold(`strike:${name}`, name, hq.x, hq.y, { dx: at.dx, height: at.height, zBias: 2 });
        continue;
      }
      // The lighthouse sweeps its beam round once, then holds it on the target.
      const lx = isoX(hq.x, hq.y) + at.dx;
      const ly = isoY(hq.x, hq.y) - at.height;
      const tx = isoX(s.x, s.y) - lx;
      const ty = isoY(s.x, s.y) - ly;
      const aim = Math.atan2(ty, tx);
      const sweep = Math.min(1, e / BEAM_SWEEP_SECONDS);
      const ease = 1 - (1 - sweep) ** 3;
      this.effects?.hold('strike:beam', name, hq.x, hq.y, { dx: at.dx, height: at.height, rotation: aim - 2 * Math.PI * (1 - ease), lengthPx: Math.hypot(tx, ty), zBias: 2 });
    }
  }

  /** A round of the strike landed: a stone's dust, a shell's burst, Greek fire, a railgun's trace. */
  onVolleyHit(kind: string, ox: number, oy: number, x: number, y: number, radius: number, drop = false): void {
    if (kind === 'rail' && drop && this.effects?.has('rail_beam')) {
      // Fired straight up by the hidden gun: the bolt comes down on the target.
      const h = DROP_TILES * RISE;
      this.effects.play('rail_beam', x, y, { height: h, rotation: Math.PI / 2, lengthPx: h, zBias: 0.5 });
      this.onBurst(x, y, radius);
      return;
    }
    if (kind === 'rail') {
      this.rails.push({ x1: ox, y1: oy, x2: x, y2: y, age: 0 });
      this.onBurst(x, y, radius);
      return;
    }
    if (kind === 'stone' && this.effects?.has('stone_impact')) this.effects.play('stone_impact', x, y, { size: radius / 0.8, zBias: 0.2 });
    else this.onBurst(x, y, radius);
    if (kind === 'fire') this.effects?.play('fire_burn', x, y, { size: radius, zBias: 0.25 });
  }

  /** The strike's rounds in flight (with a ring where they will land), and its fire on the ground. */
  private drawVolleys(g: Graphics, live: Set<number>): void {
    for (const f of this.game.fires) {
      const flick = 0.8 + 0.2 * Math.sin(this.game.time * 17 + f.x * 3);
      const k = Math.min(1, f.left);
      g.ellipse(isoX(f.x, f.y), isoY(f.x, f.y), f.radius * TILE_W * 0.5 * flick, f.radius * TILE_W * 0.25 * flick).fill({ color: 0xff7a1a, alpha: 0.28 * k });
      g.ellipse(isoX(f.x, f.y), isoY(f.x, f.y), f.radius * TILE_W * 0.3, f.radius * TILE_W * 0.15).fill({ color: 0xffd36a, alpha: 0.3 * k * flick });
    }
    for (const v of this.game.volleys) {
      // Where it lands: a ring that tightens as it comes in.
      const left = Math.max(0, Math.min(1, 1 - v.t / v.flight));
      const r = VOLLEY_ROUNDS[v.kind].radius * (1 + 0.5 * left);
      g.ellipse(isoX(v.x, v.y), isoY(v.x, v.y), r * TILE_W * 0.5, r * TILE_W * 0.25).stroke({ width: 2, color: 0xffc04a, alpha: 0.85 });
      if (v.t < 0 || v.kind === 'rail') continue;
      const t = Math.min(1, v.t / v.flight);
      // The hidden gun's rounds come straight down on the target; the battery's arc over.
      const gx = v.drop ? v.x : v.ox + (v.x - v.ox) * t;
      const gy = v.drop ? v.y : v.oy + (v.y - v.oy) * t;
      const lob = Math.hypot(v.x - v.ox, v.y - v.oy) * 0.35;
      const h = v.drop ? DROP_TILES * (1 - t * t) : 0.6 * (1 - t) + 4 * lob * t * (1 - t);
      g.ellipse(isoX(gx, gy), isoY(gx, gy), 4, 2).fill({ color: 0x000000, alpha: 0.25 });
      const id = -v.id;
      live.add(id);
      if (v.kind === 'stone') {
        const round = this.roundArt('trebuchet', 7);
        if (round) {
          const o = this.shotOrigins.get(id) ?? { dx: 0, dy: 0, h: 0, delay: 0, age: 0, t0: 0, round };
          o.age = v.t;
          this.shotOrigins.set(id, o);
          if (this.drawRound(id, o, gx, gy, h, Math.atan2(v.y - v.oy, v.x - v.ox))) continue;
        }
        g.circle(isoX(gx, gy), isoY(gx, gy, h), 6).fill(0x8a8378).stroke({ width: 1.5, color: 0x4a443c });
      } else if (v.kind === 'fire') {
        g.circle(isoX(gx, gy), isoY(gx, gy, h), 11).fill({ color: 0xff8a2a, alpha: 0.35 });
        g.circle(isoX(gx, gy), isoY(gx, gy, h), 5.5).fill(0x6b4a2a).stroke({ width: 2, color: 0xffb347 });
      } else {
        g.circle(isoX(gx, gy), isoY(gx, gy, h), 5.5).fill(PALETTE.shell).stroke({ width: 1.5, color: 0x22261e });
      }
    }
  }

  /** Dazzle lamp: a flash over its cone (stand-in drawing until it has art). */
  onFlash(towerId: number, x: number, y: number, aim: number, cone: number, range: number, big: boolean): void {
    const tower = this.game.towerById(towerId);
    const view = this.towerViews.get(towerId)?.view;
    if (tower && view) {
      view.setAim(tower.aim);
      view.fire(this.game.levelOf(tower).fireInterval);
    }
    this.flashes.push({ x, y, aim, cone, range, big, age: 0 });
  }

  /** Ricochet disc: a streak from the enemy it hit to the next one. */
  onBounce(x1: number, y1: number, x2: number, y2: number): void {
    this.glances.push({ x1, y1, x2, y2, age: 0 });
  }

  /** Siege mode: a unit fired at or rammed a gun or fence. */
  onStrike(kind: 'shoot' | 'ram' | 'bomb' | 'blast', x1: number, y1: number, x2: number, y2: number): void {
    if (kind === 'bomb') {
      this.onBurst(x2, y2, 0.7);
      return;
    }
    if (kind === 'shoot') this.strikes.push({ x1, y1, x2, y2, age: 0 });
    // A ram lands where the vehicle meets the wall.
    const ix = kind === 'ram' ? (x1 + x2) / 2 : x2;
    const iy = kind === 'ram' ? (y1 + y2) / 2 : y2;
    if (this.effects?.has('shell_burst')) this.effects.play('shell_burst', ix, iy, { size: kind === 'ram' ? 0.45 : 0.22, zBias: 0.3 });
    else if (kind === 'ram') this.bursts.push({ gx: ix, gy: iy, radius: 0.4, age: 0 });
  }

  /** Siege mode: a gun or fence was destroyed. */
  onWrecked(gx: number, gy: number, size: number): void {
    if (this.effects?.has('shell_burst')) this.effects.play('shell_burst', gx, gy, { size: 0.5 + 0.35 * size, zBias: 0.3 });
    else this.bursts.push({ gx, gy, radius: 0.5 * size + 0.3, age: 0 });
  }

  // ---- per frame -----------------------------------------------------------

  private syncFences(): void {
    const fences = this.game.fences;
    if (!fences.length && !this.fenceViews.size) return;
    const { grid } = this.game.map;
    const at = new Set(fences.map((f) => grid.index(f.cx, f.cy)));
    const has = (x: number, y: number) => grid.inBounds(x, y) && at.has(grid.index(x, y));
    const seen = new Set<number>();
    for (const f of fences) {
      seen.add(f.id);
      let view = this.fenceViews.get(f.id);
      if (!view) {
        view = new FenceView(this.art, this.artScale(), f.x, f.y);
        this.objects.addChild(view.node);
        this.fenceViews.set(f.id, view);
      }
      // Walls join their neighbours into one line.
      const mask = (has(f.cx + 1, f.cy) ? PX : 0) | (has(f.cx - 1, f.cy) ? NX : 0) | (has(f.cx, f.cy + 1) ? PY : 0) | (has(f.cx, f.cy - 1) ? NY : 0);
      view.update(f.level, mask);
    }
    for (const [id, view] of this.fenceViews) {
      if (seen.has(id)) continue;
      view.destroy();
      this.fenceViews.delete(id);
    }
  }

  /** Base mode: every building, in its state (whole, hit hard, in ruins, held by the enemy). */
  private syncBuildings(): void {
    const occupied = !!this.game.base?.state.occupied;
    for (const b of this.game.buildings) {
      let view = this.buildingViews.get(b.kind);
      if (!view) {
        view = new BuildingView(b.kind, b.x, b.y, this.art, this.artScale());
        this.objects.addChild(view.node);
        this.buildingViews.set(b.kind, view);
      }
      const state: BuildingState = b.kind === 'hq' && occupied && b.hp <= 0 ? 'occupied' : b.hp <= 0 ? 'rubble' : b.hp < b.maxHp / 2 ? 'damaged' : 'ok';
      view.update(b.level, state, this.paved());
      // Hit hard: a breach burns under a column of smoke; ruins only smoke.
      if (state !== 'ok') {
        this.effects?.hold(`smoke:${b.kind}`, 'smoke_plume', b.x, b.y, { size: 1.4, zBias: 1.5 });
        if (state === 'damaged') this.effects?.hold(`fire:${b.kind}`, 'fire_burn', b.x + 0.3, b.y + 0.3, { size: 0.9, zBias: 1.4 });
      }
    }
  }

  /** The raiding party, while it rides: the defenders' riders (the bikers' art, in the player's colours, until their own is there). */
  private syncRaid(): void {
    const riders = this.game.raiders();
    while (this.raiderViews.length > riders.length) this.raiderViews.pop()!.destroy();
    riders.forEach((r, i) => {
      let view = this.raiderViews[i];
      if (!view) {
        const own = this.art?.manifest.allies?.raiders;
        const def = own ?? this.art?.manifest.enemies?.moto;
        view = this.art && def ? new SpriteEnemyView(this.art, def, own ? 'raiders' : 'moto', this.artScale(), METRES_PER_TILE) : new PlaceholderEnemyView('moto', ENEMIES.moto.radius);
        if (!own) view.node.tint = 0x9fc4ff;
        this.objects.addChild(view.node);
        this.raiderViews[i] = view;
      }
      view.place(r.x, r.y);
      view.setHeading(r.heading);
      view.setHealth(1);
    });
  }

  private syncCommander(alpha: number): void {
    const c = this.game.commander;
    if (!c || c.down) {
      if (this.commanderView) {
        this.commanderView.destroy();
        this.commanderView = null;
      }
      return;
    }
    if (!this.commanderView) {
      const own = this.art?.manifest.allies?.voivode;
      const def = own ?? this.art?.manifest.enemies?.infantry;
      const view = this.art && def ? new SpriteEnemyView(this.art, def, own ? 'voivode' : 'infantry', this.artScale() * 1.15, METRES_PER_TILE) : new PlaceholderEnemyView('infantry', ENEMIES.infantry.radius * 1.2);
      if (!own) view.node.tint = 0xffd27a;
      this.objects.addChild(view.node);
      this.commanderView = view;
    }
    this.commanderView.place(c.px + (c.x - c.px) * alpha, c.py + (c.y - c.py) * alpha);
    this.commanderView.setHeading(c.heading);
    this.commanderView.setHealth(c.hp / c.maxHp);
  }

  private wreckArt(t: Tower): boolean {
    return !!this.art?.level(t.def, t.level + 1)?.states?.wreck;
  }

  /**
   * Where the floating menu of the selection hangs, in CSS px: the footprint's
   * horizontal centre, the top of the object (roughly, art height) and its front corner.
   */
  anchorOf(selection: Selection | null): { x: number; top: number; bottom: number } | null {
    let f: { cx: number; cy: number; size: number; tall: number } | null = null;
    if (selection?.kind === 'building') {
      const b = this.game.building(selection.what);
      if (b) f = { cx: b.cx, cy: b.cy, size: b.size, tall: 1.5 * BUILDING_LOOK_SCALE[b.kind] };
    } else if (selection?.kind === 'tower') {
      const t = this.game.towerById(selection.id);
      if (t) f = { cx: t.cx, cy: t.cy, size: t.size, tall: 1.1 };
    } else if (selection?.kind === 'fence') {
      const fc = this.game.fenceById(selection.id);
      if (fc) f = { cx: fc.cx, cy: fc.cy, size: 1, tall: 0.5 };
    } else if (selection?.kind === 'trap') {
      const tr = this.game.trapById(selection.id);
      if (tr) f = { cx: tr.cx, cy: tr.cy, size: 1, tall: 0.3 };
    } else if (selection?.kind === 'commander') {
      const c = this.game.commander;
      if (c) f = { cx: c.x - 0.5, cy: c.y - 0.5, size: 1, tall: 0.9 };
    } else if (selection?.kind === 'fences') {
      const row = selection.ids.map((id) => this.game.fenceById(id)).filter((x): x is Fence => !!x);
      const mid = [...row].sort((a, b) => a.cx + a.cy - (b.cx + b.cy))[row.length >> 1];
      if (mid) f = { cx: mid.cx, cy: mid.cy, size: 1, tall: 0.5 };
    }
    if (!f) return null;
    const mid = this.gridToScreen(f.cx + f.size / 2, f.cy + f.size / 2);
    const back = this.gridToScreen(f.cx, f.cy);
    const front = this.gridToScreen(f.cx + f.size, f.cy + f.size);
    return { x: mid.x, top: back.y - f.tall * f.size * TILE_H * this.camera.scale, bottom: front.y };
  }

  /** Siege mode: health bars over damaged guns and fences, and enemy shots; in the base, the builders' progress. */
  private drawSiege(g: Graphics, dt: number): void {
    const now = Date.now();
    const speed = this.game.base?.speed ?? 1;
    for (const t of this.game.towers) {
      const view = this.towerViews.get(t.id)?.view;
      if (view) {
        const wreck = isWreck(t);
        view.node.alpha = t.job?.kind === 'build' ? 0.45 : wreck && !this.wreckArt(t) ? 0.85 : 1;
        // A wreck: the art's wreck frame, else the gun burnt dark.
        const drawn = view.setWreck?.(wreck) ?? false;
        view.node.tint = wreck && !drawn ? 0x4a4440 : 0xffffff;
        if (wreck || t.hp < t.maxHp / 2) {
          this.effects?.hold(`smoke:t${t.id}`, 'smoke_plume', t.x, t.y, { size: 0.5 + 0.35 * t.size, zBias: 1 });
          if (!wreck) this.effects?.hold(`fire:t${t.id}`, 'fire_burn', t.x, t.y, { size: 0.3 + 0.25 * t.size, zBias: 0.9 });
        }
      }
      if (!t.job) continue;
      const total = (gunJobSeconds(t.def, t.job.kind === 'build' ? 0 : t.job.kind === 'repair' ? t.level : t.level + 1) * 1000) / speed;
      const f = Math.min(1, Math.max(0, 1 - (t.job.endsAt - now) / total));
      const w = Math.max(26, 14 * t.size);
      const x = isoX(t.x, t.y);
      const y = isoY(t.x, t.y, 0.35 * t.size + 0.4) - 16;
      g.rect(x - w / 2 - 1, y - 1, w + 2, 6).fill({ color: 0x000000, alpha: 0.6 });
      g.rect(x - w / 2, y, w * f, 4).fill(0x5fb4ff);
    }
    const bar = (s: Tower | Fence | Building, size: number, lift: number) => {
      if (s.hp >= s.maxHp) return;
      const f = Math.max(0, s.hp / s.maxHp);
      const w = Math.max(22, 14 * size);
      const x = isoX(s.x, s.y);
      const y = isoY(s.x, s.y, lift) - 8;
      g.rect(x - w / 2 - 1, y - 1, w + 2, 6).fill({ color: 0x000000, alpha: 0.6 });
      g.rect(x - w / 2, y, w * f, 4).fill(f > 0.5 ? 0x7bd36a : f > 0.25 ? 0xe6c14a : 0xe0624f);
    };
    for (const t of this.game.towers) if (!isWreck(t)) bar(t, t.size, 0.35 * t.size + 0.4);
    if (this.game.base) this.drawMarks(g);
    for (const f of this.game.fences) bar(f, 1, FENCE_HEIGHT[Math.min(f.level, 2)]! * 1.2 + 0.1);
    for (const b of this.game.buildings) if (b.hp > 0) bar(b, 3, (b.kind === 'hq' ? 1.4 + 0.18 * b.level : 1.1) * BUILDING_LOOK_SCALE[b.kind]);
    this.strikes = this.strikes.filter((s) => {
      s.age += dt;
      const k = s.age / STRIKE_LIFE;
      if (k >= 1) return false;
      g.moveTo(isoX(s.x1, s.y1), isoY(s.x1, s.y1, 0.25))
        .lineTo(isoX(s.x2, s.y2), isoY(s.x2, s.y2, 0.3))
        .stroke({ width: 1.5, color: 0xff9a5a, alpha: 0.9 * (1 - k), cap: 'round' });
      return true;
    });
  }

  /**
   * Base mode: a veteran's chevrons at the front corner of its footprint, the
   * sealed envelope floating over the muster while the day's order is unread,
   * and a ribbon per star medal by the headquarters.
   */
  private drawMarks(g: Graphics): void {
    const gold = 0xf2c94c;
    for (const t of this.game.towers) {
      const rank = this.game.rank(t);
      if (!rank || isWreck(t)) continue;
      const x = isoX(t.cx + t.size, t.cy + t.size);
      const y = isoY(t.cx + t.size, t.cy + t.size) + 2;
      for (let i = 0; i < rank; i++) {
        const yy = y + i * 4;
        g.moveTo(x - 6, yy).lineTo(x, yy + 4).lineTo(x + 6, yy).stroke({ width: 3.5, color: 0x1a1408, alpha: 0.85, cap: 'round', join: 'round' });
        g.moveTo(x - 6, yy).lineTo(x, yy + 4).lineTo(x + 6, yy).stroke({ width: 2, color: gold, cap: 'round', join: 'round' });
      }
    }
    const muster = this.game.building('muster');
    if (this.marks.envelope && muster && muster.hp > 0) {
      // A gentle bob so it catches the eye.
      const bob = Math.sin(Date.now() / 380) * 2.5;
      const x = isoX(muster.x, muster.y);
      const y = isoY(muster.x, muster.y, 2.1) + bob;
      const w = 22;
      const h = 15;
      g.roundRect(x - w / 2 - 1.5, y - h / 2 - 1.5, w + 3, h + 3, 3).fill({ color: 0x000000, alpha: 0.55 });
      g.roundRect(x - w / 2, y - h / 2, w, h, 2).fill(0xe9dcc0);
      g.moveTo(x - w / 2, y - h / 2).lineTo(x, y + 1).lineTo(x + w / 2, y - h / 2).stroke({ width: 1.4, color: 0x7a6a4a });
      g.circle(x, y + 1, 3.6).fill(0xa8261d);
    }
    const hq = this.game.hq;
    if (this.marks.medals > 0 && hq && hq.hp > 0) {
      const n = Math.min(this.marks.medals, 5);
      const x0 = isoX(hq.cx + hq.size, hq.cy) - 4;
      const y0 = isoY(hq.cx + hq.size, hq.cy, 1.2);
      for (let i = 0; i < n; i++) {
        const x = x0 + i * 8;
        g.rect(x - 2.5, y0 - 8, 5, 7).fill(i % 2 ? 0x2f5aa8 : 0xa8261d);
        g.circle(x, y0 + 1, 3.6).fill({ color: 0x1a1408, alpha: 0.8 });
        g.circle(x, y0 + 1, 2.8).fill(gold);
      }
    }
  }

  /** The build ghost: made again when it moves or changes, gently breathing so it reads as "not built yet". */
  private syncGhost(ghost: Ghost | null, dt: number): void {
    const fences = ghost?.kind === 'fence' ? this.game.fences.length : 0;
    // A trap's picture may still be loading: made again once it is in.
    const ready = ghost?.kind === 'trap' ? !!this.trapGhostTexture(ghost.trap) : true;
    const key = ghost ? JSON.stringify([ghost, fences, ready]) : '';
    if (this.ghost && this.ghost.key !== key) {
      this.ghost.destroy();
      this.ghost = null;
    }
    if (!ghost) return;
    if (!this.ghost) this.ghost = this.makeGhost(ghost, key);
    const gh = this.ghost;
    this.ghostClock += dt || 1 / 60;
    gh.view?.update(dt);
    const bad = ghost.kind === 'gun' && !ghost.ok;
    // Fences and traps are thin: they need more body than a gun to read.
    gh.node.alpha = (ghost.kind === 'gun' ? 0.6 : 0.78) + 0.12 * Math.sin(this.ghostClock * 4);
    gh.node.tint = bad ? 0xff7a6a : 0xffffff;
  }

  private makeGhost(ghost: Ghost, key: string): NonNullable<BoardRenderer['ghost']> {
    // Half grey: most of the colour taken out, a little left so the object is still recognised.
    const grey = new ColorMatrixFilter();
    grey.saturate(-0.65);
    if (ghost.kind === 'gun') {
      const size = TOWERS[ghost.def].size;
      const spec = { tower: ghost.def, level: 1, size, flash: false };
      const view: PixiTowerView = this.art?.level(ghost.def, 1) ? new SpriteTowerView(this.art, spec, METRES_PER_TILE) : new PlaceholderTowerView(spec);
      view.place(ghost.cx + size / 2, ghost.cy + size / 2);
      // Facing the camera, like a gun in a shop window.
      view.setAim(Math.PI / 4);
      view.setPaved?.(this.paved());
      view.node.filters = [grey];
      view.node.zIndex += 0.5;
      this.objects.addChild(view.node);
      return { key, node: view.node, view, destroy: () => view.destroy() };
    }
    // Fences and traps are small from afar: a lit tile under the ghost shows where it goes.
    const tile = new Graphics().poly(diamond(ghost.cx, ghost.cy, ghost.cx + 1, ghost.cy + 1)).fill({ color: PALETTE.valid, alpha: 0.16 }).stroke({ width: 2.5, color: 0xffffff, alpha: 0.9 });
    this.trapArt.addChild(tile);
    if (ghost.kind === 'fence') {
      const { grid } = this.game.map;
      const has = (x: number, y: number) => grid.inBounds(x, y) && !!this.game.fenceAt(x, y);
      const mask = (has(ghost.cx + 1, ghost.cy) ? PX : 0) | (has(ghost.cx - 1, ghost.cy) ? NX : 0) | (has(ghost.cx, ghost.cy + 1) ? PY : 0) | (has(ghost.cx, ghost.cy - 1) ? NY : 0);
      const view = new FenceView(this.art, this.artScale(), ghost.cx + 0.5, ghost.cy + 0.5);
      view.update(0, mask);
      view.node.filters = [grey];
      view.node.zIndex += 0.5;
      this.objects.addChild(view.node);
      return {
        key, node: view.node, view: null, destroy: () => {
          view.destroy();
          tile.destroy();
        },
      };
    }
    const node = new Container();
    const x = isoX(ghost.cx + 0.5, ghost.cy + 0.5);
    const y = isoY(ghost.cx + 0.5, ghost.cy + 0.5);
    const tex = this.trapGhostTexture(ghost.trap);
    if (tex) {
      const s = new Sprite(tex);
      s.anchor.set(tex.defaultAnchor?.x ?? 0.5, tex.defaultAnchor?.y ?? 0.5);
      s.scale.set(this.artScale());
      s.position.set(x, y);
      node.addChild(s);
    } else {
      node.addChild(new Graphics().circle(x, y, TILE_H * 0.32).fill({ color: 0x6a6a6a }).stroke({ width: 2, color: 0xdddddd }));
    }
    node.filters = [grey];
    this.trapArt.addChild(node);
    return {
      key, node, view: null, destroy: () => {
        node.destroy({ children: true });
        tile.destroy();
      },
    };
  }

  /** The armed look of a trap at its research level, once its sheet is loaded. */
  private trapGhostTexture(kind: TrapId): Texture | undefined {
    const def = this.art?.manifest.traps?.[kind];
    if (!def || !this.art) return undefined;
    const level = Math.min(this.game.trapLevel(kind), def.armed.length);
    return this.art.sheetTexture(def.sheet, def.armed[level - 1]!);
  }

  private createTowerView(t: Tower): PixiTowerView {
    const spec = { tower: t.def, level: t.level + 1, size: t.size, flash: this.shotFx(t.def).includes('muzzle_flash') };
    const view = this.art?.level(t.def, t.level + 1) ? new SpriteTowerView(this.art, spec, METRES_PER_TILE) : new PlaceholderTowerView(spec);
    view.place(t.x, t.y);
    view.setAim(t.aim);
    this.objects.addChild(view.node);
    return view;
  }

  private syncTowers(dt: number): void {
    const seen = new Set<number>();
    const paved = this.paved();
    for (const t of this.game.towers) {
      seen.add(t.id);
      let entry = this.towerViews.get(t.id);
      if (!entry) {
        entry = { view: this.createTowerView(t), level: t.level };
        this.towerViews.set(t.id, entry);
      }
      if (entry.level !== t.level) {
        entry.level = t.level;
        entry.view.setLevel(t.level + 1);
      }
      entry.view.setPaved?.(paved);
      entry.view.setAim(t.aim);
      entry.view.setFiring(t.firing);
      entry.view.update(isWreck(t) ? 0 : dt);
    }
    for (const [id, entry] of this.towerViews) {
      if (seen.has(id)) continue;
      entry.view.destroy();
      this.towerViews.delete(id);
    }
  }

  private syncEnemies(alpha: number): void {
    const seen = new Set<number>();
    for (const e of this.game.enemies) {
      seen.add(e.id);
      let entry = this.enemyViews.get(e.id);
      if (!entry) {
        const def = this.art?.manifest.enemies?.[e.def];
        const view: PixiEnemyView = this.art && def ? new SpriteEnemyView(this.art, def, e.def, this.artScale(), METRES_PER_TILE) : new PlaceholderEnemyView(e.def, ENEMIES[e.def].radius);
        entry = { view, kind: e.def, gx: e.x, gy: e.y };
        this.enemyViews.set(e.id, entry);
        this.objects.addChild(view.node);
      }
      entry.gx = e.px + (e.x - e.px) * alpha;
      entry.gy = e.py + (e.y - e.py) * alpha;
      entry.view.place(entry.gx, entry.gy);
      entry.view.setHeading(e.heading);
      entry.view.setHealth(e.hp / e.maxHp);
    }
    for (const [id, { view }] of this.enemyViews) {
      if (seen.has(id)) continue;
      view.destroy();
      this.enemyViews.delete(id);
    }
  }

  private drawOverlay(selection: Selection | null, armed: Armed | null): void {
    const o = this.overlay;
    const game = this.game;
    const { grid } = game.map;
    // Redraw only when something it shows has changed.
    const key = JSON.stringify([selection, armed, game.towers.map((t) => [t.id, t.level]), game.fences.length, game.traps.length, game.openField ? game.arcWidth() : 0, game.hq?.level, game.buildings.map((b) => b.hp > 0)]);
    if (key === this.overlayKey) return;
    this.overlayKey = key;
    o.clear();

    // Open field: mark the stretch of edge the running or next wave comes in from.
    if (game.openField) {
      for (const c of game.activeSpawns()) o.poly(diamond(c.x, c.y, c.x + 1, c.y + 1)).fill({ color: PALETTE.invalid, alpha: 0.28 });
    }

    // While a trap is picked, show the tiles it can go on.
    if (armed && isTrapId(armed)) {
      for (let y = 0; y < grid.rows; y++) {
        for (let x = 0; x < grid.cols; x++) {
          const err = game.trapError(armed, x, y);
          if (err === 'notBuildable' || err === 'occupied') continue;
          o.poly(diamond(x, y, x + 1, y + 1)).stroke({ width: 1, color: PALETTE.valid, alpha: 0.35 });
        }
      }
    } else if (selection?.kind === 'place' || (armed && !selection)) {
    // While a gun is picked for building, show where it can stand.
      for (let y = 0; y < grid.rows; y++) {
        for (let x = 0; x < grid.cols; x++) {
          if (grid.get(x, y) !== 'build' || game.towerAt(x, y) || game.fenceAt(x, y) || game.buildingAt(x, y) || !game.inArea(x, y, 1)) continue;
          o.poly(diamond(x, y, x + 1, y + 1)).stroke({ width: 1, color: PALETTE.gridLine, alpha: 0.22 });
        }
      }
    }

    // The base: the ring the headquarters lets the player build inside.
    if (game.hq && (selection?.kind === 'place' || armed || selection?.kind === 'building')) {
      const r = HQ_LEVELS[game.hq.level]!.radius;
      const hx = HQ_SPOT[0] + BUILDING_SIZE / 2;
      const hy = HQ_SPOT[1] + BUILDING_SIZE / 2;
      const pts: number[] = [];
      for (let i = 0; i <= 64; i++) {
        const a = (i / 64) * Math.PI * 2;
        pts.push(isoX(hx + r * Math.cos(a), hy + r * Math.sin(a)), isoY(hx + r * Math.cos(a), hy + r * Math.sin(a)));
      }
      o.poly(pts).stroke({ width: 2, color: 0xf2c94c, alpha: 0.7 });
    }

    const range = (gx: number, gy: number, radius: number, minRadius = 0) => {
      const rx = (radius * TILE_W) / Math.SQRT2;
      o.ellipse(isoX(gx, gy), isoY(gx, gy), rx, rx / 2).fill({ color: PALETTE.range, alpha: 0.1 }).stroke({ width: 2, color: PALETTE.range, alpha: 0.6 });
      if (minRadius > 0) {
        const mr = (minRadius * TILE_W) / Math.SQRT2;
        o.ellipse(isoX(gx, gy), isoY(gx, gy), mr, mr / 2).stroke({ width: 1.5, color: PALETTE.invalid, alpha: 0.5 });
      }
    };

    if (selection?.kind === 'building') {
      const b = game.building(selection.what);
      if (b) {
        // Round the building as it shows (smaller than its plot, but for the headquarters).
        const h = (b.size * Math.min(1, BUILDING_LOOK_SCALE[b.kind])) / 2;
        o.poly(diamond(b.x - h, b.y - h, b.x + h, b.y + h)).stroke({ width: 2.5, color: PALETTE.range, alpha: 0.9 });
      }
    }

    if (selection?.kind === 'place') {
      const def = TOWERS[selection.def];
      const ok = game.canBuildAt(selection.def, selection.cx, selection.cy);
      const d = diamond(selection.cx, selection.cy, selection.cx + def.size, selection.cy + def.size);
      const color = ok ? PALETTE.valid : PALETTE.invalid;
      if (ok) range(selection.cx + def.size / 2, selection.cy + def.size / 2, def.levels[0].range, 'minRange' in def ? def.minRange : 0);
      o.poly(d).fill({ color, alpha: 0.3 }).stroke({ width: 2.5, color, alpha: 0.95 });
    } else if (selection?.kind === 'tower') {
      const t = game.towerById(selection.id);
      if (t) {
        const def = TOWERS[t.def];
        range(t.x, t.y, game.levelOf(t).range, 'minRange' in def ? def.minRange : 0);
        o.poly(diamond(t.cx, t.cy, t.cx + t.size, t.cy + t.size)).stroke({ width: 2.5, color: PALETTE.hover, alpha: 0.9 });
      }
    } else if (selection?.kind === 'fence') {
      const f = game.fenceById(selection.id);
      if (f) o.poly(diamond(f.cx, f.cy, f.cx + 1, f.cy + 1)).stroke({ width: 2.5, color: PALETTE.hover, alpha: 0.9 });
    } else if (selection?.kind === 'trap') {
      const tr = game.trapById(selection.id);
      if (tr) o.poly(diamond(tr.cx, tr.cy, tr.cx + 1, tr.cy + 1)).stroke({ width: 2.5, color: PALETTE.hover, alpha: 0.9 });
    } else if (selection?.kind === 'commander') {
      const c = game.commander;
      if (c && !c.down) {
        range(c.x, c.y, COMMANDER.range);
        // Where he was sent, while he walks there.
        if (Math.hypot(c.tx - c.x, c.ty - c.y) > 0.1) o.circle(isoX(c.tx, c.ty), isoY(c.tx, c.ty), 5).fill({ color: PALETTE.hover, alpha: 0.9 });
      }
    } else if (selection?.kind === 'fences') {
      for (const id of selection.ids) {
        const f = game.fenceById(id);
        if (f) o.poly(diamond(f.cx, f.cy, f.cx + 1, f.cy + 1)).fill({ color: PALETTE.hover, alpha: 0.18 }).stroke({ width: 2, color: PALETTE.hover, alpha: 0.9 });
      }
    }
  }

  /** Traps: stand-in drawings until they have art; a spent one is faded; tar shows its patch (alight when burning). */
  /**
   * The rendered picture of a trap, and of its tar pool, when the art has them:
   * the look of its research level, or the spent one. False while the art is
   * missing or loading, so the caller draws the stand-in.
   */
  private drawTrapArt(tr: Game['traps'][number], seen: Set<number>): { trap: boolean; pool: boolean } {
    const def = this.art?.manifest.traps?.[tr.kind];
    if (!def || !this.art) return { trap: false, pool: false };
    const level = Math.min(this.game.trapLevel(tr.kind), def.armed.length);
    // Paved ground: the trap with a rim of torn setts, once that sheet is in.
    const paved = this.paved() ? def.paved : undefined;
    const tex =
      (paved && this.art.sheetTexture(paved.sheet, tr.armed ? paved.armed[Math.min(level, paved.armed.length) - 1]! : paved.spent)) ||
      this.art.sheetTexture(def.sheet, tr.armed ? def.armed[level - 1]! : def.spent);
    const poolTex = tr.patch > 0 && def.pool ? this.art.sheetTexture(def.sheet, def.pool) : undefined;
    if (!tex) return { trap: false, pool: false };
    seen.add(tr.id);
    let views = this.trapSprites.get(tr.id);
    if (!views) {
      views = { trap: new Sprite(), pool: null };
      this.trapArt.addChild(views.trap);
      this.trapSprites.set(tr.id, views);
    }
    const x = isoX(tr.x, tr.y);
    const y = isoY(tr.x, tr.y);
    if (poolTex) {
      if (!views.pool) {
        views.pool = new Sprite();
        this.trapArt.addChildAt(views.pool, 0);
      }
      const pool = views.pool;
      pool.texture = poolTex;
      pool.anchor.set(poolTex.defaultAnchor?.x ?? 0.5, poolTex.defaultAnchor?.y ?? 0.5);
      // The frame spans frameM metres; the patch spreads to its radius (in tiles) as it grows.
      const across = 2 * (TRAPS.tar.radius ?? 1) * Math.min(1, 0.4 + tr.patch) * METRES_PER_TILE;
      pool.scale.set(this.artScale() * (across / (def.frameM ?? across)));
      pool.position.set(x, y);
      pool.tint = tr.burning > 0 ? 0xffb070 : 0xffffff;
      pool.visible = true;
    } else if (views.pool) views.pool.visible = false;
    const s = views.trap;
    s.texture = tex;
    s.anchor.set(tex.defaultAnchor?.x ?? 0.5, tex.defaultAnchor?.y ?? 0.5);
    s.scale.set(this.artScale());
    s.position.set(x, y);
    // A spent barrel has spilled: its pool stands for it.
    s.visible = tr.armed || tr.kind !== 'tar' || tr.patch <= 0 || !poolTex;
    return { trap: true, pool: !!poolTex };
  }

  private drawTraps(): void {
    const g = this.trapLayer;
    g.clear();
    const seen = new Set<number>();
    for (const tr of this.game.traps) {
      const x = isoX(tr.x, tr.y);
      const y = isoY(tr.x, tr.y);
      const a = tr.armed ? 1 : 0.45;
      const art = this.drawTrapArt(tr, seen);
      if (tr.patch > 0) {
        const rx = (((TRAPS.tar.radius ?? 1) * TILE_W) / Math.SQRT2) * Math.min(1, 0.4 + tr.patch);
        if (!art.pool) g.ellipse(x, y, rx, rx / 2).fill({ color: 0x15110c, alpha: 0.7 });
        if (tr.burning > 0) {
          const f = 0.8 + 0.2 * Math.sin(this.game.time * 25 + tr.id);
          g.ellipse(x, y - 2, rx * 0.85 * f, (rx / 2) * 0.85 * f).fill({ color: 0xff7a22, alpha: 0.45 });
          g.ellipse(x, y - 3, rx * 0.5 * f, (rx / 4) * f).fill({ color: 0xffd060, alpha: 0.5 });
        }
      }
      if (art.trap) continue;
      switch (tr.kind) {
        case 'mine':
          g.ellipse(x, y, 9, 4.5).fill({ color: 0x3a3a30, alpha: a }).stroke({ width: 1, color: 0x1c1c16, alpha: a });
          g.circle(x, y - 2, 2).fill({ color: tr.armed ? 0xc23a2a : 0x555555, alpha: a });
          break;
        case 'pit':
          g.poly(diamond(tr.cx + 0.12, tr.cy + 0.12, tr.cx + 0.88, tr.cy + 0.88)).fill({ color: 0x2a2116, alpha: 0.9 * a });
          for (let i = -1; i <= 1; i++) g.moveTo(x + i * 7, y + 2).lineTo(x + i * 7, y - 6).stroke({ width: 2, color: 0x9a7a4a, alpha: a });
          break;
        case 'leg':
          g.ellipse(x, y, 10, 5).stroke({ width: 2, color: 0x6c7076, alpha: a });
          for (let i = -2; i <= 2; i++) g.moveTo(x + i * 4, y - 3).lineTo(x + i * 4, y + 3).stroke({ width: 1, color: 0x9ca0a6, alpha: a });
          break;
        case 'tar':
          if (tr.armed) {
            g.ellipse(x, y, 7, 3.5).fill({ color: 0x000000, alpha: 0.25 });
            g.roundRect(x - 6, y - 15, 12, 15, 3).fill({ color: 0x5a3c22 }).stroke({ width: 1, color: 0x2a1a0e });
            g.moveTo(x - 6, y - 11).lineTo(x + 6, y - 11).moveTo(x - 6, y - 4).lineTo(x + 6, y - 4).stroke({ width: 1, color: 0x2a2a2a });
          } else if (tr.patch <= 0) g.ellipse(x, y, 8, 4).fill({ color: 0x15110c, alpha: 0.35 });
          break;
      }
    }
    for (const [id, views] of this.trapSprites) {
      if (seen.has(id)) continue;
      views.trap.destroy();
      views.pool?.destroy();
      this.trapSprites.delete(id);
    }
  }

  /** Height flyers are drawn at, in tiles: the airship's own when its art is in. */
  private flyHeight(): number {
    const m = this.art?.manifest.enemies?.drone?.flightHeightM;
    return m ? m / METRES_PER_TILE : FLY_HEIGHT;
  }

  /**
   * Put a round's rendered picture at a point of its flight: the frame for its
   * heading (bolts) or the next tumbling frame (stones). False while the art
   * is not loaded, so the caller draws the stand-in.
   */
  private drawRound(id: number, o: ShotOrigin, gx: number, gy: number, h: number, heading: number): boolean {
    const r = o.round;
    if (!r || !this.art) return false;
    const n = r.def.headings ? frameForAim(heading, r.def.frames) : Math.floor((o.age - o.delay) * r.def.fps) % r.def.frames;
    const tex = this.art.sheetTexture(r.sheet, `${r.animation}_${String(n).padStart(2, '0')}`);
    if (!tex) return false;
    let sprite = this.roundSprites.get(id);
    if (!sprite) {
      sprite = new Sprite();
      sprite.anchor.set(0.5);
      sprite.scale.set(this.artScale());
      this.rounds.addChild(sprite);
      this.roundSprites.set(id, sprite);
    }
    sprite.texture = tex;
    sprite.position.set(isoX(gx, gy), isoY(gx, gy, h));
    return true;
  }

  private drawShots(alpha: number, dt: number): void {
    const g = this.shots;
    g.clear();
    // Steel bees' trails: faint puffs that spread and thin out where the bees have flown.
    this.beeSmoke = this.beeSmoke.filter((q) => (q.age += dt) < PUFF_LIFE);
    for (const q of this.beeSmoke) {
      const k = q.age / PUFF_LIFE;
      g.circle(q.x, q.y - 4 * k, 1.6 + 4 * k).fill({ color: q.color, alpha: 0.26 * (1 - k) * (1 - k) });
    }
    const live = new Set<number>();
    for (const p of this.game.projectiles) {
      live.add(p.id);
      const o = this.shotOrigins.get(p.id) ?? { dx: 0, dy: 0, h: 0.3, delay: 0, age: 0, t0: 0 };
      const st = p.pt + (p.t - p.pt) * alpha;
      // A round still in the sling: wait for the arm, then cover the rest of the flight in the time left.
      o.age += dt;
      if (o.age < o.delay) {
        o.t0 = st;
        continue;
      }
      const t = o.t0 > 0 ? Math.max(0, (st - o.t0) / (1 - o.t0)) : st;
      // The simulation fires from the gun's centre; visibly the round leaves the muzzle.
      let gx: number;
      let gy: number;
      if (o.t0 > 0) {
        gx = p.ox + (p.tx - p.ox) * t + o.dx * (1 - t);
        gy = p.oy + (p.ty - p.oy) * t + o.dy * (1 - t);
      } else {
        gx = p.px + (p.x - p.px) * alpha + o.dx * (1 - t);
        gy = p.py + (p.y - p.py) * alpha + o.dy * (1 - t);
      }
      if (p.kind === 'shell') {
        const lob = Math.hypot(p.tx - p.ox, p.ty - p.oy) * 0.22;
        const h = o.h + (0 - o.h) * t + 4 * lob * t * (1 - t);
        g.ellipse(isoX(gx, gy), isoY(gx, gy), 3.5, 1.75).fill({ color: 0x000000, alpha: 0.22 });
        if (!this.drawRound(p.id, o, gx, gy, h, Math.atan2(p.ty - p.oy, p.tx - p.ox))) g.circle(isoX(gx, gy), isoY(gx, gy, h), 2.6).fill(PALETTE.shell);
      } else {
        // Rounds at a flyer climb to it.
        const hit = this.game.enemies.find((e) => e.id === p.targetId)?.air ? this.flyHeight() : HIT_HEIGHT;
        let h = o.h + (hit - o.h) * t;
        let prev: [number, number, number] | undefined;
        if (o.bee) {
          const fx = p.tx - gx;
          const fy = p.ty - gy;
          const fl = Math.hypot(fx, fy) || 1;
          const left = fl / Math.max(1e-3, p.speed);   // seconds to the target
          const f = beeFigure(p.id, o.age - o.delay, left);
          gx += (fx / fl) * f.ahead - (fy / fl) * f.side;
          gy += (fy / fl) * f.ahead + (fx / fl) * f.side;
          h = Math.max(0.05, h + f.up);
          prev = o.last;
          o.last = [gx, gy, h];
        }
        const x = isoX(gx, gy);
        const y = isoY(gx, gy, h);
        if (o.bee && (!o.puffAt || Math.hypot(x - o.puffAt[0], y - o.puffAt[1]) > PUFF_STEP_PX) && this.beeSmoke.length < PUFF_MAX) {
          this.beeSmoke.push({ x, y, age: 0, color: BEE_SMOKE[o.bee - 1] ?? 0xffffff });
          o.puffAt = [x, y];
        }
        const dx = isoX(p.tx, p.ty) - x;
        const dy = isoY(p.tx, p.ty, hit) - y;
        const d = Math.hypot(dx, dy) || 1;
        if (o.bee) {
          // A short trail behind the bee, and a glow round the bees that glow.
          const tx = prev ? isoX(prev[0], prev[1]) : isoX(p.px, p.py);
          const ty = prev ? isoY(prev[0], prev[1], prev[2]) : isoY(p.px, p.py, h);
          const tl = Math.hypot(x - tx, y - ty) || 1;
          const k = Math.min(1, 9 / tl);
          g.moveTo(x - (x - tx) * k, y - (y - ty) * k).lineTo(x, y).stroke({ width: 1.4, color: BEE_TRAIL[o.bee - 1] ?? 0xffffff, alpha: 0.3, cap: 'round' });
          const glow = BEE_GLOW[o.bee - 1];
          if (glow) g.circle(x, y, 4).fill({ color: glow, alpha: 0.35 });
        }
        if (o.round) {
          g.ellipse(isoX(gx, gy), isoY(gx, gy), 4, 2).fill({ color: 0x000000, alpha: 0.25 });
          // A bee faces the way it is flying right now (its figure included).
          const heading = prev && Math.hypot(gx - prev[0], gy - prev[1]) > 1e-4 ? Math.atan2(gy - prev[1], gx - prev[0]) : Math.atan2(p.ty - gy, p.tx - gx);
          if (this.drawRound(p.id, o, gx, gy, h, heading)) continue;
        }
        const ux = dx / d;
        const uy = dy / d;
        if (p.kind === 'rocket') {
          // A firework: a sparking trail behind a bright head.
          g.moveTo(x - ux * 18, y - uy * 18).lineTo(x, y).stroke({ width: 3, color: 0xff9a3c, alpha: 0.55, cap: 'round' });
          g.circle(x, y, 2.4).fill({ color: 0xfff1b0, alpha: 0.95 });
        } else if (p.kind === 'disc') {
          g.ellipse(isoX(gx, gy), isoY(gx, gy), 4, 2).fill({ color: 0x000000, alpha: 0.25 });
          g.ellipse(x, y, 5, 2.5).fill({ color: 0x9aa39a }).stroke({ width: 1, color: 0x3c4430 });
        } else if (p.kind === 'dart') {
          g.moveTo(x - ux * 5, y - uy * 5).lineTo(x, y).stroke({ width: 1.2, color: 0xe8d27a, alpha: 0.95, cap: 'round' });
        } else if (p.hook) {
          // Harpoon: a pale line trailing back to the gun.
          const tw = this.game.towerById(p.towerId);
          if (tw) g.moveTo(isoX(tw.x, tw.y), isoY(tw.x, tw.y, o.h)).lineTo(x, y).stroke({ width: 1, color: 0xdfe6e0, alpha: 0.5 });
          g.moveTo(x - ux * 12, y - uy * 12).lineTo(x, y).stroke({ width: 2.5, color: 0xcfd6d0, alpha: 0.95, cap: 'round' });
        } else {
          const len = Math.min(d, 16);
          g.moveTo(x - ux * len, y - uy * len).lineTo(x, y).stroke({ width: 2, color: PALETTE.tracer, alpha: 0.9, cap: 'round' });
        }
      }
    }
    this.drawVolleys(g, live);
    for (const [id, sprite] of this.roundSprites) {
      if (live.has(id)) continue;
      sprite.destroy();
      this.roundSprites.delete(id);
    }
    for (const id of this.shotOrigins.keys()) if (!live.has(id)) this.shotOrigins.delete(id);
    if (this.game.mode === 'siege') this.drawSiege(g, dt);

    // Greek fire: a jet of flame from the siphon to its target (rendered when the art has it).
    for (const t of this.game.towers) {
      if (!t.firing) continue;
      const target = this.game.enemies.find((e) => e.id === t.targetId);
      if (!target) continue;
      const m = this.towerViews.get(t.id)?.view.muzzle();
      const mx = m?.gx ?? t.x;
      const my = m?.gy ?? t.y;
      const mh = (m?.heightM ?? 1) / METRES_PER_TILE;
      const heat = Math.min(1, t.heat / 3);
      if (t.def === 'glass') {
        // Devil's glass: a thin, hard beam of sunlight that sharpens as it focuses.
        const focus = Math.min(1, t.heat / ((TOWERS.glass as TowerDef).focus || 0.5));
        const bx0 = isoX(mx, my);
        const by0 = isoY(mx, my, mh);
        const bx1 = isoX(target.x, target.y);
        const by1 = isoY(target.x, target.y, target.air ? this.flyHeight() : HIT_HEIGHT);
        g.moveTo(bx0, by0).lineTo(bx1, by1).stroke({ width: 6 * (1.4 - focus), color: 0xfff3c0, alpha: 0.25 * focus, cap: 'round' });
        g.moveTo(bx0, by0).lineTo(bx1, by1).stroke({ width: 1.6, color: 0xffffff, alpha: 0.5 + 0.5 * focus, cap: 'round' });
        g.circle(bx1, by1, 2 + 4 * focus).fill({ color: 0xfff3c0, alpha: 0.7 * focus });
        continue;
      }
      if (this.shotFx(t.def).includes('fire_stream')) {
        const a = Math.atan2(target.y - my, target.x - mx);
        const len = Math.hypot(target.x - mx, target.y - my);
        const shown = this.effects?.hold(`flame:${t.id}`, 'fire_stream', mx, my, {
          height: mh * RISE,
          rotation: screenAngle(a),
          lengthPx: groundLengthPx(len, a),
          size: 0.7 + 0.3 * heat,
          zBias: 0.4,
        });
        if (shown) continue;
      }
      const x0 = isoX(mx, my);
      const y0 = isoY(mx, my, mh);
      const x1 = isoX(target.x, target.y);
      const y1 = isoY(target.x, target.y, HIT_HEIGHT);
      const flicker = 0.75 + 0.25 * Math.sin(this.game.time * 40 + t.id);
      g.moveTo(x0, y0).lineTo(x1, y1).stroke({ width: 9 * flicker, color: 0xd9531e, alpha: 0.35 + 0.25 * heat, cap: 'round' });
      g.moveTo(x0, y0).lineTo(x1, y1).stroke({ width: 4 * flicker, color: 0xffc04a, alpha: 0.8, cap: 'round' });
      g.circle(x1, y1, 6 + 6 * heat * flicker).fill({ color: 0xff8a2a, alpha: 0.5 });
    }

    // Railgun charge: a glow at the muzzle building up over the last moments before the slug.
    for (const t of this.game.towers) {
      if (!t.targetId || !this.shotFx(t.def).includes('rail_charge')) continue;
      const k = 1 - Math.min(1, t.cooldown / RAIL_CHARGE);
      if (k <= 0) continue;
      const m = this.towerViews.get(t.id)?.view.muzzle();
      if (!m) continue;
      const h = m.heightM / METRES_PER_TILE;
      const shown = this.effects?.hold(`charge:${t.id}`, 'rail_charge', m.gx, m.gy, {
        height: h * RISE,
        size: 0.4 + 0.6 * k,
        zBias: depth(t.x, t.y) - depth(m.gx, m.gy) + 0.01,
      });
      if (shown) continue;
      const x = isoX(m.gx, m.gy);
      const y = isoY(m.gx, m.gy, h);
      const pulse = 0.85 + 0.15 * Math.sin(this.game.time * 30 + t.id);
      g.circle(x, y, (3 + 7 * k) * pulse).fill({ color: 0x7fd4ff, alpha: 0.35 * k });
      g.circle(x, y, (1.5 + 2.5 * k) * pulse).fill({ color: 0xffffff, alpha: 0.6 * k });
    }

    // Railgun traces.
    this.rails = this.rails.filter((r) => {
      r.age += dt;
      const k = r.age / RAIL_LIFE;
      if (k >= 1) return false;
      const a = [isoX(r.x1, r.y1), isoY(r.x1, r.y1, 0.35)] as const;
      const b = [isoX(r.x2, r.y2), isoY(r.x2, r.y2, 0.35)] as const;
      g.moveTo(a[0], a[1]).lineTo(b[0], b[1]).stroke({ width: 8 * (1 - k), color: 0x7fd4ff, alpha: 0.5 * (1 - k), cap: 'round' });
      g.moveTo(a[0], a[1]).lineTo(b[0], b[1]).stroke({ width: 2.5, color: 0xffffff, alpha: 1 - k, cap: 'round' });
      return true;
    });

    // Dazzle lamp: the lit cone on the ground fades out quickly.
    this.flashes = this.flashes.filter((f) => {
      f.age += dt;
      const k = f.age / FLASH_LIFE;
      if (k >= 1) return false;
      const steps = 10;
      g.moveTo(isoX(f.x, f.y), isoY(f.x, f.y));
      for (let i = 0; i <= steps; i++) {
        const a = f.aim - f.cone + (2 * f.cone * i) / steps;
        g.lineTo(isoX(f.x + Math.cos(a) * f.range, f.y + Math.sin(a) * f.range), isoY(f.x + Math.cos(a) * f.range, f.y + Math.sin(a) * f.range));
      }
      g.closePath().fill({ color: 0xfffbe0, alpha: (f.big ? 0.55 : 0.35) * (1 - k) });
      return true;
    });

    // Ricochet: a short grey streak along each glance.
    this.glances = this.glances.filter((r) => {
      r.age += dt;
      const k = r.age / GLANCE_LIFE;
      if (k >= 1) return false;
      g.moveTo(isoX(r.x1, r.y1), isoY(r.x1, r.y1, HIT_HEIGHT)).lineTo(isoX(r.x2, r.y2), isoY(r.x2, r.y2, HIT_HEIGHT)).stroke({ width: 2, color: 0xc8cfc8, alpha: 0.8 * (1 - k), cap: 'round' });
      return true;
    });

    // Stunned enemies: a small ring of light above them.
    for (const e of this.game.enemies) {
      if (!e.alive || e.stun <= 0) continue;
      const v = this.enemyViews.get(e.id);
      const ex = v?.gx ?? e.x;
      const ey = v?.gy ?? e.y;
      const h = (e.air ? this.flyHeight() : HIT_HEIGHT) + 0.5;
      const spin = this.game.time * 6 + e.id;
      for (let i = 0; i < 3; i++) {
        const a = spin + (i * 2 * Math.PI) / 3;
        g.circle(isoX(ex, ey) + Math.cos(a) * 6, isoY(ex, ey, h) + Math.sin(a) * 2.5, 1.6).fill({ color: 0xfff1a0, alpha: 0.9 });
      }
    }

    // Shell bursts: a quick flash, then dust spreading over the blast circle.
    this.bursts = this.bursts.filter((b) => {
      b.age += dt;
      const k = b.age / BURST_LIFE;
      if (k >= 1) return false;
      const x = isoX(b.gx, b.gy);
      const y = isoY(b.gx, b.gy);
      const rx = ((b.radius * TILE_W) / Math.SQRT2) * (0.35 + 0.65 * Math.sqrt(k));
      g.ellipse(x, y, rx, rx / 2).fill({ color: PALETTE.dust, alpha: 0.45 * (1 - k) });
      g.ellipse(x, y, rx, rx / 2).stroke({ width: 2, color: PALETTE.dust, alpha: 0.7 * (1 - k) });
      if (k < 0.3) g.circle(x, y - 6, 14 * (1 - k / 0.3) + 4).fill({ color: PALETTE.blast, alpha: 0.9 * (1 - k / 0.3) });
      return true;
    });
  }

  /**
   * Draw one frame. `alpha` interpolates between the last two sim steps.
   * `armed` is the gun picked in the build menu, if any.
   */
  render(alpha: number, selection: Selection | null, armed: Armed | null, dtSeconds: number, ghost: Ghost | null = null): void {
    this.applyCamera();
    // The headquarters has gone up (or down) a tier: lay the new ground.
    const tier = this.tier();
    if (tier !== this.groundTierNow) {
      this.groundTierNow = tier;
      void this.loadGround();
    }
    this.syncTowers(dtSeconds);
    this.syncFences();
    if (this.game.hq) this.syncBuildings();
    this.syncStrike();
    this.syncEnemies(alpha);
    this.syncRaid();
    this.syncCommander(alpha);
    this.drawOverlay(selection, armed);
    this.drawTraps();
    this.drawShots(alpha, dtSeconds);
    this.effects?.update(dtSeconds);
    this.syncGhost(ghost, dtSeconds);

    // Floating texts rise and fade; they live in screen space so they stay crisp at any zoom.
    this.floatTexts = this.floatTexts.filter((f) => {
      f.age += dtSeconds;
      f.h += dtSeconds * 1.2;
      const p = this.gridToScreen(f.gx, f.gy, f.h);
      f.node.position.set(p.x, p.y);
      f.node.alpha = Math.max(0, 1 - f.age / FLOAT_LIFE);
      if (f.age >= FLOAT_LIFE) {
        f.node.destroy();
        return false;
      }
      return true;
    });
  }
}
