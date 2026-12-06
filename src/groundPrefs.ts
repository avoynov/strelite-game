const KEY = 'strelite.ground';

/** What is kept: the ground the player laid, and the newest one the headquarters had unlocked then. */
interface GroundPick {
  tier: number | null;
  newest: number;
}

let kept: GroundPick | undefined;

function load(): GroundPick {
  if (kept) return kept;
  try {
    const raw = localStorage.getItem(KEY);
    const v = raw === null ? null : (JSON.parse(raw) as unknown);
    // Older saves kept only the tier: take it as laid when its ground was the newest.
    if (typeof v === 'number') kept = { tier: v, newest: v };
    else if (v && typeof v === 'object') {
      const o = v as Partial<GroundPick>;
      kept = { tier: Number.isInteger(o.tier) ? o.tier! : null, newest: Number.isInteger(o.newest) ? o.newest! : 0 };
    } else kept = { tier: null, newest: 0 };
  } catch {
    kept = { tier: null, newest: 0 };
  }
  return kept;
}

function save(p: GroundPick): void {
  kept = p;
  try {
    localStorage.setItem(KEY, JSON.stringify(p));
  } catch {
    // Private mode or blocked storage: it holds for this visit only.
  }
}

/**
 * The ground tier to lay, given the newest one the headquarters has unlocked:
 * a newly unlocked ground is laid at once; the player may then go back to an
 * older one, and that stays until the next ground unlocks.
 */
export function readGroundTier(newest: number): number | null {
  const p = load();
  if (newest > p.newest) save({ tier: newest, newest });
  return kept!.tier;
}

export function writeGroundTier(tier: number): void {
  save({ tier, newest: Math.max(load().newest, tier) });
}
