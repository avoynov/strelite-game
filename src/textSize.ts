/** Text size of the interface (user 2026-12-07: the one accessibility setting). */
export const TEXT_SIZES = { normal: 1, large: 1.15, larger: 1.3 } as const;
export type TextSize = keyof typeof TEXT_SIZES;
export const TEXT_SIZE_IDS = Object.keys(TEXT_SIZES) as TextSize[];

const KEY = 'strelite.textSize';

export function readTextSize(): TextSize {
  try {
    const v = localStorage.getItem(KEY);
    return TEXT_SIZE_IDS.find((k) => k === v) ?? 'normal';
  } catch {
    return 'normal';
  }
}

/** Set it on the page (every size in the style sheet is scaled by --ts) and keep it. */
export function applyTextSize(size: TextSize, keep = true): void {
  document.documentElement.style.setProperty('--ts', String(TEXT_SIZES[size]));
  if (!keep) return;
  try {
    localStorage.setItem(KEY, size);
  } catch {
    // Private mode or blocked storage: it holds for this visit only.
  }
}
