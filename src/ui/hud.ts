import { t, type MessageKey } from '../i18n';
import { FENCE_LEVELS, gunHp, TOWER_IDS, TOWERS, type Targeting, type TowerDef, type TowerId, type TowerLevel } from '../sim/content';
import { isWreck, type ActionResult, type Building, type Fence, type Game, type Structure, type Tower } from '../sim/game';
import { armedGun, type Armed, type Selection } from '../render/boardRenderer';
import { isTrapId, TRAP_IDS, TRAPS, trapOpen, type TrapId } from '../sim/traps';
import { writeTrapAuto } from '../trapPrefs';
import { arsenalGuns, BASE_RULES, buildingHp, builders, gunJobSeconds, HQ_LEVELS, jobError, jobPrice, LAB_LEVELS, maxBuildingLevel, TREASURY_LEVELS, type BaseState, type BuildingKind, type JobError } from '../sim/base';
import { formatDuration } from './lab';
import { writeAimPrefs } from '../aimPrefs';
import { hqBrings, roman } from '../sim/research';
import type { AbilityId } from '../sim/abilities';
import { COMMANDER, commanderLevel, isDown, skillsAt, SKILL_IDS, SKILLS, toNextLevel } from '../sim/commander';
import { readCommander } from '../commanderStore';
import { RESERVE } from '../sim/waves';
import { BRANCH_LEVEL, BRANCHES, type BranchMod } from '../sim/branches';
import { medalsFor, STARS, type Order, type OrderState } from '../sim/progress';

/** A finished mission: stars won and what they, a medal and the daily order paid. */
export interface MissionResult {
  stars: number;
  /** Best on this level before the battle. */
  before: number;
  starGold: number;
  /** Gold of each medal this battle completed. */
  medals: number[];
  medalCount: number;
  /** Gold the daily order paid, 0 when it did not finish now. */
  order: number;
  /** The challenge fought, and the gold its first win paid (0 when not won or won before). */
  challenge?: { id: string; gold: number };
}

/** A veteran rank's name (0 = private). */
export const rankName = (rank: number): string => t(`rank.${Math.max(0, Math.min(4, rank))}` as MessageKey);

/** Stars as a row of three (filled and empty). */
export function starRow(n: number, cls = 'stars'): string {
  return `<span class="${cls}" aria-label="${t('stars.label', { n })}">${[1, 2, 3].map((i) => `<i class="${i <= n ? 'on' : ''}">★</i>`).join('')}</span>`;
}

/** How an attack on the base (or the battle to win the headquarters back) ended. */
export interface BaseResult {
  kind: 'won' | 'broken' | 'fell' | 'retakeWon' | 'retakeLost';
  /** Gold the defence added to the treasury. */
  bonus: number;
  /** Units holding the headquarters, or the level it came back at (1-based). */
  n: number;
}

/** What the HUD needs of the player's base (the game's hub). */
export interface BaseHud {
  /** The saved base: attack number, building jobs, the buildings' levels. */
  state(): BaseState;
  startJob(what: BuildingKind): JobError | null;
  /** Rough strength of the defence and of the coming attack. */
  strength(): { you: number; enemy: number };
  /** Once the battle is over: how it went. */
  result(): BaseResult | null;
  /** Building timers run this many times faster (testing builds). */
  speed: number;
  /** The next level of each mission kind (the muster). */
  missions(): { path: number; arc: number };
  startMission(mode: 'path' | 'arc', level: number): void;
  openLevels(): void;
  /** The attack was provoked: the raid rides out. */
  provoked(): void;
  /** Just before an attack (or the retaking) starts: the base is set up afresh and its replay begins. */
  beforeAttack(): void;
  /** The headquarters' chronicle: the last battles to watch again. */
  openChronicle(): void;
  /** Today's order at the muster: what it asks, how far along, what it pays. */
  order(): { order: Order; state: OrderState; reward: number };
  /** Stars on all mission levels, and medals earned. */
  stars(): { total: number; medals: number };
}

/**
 * Actions that first open a step sheet: what the choice costs and brings,
 * so the last tap is made knowing it (and the small menus stay small).
 */
const STEP_ACTIONS = new Set(['upgrade', 'sell', 'rebuildGun', 'job', 'provoke', 'liberate', 'rowUp', 'rowSell']);
type Step = { action: string; def?: string };

const FENCE_HP = FENCE_LEVELS.map((l) => l.hp);

const JOB_ERR: Record<JobError, MessageKey> = { maxLevel: 'reason.maxLevel', hqLevel: 'reason.labOverHq', running: 'reason.running', noBuilder: 'reason.noBuilder', noGold: 'reason.noMoney', occupied: 'reason.occupiedHq', inBattle: 'reason.inBattle' };

/** Icons drawn in line with the HUD's own (24×24, stroked). */
const ICON = {
  volley: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 21c3-9 8-14 15-16"/><path d="M14 4.5l4 .5-.5 4"/><circle cx="18" cy="18" r="3"/><path d="M18 13v2M18 21v2M13 18h2M21 18h2"/></svg>',
  bugle: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 10v4h3l9 5V5L6 10z"/><path d="M18 9a4 4 0 0 1 0 6M20.5 7a7 7 0 0 1 0 10"/></svg>',
  gear: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="3.2"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/></svg>',
  arsenal: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="7"/><path d="M12 2v5M12 17v5M2 12h5M17 12h5"/></svg>',
  pause: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/></svg>',
  info: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.2v.6"/></svg>',
  up: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 13l7-7 7 7M5 19l7-7 7 7"/></svg>',
  hammer: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M13 7l4 4M4 20l9-9M10 4.5l3-1.5 7 7-1.5 3z"/></svg>',
  wrench: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14.5 4a5 5 0 0 0 5.5 5.5L10 19.5a2.1 2.1 0 0 1-3-3L17 6.5"/><path d="M14.5 4a5 5 0 0 0-5 6"/></svg>',
  clock: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><path d="M12 7v5l3.5 2"/></svg>',
  swords: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4l11 11M20 4L9 15M13 17l4 4M11 17l-4 4M15 15l2 2M9 15l-2 2"/></svg>',
  flag: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 21V4M6 4h11l-2.5 4L17 12H6"/></svg>',
  tiles: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5zM3 13l9 5 9-5"/></svg>',
  flask: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 3h6M10 3v6l-5.5 9.5A1.7 1.7 0 0 0 6 21h12a1.7 1.7 0 0 0 1.5-2.5L14 9V3M7.5 15h9"/></svg>',
  road: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 3L4 21M16 3l4 18M12 4v3M12 10.5v3M12 17v3"/></svg>',
  bow: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3c9 3 9 15 0 18M5 3v18M5 12h15M17 9l3 3-3 3"/></svg>',
  list: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6h11M9 12h11M9 18h11M4.5 6h.01M4.5 12h.01M4.5 18h.01"/></svg>',
  scroll: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4h11v13a3 3 0 0 1-3 3H6a3 3 0 0 1-3-3v-1h11v1a3 3 0 0 0 3 3M7 4a2 2 0 0 0-2 2v10M10 8h5M10 12h5"/></svg>',
  cannon: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 14l13-6 2 4-13 6zM16 8l4-2M7 17.5a3 3 0 1 0 5 0"/></svg>',
  fence: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 21V7l2-3 2 3v14M15 21V7l2-3 2 3v14M3 11h18M3 17h18"/></svg>',
  trap: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 15h18M5 15l1.5-4 1.5 4 1.5-4 1.5 4 1.5-4 1.5 4 1.5-4 1.5 4 1.5-4 1 4M6 19h12"/></svg>',
  close: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>',
};

/** Small icons for the stat bars of the upgrade steps and building sheets. */
const STAT_ICON = {
  damage: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.5c2.8 2.6 4 5.6 4 8.5v8.5H8V11c0-2.9 1.2-5.9 4-8.5z"/><path d="M8 15.5h8M10 19.5v2M14 19.5v2"/></svg>',
  dps: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 18a8.5 8.5 0 1 1 17 0"/><path d="M12 18l4.5-6.5"/><circle cx="12" cy="18" r="1.4"/><path d="M6.5 12.5l1.2.8M12 8v1.5M17.5 12.5l-1.2.8"/></svg>',
  rate: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6l7 6-7 6M13 6l7 6-7 6"/></svg>',
  range: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4"/><path d="M12 1.5v3M12 19.5v3M1.5 12h3M19.5 12h3"/></svg>',
  splash: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4M5 5l2.8 2.8M16.2 16.2 19 19M5 19l2.8-2.8M16.2 7.8 19 5"/></svg>',
  flame: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 22c4 0 7-2.8 7-7 0-4.5-4-6.5-4-11-2.5 1.5-4 4-4 6.5C9.5 9 9 8 9 6.5 6.5 8.5 5 11.5 5 15c0 4.2 3 7 7 7z"/></svg>',
  hp: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s-8-4.6-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 10c0 6.4-8 11-8 11z"/></svg>',
  radius: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 9V3h6M21 9V3h-6M3 15v6h6M21 15v6h-6"/><rect x="9" y="9" width="6" height="6"/></svg>',
  tree: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="6" cy="5" r="2"/><circle cx="6" cy="19" r="2"/><circle cx="18" cy="12" r="2"/><path d="M6 7v10M6 12h10"/></svg>',
  slots: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 3h6M10 3v6l-5.5 9.5A1.7 1.7 0 0 0 6 21h12a1.7 1.7 0 0 0 1.5-2.5L14 9V3"/></svg>',
  gold: '<svg viewBox="0 0 24 24" aria-hidden="true"><ellipse cx="12" cy="7" rx="7" ry="3"/><path d="M5 7v5c0 1.7 3.1 3 7 3s7-1.3 7-3V7M5 12v5c0 1.7 3.1 3 7 3s7-1.3 7-3v-5"/></svg>',
};

/** 1 → I, 11 → XI. */
const romanN = (n: number) => ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII'][n] ?? String(n);

/** One stat bar: icon, short name, value now with the gain, and a bar filled to now (gain in green) against the best level. */
type StatBar = { ico: string; label: string; now: number; next?: number; max: number; digits?: number; of?: boolean };

/** A sheet over the base, opened from a building's bar: its full description, or a list too long for the bar. */
type SheetKind = 'info' | 'traps' | 'ground' | 'order';

export interface HudCallbacks {
  getSelection(): Selection | null;
  /** Screen point (CSS px) the selection's floating menu hangs from. */
  anchor(): { x: number; top: number; bottom: number } | null;
  setSelection(sel: Selection | null): void;
  /** Gun (or, in siege mode, fence) picked in the build menu, if any. */
  getArmed(): Armed | null;
  setArmed(def: Armed | null): void;
  /** CSS for a small picture of a gun, or '' when there is no art for it. */
  towerIcon(def: TowerId): string;
  getSpeed(): number;
  setSpeed(speed: number): void;
  /** Start over, on the given map level (default: the current one); in the base, the base as it stands. */
  restart(level?: number): void;
  openArsenal(): void;
  openLab(): void;
  /** Back to the base from a mission. */
  toBase(): void;
  /** Gold this battle has put in the research treasury so far. */
  banked(): number;
  /** A finished mission's stars; null while it runs and in the base. */
  missionResult(): MissionResult | null;
  /** The player's base, when this battle is fought at it. */
  base(): BaseHud | null;
  /** Stop the battle and open the pause screen (sound, graphics, language, install); in the base, the settings. */
  pause(): void;
  /** A build, upgrade or repair went through. */
  done?(): void;
  /** The grounds the art has (by tier), which the headquarters has unlocked, and the one laid now. */
  grounds?(): { tier: number; fromHq: number; open: boolean; on: boolean }[];
  /** Lay a ground the headquarters has unlocked. */
  setGround?(tier: number): void;
  /** The ability waiting for a tap on the board (the headquarters' strike, the second bugle), if any. */
  getAiming?(): AbilityId | null;
  setAiming?(a: AbilityId | null): void;
  /** Whether the battle just over can be watched again. */
  hasReplay?(): boolean;
  /** Watch the battle just over again. */
  watchReplay?(): void;
}

