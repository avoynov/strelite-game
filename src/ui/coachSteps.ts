import type { MessageKey } from '../i18n';
import type { Selection } from '../render/boardRenderer';
import type { BuildingKind } from '../sim/base';
import type { Game } from '../sim/game';
import type { CoachStep, CoachTarget } from './coach';

export interface CoachWorld {
  game(): Game;
  selection(): Selection | null;
  anchor(sel: Selection): { x: number; top: number; bottom: number } | null;
  /** Highest mission level won, path or arc. */
  won(): number;
  /** The research screen has been opened at least once. */
  labSeen(): boolean;
  /** Attacks on the base fought so far (1 = none yet). */
  attack(): number;
}

const btn = (sel: string): CoachTarget | null => {
  const el = document.querySelector(`#hud ${sel}`);
  return el ? { el } : null;
};
/** The confirm button of an open step sheet: its own text explains, so just the ring. */
const sheetGo = (): CoachTarget | null => {
  const el = document.querySelector('#hud-sheet [data-action="go"]');
  return el ? { el, quiet: true } : null;
};

/** A box around a building or gun on the board, from its screen anchor. */
const around = (a: { x: number; top: number; bottom: number }): CoachTarget => {
  const h = Math.max(40, a.bottom - a.top);
  return { x: a.x, y: (a.top + a.bottom) / 2, w: h * 1.3, h };
};

/**
 * A new player's first minutes, in order: out to the first mission, build a
 * gun, start the wave, raise a gun, then back in the base the laboratory and
 * the first defence of the base. Each step is a single short line.
 */
export function coachSteps(w: CoachWorld): CoachStep[] {
  const g = () => w.game();
  const inBase = () => !!g().base;
  const peace = () => g().phase === 'build' && g().wave === 0 && g().raidTime === null;
  const picked = (what: BuildingKind) => {
    const s = w.selection();
    return s?.kind === 'building' && s.what === what;
  };
  const building = (what: BuildingKind): CoachTarget | null => {
    const a = w.anchor({ kind: 'building', what });
    return a ? around(a) : null;
  };
  /** A building's bar button once it is tapped, else the building itself. */
  const via = (what: BuildingKind, button: string): CoachTarget | null => (picked(what) ? btn(button) : building(what));
  const mission = () => !inBase() && g().phase !== 'won' && g().phase !== 'lost';
  const missionGuns = () => (inBase() ? [] : g().towers);

  return [
    {
      id: 'muster',
      text: (): MessageKey => (picked('muster') ? 'coach.path' : 'coach.muster'),
      when: () => inBase() && peace(),
      done: () => !inBase() || w.won() > 0,
      target: () => via('muster', '[data-action="mission"][data-def="path"]'),
    },
    {
      id: 'build',
      text: (): MessageKey => (btn('[data-action="build"]') ? 'coach.build' : 'coach.pick'),
      when: () => mission() && g().phase === 'build' && g().towers.length === 0,
      done: () => missionGuns().length > 0 || w.won() > 0,
      target: () => btn('[data-action="build"]') ?? btn('[data-action="pick"]'),
    },
    {
      id: 'wave',
      text: (): MessageKey => 'coach.wave',
      when: () => mission() && g().phase === 'build' && g().wave === 0 && g().towers.length > 0,
      done: () => (!inBase() && g().wave > 0) || w.won() > 0,
      target: () => btn('[data-action="wave"]'),
    },
    {
      id: 'upgrade',
      // While a gun is still being placed, a tap on the board moves its outline: put it away first.
      text: (): MessageKey => (!sheetGo() && btn('[data-action="cancel"]') ? 'coach.cancel' : 'coach.upgrade'),
      when: () => mission() && g().wave > 0 && missionGuns().some((tw) => (g().upgradeCost(tw) ?? Infinity) <= g().money),
      done: () => missionGuns().some((tw) => tw.level > 0),
      // The first mission over without it: not worth stopping for any more.
      skip: () => w.won() > 0 || inBase(),
      target: () => {
        const go = sheetGo();
        if (go) return go;
        const cancel = btn('[data-action="cancel"]');
        if (cancel) return cancel;
        const s = w.selection();
        if (s?.kind === 'tower') return btn('[data-action="upgrade"]');
        const tw = missionGuns().find((x) => (g().upgradeCost(x) ?? Infinity) <= g().money);
        const a = tw && w.anchor({ kind: 'tower', id: tw.id });
        return a ? around(a) : null;
      },
    },
    {
      // Back in the base without a win yet: straight out again.
      id: 'again',
      text: (): MessageKey => (picked('muster') ? 'coach.path' : 'coach.again'),
      when: () => inBase() && peace() && w.won() === 0,
      done: () => w.won() > 0,
      target: () => via('muster', '[data-action="mission"][data-def="path"]'),
    },
    {
      id: 'lab',
      text: (): MessageKey => 'coach.lab',
      when: () => inBase() && peace() && w.won() > 0,
      done: () => w.labSeen(),
      target: () => via('lab', '[data-action="lab"]'),
    },
    {
      id: 'provoke',
      text: (): MessageKey => 'coach.provoke',
      when: () => inBase() && peace() && w.won() > 0,
      done: () => w.attack() > 1 || (inBase() && !peace()),
      target: () => sheetGo() ?? via('hq', '[data-action="provoke"]'),
    },
  ];
}
