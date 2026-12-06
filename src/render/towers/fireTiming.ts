import type { TowerFireArt } from './towerArt';

/**
 * How a shot animation moves through its rendered frames, gun by gun.
 *
 * The position is a fractional frame: 1 is the first fire frame, N the last,
 * N + 1 the aim frame (the gun loaded and ready). A phase moves the position
 * to `to` over `s` seconds with an easing; a hold keeps it still. After the
 * last phase the gun shows its aim frame and waits there for the next shot.
 * The timings follow how the machine would really move: a recoil kicks at once
 * and slows as it returns, a counterweight throw speeds up, a crew winches at
 * an even pace that starts and stops softly, with short pauses between.
 *
 * `blend`: fade the next frame in over the current one. Good when two frames
 * are close (a recoil, a winding crank); off when the frames are far apart,
 * where a fade shows the part twice.
 */
export type Ease = 'linear' | 'in' | 'out' | 'inOut';

export type FirePhase = { to: number; s: number; ease?: Ease } | { hold: number };

export interface FireTiming {
  /** Number of rendered fire frames these phases are written for. */
  frames: number;
  phases: FirePhase[];
  blend: boolean;
}

/** A recoil gun: the kick is frame 1, the barrel runs back home slowing to a stop. */
const recoil = (frames: number, s: number): FireTiming => ({ frames, phases: [{ to: frames + 1, s, ease: 'out' }], blend: true });

/**
 * The trebuchet, as first rendered (16 frames): 1 latch tripped … 6 the round
 * leaves … 9 end of the throw, 10-11 the arm rocks back, 12-16 the crew winches
 * it down, 16 a new round in the pouch. Five frames for the winch: it cuts.
 */
const TREBUCHET_16: FireTiming = {
  frames: 16,
  phases: [
    { to: 6, s: 0.34, ease: 'in' },
    { to: 9, s: 0.24, ease: 'out' },
    { to: 11, s: 0.3, ease: 'inOut' },
    { hold: 0.4 },
    { to: 16, s: 1.25, ease: 'inOut' },
    { hold: 0.15 },
    { to: 17, s: 0.12 },
  ],
  blend: false,
};

/**
 * The trebuchet with in-betweens (46 frames, art/pipeline trebuchet.FIRE_KEYS):
 * 11 the release, 17 end of the throw, 23 rocked back to rest, 23-46 the winch
 * (one frame per ~6.5° of arm), 46 a new round in the pouch.
 */
const TREBUCHET_46: FireTiming = {
  frames: 46,
  phases: [
    { to: 11, s: 0.34, ease: 'in' },
    { to: 17, s: 0.24, ease: 'out' },
    { to: 23, s: 0.32, ease: 'inOut' },
    { hold: 0.4 },
    { to: 46, s: 1.3, ease: 'inOut' },
    { hold: 0.15 },
    { to: 47, s: 0.12 },
  ],
  blend: true,
};

/** Per gun, one timing for each rendered frame count (the art may be re-rendered with more). */
export const FIRE_TIMINGS: Record<string, FireTiming[]> = {
  trebuchet: [TREBUCHET_16, TREBUCHET_46],
};

