import { t, type MessageKey } from '../i18n';
import { afterArmor } from '../sim/damage';
import { ENEMIES, TOWERS, type EnemyDef, type EnemyId, type TowerDef, type TowerId } from '../sim/content';

const KEY = 'strelite.hints';
/** Each hint at most this many times ever: it is a nudge, not a nag. */
const MAX_TIMES = 2;
const SHOW_MS = 6000;

export type HintId = 'air' | 'armor';

export interface Hint {
  id: HintId;
  key: MessageKey;
  params: Record<string, string>;
}

/** A gun on the field: its kind and level, whether it still stands. */
export interface FieldGun {
  def: TowerId;
  level: number;
  standing: boolean;
}

/** Can this gun, at this level, hit this enemy and keep at least half of each hit? */
export function answers(def: TowerId, level: number, enemy: EnemyId): boolean {
  const g: TowerDef = TOWERS[def];
  const e: EnemyDef = ENEMIES[enemy];
  if (e.air && !g.hitsAir) return false;
  if (g.maxArmor !== undefined && e.armor > g.maxArmor) return false;
  const dmg = (g.levels[Math.min(level, g.levels.length - 1)] ?? g.levels[0]).damage;
  return afterArmor(dmg, e.armor, g.pierce) >= dmg * 0.5;
}

/**
 * The one hint an enemy getting through calls for, if any: a flyer with no
 * gun on the field that shoots the air, or armour that no gun on the field
 * gets through. Names up to two guns the player has that would.
 */
export function hintForLeak(enemy: EnemyId, field: readonly FieldGun[], available: readonly TowerId[]): Hint | null {
  const e: EnemyDef = ENEMIES[enemy];
  const up = field.filter((f) => f.standing);
  const names = (ok: (d: TowerId) => boolean) =>
    available.filter(ok).slice(0, 2).map((d) => t(`tower.${d}` as MessageKey)).join(', ');
  if (e.air) {
    if (up.some((f) => TOWERS[f.def].hitsAir)) return null;
    const guns = names((d) => TOWERS[d].hitsAir);
    return guns ? { id: 'air', key: 'hint.air', params: { guns } } : null;
  }
  if (e.armor < 5) return null;
  if (up.some((f) => answers(f.def, f.level, enemy))) return null;
  const guns = names((d) => answers(d, 0, enemy));
  return guns ? { id: 'armor', key: 'hint.armor', params: { name: t(`enemy.${enemy}` as MessageKey), guns } } : null;
}

function readCounts(): Partial<Record<HintId, number>> {
  try {
    const raw = JSON.parse(localStorage.getItem(KEY) ?? '{}') as unknown;
    return raw && typeof raw === 'object' ? (raw as Partial<Record<HintId, number>>) : {};
  } catch {
    return {};
  }
}

/**
 * Hints that answer a real problem in the battle, small and rare: at most one
 * a battle, each kind at most twice ever. A small strip under the top bar;
 * the battle runs on, a tap sends it away.
 */
export class Hints {
  readonly el: HTMLElement;
  private counts = readCounts();
  private battleShown = false;
  private timer = 0;

  constructor() {
    this.el = document.createElement('div');
    this.el.className = 'hint-pill';
    this.el.setAttribute('role', 'status');
    this.el.addEventListener('click', () => this.hide());
  }

  /** A new battle: one hint may show again. */
  newBattle(): void {
    this.battleShown = false;
    this.hide();
  }

  offer(h: Hint | null): void {
    if (!h || this.battleShown || (this.counts[h.id] ?? 0) >= MAX_TIMES) return;
    this.battleShown = true;
    this.counts[h.id] = (this.counts[h.id] ?? 0) + 1;
    try {
      localStorage.setItem(KEY, JSON.stringify(this.counts));
    } catch {
      // Blocked storage: it may come once more, harmless.
    }
    this.el.textContent = t(h.key, h.params);
    this.el.classList.add('show');
    window.clearTimeout(this.timer);
    this.timer = window.setTimeout(() => this.hide(), SHOW_MS);
  }

  private hide(): void {
    window.clearTimeout(this.timer);
    this.el.classList.remove('show');
  }
}
