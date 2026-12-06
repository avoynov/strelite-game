import { REPLAY_VERSION, type Replay } from './sim/replay';

/** The last battles kept for watching again: missions and attacks on the base apart. */
export const KEEP_BATTLES = 10;
export const KEEP_ATTACKS = 5;
const KEY = 'strelite.replays';

interface Saved {
  battles: Replay[];
  attacks: Replay[];
}

function read(): Saved {
  try {
    const raw = JSON.parse(localStorage.getItem(KEY) ?? 'null') as Partial<Saved> | null;
    const ok = (r: Replay) => r && r.v === REPLAY_VERSION && Array.isArray(r.log) && typeof r.steps === 'number';
    return { battles: (raw?.battles ?? []).filter(ok), attacks: (raw?.attacks ?? []).filter(ok) };
  } catch {
    return { battles: [], attacks: [] };
  }
}

export class ReplayStore {
  private saved = read();

  /** Newest first. */
  get battles(): readonly Replay[] {
    return this.saved.battles;
  }

  get attacks(): readonly Replay[] {
    return this.saved.attacks;
  }

  find(id: string): Replay | null {
    return this.saved.attacks.find((r) => r.id === id) ?? this.saved.battles.find((r) => r.id === id) ?? null;
  }

  add(r: Replay): void {
    const s = this.saved;
    if (r.mode === 'siege') s.attacks = [r, ...s.attacks].slice(0, KEEP_ATTACKS);
    else s.battles = [r, ...s.battles].slice(0, KEEP_BATTLES);
    this.write();
  }

  /** Keep what fits: when storage is full, the oldest go first. */
  private write(): void {
    const s = this.saved;
    for (;;) {
      try {
        localStorage.setItem(KEY, JSON.stringify(s));
        return;
      } catch {
        // Blocked storage, or nothing left to drop: replays live only until the page closes.
        if (!s.battles.length && !s.attacks.length) return;
        const longer = s.battles.length >= s.attacks.length ? s.battles : s.attacks;
        longer.pop();
      }
    }
  }
}
