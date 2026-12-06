import { t } from '../i18n';
import { TICK } from '../sim/content';
import type { Replay } from '../sim/replay';

/** Playback speeds of a replay. */
export const REPLAY_SPEEDS = [1, 2, 4, 8];

export interface ReplayBarState {
  replay: Replay;
  step: number;
  playing: boolean;
  speed: number;
  wave: number;
  totalWaves: number;
  /** Still getting to the point picked on the slider. */
  seeking: boolean;
  /** The replay ended otherwise than the battle did. */
  astray: boolean;
}

export interface ReplayBarCallbacks {
  close(): void;
  toggle(): void;
  setSpeed(speed: number): void;
  seek(step: number): void;
}

const clock = (steps: number) => {
  const s = Math.max(0, Math.round(steps * TICK));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
};

/** What a replay was: the attack or mission, and how it ended. */
export function replayTitle(r: Replay): string {
  const what = r.mode === 'siege' ? (r.retake ? t('replay.retake') : t('replay.attack', { n: r.level })) : t(r.mode === 'arc' ? 'mission.arc' : 'mission.path', { n: r.level });
  return `${what} · ${t(r.won ? 'replay.won' : 'replay.lost')}`;
}

const ICON = {
  play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4.5v15l12-7.5z"/></svg>',
  pause: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/></svg>',
  close: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>',
  again: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12a8 8 0 1 0 2.4-5.7M4 4v4.5h4.5"/></svg>',
};

/** The bar under a replay: play or pause, speed, a slider through the battle with its waves marked, and the way out. */
export class ReplayBar {
  readonly el: HTMLElement;
  private readonly slider: HTMLInputElement;
  private readonly head: HTMLElement;
  private readonly info: HTMLElement;
  private readonly playBtn: HTMLButtonElement;
  private readonly speedBtn: HTMLButtonElement;
  private readonly marks: HTMLElement;
  private dragging = false;
  private lastKey = '';

  constructor(private readonly cb: ReplayBarCallbacks) {
    this.el = document.createElement('div');
    this.el.className = 'replay-ui';
    this.el.hidden = true;
    this.el.innerHTML = `
      <div class="rp-top">
        <span class="rp-rec" aria-hidden="true"></span>
        <div class="rp-head"></div>
        <button class="rp-x" data-rp="close" aria-label="${t('action.close')}">${ICON.close}</button>
      </div>
      <div class="rp-bar">
        <button class="rp-btn rp-play" data-rp="toggle"></button>
        <div class="rp-track">
          <div class="rp-marks"></div>
          <input class="rp-slider" type="range" min="0" step="1" value="0" aria-label="${t('replay.seek')}">
        </div>
        <button class="rp-btn rp-speed" data-rp="speed"></button>
        <div class="rp-info"></div>
      </div>`;
    this.head = this.el.querySelector('.rp-head')!;
    this.info = this.el.querySelector('.rp-info')!;
    this.slider = this.el.querySelector('.rp-slider')!;
    this.playBtn = this.el.querySelector('.rp-play')!;
    this.speedBtn = this.el.querySelector('.rp-speed')!;
    this.marks = this.el.querySelector('.rp-marks')!;
    this.el.addEventListener('click', (ev) => {
      const b = (ev.target as HTMLElement).closest<HTMLButtonElement>('button[data-rp]');
      if (!b) return;
      if (b.dataset.rp === 'close') this.cb.close();
      else if (b.dataset.rp === 'toggle') this.cb.toggle();
      else if (b.dataset.rp === 'speed') {
        const i = REPLAY_SPEEDS.indexOf(Number(b.dataset.speed));
        this.cb.setSpeed(REPLAY_SPEEDS[(i + 1) % REPLAY_SPEEDS.length]!);
      }
    });
    // Pointer events stay in the bar (the board must not pan under the slider).
    for (const type of ['pointerdown', 'pointermove', 'pointerup', 'wheel']) this.el.addEventListener(type, (ev) => ev.stopPropagation());
    this.slider.addEventListener('pointerdown', () => (this.dragging = true));
    this.slider.addEventListener('input', () => this.cb.seek(Number(this.slider.value)));
    const done = () => (this.dragging = false);
    this.slider.addEventListener('pointerup', done);
    this.slider.addEventListener('change', done);
  }

  show(r: Replay): void {
    this.el.hidden = false;
    this.lastKey = '';
    this.slider.max = String(r.steps);
    this.marks.innerHTML = r.waves
      .map((s, i) => `<i style="left:${((s / Math.max(1, r.steps)) * 100).toFixed(2)}%" title="${t('replay.wave', { n: i + 1 })}"></i>`)
      .join('');
    this.head.innerHTML = `<p class="rp-kicker">${t('replay.title')}</p><p class="rp-name">${replayTitle(r)}${r.resumed ? ` <span class="rp-note">${t('replay.resumed')}</span>` : ''}</p>`;
  }

