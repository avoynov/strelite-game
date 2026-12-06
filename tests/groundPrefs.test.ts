import { beforeEach, describe, expect, it, vi } from 'vitest';

describe('ground pick', () => {
  beforeEach(() => {
    vi.resetModules();
    const store = new Map<string, string>();
    vi.stubGlobal('localStorage', { getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => store.set(k, v) });
  });

  it('lays a newly unlocked ground at once; an older pick holds until the next unlocks', async () => {
    const { readGroundTier, writeGroundTier } = await import('../src/groundPrefs');
    expect(readGroundTier(1)).toBe(1);
    expect(readGroundTier(3)).toBe(3);
    writeGroundTier(1);
    expect(readGroundTier(3)).toBe(1);
    expect(readGroundTier(4)).toBe(4);
  });

  it('keeps an older save’s pick (a bare tier number)', async () => {
    localStorage.setItem('strelite.ground', '2');
    const { readGroundTier } = await import('../src/groundPrefs');
    expect(readGroundTier(2)).toBe(2);
    expect(readGroundTier(3)).toBe(3);
  });
});