const SPEEDS = [1, 2, 3];

const escapeHtml = (s: string) => s.replace(/[&<>"]/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[ch]!);

/**
 * DOM overlay: top bar (gold, lives, wave, speed, language) and a bottom sheet
 * whose content follows the current selection. DOM keeps text crisp and
 * accessible on phones; the canvas only draws the board.
 */
export class Hud {
  private readonly top: HTMLElement;
  private readonly panel: HTMLElement;
  private readonly float: HTMLElement;
  private lastFloat = '';
  /**
   * The floating menu's placing, kept while the same thing stays picked so the
   * menu does not jump as numbers in it change (a gun firing, the bottom bar
   * growing): which selection, which side of it, and the largest size it has had.
   */
  private floatFor = '';
  private floatSide: 'below' | 'above' | null = null;
  private floatMin = { w: 0, h: 0 };
  private floatMaxY = Infinity;
  /** The step sheet before a weighty choice (upgrade, sell, provoke...), when one is open. */
  private step: Step | null = null;
  /** Base mode: the small bar of the tapped building (Clash of Clans style) and the sheet it opens. */
  private readonly bbar: HTMLElement;
  private lastBbar = '';
  private readonly sheet: HTMLElement;
  private lastSheet = '';
  /** What the open sheet is about, so a redraw of the same sheet (numbers ticking in battle) does not pop it in again. */
  private sheetKey = '';
  private sheetOpen: { kind: SheetKind; what: BuildingKind } | null = null;
  private readonly toast: HTMLElement;
  private readonly endScreen: HTMLElement;
  private lastTop = '';
  private lastPanel = '';
  private lastEnd = '';
  private toastTimer = 0;

  constructor(
    root: HTMLElement,
    private game: Game,
    private readonly cb: HudCallbacks,
  ) {
    root.innerHTML = `
      <header class="hud-top" id="hud-top"></header>
      <div class="toast" id="toast" role="status" aria-live="polite"></div>
      <section class="hud-panel" id="hud-panel"></section>
      <section class="hud-float" id="hud-float" hidden></section>
      <section class="hud-bbar" id="hud-bbar" hidden></section>
      <div class="hud-sheet" id="hud-sheet" hidden></div>
      <div class="end-screen" id="end-screen" hidden></div>`;
    this.bbar = root.querySelector('#hud-bbar')!;
    this.sheet = root.querySelector('#hud-sheet')!;
    // A tap on the dimmed base round the sheet closes it.
    this.sheet.addEventListener('click', (ev) => {
      if (ev.target === this.sheet) {
        if (this.step) this.step = null;
        else this.sheetOpen = null;
        this.update();
      }
    });
    this.top = root.querySelector('#hud-top')!;
    this.panel = root.querySelector('#hud-panel')!;
    this.float = root.querySelector('#hud-float')!;
    this.toast = root.querySelector('#toast')!;
    this.endScreen = root.querySelector('#end-screen')!;
    root.addEventListener('click', (ev) => {
      const btn = (ev.target as HTMLElement).closest<HTMLButtonElement>('button[data-action]');
      if (btn && !btn.disabled) this.onAction(btn.dataset.action!, btn.dataset.def);
    });
  }

  /** Start the given map level (from the level list). */
  restartAt(level: number): void {
    this.cb.restart(level);
    this.update();
  }

  setGame(game: Game): void {
    this.game = game;
    this.invalidate();
  }

  invalidate(): void {
    // Something no render produces, so the next update redraws (and hides an empty end screen).
    this.lastTop = this.lastPanel = this.lastEnd = this.lastFloat = this.lastBbar = this.lastSheet = '\0';
  }

  /** Height in CSS px the HUD covers at the top and bottom; the board fits between. */
  insets(): { top: number; bottom: number } {
    return { top: this.top.getBoundingClientRect().bottom, bottom: window.innerHeight - this.panel.offsetTop };
  }

  showToast(text: string): void {
    this.toast.textContent = text;
    this.toast.classList.add('show');
    window.clearTimeout(this.toastTimer);
    this.toastTimer = window.setTimeout(() => this.toast.classList.remove('show'), 1800);
  }

  showResult(r: ActionResult): void {
    if (r.ok) {
      this.cb.done?.();
      return;
    }
    const key: Partial<Record<typeof r.reason, MessageKey>> = { noMoney: 'reason.noMoney', maxLevel: 'reason.maxLevel', levelLocked: 'reason.levelLocked', blocks: 'reason.blocks', notBuildable: 'hint.notBuildable', occupied: 'reason.occupied', noBuilder: 'reason.noBuilder', busy: 'reason.busy', noArsenal: 'reason.noArsenal', wreck: 'reason.wreck', trapCap: 'reason.trapCap', armed: 'reason.armed', gunCap: 'reason.gunCap', inBattle: 'reason.inBattle', challenge: 'reason.challenge', notReady: 'reason.notReady' };
    if (r.reason === 'trapHq') {
      const armed = this.cb.getArmed();
      this.showToast(t('reason.trapHq', { n: armed && isTrapId(armed) ? TRAPS[armed].hq : 2 }));
      return;
    }
    if (r.reason === 'notBuildable' && isTrapId(this.cb.getArmed())) {
      this.showToast(t('reason.trapCell'));
      return;
    }
    if (r.reason === 'locked') {
      this.showToast(t('reason.locked'));
      return;
    }
    const k = key[r.reason];
    if (k) this.showToast(t(k));
  }

  update(): void {
    const g = this.game;
    const speed = this.cb.getSpeed();
    const base = this.cb.base();
    const fighting = g.phase === 'wave' || (g.wave > 0 && g.phase === 'build') || g.raidTime !== null;
    let top: string;
    if (base) {
      const st = base.state();
      const free = Math.max(0, g.freeBuilders());
      const where = g.retake ? t('building.hq') : t('base.attack', { n: g.level });
      top = `
        <button class="stat" data-action="sel" data-def="treasury" title="${t('building.treasury')}"><span class="ico ico-gold" aria-hidden="true"></span><b>${g.money}</b></button>
        <div class="stat" title="${t('base.builders', { free, total: builders(st) })}"><span class="ico ico-hammer" aria-hidden="true"></span><b>${free}/${builders(st)}</b></div>
        ${fighting ? `<div class="stat wave"><span>${where}</span><span>${g.raidTime !== null && g.wave <= 1 && g.phase !== 'wave' ? t('hud.raid') : t('hud.wave', { n: g.wave, total: g.totalWaves })}</span></div>` : ''}
        <div class="spacer"></div>
        ${fighting ? `<button class="chip" data-action="speed" aria-label="${t('action.speed')}">${speed}×</button>` : ''}
        <button class="chip chip-ico" data-action="pause" aria-label="${t('action.settings')}" title="${t('action.settings')}">${ICON.gear}</button>`;
    } else {
      top = `
        <div class="stat" title="${t('hud.money')}"><span class="ico ico-gold" aria-hidden="true"></span><b>${g.money}</b></div>
        <div class="stat" title="${t('hud.lives')}"><span class="ico ico-heart" aria-hidden="true"></span><b>${g.lives}</b></div>
        <div class="stat wave"><span>${t(g.mode === 'arc' ? 'hud.arc' : 'hud.path', { n: g.level })}</span><span>${t('hud.wave', { n: g.wave, total: g.totalWaves })}</span>${g.challenge ? `<span class="hud-challenge">${t(`challenge.${g.challenge}`)}</span>` : ''}</div>
        <div class="spacer"></div>
        ${g.phase === 'build' ? `<button class="chip chip-ico" data-action="arsenal" aria-label="${t('arsenal.title')}" title="${t('arsenal.title')}">${ICON.arsenal}</button>` : ''}
        <button class="chip" data-action="speed" aria-label="${t('action.speed')}">${speed}×</button>
        <button class="chip chip-ico pause-btn" data-action="pause" aria-label="${t('action.pause')}" title="${t('action.pause')}">${ICON.pause}</button>`;
    }
    if (top !== this.lastTop) {
      this.top.innerHTML = top;
      this.lastTop = top;
    }

    const panel = this.panelHtml();
    if (panel !== this.lastPanel) {
      this.panel.innerHTML = panel;
      this.lastPanel = panel;
    }

    const selKey = JSON.stringify(this.cb.getSelection());
    if (selKey !== this.floatFor) {
      this.floatFor = selKey;
      this.floatSide = null;
      this.floatMin = { w: 0, h: 0 };
      this.floatMaxY = Infinity;
    }
    // The end card owns the screen: no floating menu over it.
    const fl = g.phase === 'won' || g.phase === 'lost' ? '' : this.floatHtml();
    if (fl !== this.lastFloat) {
      const fresh = this.float.hidden || !this.lastFloat;
      this.float.innerHTML = fl ? `<div class="float-card">${fl}</div>` : '';
      this.float.hidden = !fl;
      // Pop in only when it first appears, not on every redraw.
      if (fl && fresh) {
        this.float.classList.remove('pop');
        void this.float.offsetWidth;
        this.float.classList.add('pop');
      }
      this.lastFloat = fl;
    }
    // In the base at peace the panel only holds a hint: tuck it away while a menu is open, and while it is empty.
    const quiet = !!base && g.phase === 'build' && g.wave === 0 && g.raidTime === null;
    this.panel.classList.toggle('tucked', (!!fl && quiet) || (!!base && panel === ''));
    this.place();

    const bb = this.bbarHtml();
    if (bb !== this.lastBbar) {
      const fresh = this.bbar.hidden || !this.lastBbar;
      this.bbar.innerHTML = bb;
      this.bbar.hidden = !bb;
      if (bb && fresh) {
        this.bbar.classList.remove('pop');
        void this.bbar.offsetWidth;
        this.bbar.classList.add('pop');
      }
      this.lastBbar = bb;
    }
    if (bb) {
      // Over the bottom panel when it shows, else just above the screen's edge.
      const top = this.panel.getBoundingClientRect().top;
      this.bbar.style.bottom = `${Math.max(0, Math.round(window.innerHeight - top)) + 10}px`;
    }
    const sh = this.step ? this.stepHtml() : this.sheetHtml();
    if (sh !== this.lastSheet) {
      const key = this.step
        ? `step:${this.step.action}:${this.step.def ?? ''}:${selKey}`
        : `sheet:${this.sheetOpen?.kind ?? ''}:${this.sheetOpen?.what ?? ''}`;
      const fresh = this.sheet.hidden || !this.lastSheet || key !== this.sheetKey;
      // Keep the reader's scroll place when only the numbers change.
      const scroll = fresh ? 0 : (this.sheet.querySelector('.sheet-card')?.scrollTop ?? 0);
      this.sheet.innerHTML = sh;
      this.sheet.hidden = !sh;
      this.lastSheet = sh;
      this.sheetKey = sh ? key : '';
      // Pop in only when it first opens, not on every shot that changes a number in it.
      this.sheet.classList.remove('pop');
      if (sh && fresh) {
        void this.sheet.offsetWidth;
        this.sheet.classList.add('pop');
      } else if (scroll) {
        const card = this.sheet.querySelector('.sheet-card');
        if (card) card.scrollTop = scroll;
      }
    }

    const result = base?.result() ?? null;
    let end = '';
    if (base && result && (g.phase === 'won' || g.phase === 'lost')) {
      const head: Record<BaseResult['kind'], string> = {
        won: t('end.baseWon'),
        broken: t('end.baseBroken'),
        fell: t('end.baseLost'),
        retakeWon: t('end.retakeWon'),
        retakeLost: t('end.retakeLost'),
      };
      const text: Record<BaseResult['kind'], string> = {
        won: t('end.summary', { n: g.wave }),
        broken: t('end.baseBrokenText'),
        fell: t('end.hqHeld', { n: result.n }),
        retakeWon: t('end.retakeWonText', { n: result.n }),
        retakeLost: t('end.retakeLostText', { n: result.n }),
      };
      end = `<div class="end-card">
           <h2>${head[result.kind]}</h2>
           <p>${text[result.kind]}</p>
           ${result.bonus > 0 ? `<p class="end-banked"><span class="ico ico-gold" aria-hidden="true"></span>${t('end.baseBonus', { n: result.bonus })}</p>` : ''}
           <button class="btn primary" data-action="restart">${t('action.toBase')}</button>
           ${this.cb.hasReplay?.() ? `<button class="btn" data-action="replay">${t('replay.watch')}</button>` : ''}
         </div>`;
    } else if (!base && (g.phase === 'won' || g.phase === 'lost')) {
      const mr = this.cb.missionResult();
      const extras: string[] = [];
      if (mr && mr.starGold > 0) extras.push(`<p class="end-banked"><span class="ico ico-gold" aria-hidden="true"></span>${t('end.starGold', { n: mr.starGold, k: mr.stars - mr.before })}</p>`);
      for (const gold of mr?.medals ?? []) extras.push(`<p class="end-medal">${t('end.medal', { n: gold })}</p>`);
      if (mr?.challenge && g.phase === 'won') extras.push(`<p class="end-banked"><span class="ico ico-gold" aria-hidden="true"></span>${mr.challenge.gold > 0 ? t('end.challenge', { n: mr.challenge.gold, name: t(`challenge.${mr.challenge.id}` as MessageKey) }) : t('end.challengeAgain', { name: t(`challenge.${mr.challenge.id}` as MessageKey) })}</p>`);
      if (mr && mr.order > 0) extras.push(`<p class="end-banked"><span class="ico ico-gold" aria-hidden="true"></span>${t('end.order', { n: mr.order })}</p>`);
      end = `<div class="end-card">
           ${g.phase === 'won' && mr ? starRow(mr.stars, 'stars end-stars') : ''}
           <h2>${t(g.phase === 'won' ? 'end.won' : 'end.lost')}</h2>
           <p>${t('end.summary', { n: g.phase === 'won' ? g.wave : Math.max(0, g.wave - 1) })}</p>
           ${g.phase === 'won' && mr && mr.stars < 3 ? `<p class="end-hint">${t(mr.stars < 2 ? 'stars.hint2' : 'stars.hint3')}</p>` : ''}
           <p class="end-banked"><span class="ico ico-gold" aria-hidden="true"></span>${t('end.banked', { n: this.cb.banked() })}</p>
           ${extras.join('')}
           ${g.phase === 'won' ? `<button class="btn primary" data-action="next">${t(g.mode === 'arc' ? 'mission.arc' : 'mission.path', { n: g.level + 1 })}</button>` : ''}
           <button class="btn${g.phase === 'won' ? '' : ' primary'}" data-action="restart">${t(g.phase === 'won' ? 'action.restart' : 'action.retry')}</button>
           <button class="btn" data-action="toBase">${t('action.toBase')}</button>
           ${this.cb.hasReplay?.() ? `<button class="btn" data-action="replay">${t('replay.watch')}</button>` : ''}
         </div>`;
    }
    if (end !== this.lastEnd) {
      this.endScreen.innerHTML = end;
      this.endScreen.hidden = !end;
      this.lastEnd = end;
    }
  }

  private panelHtml(): string {
    const g = this.game;
    const base = this.cb.base();
    const sel = this.cb.getSelection();
    const armed = this.cb.getArmed();
    let body: string;

    if (sel?.kind === 'place') {
      const lvl: TowerLevel = g.levelStats(sel.def, 0);
      const ok = g.canBuildAt(sel.def, sel.cx, sel.cy);
      body = `
        <div class="row">
          ${this.iconHtml(sel.def)}
          <div class="info">
            <div class="title">${escapeHtml(t(`tower.${sel.def}`))}</div>
            ${this.statsHtml(g.defOf(sel.def), lvl)}
          </div>
          <div class="actions">
            <button class="btn primary" data-action="build" ${ok && g.money >= g.buildCost(sel.def) ? '' : 'disabled'}>
              ${t('action.build')}<span class="cost"><span class="ico ico-gold"></span>${g.buildCost(sel.def)}</span>
            </button>
            <button class="btn" data-action="cancel">${t('action.cancel')}</button>
          </div>
        </div>`;
    } else if (base) {
      // The base: no build bar; the arsenal sends guns and fences. A picked one is placed with a tap.
      const mend = g.repairAllCost();
      // Nothing picked: no hint (the buildings explain themselves when tapped), so the panel may stay away.
      const hint = armed === 'fence' ? t('hint.fence', { cost: g.fenceCost() }) : isTrapId(armed) ? t('hint.trap', { cost: TRAPS[armed].cost }) : armedGun(armed) ? t('hint.place', { name: t(`tower.${armedGun(armed)!}`) }) : '';
      const lostPct = Math.round(g.lostShare() * 100);
      const maxPct = Math.round(BASE_RULES.lossShare * 100);
      // Destroyed so far, against the line where the attack stops.
      const lost = g.phase === 'wave'
        ? `<div class="lossbar" title="${escapeHtml(t('base.lost', { n: lostPct, max: maxPct }))}">${ICON.flag}<i style="--hp:${Math.min(100, (lostPct / maxPct) * 100).toFixed(1)}%"></i><b>${lostPct}%<small>/${maxPct}%</small></b></div>`
        : '';
      const mendRow = mend > 0 || lost ? `<div class="base-row">${lost}${mend > 0 && g.phase !== 'won' && g.phase !== 'lost' ? `<button class="chip" data-action="repairAll" ${g.money <= 0 ? 'disabled' : ''}>${t('action.repairAll')}<span class="cost"><span class="ico ico-gold"></span>${mend}</span></button>` : ''}</div>` : '';
      body = hint || mendRow
        ? `<div class="picker base-idle">
        ${hint ? `<div class="base-row">
          <p class="hint">${escapeHtml(hint)}</p>
          ${armed ? `<button class="chip" data-action="cancel">${t('action.cancel')}</button>` : ''}
        </div>` : ''}
        ${mendRow}
      </div>`
        : '';
    } else {
      // Build menu: one card per gun; the picked one stays armed for placing.
      // Only the guns this map level allows.
      const cards = TOWER_IDS.filter((id) => g.isUnlocked(id)).map((id) => {
        const cost = g.buildCost(id);
        return `
          <button class="card${armed === id ? ' armed' : ''}${g.money < cost || !g.kindAllowed(id) ? ' poor' : ''}" data-action="pick" data-def="${id}" aria-pressed="${armed === id}">
            ${this.iconHtml(id)}
            <span class="card-name">${escapeHtml(t(`tower.${id}`))}</span>
            <span class="cost"><span class="ico ico-gold"></span>${cost}</span>
          </button>`;
      }).join('');
      const gun = armedGun(armed);
      const hint = isTrapId(armed) ? t('hint.trap', { cost: TRAPS[armed].cost }) : gun ? t('hint.place', { name: t(`tower.${gun}`) }) : t('hint.pick');
      body = `<div class="picker"><div class="cards">${cards}${this.trapCardsHtml()}</div><p class="hint">${escapeHtml(hint)}</p></div>`;
    }

    // In the base the attack is provoked (or the headquarters retaken) from the headquarters; the button only runs the waves after.
    const waveBtn = base && (g.wave === 0 || g.phase === 'won' || g.phase === 'lost')
      ? ''
      : g.phase === 'build' && g.raidTime === null
      ? g.breakLeft !== null
        ? `<button class="btn go" data-action="wave">${t('action.callWave', { n: g.wave + 1, s: Math.ceil(g.breakLeft) })}${g.earlyGoldNow() > 0 ? `<span class="cost"><span class="ico ico-gold"></span>+${g.earlyGoldNow()}</span>` : ''}</button>`
        : `<button class="btn go" data-action="wave">${t('action.startWave', { n: g.wave + 1 })}</button>`
      : `<button class="btn go" disabled>${t('action.waveRunning')}</button>`;
    const extra = this.abilitiesHtml() + this.previewHtml();
    // Missions: before the first wave the reserve can be called on, beside the start button.
    const reserve = !base && g.wave === 0 && g.phase === 'build' ? this.reserveHtml() : '';
    if (!body && !waveBtn && !extra) return '';
    return `<div class="panel-body">${body}</div>${extra}${reserve && waveBtn ? `<div class="wave-row">${reserve}${waveBtn}</div>` : `${reserve}${waveBtn}`}`;
  }

  /** The next wave, unit by unit, while the player waits for it (flyers and bosses marked). */
  private previewHtml(): string {
    const g = this.game;
    if (this.cb.base() && g.wave === 0) return '';
    const rows = g.wavePreview();
    if (!rows.length) return '';
    const units = rows
      .map((r) => `<span class="wp-unit${r.air ? ' air' : ''}${r.boss ? ' boss' : ''}">${r.boss ? '☠ ' : r.air ? '✈ ' : ''}<b>${r.count}</b> ${escapeHtml(t(`enemy.${r.enemy}` as MessageKey))}</span>`)
      .join('');
    return `<div class="wave-preview"><span class="wp-head">${t('hud.nextWave')}</span>${units}</div>`;
  }

  /** The headquarters' strike and the second bugle: ready, reloading (with the time left), or waiting for a tap on the board. */
  private abilitiesHtml(): string {
    const g = this.game;
    if (g.phase === 'won' || g.phase === 'lost' || (g.phase === 'build' && g.wave === 0)) return '';
    const open = (['volley', 'bugle'] as const).filter((id) => g.abilityOpen(id));
    if (!open.length) return '';
    const aiming = this.cb.getAiming?.() ?? null;
    const mmss = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
    const btns = open
      .map((id) => {
        const left = Math.ceil(g.abilityLeft(id));
        const on = aiming === id;
        return `<button class="btn ability${on ? ' armed' : ''}${left <= 0 ? ' ready' : ''}" data-action="ability" data-def="${id}" aria-pressed="${on}" ${g.canUse(id) || on ? '' : 'disabled'}>
          <span class="ab-ico">${ICON[id]}</span><span class="ab-name">${t(`ability.${id}`)}</span>${left > 0 ? `<span class="ab-cd">${mmss(left)}</span>` : ''}
        </button>`;
      })
      .join('');
    const hint = aiming ? `<p class="hint ab-hint">${t(`ability.${aiming}.aim`)}</p>` : '';
    return `<div class="abilities">${btns}</div>${hint}`;
  }

  /**
   * Hang the floating menu under its object (above it when the bottom panel is
   * in the way), kept inside the screen, with its pointer aimed at the object.
   */
  private place(): void {
    if (this.float.hidden) return;
    const a = this.cb.anchor();
    if (!a) {
      this.float.style.visibility = 'hidden';
      return;
    }
    this.float.style.visibility = '';
    // Never shrink while the same thing is picked: changing numbers would make it twitch.
    const card = this.float.firstElementChild as HTMLElement | null;
    if (card) {
      card.style.minWidth = `${this.floatMin.w}px`;
      card.style.minHeight = `${this.floatMin.h}px`;
    }
    const w = this.float.offsetWidth;
    const h = this.float.offsetHeight;
    this.floatMin = { w: Math.max(this.floatMin.w, card?.offsetWidth ?? 0), h: Math.max(this.floatMin.h, card?.offsetHeight ?? 0) };
    const gap = 14;
    const minY = this.top.getBoundingClientRect().bottom + 6;
    // The bottom bar grows and shrinks in battle (losses, repair-all): go by the tallest it has been.
    this.floatMaxY = Math.min(this.floatMaxY, this.panel.getBoundingClientRect().top - 6);
    const maxY = this.floatMaxY;
    const fitsBelow = a.bottom + gap + h <= maxY;
    const fitsAbove = a.top - gap - h >= minY;
    // Keep the side it opened on while it still fits there.
    const below = this.floatSide === 'above' ? !fitsAbove && fitsBelow : fitsBelow || !fitsAbove;
    this.floatSide = below ? 'below' : 'above';
    let y = below ? a.bottom + gap : a.top - gap - h;
    y = Math.max(minY, Math.min(y, maxY - h));
    const x = Math.max(8, Math.min(a.x - w / 2, window.innerWidth - w - 8));
    this.float.classList.toggle('above', !below);
    this.float.style.setProperty('--ax', `${Math.round(Math.max(18, Math.min(a.x - x, w - 18)))}px`);
    this.float.style.transform = `translate3d(${Math.round(x)}px, ${Math.round(y)}px, 0)`;
  }

  /** The floating menu under the picked gun, fence or building; empty when nothing is picked. */
  private floatHtml(): string {
    const g = this.game;
    const sel = this.cb.getSelection();
    let body = '';
    if (sel?.kind === 'fence' && g.fenceById(sel.id)) {
      const f = g.fenceById(sel.id)!;
      const up = g.fenceUpgradeCost(f);
      body = `
        <div class="row">
          <span class="gun-ico fence-ico fence-${f.level}" aria-hidden="true"></span>
          <div class="info">
            <div class="title">${escapeHtml(t(`fence.${f.level}` as MessageKey))}</div>
            ${this.hpMini(f.hp, f.maxHp)}
          </div>
          <div class="actions">
            ${up === null
              ? `<button class="btn" disabled>${t('fence.max')}</button>`
              : g.inBattle
              ? `<button class="btn" disabled>${t('battle.noUpgrade')}</button>`
              : `<button class="btn primary" data-action="fenceUp" ${g.money < up ? 'disabled' : ''}>${escapeHtml(t(`fence.${f.level + 1}` as MessageKey))}<span class="cost"><span class="ico ico-gold"></span>${up}</span></button>`}
            ${this.repairHtml(f)}
            ${g.fenceRow(f.id).length > 1 ? `<button class="btn" data-action="fenceRow">${t('fence.row', { n: g.fenceRow(f.id).length })}</button>` : ''}
            <button class="btn" data-action="fenceSell">${t('action.sell')}<span class="cost">+${g.fenceSellValue(f)}</span></button>
          </div>
        </div>`;
    } else if (sel?.kind === 'fences') {
      const row = sel.ids.map((id) => g.fenceById(id)).filter((x): x is Fence => !!x);
      const level = Math.min(...row.map((f) => f.level));
      const ups = row.filter((f) => f.level === level && g.fenceUpgradeCost(f) !== null);
      const upCost = ups.reduce((a, f) => a + (g.fenceUpgradeCost(f) ?? 0), 0);
      const sell = row.reduce((a, f) => a + g.fenceSellValue(f), 0);
      body = `
        <div class="row">
          <span class="gun-ico fence-ico fence-${level}" aria-hidden="true"></span>
          <div class="info">
            <div class="title">${escapeHtml(t('fence.rowTitle', { name: t(`fence.${level}` as MessageKey), n: row.length }))}</div>
          </div>
          <div class="actions">
            ${ups.length
              ? `<button class="btn primary" data-action="rowUp" ${g.money < upCost ? 'disabled' : ''}>${escapeHtml(t('fence.rowUp', { name: t(`fence.${level + 1}` as MessageKey) }))}<span class="cost"><span class="ico ico-gold"></span>${upCost}</span></button>`
              : `<button class="btn" disabled>${t('fence.max')}</button>`}
            <button class="btn" data-action="rowSell">${t('fence.rowSell')}<span class="cost">+${sell}</span></button>
          </div>
        </div>`;
    } else if (sel?.kind === 'trap' && g.trapById(sel.id)) {
      const tr = g.trapById(sel.id)!;
      const def = TRAPS[tr.kind];
      body = `
        <div class="row">
          <span class="gun-ico trap-ico trap-${tr.kind}" aria-hidden="true"></span>
          <div class="info">
            <div class="title">${escapeHtml(t(`trap.${tr.kind}`))} · ${tr.armed ? t('trap.armed') : t('trap.spent')}</div>
            <div class="stats ichips"><span class="ichip" title="${escapeHtml(t('trap.title'))}">${ICON.trap}<b>${g.traps.length}/${g.trapLimit}</b></span></div>
          </div>
          <div class="actions">
            ${tr.armed ? '' : `<button class="btn primary" data-action="trapRecharge" ${g.money < def.recharge || tr.patch > 0 ? 'disabled' : ''}>${t('trap.recharge')}<span class="cost"><span class="ico ico-gold"></span>${def.recharge}</span></button>`}
            <button class="btn" data-action="trapAuto" aria-pressed="${g.trapAuto}">${g.trapAuto ? t('trap.auto') : t('trap.autoOff')}</button>
            <button class="btn" data-action="trapSell">${t('action.sell')}<span class="cost">+${g.trapSellValue(tr)}</span></button>
          </div>
        </div>`;
    } else if (sel?.kind === 'commander' && g.commander && !g.commander.down) {
      const c = g.commander;
      const skills = c.skills.map((sk) => {
        const wait = c.ready[sk];
        return `<button class="btn${wait > 0 ? '' : ' primary'}" data-action="skill" data-def="${sk}" ${wait > 0 || g.phase !== 'wave' ? 'disabled' : ''}>${escapeHtml(t(`commander.skill.${sk}`))}${wait > 0 ? `<span class="cost">${Math.ceil(wait)} s</span>` : ''}</button>`;
      }).join('');
      body = `
        <div class="row">
          <div class="info">
            <div class="title">${t('commander.name')} · ${t('tower.level', { n: c.level })}</div>
            <div class="stats muted"><span>${t('stat.hp')} <b>${Math.ceil(c.hp)}/${c.maxHp}</b></span>${c.forwardLeft > 0 ? `<span>${t('commander.skill.forward')} ${Math.ceil(c.forwardLeft)} s</span>` : ''}</div>
            <div class="stats muted"><span>${escapeHtml(t('commander.moveHint'))}</span></div>
          </div>
          <div class="actions">${skills}</div>
        </div>`;
    } else if (sel?.kind === 'tower' && g.towerById(sel.id) && isWreck(g.towerById(sel.id)!)) {
      const tower = g.towerById(sel.id)!;
      const cost = g.rebuildCost(tower);
      body = `
        <div class="row">
          <div class="info">
            ${this.nameLv(t(`tower.${tower.def}`), tower.level + 1, ` <span class="lvp bad">${escapeHtml(t('stat.wreck'))}</span>`)}
            ${tower.job ? `<div class="stats job"><span>${t('building.inWork', { time: formatDuration((tower.job.endsAt - Date.now()) / 1000) })}</span></div>` : ''}
          </div>
          <div class="actions">
            ${tower.job ? '' : `<button class="btn primary" data-action="rebuildGun" ${g.money < cost ? 'disabled' : ''}>${t('building.rebuildIt')}<span class="cost"><span class="ico ico-gold"></span>${cost}</span></button>`}
            <button class="btn" data-action="sell">${t('action.sell')}<span class="cost">+${g.sellValue(tower)}</span></button>
          </div>
        </div>`;
    } else if (sel?.kind === 'tower' && g.towerById(sel.id)) {
      // Small: name, health and the buttons; the numbers come in the step each button opens.
      const tower = g.towerById(sel.id)!;
      const up = g.upgradeCost(tower);
      const rank = g.rank(tower);
      const gate = g.levelGate(tower);
      // The headquarters finished rising during this attack: its levels count once the attack is over.
      const hqReady = gate?.kind === 'hq' && (this.cb.base()?.state().buildings.hq.level ?? -1) + 1 >= gate.hq;
      const why =
        up === null || tower.job
          ? ''
          : gate?.kind === 'hq'
          ? t(hqReady ? 'why.levelAfter' : 'why.levelHq', { n: tower.level + 2, h: gate.hq, now: g.hqLevelNow() + 1 })
          : gate
          ? t('why.levelLab', { n: tower.level + 2 })
          : '';
      body = `
        <div class="row">
          <div class="info">
            ${this.nameLv(t(`tower.${tower.def}`), tower.level + 1, `${this.branchTag(tower)}${rank ? ` <span class="lvp rank" title="${escapeHtml(rankName(rank))}">${'›'.repeat(rank)}</span>` : ''}`)}
            ${tower.job ? `<div class="stats job"><span>${ICON.clock}${tower.job.kind === 'build' ? '' : `${romanN(tower.level + 2)} · `}${formatDuration((tower.job.endsAt - Date.now()) / 1000)}</span></div>` : ''}
            ${g.mode === 'siege' ? this.hpMini(tower.hp, tower.maxHp) : ''}
            ${this.aimHtml(tower)}
          </div>
          <div class="actions">
            ${up === null
              ? `<button class="btn" disabled>${t('tower.maxLevel')}</button>`
              : tower.job
              ? `<button class="btn" disabled>${t('action.upgrade')}</button>`
              : gate?.kind === 'hq'
              ? `<button class="btn" disabled>${t(hqReady ? 'tower.levelAfter' : 'tower.levelHq', { n: tower.level + 2, h: gate.hq })}</button>`
              : gate
              ? `<button class="btn" data-action="lab">${t('tower.levelLocked', { n: tower.level + 2 })}</button>`
              : tower.level + 1 === BRANCH_LEVEL
              ? this.branchPickHtml(tower, up)
              : `<button class="btn primary" data-action="upgrade">${t('action.upgrade')}<span class="cost"><span class="ico ico-gold"></span>${up}</span>${g.inBattle ? `<span class="xtag" title="${escapeHtml(t('why.battlePrice', { x: BASE_RULES.battleUpgrade }))}">×${BASE_RULES.battleUpgrade}</span>` : ''}</button>`}
            ${this.branchSwitchHtml(tower)}
            ${this.repairHtml(tower)}
            <button class="btn" data-action="sell">${t('action.sell')}<span class="cost">+${g.sellValue(tower)}</span></button>
          </div>
          ${why ? `<span class="muted-note">${escapeHtml(why)}</span>` : ''}
        </div>`;
    }
    return body;
  }

  /** The reserve toggle before a battle (from headquarters III), or what it waits for. */
  private reserveHtml(): string {
    const g = this.game;
    if (!g.reserveOpen) return `<p class="sh-note reserve-note">${escapeHtml(t('reserve.locked', { n: RESERVE.hq + 1 }))}</p>`;
    return `<button class="chip reserve-chip${g.reserve ? ' on' : ''}" data-action="reserve" aria-pressed="${g.reserve}">${escapeHtml(g.reserve ? t('reserve.on', { n: Math.round(RESERVE.gold * 100) }) : t('reserve.off'))}</button>`;
  }

  /** Raising a gun to level V: one button per branch, each with what it changes. */
  private branchPickHtml(tower: Tower, cost: number): string {
    const poor = this.game.money < cost;
    const pick = BRANCHES[tower.def].map((mod, i) => `
      <button class="btn primary branch-pick" data-action="upgrade" data-def="${i}" ${poor ? 'disabled' : ''}>
        <span class="branch-text"><span class="branch-name"><img class="branch-mark" src="${import.meta.env.BASE_URL}art/branches/${tower.def}-${i}.svg" alt="" aria-hidden="true">${escapeHtml(t(`branch.${tower.def}.${i}` as MessageKey))}</span>
        <span class="branch-chips">${branchChips(mod).map((c) => `<span class="chip-s">${escapeHtml(c)}</span>`).join('')}</span></span>
        <span class="cost"><span class="ico ico-gold"></span>${cost}</span>
      </button>`).join('');
    return `<div class="branch-row" role="group" aria-label="${escapeHtml(t('branch.pick'))}">${pick}</div>`;
  }

  /** From level V: switch to the other branch for gold (not during an attack). */
  private branchSwitchHtml(tower: Tower): string {
    const g = this.game;
    const cost = g.branchSwitchCost(tower);
    if (cost === null || tower.job || g.inBattle) return '';
    const other = (tower.branch ?? 0) === 0 ? 1 : 0;
    return `<button class="btn" data-action="branchSwitch" ${g.money < cost ? 'disabled' : ''}>${escapeHtml(t('branch.switch', { name: t(`branch.${tower.def}.${other}` as MessageKey) }))}<span class="cost"><span class="ico ico-gold"></span>${cost}</span></button>`;
  }

  /** The branch's mark and name beside a gun's title, from level V. */
  private branchTag(tower: Tower): string {
    if (tower.level < BRANCH_LEVEL || tower.branch === undefined) return '';
    const name = t(`branch.${tower.def}.${tower.branch}` as MessageKey);
    return ` <span class="branch-tag" title="${escapeHtml(name)}"><img class="branch-mark" src="${import.meta.env.BASE_URL}art/branches/${tower.def}-${tower.branch}.svg" alt="" aria-hidden="true">${escapeHtml(name)}</span>`;
  }

  /**
   * The Войвода in the Военен съвет, at a glance: his level pill and experience bar,
   * a clock while he heals, and his skills as chips (the one the next level brings marked new).
   */
  private commanderHtml(musterLevel: number, nextLevel?: number): string {
    const c = readCommander();
    const lvl = commanderLevel(c.xp);
    const left = toNextLevel(c.xp);
    const from = COMMANDER.levels[lvl - 1] ?? 0;
    const xpBar = this.barsHtml([{ ico: ICON.up, label: t('sb.xp'), now: left === null ? 1 : c.xp - from, max: left === null ? 1 : c.xp - from + left, of: left !== null }]);
    const now = skillsAt(musterLevel);
    const then = nextLevel === undefined ? now : skillsAt(nextLevel);
    const chips = SKILL_IDS.map((sk) => {
      const has = now.includes(sk);
      const gets = !has && then.includes(sk);
      const lock = !has && !gets;
      const tip = lock ? t('commander.noSkill', { n: SKILLS[sk].muster + 1 }) : t(`commander.skill.${sk}`);
      return `<span class="ichip${gets ? ' new' : lock ? ' off' : ''}" title="${escapeHtml(tip)}">${gets ? '+' : ''}<b>${escapeHtml(t(`commander.skill.${sk}`))}</b>${lock ? `<small>${romanN(SKILLS[sk].muster + 1)}</small>` : ''}</span>`;
    }).join('');
    const heal = isDown(c, Date.now()) ? `<span class="ichip st-bad" title="${escapeHtml(t('commander.healing', { time: formatDuration(((c.downUntil ?? 0) - Date.now()) / 1000) }))}">${ICON.clock}<b>${formatDuration(((c.downUntil ?? 0) - Date.now()) / 1000)}</b></span>` : '';
    return `<div class="cmd-box"><div class="title">${escapeHtml(t('commander.name'))} <span class="lvp" title="${escapeHtml(t('tower.level', { n: lvl }))}">${romanN(lvl)}</span></div>${xpBar}<div class="stats ichips">${heal}${chips}</div></div>`;
  }


  /** Level pips: filled up to now, the next one lit, the rest dim; with "IV → V" beside them. */
  private levelsHtml(now: number, next: number | undefined, max: number): string {
    const pips = Array.from({ length: max }, (_, i) => `<i class="${i < now ? 'on' : i === now && next ? 'nx' : ''}"></i>`).join('');
    return `<div class="sb-lv"><span class="sb-pips">${pips}</span><b>${romanN(now)}${next ? `<em>→</em>${romanN(next)}` : ''}</b></div>`;
  }

  /** Stat bars: what a level brings, readable at a glance (numbers and bars, no sentences). */
  private barsHtml(rows: StatBar[]): string {
    const f = (v: number, d = 0) => (Math.abs(v) >= 100 ? Math.round(v).toString() : v.toFixed(d).replace(/\.0+$/, ''));
    return `<div class="sb-list">${rows
      .map((r) => {
        const d = r.digits ?? 0;
        const max = Math.max(r.max, r.now, r.next ?? 0) || 1;
        const a = Math.max(0, Math.min(100, (r.now / max) * 100));
        const b = r.next === undefined ? a : Math.max(a, Math.min(100, (r.next / max) * 100));
        const gain = r.next !== undefined ? r.next - r.now : 0;
        const gainTxt = Math.abs(gain) >= 10 ** -d / 2 ? `<em class="${gain > 0 ? 'up' : 'down'}">${gain > 0 ? '+' : '−'}${f(Math.abs(gain), d)}</em>` : '';
        return `<div class="sb"><span class="sb-ico">${r.ico}</span><span class="sb-l">${escapeHtml(r.label)}</span><b class="sb-v">${f(r.now, d)}${r.of ? `<small>/${f(max, d)}</small>` : ''}${gainTxt}</b><i class="sb-bar" style="--a:${a.toFixed(1)}%;--b:${b.toFixed(1)}%"></i></div>`;
      })
      .join('')}</div>`;
  }

  /** A gun's stat bars from one level to the next (bars measured against its best level). */
  private gunBars(tower: Tower, next?: TowerLevel): StatBar[] {
    const g = this.game;
    const def = tower.def;
    const d = TOWERS[def];
    const now = g.levelOf(tower);
    const all = d.levels.map((_, i) => g.levelStats(def, i));
    const top = (k: (l: TowerLevel) => number) => Math.max(...all.map(k), k(now), next ? k(next) : 0);
    const rate = (l: TowerLevel) => 1 / l.fireInterval;
    const bars: StatBar[] = [];
    const dmgD = now.damage % 1 || (next && next.damage % 1) ? 1 : 0;
    if (d.projectile !== 'beam') {
      bars.push({ ico: STAT_ICON.damage, label: t('stat.damage'), now: now.damage, next: next?.damage, max: top((l) => l.damage), digits: dmgD });
      bars.push({ ico: STAT_ICON.rate, label: t('stat.rate'), now: rate(now), next: next && rate(next), max: top(rate), digits: 2 });
    } else bars.push({ ico: STAT_ICON.flame, label: t('stat.flame'), now: now.damage, next: next?.damage, max: top((l) => l.damage), digits: dmgD });
    bars.push({ ico: STAT_ICON.range, label: t('stat.range'), now: now.range, next: next?.range, max: top((l) => l.range), digits: now.range % 1 ? 1 : 0 });
    if (now.splash || next?.splash) bars.push({ ico: STAT_ICON.splash, label: t('stat.splash'), now: now.splash ?? 0, next: next?.splash, max: top((l) => l.splash ?? 0), digits: 1 });
    return bars;
  }

  /** A building's numbers at a level as stat bars (health first), with the next level's gain when given. */
  private buildingBars(what: BuildingKind, level: number, next?: number): StatBar[] {
    const top = maxBuildingLevel(what);
    const bar = (ico: string, label: string, v: (l: number) => number): StatBar => ({ ico, label, now: v(level), next: next === undefined ? undefined : v(next), max: v(top) });
    const bars = [bar(STAT_ICON.hp, t('stat.hp'), (l) => buildingHp(what, l))];
    switch (what) {
      case 'hq':
        bars.push(bar(STAT_ICON.radius, t('sb.radius'), (l) => HQ_LEVELS[l]!.radius));
        bars.push(bar(STAT_ICON.tree, t('sb.tree'), (l) => l + 1));
        if (HQ_LEVELS.some((l) => l.traps)) bars.push(bar(ICON.trap, t('sb.traps'), (l) => HQ_LEVELS[l]!.traps ?? 0));
        break;
      case 'lab':
        bars.push(bar(STAT_ICON.tree, t('sb.tree'), (l) => l + 1));
        bars.push(bar(STAT_ICON.slots, t('sb.slots'), (l) => LAB_LEVELS[l]!.slots));
        bars.push(bar(ICON.hammer, t('sb.builders'), (l) => LAB_LEVELS[l]!.builders));
        break;
      case 'treasury':
        bars.push(bar(STAT_ICON.gold, t('sb.protect'), (l) => TREASURY_LEVELS[l]!.protect));
        break;
      case 'arsenal':
        bars.push(bar(ICON.cannon, t('sb.guns'), (l) => arsenalGuns(l)));
        break;
      case 'muster':
        break;
    }
    return bars;
  }

  /** What a new HQ level opens, as small chips (gun and its new top level). */
  private opensHtml(hqLevel: number): string {
    const opens = hqBrings(hqLevel);
    if (!opens.length) return '';
    return `<div class="sb-opens"><span>${escapeHtml(t('sb.opens'))}</span>${opens.map((o) => `<b>${escapeHtml(t(`tower.${o.gun}` as MessageKey))} ${roman(o.levels)}</b>`).join('')}</div>`;
  }

  /** A small health bar with the number on it (green, amber when hurt, red when low). */
  private hpMini(hp: number, max: number): string {
    const pct = max > 0 ? Math.max(0, Math.min(100, (hp / max) * 100)) : 0;
    const tone = pct > 60 ? '' : pct > 30 ? ' mid' : ' low';
    return `<div class="hpm${tone}" title="${escapeHtml(t('stat.hp'))}">${STAT_ICON.hp}<i style="--hp:${pct.toFixed(1)}%"></i><b>${Math.ceil(hp)}</b></div>`;
  }

  /** Name with the level as a small roman pill. */
  private nameLv(name: string, level: number, extra = ''): string {
    return `<div class="title">${escapeHtml(name)} <span class="lvp" title="${escapeHtml(t('tower.level', { n: level }))}">${romanN(level)}</span>${extra}</div>`;
  }

  /** Cost, time and free builders in one glanceable line. */
  private priceHtml(cost: number | null, seconds?: number, builders?: number): string {
    return `<div class="sh-price">${cost === null ? '' : cost ? `<span><span class="ico ico-gold"></span>${cost}</span>` : `<span>${t('bb.free')}</span>`}${seconds !== undefined ? `<span>${ICON.clock}${formatDuration(seconds)}</span>` : ''}${builders !== undefined ? `<span class="${builders > 0 ? '' : 'st-bad'}" title="${escapeHtml(t('step.builders', { n: Math.max(0, builders) }))}">${ICON.hammer}${Math.max(0, builders)}</span>` : ''}</div>`;
  }



  /**
   * The step before a weighty choice: what it costs, what it brings and what
   * is lost, then the button that does it. Empty (and closed) once the thing
   * it is about is gone.
   */
  private stepHtml(): string {
    const st = this.step!;
    const g = this.game;
    const base = this.cb.base();
    const sel = this.cb.getSelection();
    const tower = sel?.kind === 'tower' ? g.towerById(sel.id) : undefined;
    let kicker = '';
    let title = '';
    let body = '';
    let go = '';
    let goOk = true;
    const warn: string[] = [];
    const price = (cost: number) => `<span class="cost"><span class="ico ico-gold"></span>${cost}</span>`;
    const freeBuilders = () => {
      if (!base) return undefined;
      const free = g.freeBuilders();
      if (free <= 0) warn.push(t('reason.noBuilder'));
      return free;
    };

    switch (st.action) {
      case 'upgrade': {
        if (!tower) break;
        const cost = g.upgradeCost(tower);
        if (cost === null) break;
        const now = g.levelOf(tower);
        const plain = g.levelStats(tower.def, tower.level);
        const raw = g.levelStats(tower.def, tower.level + 1);
        // The veteran's bonus carries over to the new level.
        const next = { ...raw, damage: Math.round(raw.damage * (now.damage / plain.damage) * 10) / 10 };
        const hpNext = tower.maxHp + gunHp(tower.size, tower.level + 1) - gunHp(tower.size, tower.level);
        kicker = t('step.upgrade');
        title = t(`tower.${tower.def}`);
        const bars = this.gunBars(tower, next);
        if (g.mode === 'siege') {
          const last = TOWERS[tower.def].levels.length - 1;
          bars.push({ ico: STAT_ICON.hp, label: t('stat.hp'), now: tower.maxHp, next: hpNext, max: tower.maxHp + gunHp(tower.size, last) - gunHp(tower.size, tower.level) });
        }
        body = `${this.levelsHtml(tower.level + 1, tower.level + 2, TOWERS[tower.def].levels.length)}
          ${this.barsHtml(bars)}
          ${this.priceHtml(null, base ? gunJobSeconds(tower.def, tower.level + 1) / (base.speed ?? 1) : undefined, freeBuilders())}
          ${g.inBattle ? `<div class="stats ichips"><span class="ichip" title="${escapeHtml(t('why.battlePrice', { x: BASE_RULES.battleUpgrade }))}"><span class="ico ico-gold"></span><b>×${BASE_RULES.battleUpgrade}</b></span></div>` : ''}`;
        if (g.money < cost) warn.push(t('reason.noMoney'));
        goOk = g.money >= cost && g.freeBuilders() > 0 && !tower.job;
        go = `${t('action.upgrade')}${price(cost)}`;
        break;
      }
      case 'sell': {
        if (!tower) break;
        const value = g.sellValue(tower);
        const rank = g.rank(tower);
        kicker = t('step.sell');
        title = `${t(`tower.${tower.def}`)} · ${t('tower.level', { n: tower.level + 1 })}`;
        body = `<div class="sh-price sh-big"><span>+${value} <span class="ico ico-gold"></span></span><span class="muted">${escapeHtml(t('step.sellOf', { n: Math.round(tower.stats.invested) }))}</span></div>
          ${rank ? `<p class="sh-warn">${escapeHtml(t('step.sellVet', { rank: rankName(rank), k: tower.vet ?? 0 }))}</p>` : ''}`;
        go = `${t('action.sell')}<span class="cost">+${value}</span>`;
        break;
      }
      case 'rebuildGun': {
        if (!tower) break;
        const cost = g.rebuildCost(tower);
        kicker = t('step.rebuild');
        title = `${t(`tower.${tower.def}`)} · ${t('tower.level', { n: tower.level + 1 })}`;
        body = this.priceHtml(null, base ? gunJobSeconds(tower.def, tower.level) / (base.speed ?? 1) : undefined, freeBuilders());
        if (g.money < cost) warn.push(t('reason.noMoney'));
        goOk = g.money >= cost && g.freeBuilders() > 0;
        go = `${t('building.rebuildIt')}${price(cost)}`;
        break;
      }
      case 'job': {
        const what = g.buildings.find((b) => b.kind === st.def)?.kind;
        if (!base || !what) break;
        const bs = base.state();
        const p = jobPrice(bs, what);
        if (!p) break;
        const level = bs.buildings[what].level;
        const err = jobError(bs, what, g.money);
        kicker = p.kind === 'rebuild' ? t('step.rebuild') : t('step.upgrade');
        title = t(`building.${what}`);
        const top = maxBuildingLevel(what) + 1;
        const what2 =
          p.kind === 'upgrade'
            ? `${this.levelsHtml(level + 1, level + 2, top)}${this.barsHtml(this.buildingBars(what, level, level + 1))}${what === 'hq' ? this.opensHtml(level + 2) : ''}${what === 'muster' ? this.commanderHtml(level, level + 1) : ''}`
            : `${this.levelsHtml(level + 1, undefined, top)}<p class="sh-note">${escapeHtml(t(`ruin.${what}`))}</p>`;
        body = `${what2}${this.priceHtml(p.cost, p.seconds / base.speed, freeBuilders())}`;
        if (err && err !== 'noBuilder') warn.push(t(JOB_ERR[err]));
        goOk = !err;
        go = `${p.kind === 'rebuild' ? t('building.rebuildIt') : t('action.upgrade')}${p.cost ? price(p.cost) : ''}`;
        break;
      }
      case 'provoke': {
        if (!base) break;
        const s = base.strength();
        const bs = base.state();
        kicker = t('step.provoke');
        title = t('step.attack', { n: bs.attack });
        body = `<div class="st-vs"><span><small>${t('step.you')}</small><b>${s.you}</b></span><i>vs</i><span><small>${t('step.enemy')}</small><b>${s.enemy}</b></span></div>
          <p class="sh-note ${s.you >= s.enemy ? 'st-good' : 'st-bad'}">${escapeHtml(t(s.you >= s.enemy ? 'step.ahead' : 'step.behind'))}</p>
          <div class="stats ichips st-chips">
            <span class="ichip" title="${escapeHtml(t('step.waves', { n: g.totalWaves }))}">${ICON.swords}<b>${g.totalWaves}</b></span>
            <span class="ichip" title="${escapeHtml(t('step.gold', { x: BASE_RULES.goldFactor }))}"><span class="ico ico-gold"></span><b>×${BASE_RULES.goldFactor}</b></span>
            <span class="ichip" title="${escapeHtml(t('step.stop', { max: Math.round(BASE_RULES.lossShare * 100) }))}">${ICON.flag}<b>${Math.round(BASE_RULES.lossShare * 100)}%</b></span>
          </div>
          ${this.reserveHtml()}
          <p class="sh-warn">${escapeHtml(t('step.risk'))}</p>`;
        go = t('action.provoke');
        break;
      }
      case 'liberate': {
        if (!base) break;
        const s = base.strength();
        kicker = t('step.provoke');
        title = t('action.liberate');
        body = `<div class="st-vs"><span><small>${t('step.you')}</small><b>${s.you}</b></span><i>vs</i><span><small>${t('step.enemy')}</small><b>${s.enemy}</b></span></div>
          <p class="sh-note">${escapeHtml(t('base.occupiedFx', { n: base.state().occupied?.length ?? 0 }))}</p>`;
        go = t('action.liberate');
        break;
      }
      case 'rowUp':
      case 'rowSell': {
        if (sel?.kind !== 'fences') break;
        const row = sel.ids.map((id) => g.fenceById(id)).filter((x): x is Fence => !!x);
        if (!row.length) break;
        const level = Math.min(...row.map((f) => f.level));
        kicker = t('step.row');
        title = t('fence.rowTitle', { name: t(`fence.${level}` as MessageKey), n: row.length });
        if (st.action === 'rowSell') {
          const value = row.reduce((a, f) => a + g.fenceSellValue(f), 0);
          body = `<div class="sh-price"><span>+${value} <span class="ico ico-gold"></span></span></div>`;
          go = `${t('fence.rowSell')}<span class="cost">+${value}</span>`;
        } else {
          const ups = row.filter((f) => f.level === level && g.fenceUpgradeCost(f) !== null);
          if (!ups.length) break;
          const cost = ups.reduce((a, f) => a + (g.fenceUpgradeCost(f) ?? 0), 0);
          body = `${this.barsHtml([{ ico: STAT_ICON.hp, label: `${t('stat.hp')} ×${ups.length}`, now: FENCE_HP[level] ?? 0, next: FENCE_HP[level + 1], max: Math.max(...FENCE_HP) }])}`;
          if (g.money < cost) warn.push(t('reason.noMoney'));
          goOk = g.money >= cost;
          go = `${t('action.upgrade')}${price(cost)}`;
        }
        break;
      }
    }
    if (!go) {
      this.step = null;
      return '';
    }
    return `<div class="sheet-card step-card" role="dialog" aria-modal="true" aria-label="${escapeHtml(title)}">
      <header class="sh-head">
        <div><p class="lab-kicker">${escapeHtml(kicker)}</p><h3>${escapeHtml(title)}</h3></div>
        <button class="chip chip-ico" data-action="stepBack" aria-label="${t('info.close')}" title="${t('info.close')}">${ICON.close}</button>
      </header>
      <div class="sh-body">${body}${warn.map((w) => `<p class="sh-warn">${escapeHtml(w)}</p>`).join('')}</div>
      <div class="st-actions">
        <button class="btn" data-action="stepBack">${t('action.back')}</button>
        <button class="btn primary" data-action="go" ${goOk ? '' : 'disabled'}>${go}</button>
      </div>
    </div>`;
  }


  /** The muster's daily order: sealed until opened, then what it asks and what it pays. */
  private orderHtml(): string {
    const base = this.cb.base()!;
    const { order, state, reward } = base.order();
    const what = order.kind === 'kill' ? t('order.kill', { n: order.count ?? 0, name: t(`enemy.${order.enemy ?? 'infantry'}`) }) : t(`order.${order.kind}`);
    const streak = state.lastDone ? `<span>${t('order.streak', { n: state.steps * 10 })}</span>` : '';
    const progress = order.kind === 'kill' && !state.done ? `<span>${t('order.progress', { n: state.progress, total: order.count ?? 0 })}</span>` : '';
    return `<div class="order${state.done ? ' done' : ''}">
      <div class="order-head"><b>${t('order.title')}</b>${state.done ? `<span class="order-tag">${t('order.done')}</span>` : `<span class="cost"><span class="ico ico-gold"></span>${reward}</span>`}</div>
      <p>${escapeHtml(what)}</p>
      <div class="stats muted">${progress}${streak}</div>
    </div>`;
  }

  /** Kinds of trap the headquarters has brought (none while no trap may be laid). */
  private openTraps(): TrapId[] {
    const g = this.game;
    return g.trapLimit > 0 ? TRAP_IDS.filter((k) => trapOpen(k, g.trapHq)) : [];
  }

  /** The build bar's trap cards, after the guns. */
  private trapCardsHtml(): string {
    const g = this.game;
    const armed = this.cb.getArmed();
    if (g.challenge === 'notraps') return '';
    return this.openTraps()
      .map((k) => `
          <button class="card trap-card${armed === k ? ' armed' : ''}${g.money < TRAPS[k].cost ? ' poor' : ''}" data-action="pick" data-def="${k}" aria-pressed="${armed === k}" ${g.traps.length >= g.trapLimit && armed !== k ? 'disabled' : ''} title="${escapeHtml(t(`trap.${k}.role` as MessageKey))}">
            <span class="gun-ico trap-ico trap-${k}" aria-hidden="true"></span>
            <span class="card-name">${escapeHtml(t(`trap.${k}`))}</span>
            <span class="cost"><span class="ico ico-gold"></span>${TRAPS[k].cost}</span>
          </button>`)
      .join('');
  }

  /** Base mode: a repair button for a damaged part. */
  private repairHtml(s: Structure): string {
    const cost = this.game.repairCost(s);
    if (cost <= 0) return '';
    return `<button class="btn" data-action="repair" ${this.game.money < cost ? 'disabled' : ''}>${t('action.repair')}<span class="cost"><span class="ico ico-gold"></span>${cost}</span></button>`;
  }

  /** The tapped building in the base, while it is picked. */
  private pickedBuilding(): Building | null {
    const sel = this.cb.getSelection();
    if (!this.cb.base() || sel?.kind !== 'building') return null;
    return this.game.building(sel.what) ?? null;
  }

  /** One square button of a building's bar: an icon, maybe a price, a short label. */
  private bbBtn(o: { action: string; def?: string; icon: string; label: string; cost?: number; time?: string; primary?: boolean; off?: boolean; disabled?: boolean; dot?: boolean; title?: string }): string {
    const cls = `bb-btn${o.primary ? ' primary' : ''}${o.off ? ' off' : ''}`;
    const price = o.cost !== undefined ? `<span class="bb-cost">${o.cost > 0 ? `<span class="ico ico-gold"></span>${o.cost}` : t('bb.free')}</span>` : '';
    return `<button class="${cls}" data-action="${o.action}"${o.def ? ` data-def="${o.def}"` : ''} ${o.disabled ? 'disabled' : ''} aria-label="${escapeHtml(o.title ?? o.label)}" title="${escapeHtml(o.title ?? o.label)}">
      <span class="bb-ico">${o.icon}${o.dot ? '<i class="bb-dot"></i>' : ''}</span>${price}<span class="bb-label">${escapeHtml(o.label)}</span>${o.time ? `<span class="bb-time">${o.time}</span>` : ''}
    </button>`;
  }

  /**
   * Base mode: the tapped building's bar at the foot of the screen, small like
   * Clash of Clans: its name and level, then a row of square buttons (info,
   * raising it, and what the building is for). The full text is behind "Инфо".
   */
  private bbarHtml(): string {
    const b = this.pickedBuilding();
    if (!b) return '';
    const g = this.game;
    const base = this.cb.base()!;
    const st = base.state();
    const what = b.kind;
    const level = st.buildings[what].level;
    const ruined = b.hp <= 0;
    const job = st.jobs.find((j) => j.what === what);
    const price = jobPrice(st, what);
    const peace = g.phase === 'build' && g.wave === 0 && g.raidTime === null;
    const over = g.phase === 'won' || g.phase === 'lost';
    const held = what === 'hq' && !!st.occupied;
    const btns: string[] = [this.bbBtn({ action: 'sheet', def: 'info', icon: ICON.info, label: t('bb.info') })];
    let sub = '';

    // Raising it, rebuilding it, or the time left on the job.
    if (job) {
      const left = formatDuration((job.endsAt - Date.now()) / 1000);
      sub = `<span class="bb-job">${t('bb.building')} · ${left}</span>`;
      btns.push(this.bbBtn({ action: 'sheet', def: 'info', icon: ICON.clock, label: left, disabled: true, title: t('building.inWork', { time: left }) }));
    } else if (price && !held) {
      // During an attack only guns rise.
      const err = price.kind === 'upgrade' && g.inBattle ? 'inBattle' : jobError(st, what, g.money);
      const rebuild = price.kind === 'rebuild';
      btns.push(this.bbBtn({
        action: 'job',
        def: what,
        icon: rebuild ? ICON.hammer : ICON.up,
        label: rebuild ? t('bb.rebuild') : t('bb.upgrade', { n: level + 2 }),
        cost: price.cost,
        time: formatDuration(price.seconds / base.speed),
        primary: rebuild && !err,
        // Still pressable, so a tap says what stands in the way.
        off: !!err,
      }));
    } else if (!ruined && !held && level >= maxBuildingLevel(what)) {
      btns.push(this.bbBtn({ action: 'sheet', def: 'info', icon: ICON.up, label: t('bb.max'), disabled: true }));
    }
    const mend = this.game.repairCost(b);
    if (mend > 0) btns.push(this.bbBtn({ action: 'repair', icon: ICON.wrench, label: t('action.repair'), cost: mend, off: g.money < mend }));

    // What the building is for.
    // The chronicle: the last battles to watch again, whatever state the headquarters is in.
    if (what === 'hq') btns.push(this.bbBtn({ action: 'chronicle', icon: ICON.scroll, label: t('bb.chronicle') }));
    if (held) {
      const guns = g.towers.some((x) => !isWreck(x) && x.job?.kind !== 'build');
      if (peace) btns.push(this.bbBtn({ action: 'liberate', icon: ICON.flag, label: t('action.liberate'), primary: guns, disabled: !guns, title: guns ? t('action.liberate') : t('base.needGuns') }));
      sub = `<span class="bb-warn">${escapeHtml(t('base.occupiedFx', { n: st.occupied!.length }))}</span>`;
    } else if (what === 'hq' && !ruined) {
      if (peace) {
        // The strength comparison waits in the step the button opens.
        btns.push(this.bbBtn({ action: 'provoke', icon: ICON.swords, label: t('bb.provoke'), primary: true, title: t('base.provokeHint') }));
      }
      if ((this.cb.grounds?.() ?? []).length >= 2) btns.push(this.bbBtn({ action: 'sheet', def: 'ground', icon: ICON.tiles, label: t('bb.ground') }));
    } else if (what === 'muster' && !ruined && peace) {
      const m = base.missions();
      const { state } = base.order();
      btns.push(this.bbBtn({ action: 'mission', def: 'path', icon: ICON.road, label: t('bb.path', { n: m.path }), primary: true, title: t('mission.path', { n: m.path }) }));
      btns.push(this.bbBtn({ action: 'mission', def: 'arc', icon: ICON.bow, label: t('bb.arc', { n: m.arc }), primary: true, title: t('mission.arc', { n: m.arc }) }));
      btns.push(this.bbBtn({ action: 'levels', icon: ICON.list, label: t('bb.levels'), title: t('action.allLevels') }));
      btns.push(this.bbBtn({ action: 'sheet', def: 'order', icon: ICON.scroll, label: t('bb.order'), dot: !state.done }));
    } else if (what === 'arsenal' && !ruined && !over) {
      const cap = g.gunLimit ?? 0;
      btns.push(this.bbBtn({ action: 'arsenal', icon: ICON.cannon, label: `${t('action.guns')} ${g.towers.length}/${cap}`, primary: g.towers.length < cap, title: t('info.gunCount', { n: g.towers.length, cap }) }));
      btns.push(this.bbBtn({ action: 'pick', def: 'fence', icon: ICON.fence, label: t('fence.name'), cost: g.fenceCost() }));
      if (this.openTraps().length) btns.push(this.bbBtn({ action: 'sheet', def: 'traps', icon: ICON.trap, label: t('trap.title'), off: g.traps.length >= g.trapLimit }));
    } else if (what === 'lab') {
      btns.push(this.bbBtn({ action: 'lab', icon: ICON.flask, label: t('action.research'), primary: !ruined }));
    }

    const name = `${t(`building.${what}`)}`;
    const lv = ruined && !held ? t('building.ruins') : t('tower.level', { n: level + 1 });
    return `<div class="bb-head"><b>${escapeHtml(name)}</b><span class="bb-lv">${escapeHtml(lv)}</span></div>
      ${sub ? `<div class="bb-sub">${sub}</div>` : ''}
      <div class="bb-row">${btns.join('')}</div>`;
  }


  /** The sheet over the base: a building's full description, or one of its longer lists. Closes when the building is let go. */
  private sheetHtml(): string {
    const b = this.pickedBuilding();
    if (!b || !this.sheetOpen || this.sheetOpen.what !== b.kind) {
      this.sheetOpen = null;
      return '';
    }
    const g = this.game;
    const base = this.cb.base()!;
    const st = base.state();
    const what = b.kind;
    const level = st.buildings[what].level;
    const ruined = b.hp <= 0;
    const kind = this.sheetOpen.kind;
    let body: string;
    let kicker = t('info.level', { n: level + 1, max: maxBuildingLevel(what) + 1 });

    if (kind === 'info') {
      const hpPct = b.maxHp > 0 ? Math.max(0, Math.min(100, (b.hp / b.maxHp) * 100)) : 0;
      const hp = ruined
        ? `<p class="sh-warn">${escapeHtml(st.occupied && what === 'hq' ? t('base.occupiedFx', { n: st.occupied.length }) : t(`ruin.${what}`))}</p>`
        : `<div class="sh-hp"><span>${t('stat.hp')}</span><b>${Math.ceil(b.hp)} / ${b.maxHp}</b><i style="--hp:${hpPct.toFixed(1)}%"></i></div>`;
      let next = '';
      const price = jobPrice(st, what);
      const up = price?.kind === 'upgrade';
      const nl = level + 1;
      if (up) {
        const err = jobError(st, what, g.money);
        next = `${what === 'hq' ? this.opensHtml(nl + 1) : ''}
          ${this.priceHtml(price.cost, price.seconds / base.speed)}
          ${err === 'hqLevel' ? `<p class="sh-warn">${escapeHtml(t('info.needHq', { n: nl + 1 }))}</p>` : ''}`;
      } else if (!ruined && level >= maxBuildingLevel(what)) {
        next = `<p class="sh-note">${t('building.max')}</p>`;
      }
      let extra = '';
      if (what === 'muster' && !ruined) {
        const s2 = base.stars();
        const toMedal = STARS.perMedal * (medalsFor(s2.total) + 1) - s2.total;
        const inMedal = STARS.perMedal - toMedal;
        extra = `<div class="sb-list">${this.barsHtml([{ ico: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l2.6 5.6 6 .7-4.5 4.1 1.2 6L12 16.4 6.7 19.4l1.2-6L3.4 9.3l6-.7z"/></svg>', label: t('stars.toMedal', { n: toMedal }), now: inMedal, max: STARS.perMedal, of: true }])}</div>
          <div class="stats ichips"><span class="ichip" title="${escapeHtml(t('stars.total', { n: s2.total, m: s2.medals, left: toMedal }))}">★<b>${s2.total}</b></span><span class="ichip">🎖<b>${s2.medals}</b></span></div>
          ${this.commanderHtml(level, up ? nl : undefined)}`;
      }
      if (what === 'arsenal') extra = `<div class="stats ichips"><span class="ichip" title="${escapeHtml(t('info.gunCount', { n: g.towers.length, cap: g.gunLimit ?? 0 }))}">${ICON.cannon}<b>${g.towers.length}/${g.gunLimit ?? 0}</b></span>${g.trapLimit > 0 ? `<span class="ichip" title="${escapeHtml(t('info.traps', { n: g.traps.length, cap: g.trapLimit }))}">${ICON.trap}<b>${g.traps.length}/${g.trapLimit}</b></span>` : ''}</div>`;
      body = `${hp}
        ${up ? this.levelsHtml(level + 1, nl + 1, maxBuildingLevel(what) + 1) : ''}
        ${this.barsHtml(this.buildingBars(what, level, up ? nl : undefined).slice(1))}
        ${extra}
        ${next}`;
    } else if (kind === 'order') {
      kicker = t('bb.order');
      body = this.orderHtml();
    } else if (kind === 'traps') {
      kicker = t('info.traps', { n: g.traps.length, cap: g.trapLimit });
      const full = g.traps.length >= g.trapLimit;
      body = `<div class="sh-list">${this.openTraps()
        .map((k) => `<button class="sh-item" data-action="pick" data-def="${k}" ${full || g.money < TRAPS[k].cost ? 'disabled' : ''}>
            <span class="gun-ico trap-ico trap-${k}" aria-hidden="true"></span>
            <span class="sh-item-text"><b>${escapeHtml(t(`trap.${k}`))}</b><small>${escapeHtml(t(`trap.${k}.role` as MessageKey))}</small></span>
            <span class="cost"><span class="ico ico-gold"></span>${TRAPS[k].cost}</span>
          </button>`)
        .join('')}</div>`;
    } else {
      kicker = t('ground.title').replace(/:$/, '');
      const list = this.cb.grounds?.() ?? [];
      body = `<div class="sh-list">${list
        .map((gr) => {
          const nm = escapeHtml(t(`ground.t${gr.tier}` as MessageKey));
          return `<button class="sh-item${gr.on ? ' on' : ''}" data-action="ground" data-def="${gr.tier}" ${gr.open ? '' : 'disabled'} ${gr.on ? 'aria-pressed="true"' : ''}>
            <span class="sh-item-text"><b>${nm}</b></span>${gr.open ? '' : `<span class="lab-time">${t('lab.hqShort', { n: gr.fromHq })}</span>`}
          </button>`;
        })
        .join('')}</div>`;
    }
    return `<div class="sheet-card" role="dialog" aria-modal="true" aria-label="${escapeHtml(t(`building.${what}`))}">
      <header class="sh-head">
        <div><p class="lab-kicker">${escapeHtml(kicker)}</p><h3>${escapeHtml(t(`building.${what}`))}</h3></div>
        <button class="chip chip-ico" data-action="sheetClose" aria-label="${t('info.close')}" title="${t('info.close')}">${ICON.close}</button>
      </header>
      <div class="sh-body">${body}</div>
    </div>`;
  }

  private iconHtml(def: TowerId): string {
    const css = this.cb.towerIcon(def);
    return css ? `<span class="gun-ico"><span style="${css}"></span></span>` : `<span class="gun-ico gun-ico-none"></span>`;
  }

  private statsHtml(def: TowerDef, lvl: TowerLevel): string {
    const rate = 1 / lvl.fireInterval;
    // A flame has no shots: show how hot it starts and how hot it gets.
    const chip = (ico: string, label: string, v: string | number) => `<span class="ichip" title="${escapeHtml(label)}">${ico}<b>${v}</b></span>`;
    const fire = def.projectile === 'beam'
      ? chip(STAT_ICON.flame, t('stat.flame'), `${Math.round((def.rampFrom ?? lvl.damage) * (lvl.damage / def.levels[0].damage))}–${lvl.damage}`)
      : chip(STAT_ICON.damage, t('stat.damage'), lvl.damage) +
        chip(STAT_ICON.dps, t('stat.dpsLong'), `${(lvl.damage * (lvl.darts ?? 1) * rate).toFixed(1)}/${t('unit.sec.short')}`);
    return `<div class="stats ichips">${fire}${chip(STAT_ICON.range, t('stat.range'), lvl.range)}${lvl.splash ? chip(STAT_ICON.splash, t('stat.splash'), lvl.splash) : ''}</div>`;
  }

  /** What the gun aims at, as a switch once research opened a second mode. */
  private aimHtml(tower: { id: number; def: TowerId }): string {
    const g = this.game;
    const modes = g.aimModes(tower.def);
    if (modes.length < 2) return '';
    const now = g.aimOf(g.towerById(tower.id)!);
    const opts = modes
      .map((m) => `<button class="aim-opt" data-action="aim" data-def="${m}" aria-pressed="${m === now}">${escapeHtml(t(`aim.${m}` as MessageKey))}</button>`)
      .join('');
    return `<div class="aim" role="group" aria-label="${escapeHtml(t('target.label'))}"><span>${t('target.label')}</span>${opts}</div>`;
  }

  private onAction(action: string, def?: string, confirmed = false): void {
    const g = this.game;
    const sel = this.cb.getSelection();
    if (!confirmed && STEP_ACTIONS.has(action)) {
      this.step = { action, def };
      this.update();
      return;
    }
    switch (action) {
      case 'go': {
        const st = this.step;
        this.step = null;
        if (st) this.onAction(st.action, st.def, true);
        return;
      }
      case 'stepBack':
        this.step = null;
        break;
      case 'pick': {
        if (isTrapId(def)) {
          this.cb.setArmed(this.cb.getArmed() === def ? null : def);
          this.cb.setSelection(null);
          if (this.cb.getArmed() && g.traps.length >= g.trapLimit) this.showToast(t('reason.trapCap'));
          break;
        }
        if (def === 'fence') {
          this.cb.setArmed(this.cb.getArmed() === 'fence' ? null : 'fence');
          this.cb.setSelection(null);
          break;
        }
        const id = TOWER_IDS.find((d) => d === def);
        if (!id) break;
        this.cb.setArmed(this.cb.getArmed() === id ? null : id);
        if (g.money < g.buildCost(id) && this.cb.getArmed()) this.showToast(t('reason.noMoney'));
        break;
      }
      case 'build':
        if (sel?.kind === 'place') {
          const r = g.build(sel.def, sel.cx, sel.cy);
          this.showResult(r);
          // Stay armed so several guns of a kind can be placed in a row.
          if (r.ok) this.cb.setSelection(null);
        }
        break;
      case 'cancel':
        this.cb.setSelection(null);
        this.cb.setArmed(null);
        break;
      case 'aim': {
        const tower = sel?.kind === 'tower' ? g.towerById(sel.id) : undefined;
        if (!tower || !def) break;
        const r = g.setAim(tower.id, def as Targeting);
        if (r.ok) writeAimPrefs(g.aimPrefs);
        else this.showResult(r);
        break;
      }
      case 'reserve':
        this.showResult(g.setReserve(!g.reserve));
        this.invalidate();
        break;
      case 'skill': {
        if (def === 'forward' || def === 'strike') this.showResult(g.useSkill(def));
        break;
      }
      case 'branchSwitch': {
        const tower = sel?.kind === 'tower' ? g.towerById(sel.id) : undefined;
        if (tower) this.showResult(g.switchBranch(tower.id));
        break;
      }
      case 'upgrade':
      case 'sell': {
        const tower = sel?.kind === 'tower' ? g.towerById(sel.id) : undefined;
        if (!tower) break;
        if (action === 'upgrade') this.showResult(g.upgrade(tower.id, def === '0' || def === '1' ? Number(def) : undefined));
        else {
          g.sell(tower.id);
          this.cb.setSelection(null);
        }
        break;
      }
      case 'trapRecharge':
      case 'trapSell':
      case 'trapAuto': {
        const tr = sel?.kind === 'trap' ? g.trapById(sel.id) : undefined;
        if (!tr) break;
        if (action === 'trapRecharge') this.showResult(g.rechargeTrap(tr.id));
        else if (action === 'trapAuto') {
          g.trapAuto = !g.trapAuto;
          writeTrapAuto(g.trapAuto);
        } else {
          g.sellTrap(tr.id);
          this.cb.setSelection(null);
        }
        this.cb.done?.();
        break;
      }
      case 'fenceUp':
      case 'fenceSell': {
        const f = sel?.kind === 'fence' ? g.fenceById(sel.id) : undefined;
        if (!f) break;
        if (action === 'fenceUp') this.showResult(g.upgradeFence(f.id));
        else {
          g.sellFence(f.id);
          this.cb.setSelection(null);
        }
        break;
      }
      case 'fenceRow': {
        const f = sel?.kind === 'fence' ? g.fenceById(sel.id) : undefined;
        if (f) this.cb.setSelection({ kind: 'fences', ids: g.fenceRow(f.id).map((x) => x.id) });
        break;
      }
      case 'rowUp':
      case 'rowSell': {
        if (sel?.kind !== 'fences') break;
        const row = sel.ids.map((id) => g.fenceById(id)).filter((x): x is Fence => !!x);
        if (action === 'rowSell') {
          for (const f of row) g.sellFence(f.id);
          this.cb.setSelection(null);
          this.cb.done?.();
          break;
        }
        // The whole row goes up one level together, or not at all.
        const level = Math.min(...row.map((f) => f.level));
        const ups = row.filter((f) => f.level === level && g.fenceUpgradeCost(f) !== null);
        const cost = ups.reduce((a, f) => a + (g.fenceUpgradeCost(f) ?? 0), 0);
        if (g.money < cost) {
          this.showResult({ ok: false, reason: 'noMoney' });
          break;
        }
        for (const f of ups) g.upgradeFence(f.id);
        this.cb.done?.();
        break;
      }
      case 'wave': {
        const early = g.earlyGoldNow();
        if (g.startWave().ok && early > 0) this.showToast(t('toast.early', { n: early }));
        break;
      }
      case 'ability': {
        const id = def === 'volley' || def === 'bugle' ? def : null;
        if (!id) break;
        const was = this.cb.getAiming?.() ?? null;
        this.cb.setArmed(null);
        this.cb.setAiming?.(was === id ? null : id);
        break;
      }
      case 'job': {
        const base = this.cb.base();
        const what = g.buildings.find((b) => b.kind === def)?.kind;
        if (!base || !what) break;
        const err = base.startJob(what);
        if (err) this.showToast(t(JOB_ERR[err]));
        else this.cb.done?.();
        break;
      }
      case 'repair': {
        const s: Structure | undefined =
          sel?.kind === 'tower' ? g.towerById(sel.id) : sel?.kind === 'fence' ? g.fenceById(sel.id) : sel?.kind === 'building' ? (g.building(sel.what) ?? undefined) : undefined;
        if (s) this.showResult(g.repair(s));
        break;
      }
      case 'repairAll':
        this.showResult(g.repairAll());
        break;
      case 'rebuildGun':
        if (sel?.kind === 'tower') this.showResult(g.rebuildGun(sel.id));
        break;
      case 'sel': {
        const b = g.buildings.find((x) => x.kind === def);
        if (b) this.cb.setSelection({ kind: 'building', what: b.kind });
        break;
      }
      case 'ground':
        if (def) this.cb.setGround?.(Number(def));
        break;
      case 'sheet': {
        const b = this.pickedBuilding();
        if (b && (def === 'info' || def === 'traps' || def === 'ground' || def === 'order')) this.sheetOpen = { kind: def, what: b.kind };
        break;
      }
      case 'sheetClose':
        this.sheetOpen = null;
        break;
      case 'provoke': {
        this.cb.base()?.beforeAttack();
        const r = this.game.provoke();
        this.showResult(r);
        if (r.ok) {
          this.cb.setSelection(null);
          this.cb.base()?.provoked();
        }
        break;
      }
      case 'liberate': {
        this.cb.base()?.beforeAttack();
        const r = this.game.startWave();
        this.showResult(r);
        if (r.ok) this.cb.setSelection(null);
        break;
      }
      case 'mission': {
        const base = this.cb.base();
        if (!base || (def !== 'path' && def !== 'arc')) break;
        base.startMission(def, base.missions()[def]);
        return;
      }
      case 'toBase':
        this.cb.toBase();
        return;
      case 'speed': {
        const i = SPEEDS.indexOf(this.cb.getSpeed());
        this.cb.setSpeed(SPEEDS[(i + 1) % SPEEDS.length]!);
        break;
      }
      case 'pause':
        this.cb.pause();
        break;
      case 'restart':
        this.cb.restart();
        break;
      case 'next':
        this.cb.restart(g.level + 1);
        break;
      case 'arsenal':
        this.cb.openArsenal();
        break;
      case 'lab':
        this.cb.openLab();
        break;
      case 'levels':
        this.cb.base()?.openLevels();
        break;
      case 'chronicle':
        this.cb.base()?.openChronicle();
        break;
      case 'replay':
        this.cb.watchReplay?.();
        return;
    }
    this.update();
  }
}

/** What a branch changes, as short chips (no sentences in upgrade menus). */
export function branchChips(mod: BranchMod): string[] {
  const x = (v: number) => String(Math.round(v * 100) / 100);
  const out: string[] = [];
  if (mod.shots && mod.shots > 1) out.push(t('branch.chip.shots', { x: mod.shots }));
  if (mod.damage !== undefined && mod.damage !== 1) out.push(t('branch.chip.damage', { x: x(mod.damage) }));
  if (mod.fireInterval !== undefined && mod.fireInterval !== 1) out.push(t('branch.chip.rate', { x: x(1 / mod.fireInterval) }));
  if (mod.range) out.push(t('branch.chip.range', { x: x(mod.range) }));
  if (mod.splash !== undefined) out.push(t('branch.chip.splash', { x: x(mod.splash) }));
  if (mod.pierce) out.push(t('branch.chip.pierce', { x: Math.round(mod.pierce * 100) }));
  if (mod.airDamage) out.push(t('branch.chip.air', { x: x(mod.airDamage) }));
  if (mod.hold) out.push(t('branch.chip.hold', { x: x(mod.hold) }));
  if (mod.hitStun) out.push(t('branch.chip.stun', { x: x(mod.hitStun) }));
  if (mod.fragments) out.push(t('branch.chip.fragments', { x: mod.fragments + 1 }));
  if (mod.spill) out.push(t('branch.chip.spill', { x: mod.spill.max }));
  if (mod.bounces) out.push(t('branch.chip.bounces', { x: mod.bounces }));
  if (mod.bounceLoss === 0) out.push(t('branch.chip.noLoss'));
  if (mod.cone) out.push(t('branch.chip.cone', { x: `${mod.cone > 0 ? '+' : '−'}${Math.round(Math.abs(mod.cone) * 180 / Math.PI)}` }));
  if (mod.stun !== undefined && mod.stun !== 1) out.push(t('branch.chip.flash', { x: x(mod.stun) }));
  return out;
}
