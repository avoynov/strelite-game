import { describe, expect, it } from 'vitest';
import { Game } from '../src/sim/game';
import { buildPathMap, MEADOW } from '../src/sim/maps';
import { waveOfStrength } from '../src/sim/waves';
import { afterBattle, commanderLevel, healSeconds, isDown, parseCommander, skillsAt, SKILLS } from '../src/sim/commander';
import { run } from './helpers/bot';

const newGame = (commander?: { level: number; skills: ('forward' | 'strike')[] }) =>
  new Game(buildPathMap(MEADOW), { level: 6, totalWaves: 15, waves: (n, l) => waveOfStrength(n, l), commander });

describe('Войвода', () => {
  it('is on the field only when given', () => {
    expect(newGame().commander).toBeNull();
    expect(newGame({ level: 1, skills: [] }).commander).not.toBeNull();
  });

  it('walks where he is sent and fights a wave on his own', () => {
    const g = newGame({ level: 5, skills: [] });
    const c = g.commander!;
    expect(g.moveCommander(1, 5).ok).toBe(true);
    g.startWave();
    run(g, 60);
    expect(Math.hypot(c.x - 1, c.y - 5)).toBeLessThan(0.1);
    expect(c.kills + (c.down ? 1 : 0)).toBeGreaterThan(0);
  });

  it('starts with no skill; the Военен съвет at level V opens Напред!, at VIII his strike', () => {
    expect(skillsAt(3)).toEqual([]);
    expect(skillsAt(4)).toEqual(['forward']);
    expect(skillsAt(7)).toEqual(['forward', 'strike']);
    const g = newGame({ level: 1, skills: [] });
    g.startWave();
    expect(g.useSkill('forward')).toEqual({ ok: false, reason: 'locked' });
  });

  it('Напред! speeds the guns near him, then waits its cooldown', () => {
    const g = newGame({ level: 1, skills: ['forward'] });
    g.money = 1e5;
    g.build('crossbow', 2, 2);
    const t = g.towers[0]!;
    g.moveCommander(t.x, t.y + 1);
    run(g, 2);
    g.startWave();
    expect(g.useSkill('forward').ok).toBe(true);
    expect(g.useSkill('forward')).toEqual({ ok: false, reason: 'busy' });
    expect(g.commander!.ready.forward).toBe(SKILLS.forward.cooldown);
  });

  it('grows between battles and heals in real time once felled', () => {
    const s = afterBattle(parseCommander(null), 30, true, true, 1000);
    expect(s.xp).toBe(10 + 60 + 15);
    expect(commanderLevel(s.xp)).toBe(2);
    expect(isDown(s, 1000 + healSeconds(2) * 1000 - 1)).toBe(true);
    expect(isDown(s, 1000 + healSeconds(2) * 1000)).toBe(false);
    expect(parseCommander({ xp: -5 })).toEqual({ xp: 0 });
  });

  it('is kept in a saved battle', () => {
    const g = newGame({ level: 3, skills: [] });
    g.moveCommander(3, 3);
    run(g, 1);
    const save = g.saveBattle();
    const h = newGame({ level: 3, skills: [] });
    expect(h.restoreBattle(JSON.parse(JSON.stringify(save)))).toBe(true);
    expect(h.commander!.x).toBeCloseTo(g.commander!.x);
  });
});
