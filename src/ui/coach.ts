import { t, type MessageKey } from '../i18n';

/** Where a step points: a button on screen, or a spot on the board in screen pixels. */
/** `quiet`: ring only, no bubble (e.g. on a sheet whose own text says it all). */
export type CoachTarget = ({ el: Element } | { x: number; y: number; w?: number; h?: number }) & { quiet?: boolean };

/**
 * One step of the first-minutes guide. It shows while `when()` holds, points at
 * `target()`, and is passed for good once `done()` (or `skip()`) holds.
 */
export interface CoachStep {
  id: string;
  text(): MessageKey;
  when(): boolean;
  done(): boolean;
  /** Passed without being shown, e.g. the battle ended before it came up. */
  skip?(): boolean;
  target(): CoachTarget | null;
}

const KEY = 'strelite.coach';

function readStep(): number | 'off' {
  try {
    const v = localStorage.getItem(KEY);
    if (v === 'off') return 'off';
    return Math.max(0, Math.floor(Number(v) || 0));
  } catch {
    return 0;
  }
}

function writeStep(v: number | 'off'): void {
  try {
    localStorage.setItem(KEY, String(v));
  } catch {
    // Blocked storage: the guide starts over next time, harmless.
  }
}

/**
 * The guide for a new player's first minutes: one small bubble at a time with
 * a pulsing ring on what to tap, and "Пропусни" to stop it for good. It never
 * blocks the game: taps go through everywhere except on the bubble itself.
 */
export class Coach {
  readonly el: HTMLElement;
  private readonly bubble: HTMLElement;
  private readonly text: HTMLElement;
  private readonly ring: HTMLElement;
  private at: number | 'off';
  private shown = '';

  constructor(private readonly steps: CoachStep[], seasoned: boolean) {
    this.at = readStep();
    // A player who has already won a mission or researched something needs no guide.
    if (this.at === 0 && seasoned) this.stop();
    this.el = document.createElement('div');
    this.el.className = 'coach';
    this.el.innerHTML = `<div class="coach-ring"></div>
      <div class="coach-bubble" role="status"><p class="coach-text"></p><button class="coach-skip" type="button"></button></div>`;
    this.bubble = this.el.querySelector('.coach-bubble')!;
    this.text = this.el.querySelector('.coach-text')!;
    this.ring = this.el.querySelector('.coach-ring')!;
    const skip = this.el.querySelector<HTMLButtonElement>('.coach-skip')!;
    skip.addEventListener('click', () => this.stop());
    this.el.hidden = true;
  }

  get active(): boolean {
    return this.at !== 'off';
  }

  stop(): void {
    this.at = 'off';
    writeStep('off');
    if (this.el) this.el.hidden = true;
  }

  /** Called every frame: move on past finished steps, then show the current one if its time has come. */
  tick(blocked: boolean): void {
    if (this.at === 'off') return;
    let moved = false;
    while (this.at < this.steps.length) {
      const s = this.steps[this.at]!;
      if (!s.done() && !s.skip?.()) break;
      this.at++;
      moved = true;
    }
    if (this.at >= this.steps.length) {
      this.stop();
      return;
    }
    if (moved) writeStep(this.at);
    // The first step still to do whose moment it is: a player who wanders off (back to the base
    // before building, say) is met by the step that fits where they are.
    const step = blocked ? null : this.steps.slice(this.at).find((s) => !s.done() && !s.skip?.() && s.when());
    const target = step ? step.target() : null;
    const rect = target && rectOf(target);
    if (!rect) {
      this.el.hidden = true;
      return;
    }
    this.el.hidden = false;
    this.bubble.hidden = !!target.quiet;
    const msg = step!.text();
    const key = `${msg}:${this.shownLang()}`;
    if (this.shown !== key) {
      this.shown = key;
      this.text.textContent = t(msg);
      this.el.querySelector('.coach-skip')!.textContent = t('coach.skip');
    }
    this.place(rect);
  }

  private shownLang(): string {
    return document.documentElement.lang;
  }

  private place(r: { x: number; y: number; w: number; h: number }): void {
    const pad = 6;
    this.ring.style.left = `${r.x - pad}px`;
    this.ring.style.top = `${r.y - pad}px`;
    this.ring.style.width = `${r.w + pad * 2}px`;
    this.ring.style.height = `${r.h + pad * 2}px`;
    const bw = this.bubble.offsetWidth;
    const bh = this.bubble.offsetHeight;
    const vw = window.innerWidth;
    const gap = 14;
    // Above the target when it fits under the top bar, else below it.
    const above = r.y - pad - gap - bh > 64;
    const top = above ? r.y - pad - gap - bh : r.y + r.h + pad + gap;
    const cx = r.x + r.w / 2;
    const left = Math.max(8, Math.min(vw - bw - 8, cx - bw / 2));
    this.bubble.style.left = `${left}px`;
    this.bubble.style.top = `${top}px`;
    this.bubble.classList.toggle('below', !above);
    this.bubble.style.setProperty('--tip', `${Math.max(14, Math.min(bw - 14, cx - left))}px`);
  }
}

function rectOf(target: CoachTarget): { x: number; y: number; w: number; h: number } | null {
  if ('el' in target) {
    const b = target.el.getBoundingClientRect();
    if (b.width === 0 && b.height === 0) return null;
    return { x: b.left, y: b.top, w: b.width, h: b.height };
  }
  const w = target.w ?? 56;
  const h = target.h ?? 56;
  return { x: target.x - w / 2, y: target.y - h / 2, w, h };
}
