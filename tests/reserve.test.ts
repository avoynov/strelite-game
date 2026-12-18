import { describe, expect, it } from 'vitest';
import { ENEMIES, ENEMY_IDS } from '../src/sim/content';
import { Game } from '../src/sim/game';
import { buildPathMap, MEADOW } from '../src/sim/maps';
import { RESERVE, reserveGroups, waveOfStrength, waveSpec } from '../src/sim/waves';
import { run } from './helpers/bot';

const newGame = (hqLevel: number) => new Game(buildPathMap(MEADOW), { level: 20, totalWaves: 15, hqLevel });

describe('reserve', () => {
  it('its units never come in the plain waves', () => {
    const reserve = ENEMY_IDS.filter((id) => (ENEMIES[id] as { reserve?: boolean }).reserve);
    expect(reserve.sort()).toEqual(['banner', 'siegetower', 'smokecart']);
    for (const level of [1, 50, 159, 289]) {
      for (let n = 1; n <= 20; n++) for (const g of waveSpec(n, level, 10).groups) expect(reserve).not.toContain(g.enemy);
    }
    for (let k = 4; k < 24; k++) for (const g of waveOfStrength(k, 300, 10).groups) expect(reserve).not.toContain(g.enemy);
  });

  it('opens with headquarters III and only before the first wave', () => {
    expect(newGame(RESERVE.hq - 1).setReserve(true)).toEqual({ ok: false, reason: 'locked' });
    const g = newGame(RESERVE.hq);
    expect(g.setReserve(true)).toEqual({ ok: true });
    g.startWave();
    expect(g.setReserve(false)).toEqual({ ok: false, reason: 'busy' });
    expect(g.reserve).toBe(true);
  });

  it('adds banner-bearers every wave, a smoke cart every second, a siege tower every third', () => {
    expect(reserveGroups(5, 20).map((g) => g.enemy)).toEqual(['banner']);
    expect(reserveGroups(6, 20).map((g) => g.enemy)).toEqual(['banner', 'smokecart', 'siegetower']);
  });

  it('a battle with the reserve runs and the reserve shows up', () => {
    const g = newGame(RESERVE.hq);
    g.setReserve(true);
    g.startWave();
    const seen = new Set<string>();
    for (let i = 0; i < 600; i++) {
      run(g, 0.1);
      for (const e of g.enemies) seen.add(e.def);
    }
    expect(seen.has('banner')).toBe(true);
  });
});
