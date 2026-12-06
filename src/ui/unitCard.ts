import { t, tMaybe } from '../i18n';
import type { EnemyId, TowerId } from '../sim/content';

const ENEMY_KEY = 'strelite.seen.enemies';
const GUN_KEY = 'strelite.seen.guns';
/** How long a card stays, in ms; shorter while more wait their turn. */
const SHOW_MS = 7000;
const QUEUED_MS = 4000;

function readSet(key: string): Set<string> | null {
  try {
    const raw = JSON.parse(localStorage.getItem(key) ?? 'null') as unknown;
    return Array.isArray(raw) ? new Set(raw.filter((x): x is string => typeof x === 'string')) : null;
  } catch {
    return null;
  }
}

function writeSet(key: string, s: Set<string>): void {
  try {
    localStorage.setItem(key, JSON.stringify([...s]));
  } catch {
    // Blocked storage: a card may show again, harmless.
  }
}

interface Card {
  kind: 'enemy' | 'gun';
  id: string;
}

export interface UnitCardArt {
  /** Inline CSS for the picture, or '' while there is none worth showing (art not in, or a placeholder). */
  enemy(id: EnemyId): string;
  gun(id: TowerId): string;
}

/**
 * A small card at the side of the screen the first time an enemy shows up on
 * the field or a gun becomes available: picture, name, what it does and what
 * beats it. The battle keeps running; the card slides away by itself or on a tap.
 * An enemy whose art is not in yet is not marked seen, so its card waits for the art.
 */
export class UnitCards {
  readonly el: HTMLElement;
  private readonly enemies: Set<string>;
  private readonly guns: Set<string>;
  private readonly queue: Card[] = [];
  private timer = 0;
  private showing = false;

  /**
   * `seenEnemies` / `knownGuns` seed a save that has no record yet, so a
   * player already past them is not shown cards for old news.
   */
  constructor(
    private readonly art: UnitCardArt,
    seed: { enemies: readonly EnemyId[]; guns: readonly TowerId[] },
  ) {
    this.enemies = readSet(ENEMY_KEY) ?? new Set(seed.enemies);
    this.guns = readSet(GUN_KEY) ?? new Set(seed.guns);
    writeSet(ENEMY_KEY, this.enemies);
    writeSet(GUN_KEY, this.guns);
    this.el = document.createElement('div');
    this.el.className = 'unit-card';
    this.el.setAttribute('role', 'status');
    this.el.addEventListener('click', () => this.next());
  }

  hasSeen(id: EnemyId): boolean {
    return this.enemies.has(id);
  }

  /** An enemy is on the field: its card, the first time. */
  sawEnemy(id: EnemyId): void {
    if (this.enemies.has(id)) return;
    if (!this.art.enemy(id)) return; // no real art yet: wait for it
    this.enemies.add(id);
    writeSet(ENEMY_KEY, this.enemies);
    this.push({ kind: 'enemy', id });
  }

  /** The guns the player may build now: a card for each one new. */
  sawGuns(ids: readonly TowerId[]): void {
    for (const id of ids) {
      if (this.guns.has(id)) continue;
      this.guns.add(id);
      writeSet(GUN_KEY, this.guns);
      this.push({ kind: 'gun', id });
    }
  }

  private push(c: Card): void {
    this.queue.push(c);
    if (!this.showing) this.next();
  }

  private next(): void {
    window.clearTimeout(this.timer);
    const c = this.queue.shift();
    if (!c) {
      this.showing = false;
      this.el.classList.remove('show');
      return;
    }
    this.showing = true;
    this.el.innerHTML = this.html(c);
    // Restart the slide-in.
    this.el.classList.remove('show');
    void this.el.offsetWidth;
    this.el.classList.add('show');
    this.timer = window.setTimeout(() => this.next(), this.queue.length ? QUEUED_MS : SHOW_MS);
  }

  private html(c: Card): string {
    const enemy = c.kind === 'enemy';
    const css = enemy ? this.art.enemy(c.id as EnemyId) : this.art.gun(c.id as TowerId);
    const name = tMaybe(enemy ? `enemy.${c.id}` : `tower.${c.id}`) ?? c.id;
    const lines = enemy
      ? [tMaybe(`enemy.${c.id}.what`), tMaybe(`enemy.${c.id}.beat`)]
      : [tMaybe(`tower.${c.id}.role`), t('card.gunMore')];
    return `<span class="uc-pic">${css ? `<span style="${css}"></span>` : ''}</span>
      <span class="uc-body">
        <span class="uc-kicker">${escapeHtml(t(enemy ? 'card.newEnemy' : 'card.newGun'))}</span>
        <b class="uc-name">${escapeHtml(name)}</b>
        ${lines.filter(Boolean).map((l) => `<span class="uc-line">${escapeHtml(l!)}</span>`).join('')}
      </span>`;
  }
}

function escapeHtml(s: string): string {
  return s.replace(/[&<>"']/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[ch]!);
}
