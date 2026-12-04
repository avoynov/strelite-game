import { describe, expect, it } from 'vitest';
import { TOWER_IDS } from '../src/sim/content';
import { Game } from '../src/sim/game';
import { buildPathMap, MEADOW } from '../src/sim/maps';
import { LAB_LEVELS } from '../src/sim/base';
import { STAGE_DAYS, STAGE_SPLIT } from '../src/sim/stages';
import { ACTS, bank, battleTakings, levelHq, MASTERY_DAMAGE, newResearch, pause, RESEARCH, researchItem, resume, sanitize, settle, start, startError, status, upgrades, victoryBonus } from '../src/sim/research';

describe('research', () => {
  it('every item needs only items that exist, and deeper items cost more and take longer', () => {
    const ids = new Set(RESEARCH.map((r) => r.id));
    for (const r of RESEARCH) {
      for (const req of r.requires) {
        expect(ids.has(req), `${r.id} needs ${req}`).toBe(true);
        const before = RESEARCH.find((x) => x.id === req)!;
        if (before.branch === r.branch) {
          expect(r.cost, r.id).toBeGreaterThan(before.cost);
          expect(r.seconds, r.id).toBeGreaterThan(before.seconds);
        }
      }
    }
  });

  it('a newer gun takes more gold and time than an older one to reach the same level', () => {
    for (let n = 4; n <= 7; n++) {
      const items = TOWER_IDS.map((g) => researchItem(`lvl${n}.${g}`)!);
      for (let i = 1; i < items.length; i++) {
        expect(items[i]!.cost, items[i]!.id).toBeGreaterThan(items[i - 1]!.cost);
        expect(items[i]!.seconds, items[i]!.id).toBeGreaterThan(items[i - 1]!.seconds);
      }
    }
  });

  it("each act lasts its stage's research share: every place busy, or its longest chain", () => {
    for (let act = 1; act <= ACTS; act++) {
      const items = RESEARCH.filter((r) => (r.hq ?? 1) === act);
      const chain = new Map<string, number>();
      const end = (r: (typeof items)[number]): number => {
        if (!chain.has(r.id)) chain.set(r.id, r.seconds + Math.max(0, ...r.requires.map((q) => items.find((x) => x.id === q)).filter((x) => x !== undefined).map(end)));
        return chain.get(r.id)!;
      };
      const days = Math.max(items.reduce((s, r) => s + r.seconds, 0) / LAB_LEVELS[act - 1]!.slots, ...items.map(end)) / 86400;
      const want = STAGE_DAYS[act - 1]! * STAGE_SPLIT.research;
      expect(days / want, `act ${act}: ${days.toFixed(1)} of ${want.toFixed(1)} days`).toBeGreaterThan(0.95);
      expect(days / want, `act ${act}: ${days.toFixed(1)} of ${want.toFixed(1)} days`).toBeLessThan(1.05);
    }
  });

  it('costs gold, runs one at a time and finishes on the clock', () => {
    let s = bank(newResearch(), 300);
    expect(startError(s, 'boost.damage1')).toBe('locked');
    expect(startError(s, 'fx.zis3')).toBe('locked');
    expect(startError(s, 'boost.lives1')).toBe('locked');
    expect(startError(bank(newResearch(), 200), 'fx.crossbow')).toBe('noGold');
    s = start(s, 'boost.gold1', 0);
    const ms = researchItem('boost.gold1')!.seconds * 1000;
    expect(s.gold).toBe(100);
    expect(status(s, 'boost.gold1')).toBe('active');
    expect(startError(bank(s, 5000), 'fx.crossbow')).toBe('busy');
    expect(settle(s, ms - 1)).toBe(s);
    s = settle(s, ms);
    expect(s.done).toEqual(['boost.gold1']);
    expect(s.active).toEqual([]);
    expect(startError(s, 'boost.gold1')).toBe('done');
  });

  it('a faster clock shortens the timer', () => {
    const s = start(bank(newResearch(), 1000), 'boost.gold1', 0, 600);
    expect(s.active[0]?.endsAt).toBe((researchItem('boost.gold1')!.seconds * 1000) / 600);
  });

  it('banks only the gold a battle earned and did not spend, plus a bonus for a win', () => {
    expect(battleTakings(500, 120, false, 1)).toBe(120); // the starting gold stays behind
    expect(battleTakings(30, 400, false, 1)).toBe(30); // spent is spent
    expect(battleTakings(30, 400, true, 3)).toBe(30 + victoryBonus(3));
  });

  it('opens gun levels 4 and 5 only through research', () => {
    const none = upgrades([], TOWER_IDS);
    expect(none.maxLevel.crossbow).toBe(3);
    expect(upgrades(['lvl4.crossbow', 'lvl5.crossbow'], TOWER_IDS).maxLevel.crossbow).toBe(5);
    const g = new Game(buildPathMap(MEADOW), { upgrades: none });
    g.money = 10000;
    g.build('crossbow', 2, 2);
    const t = g.towers[0]!;
    g.upgrade(t.id);
    g.upgrade(t.id);
    expect(t.level + 1).toBe(3);
    expect(g.upgrade(t.id)).toEqual({ ok: false, reason: 'levelLocked' });
  });

  it('repairs a broken save', () => {
    expect(sanitize(null)).toEqual(newResearch());
    expect(sanitize({ gold: -5, done: ['fx.crossbow', 'nope', 'fx.crossbow'], active: { id: 'fx.crossbow', endsAt: 1 } })).toEqual({ gold: 0, done: ['fx.crossbow'], active: [], pausedAt: null, halfPrice: [] });
    // An older save with one running item keeps it.
    expect(sanitize({ gold: 1, done: [], active: { id: 'fx.crossbow', endsAt: 5 } }).active).toEqual([{ id: 'fx.crossbow', endsAt: 5 }]);
    // Gun unlocks are no longer research (the headquarters brings the guns): a save's old ones drop out.
    expect(sanitize({ gold: 1, done: ['gun.howitzer', 'fx.crossbow'] }).done).toEqual(['fx.crossbow']);
  });

  it('applies boosts and effects to the battle', () => {
    const all = RESEARCH.map((r) => r.id);
    const base = new Game(buildPathMap(MEADOW), { upgrades: upgrades([], TOWER_IDS) });
    const g = new Game(buildPathMap(MEADOW), { upgrades: upgrades(all, TOWER_IDS) });
    // Every boost: gold 100 + 300 + 250, lives 5 + 5, damage +10 +10 +30 +40 +25 +50 %, reload ×0.85 ×0.9 ×0.75.
    expect(g.money).toBe(base.money + 650);
    expect(g.lives).toBe(base.lives + 10);
    // The damage boosts, and the full crossbow set on top.
    expect(g.levelStats('crossbow', 0).damage).toBeCloseTo(base.levelStats('crossbow', 0).damage * 2.65 * (1 + MASTERY_DAMAGE), 1);
    expect(g.levelStats('railgun', 0).fireInterval).toBeCloseTo(base.levelStats('railgun', 0).fireInterval * 0.85 * 0.9 * 0.75 * 0.8, 2);
    expect(g.levelStats('zis3', 0).range).toBe(base.levelStats('zis3', 0).range + 1);
    expect(g.defOf('crossbow').pierce).toBe(0.25);
    expect(g.defOf('scorpion').passThrough).toBe(2);
    expect(g.defOf('greekfire').rampTime).toBe(1);
  });

  it('the laboratory: a higher one runs two at once (no faster); the headquarters brings deeper items into the tree, the laboratory opens them; destroyed, it stops the clocks', () => {
    const rich = bank(newResearch(), 100000);
    // Level 1: one at a time.
    let s = start(rich, 'boost.gold1', 0);
    expect(startError(s, 'fx.crossbow')).toBe('busy');
    // Level 4 (index 3): two at once, at the same speed.
    const lab4 = { level: 3, standing: true };
    s = start(rich, 'boost.gold1', 0, 1, lab4);
    expect(s.active[0]!.endsAt).toBe(researchItem('boost.gold1')!.seconds * 1000);
    expect(startError(s, 'fx.crossbow', lab4)).toBeNull();
    s = start(s, 'fx.crossbow', 0, 1, lab4);
    expect(s.active).toHaveLength(2);
    expect(startError(s, 'lvl4.crossbow', lab4)).toBe('busy');
    // The headquarters decides how far the tree reaches.
    expect(startError(rich, 'lvl4.railgun')).toBe('hqLevel');
    expect(startError(rich, 'lvl4.railgun', { level: 8, standing: true, hq: 6 })).toBe('hqLevel');
    // In the tree (act VIII, as its table says), it also needs a laboratory raised as far.
    expect(startError(rich, 'lvl4.railgun', { level: 0, standing: true, hq: 7 })).toBe('labLevel');
    expect(startError(rich, 'lvl4.railgun', { level: 7, standing: true, hq: 7 })).toBeNull();
    // Each level waits for its own headquarters and laboratory: the crossbow's IV for III, its V for VI.
    expect(startError(rich, 'lvl4.crossbow', { level: 1, standing: true, hq: 10 })).toBe('labLevel');
    expect(startError(rich, 'lvl4.crossbow', { level: 2, standing: true, hq: 10 })).toBeNull();
    expect(startError({ ...rich, done: ['lvl4.crossbow'] }, 'lvl5.crossbow', { level: 4, standing: true, hq: 10 })).toBe('labLevel');
    expect(startError({ ...rich, done: ['lvl4.crossbow'] }, 'lvl5.crossbow', { level: 5, standing: true, hq: 10 })).toBeNull();
    for (const g of TOWER_IDS) for (let n = 4; n <= 7; n++) expect(researchItem(`lvl${n}.${g}`)!.hq ?? 1, `${g} ${n}`).toBe(levelHq(g, n));
    // The deeper (dearer) the item, the higher the headquarters that brings it into the tree.
    for (const r of RESEARCH) for (const req of r.requires) expect(r.hq ?? 1, r.id).toBeGreaterThanOrEqual(RESEARCH.find((x) => x.id === req)!.hq ?? 1);
    expect(RESEARCH.filter((r) => (r.hq ?? 1) === 5).length).toBeGreaterThan(0);
    // Destroyed: nothing starts, nothing finishes; rebuilt, the clock goes on.
    expect(startError(rich, 'boost.gold1', { level: 0, standing: false })).toBe('noLab');
    const ms = researchItem('boost.gold1')!.seconds * 1000;
    let p = start(rich, 'boost.gold1', 0);
    p = pause(p, 60_000);
    expect(settle(p, ms + 10 * 60_000)).toBe(p);
    p = resume(p, 10 * 60_000);
    expect(settle(p, ms + 9 * 60_000 - 1).done).toEqual([]);
    expect(settle(p, ms + 9 * 60_000).done).toEqual(['boost.gold1']);
  });
});
