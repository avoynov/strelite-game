import { describe, expect, it } from 'vitest';
import { applySave, BACKUP_KEY, BUILD_KEY, collectSave, parseSave, saveFileName, type KeyStore } from '../src/save/saveFile';
import { applyPendingSave, backupOnNewBuild, PENDING_KEY, queueSave, readBackup } from '../src/save/backup';
import { dueWhileAway } from '../src/save/away';
import { newBase } from '../src/sim/base';
import { newResearch } from '../src/sim/research';

/** An in-memory Storage. */
function mem(init: Record<string, string> = {}): KeyStore & { map: Map<string, string> } {
  const map = new Map(Object.entries(init));
  return {
    map,
    get length() {
      return map.size;
    },
    key: (i) => [...map.keys()][i] ?? null,
    getItem: (k) => map.get(k) ?? null,
    setItem: (k, v) => void map.set(k, v),
    removeItem: (k) => void map.delete(k),
  };
}

describe('save file', () => {
  it('takes every strelite entry but the device ones and the backup', () => {
    const s = mem({ 'strelite.base': '{"a":1}', 'strelite.won': '4', 'strelite.quality': 'high', [BACKUP_KEY]: 'x', [BUILD_KEY]: 'b', other: '1' });
    expect(Object.keys(collectSave(s, 5).data)).toEqual(['strelite.base', 'strelite.won']);
  });

  it('round-trips and replaces the whole save', () => {
    const from = mem({ 'strelite.base': 'B', 'strelite.won': '9' });
    const file = parseSave(JSON.stringify(collectSave(from, 7)));
    if (typeof file === 'string') throw new Error(file);
    const to = mem({ 'strelite.base': 'old', 'strelite.level': '3', 'strelite.quality': 'low' });
    applySave(to, file);
    expect(Object.fromEntries(to.map)).toEqual({ 'strelite.base': 'B', 'strelite.won': '9', 'strelite.quality': 'low' });
  });

  it('refuses foreign or broken files', () => {
    expect(parseSave('nope')).toBe('notJson');
    expect(parseSave('{"game":"other","version":1,"data":{}}')).toBe('notOurs');
    expect(parseSave('{"game":"strelite","version":99,"data":{"strelite.a":"1"}}')).toBe('tooNew');
    expect(parseSave('{"game":"strelite","version":1,"data":{"evil":"1"}}')).toBe('empty');
  });

  it('names the file by its day', () => {
    expect(saveFileName(new Date(2026, 11, 6, 15).getTime())).toBe('strelite-2026-12-06.json');
  });
});

describe('backups', () => {
  it('keeps a copy on the first start of a new build only', () => {
    const s = mem({ 'strelite.won': '3' });
    expect(backupOnNewBuild(s, 'a')).toBe(false); // first visit: nothing from before
    expect(backupOnNewBuild(s, 'a')).toBe(false);
    expect(backupOnNewBuild(s, 'b', 100)).toBe(true);
    expect(readBackup(s)?.data).toEqual({ 'strelite.won': '3' });
  });

  it('puts a queued save in place at start, the old one kept as backup', () => {
    const local = mem({ 'strelite.won': '3' });
    const session = mem();
    queueSave(session, { game: 'strelite', version: 1, at: 1, data: { 'strelite.won': '10' } });
    // The game writes while it closes: the queued save still wins.
    local.setItem('strelite.won', '4');
    expect(applyPendingSave(local, session, 50)).toBe(true);
    expect(local.getItem('strelite.won')).toBe('10');
    expect(readBackup(local)?.data).toEqual({ 'strelite.won': '4' });
    expect(session.getItem(PENDING_KEY)).toBeNull();
    expect(applyPendingSave(local, session)).toBe(false);
  });
});

describe('while you were away', () => {
  it('lists research, buildings and guns finished by now', () => {
    const base = newBase();
    base.jobs = [
      { what: 'lab', kind: 'upgrade', endsAt: 50 },
      { what: 'hq', kind: 'upgrade', endsAt: 500 },
    ];
    base.guns[0].job = { kind: 'upgrade', endsAt: 10 };
    base.guns[1].job = { kind: 'build', endsAt: 20 };
    const research = { ...newResearch(), active: [{ id: 'x', endsAt: 30 }, { id: 'y', endsAt: 900 }] };
    expect(dueWhileAway(base, research, 100)).toEqual([
      { kind: 'research', id: 'x' },
      { kind: 'building', what: 'lab', job: 'upgrade', level: 1 },
      { kind: 'guns', def: 'crossbow', count: 2 },
    ]);
  });

  it('a ruined laboratory finishes nothing', () => {
    const research = { ...newResearch(), pausedAt: 5, active: [{ id: 'x', endsAt: 30 }] };
    expect(dueWhileAway(newBase(), research, 100)).toEqual([]);
  });
});
