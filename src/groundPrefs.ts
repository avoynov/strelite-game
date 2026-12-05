const KEY = 'strelite.ground';

/** The ground tier the player picked (a headquarters only unlocks the next one); null until they pick. */
let chosen: number | null | undefined;

export function readGroundTier(): number | null {
  if (chosen !== undefined) return chosen;
  try {
    const n = Number(localStorage.getItem(KEY));
    chosen = Number.isInteger(n) && n > 0 ? n : null;
  } catch {
    chosen = null;
  }
  return chosen;
}

export function writeGroundTier(tier: number): void {
  chosen = tier;
  try {
    localStorage.setItem(KEY, String(tier));
  } catch {
    // Private mode or blocked storage: it holds for this visit only.
  }
}