  hide(): void {
    this.el.hidden = true;
  }

  update(s: ReplayBarState): void {
    const end = s.step >= s.replay.steps;
    const key = [s.playing, s.speed, end, s.wave, s.seeking, s.astray, Math.floor(s.step * TICK)].join();
    if (!this.dragging) this.slider.value = String(s.step);
    if (key === this.lastKey) return;
    this.lastKey = key;
    this.playBtn.innerHTML = s.playing && !end ? ICON.pause : end ? ICON.again : ICON.play;
    this.playBtn.setAttribute('aria-label', t(s.playing && !end ? 'replay.pause' : end ? 'replay.again' : 'replay.play'));
    this.speedBtn.textContent = `${s.speed}×`;
    this.speedBtn.dataset.speed = String(s.speed);
    const waves = s.totalWaves;
    this.info.innerHTML = `<b>${s.wave > 0 ? t('replay.wave', { n: s.wave }) + (waves ? `/${waves}` : '') : t('replay.before')}</b><span>${clock(s.step)} / ${clock(s.replay.steps)}</span>${
      s.seeking ? `<em>${t('replay.seeking')}</em>` : end && s.astray ? `<em class="bad">${t('replay.astray')}</em>` : ''
    }`;
  }
}

export interface ChronicleCallbacks {
  attacks(): readonly Replay[];
  battles(): readonly Replay[];
  watch(id: string): void;
  close(): void;
}

/** The headquarters' chronicle: the last attacks on the base and the last missions, each to watch again. */
export class Chronicle {
  readonly el: HTMLElement;

  constructor(private readonly cb: ChronicleCallbacks) {
    this.el = document.createElement('div');
    this.el.className = 'levels chronicle';
    this.el.hidden = true;
    this.el.setAttribute('role', 'dialog');
    this.el.setAttribute('aria-modal', 'true');
    this.el.addEventListener('click', (ev) => {
      const b = (ev.target as HTMLElement).closest<HTMLButtonElement>('button[data-ch]');
      if (!b) return;
      if (b.dataset.ch === 'close') this.close();
      else {
        this.el.hidden = true;
        this.cb.watch(b.dataset.ch!);
      }
    });
  }

  get isOpen(): boolean {
    return !this.el.hidden;
  }

  open(): void {
    this.render();
    this.el.hidden = false;
  }

  close(): void {
    if (!this.isOpen) return;
    this.el.hidden = true;
    this.cb.close();
  }

  invalidate(): void {
    if (this.isOpen) this.render();
  }

  private row(r: Replay): string {
    const ago = agoText(Date.now() - r.when);
    return `<li><button class="ch-row ${r.won ? 'won' : 'lost'}" data-ch="${r.id}">
        <span class="ch-play" aria-hidden="true">${ICON.play}</span>
        <span class="ch-what">${replayTitle(r)}</span>
        <span class="ch-when">${ago} · ${clock(r.steps)}</span>
      </button></li>`;
  }

  private render(): void {
    const attacks = this.cb.attacks();
    const battles = this.cb.battles();
    const list = (items: readonly Replay[]) => (items.length ? `<ol class="ch-list">${items.map((r) => this.row(r)).join('')}</ol>` : `<p class="ch-empty">${t('chronicle.empty')}</p>`);
    this.el.innerHTML = `
      <header class="lab-head">
        <div>
          <p class="lab-kicker">${t('building.hq')}</p>
          <h1 class="lab-title">${t('chronicle.title')}</h1>
        </div>
        <button class="win-x" data-ch="close" aria-label="${t('action.close')}">${ICON.close}</button>
      </header>
      <div class="ch-body">
        <h2 class="ch-h">${t('chronicle.attacks')}</h2>
        ${list(attacks)}
        <h2 class="ch-h">${t('chronicle.battles')}</h2>
        ${list(battles)}
      </div>
      <footer class="lab-foot">
        <p class="lv-note">${t('chronicle.note')}</p>
        <button class="btn" data-ch="close">${t('action.back')}</button>
      </footer>`;
  }
}

function agoText(ms: number): string {
  const min = Math.floor(ms / 60000);
  if (min < 1) return t('ago.now');
  if (min < 60) return t('ago.min', { n: min });
  const h = Math.floor(min / 60);
  if (h < 24) return t('ago.hours', { n: h });
  return t('ago.days', { n: Math.floor(h / 24) });
}