export const FIRE_TIMING: Record<string, FireTiming> = {
  // 1 loosed, 2 the bolt away, 3-4 the slider runs forward and the claw takes the
  // string, 5-11 winding back, 12 the next bolt laid in.
  scorpion: {
    frames: 12,
    phases: [
      { to: 2, s: 0.06 },
      { to: 4, s: 0.24, ease: 'inOut' },
      { hold: 0.15 },
      { to: 11, s: 0.9, ease: 'inOut' },
      { hold: 0.1 },
      { to: 13, s: 0.22, ease: 'inOut' },
    ],
    blend: true,
  },
  // 1 the weight half down, 2 bottom: the spear leaves; 3-4 the feed pushes the next
  // spear in; 5-8 the crew hauls the weight back up.
  zadnoper: {
    frames: 8,
    phases: [
      { to: 2, s: 0.1, ease: 'in' },
      { to: 4, s: 0.32, ease: 'inOut' },
      { hold: 0.2 },
      { to: 9, s: 1.0, ease: 'inOut' },
    ],
    blend: true,
  },
  // 1 braced, 2 the harpoon away (kick), 3-5 the gun settles, 6 a new harpoon.
  harpoon: {
    frames: 6,
    phases: [
      { to: 2, s: 0.07 },
      { to: 5, s: 0.42, ease: 'out' },
      { hold: 0.25 },
      { to: 7, s: 0.3, ease: 'inOut' },
    ],
    blend: true,
  },
  // 1-2 the wheel flings the disc, 3-4 it spins on, 5-6 the next disc rises into place.
  ricochet: {
    frames: 6,
    phases: [
      { to: 2, s: 0.08, ease: 'in' },
      { to: 5, s: 0.38, ease: 'out' },
      { hold: 0.15 },
      { to: 7, s: 0.3, ease: 'inOut' },
    ],
    blend: true,
  },
  // 1-4 the launcher rocks back from the salvo, 5-6 reloaded.
  rockets: {
    frames: 6,
    phases: [{ to: 5, s: 0.38, ease: 'out' }, { hold: 0.35 }, { to: 7, s: 0.25, ease: 'inOut' }],
    blend: true,
  },
  // The glow flares and dies away.
  flasher: { frames: 4, phases: [{ to: 5, s: 0.45, ease: 'out' }], blend: true },
  zis3: recoil(6, 0.55),
  howitzer: recoil(6, 0.8),
  railgun: recoil(6, 0.55),
  tarkan: recoil(6, 0.45),
};

export function ease(kind: Ease | undefined, t: number): number {
  if (kind === 'in') return t * t;
  if (kind === 'out') return 1 - (1 - t) * (1 - t);
  if (kind === 'inOut') return t * t * (3 - 2 * t);
  return t;
}

/** The timing for a gun's shot: its own table when it matches the art, else every frame at `fps`. */
export function timingFor(tower: string, fire: TowerFireArt): FireTiming {
  const own = [FIRE_TIMING[tower], ...(FIRE_TIMINGS[tower] ?? [])].find((t) => t?.frames === fire.frames);
  if (own) return own;
  return { frames: fire.frames, phases: [{ to: fire.frames + 1, s: fire.frames / fire.fps }], blend: false };
}

/** Seconds the phases take. */
export function timingLength(t: FireTiming): number {
  return t.phases.reduce((sum, p) => sum + ('hold' in p ? p.hold : p.s), 0);
}

/**
 * Where the shot is `age` seconds in: a fractional frame (see FireTiming), or 0
 * once it is over. A reload shorter than the animation squeezes all of it.
 */
export function timingPos(t: FireTiming, age: number, reload: number): number {
  const len = timingLength(t);
  const k = reload > 0 && reload < len ? reload / len : 1;
  let pos = 1;
  let at = 0;
  for (const p of t.phases) {
    const d = ('hold' in p ? p.hold : p.s) * k;
    if (age < at + d) {
      if ('hold' in p) return pos;
      return pos + (p.to - pos) * ease(p.ease, (age - at) / d);
    }
    at += d;
    if (!('hold' in p)) pos = p.to;
  }
  return 0;
}

/** Seconds until the position first reaches `frame` (the release). */
export function timingTimeTo(t: FireTiming, frame: number, reload: number): number {
  const len = timingLength(t);
  const k = reload > 0 && reload < len ? reload / len : 1;
  let pos = 1;
  let at = 0;
  if (frame <= 1) return 0;
  for (const p of t.phases) {
    if ('hold' in p) {
      at += p.hold * k;
      continue;
    }
    if (p.to >= frame && pos < frame) {
      // Invert the easing by bisection; it is monotonic.
      const want = (frame - pos) / (p.to - pos);
      let lo = 0;
      let hi = 1;
      for (let i = 0; i < 30; i++) {
        const mid = (lo + hi) / 2;
        if (ease(p.ease, mid) < want) lo = mid;
        else hi = mid;
      }
      return at + hi * p.s * k;
    }
    at += p.s * k;
    pos = p.to;
  }
  return at;
}
