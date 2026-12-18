import { describe, expect, it } from 'vitest';
import { answers, hintForLeak } from '../src/ui/hints';

const gun = (def: 'crossbow' | 'zis3' | 'howitzer' | 'scorpion', level = 0, standing = true) => ({ def, level, standing });

describe('hints', () => {
  it('a flyer through with nothing that shoots the air names the guns that do', () => {
    const h = hintForLeak('drone', [gun('zis3')], ['crossbow', 'zis3', 'scorpion']);
    expect(h?.id).toBe('air');
    expect(h?.params.guns).toContain('Самострел');
    expect(h?.params.guns).not.toContain('ЗИС-3');
  });

  it('no air hint when an anti-air gun stands on the field', () => {
    expect(hintForLeak('drone', [gun('crossbow')], ['crossbow'])).toBeNull();
  });

  it('a wrecked anti-air gun does not count', () => {
    expect(hintForLeak('drone', [gun('crossbow', 0, false)], ['crossbow'])?.id).toBe('air');
  });

  it('armour no gun on the field gets through calls for the heavy guns', () => {
    const h = hintForLeak('apc', [gun('crossbow')], ['crossbow', 'zis3', 'howitzer']);
    expect(h?.id).toBe('armor');
    expect(h?.params.guns).not.toContain('Самострел');
  });

  it('light enemies never call for a hint', () => {
    expect(hintForLeak('infantry', [], ['crossbow'])).toBeNull();
    expect(hintForLeak('moto', [], ['crossbow'])).toBeNull();
  });

  it('ZIS-3 cannot answer armour above its limit', () => {
    expect(answers('zis3', 0, 'tank')).toBe(false);
    expect(answers('zis3', 0, 'apc')).toBe(true);
  });
});
