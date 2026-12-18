/**
 * The whole game save as one file: every `strelite.*` entry the browser keeps,
 * so a player can carry it to another device or keep a copy of their own.
 */

export const SAVE_PREFIX = 'strelite.';
/** The copy kept before an update or an import (see backup.ts). */
export const BACKUP_KEY = 'strelite.backup';
/** The build the save was last opened with. */
export const BUILD_KEY = 'strelite.build';
/** Kept out of the file: the copy itself, and what belongs to this device rather than the player. */
const NOT_SAVED = new Set([BACKUP_KEY, BUILD_KEY, 'strelite.quality', 'strelite.quality.auto']);

export const SAVE_GAME = 'strelite';
export const SAVE_VERSION = 1;

export interface SaveFile {
  game: typeof SAVE_GAME;
  version: number;
  /** When it was made, ms since the epoch. */
  at: number;
  data: Record<string, string>;
}

/** The part of Storage the save needs (localStorage, or a stand-in in tests). */
export interface KeyStore {
  readonly length: number;
  key(i: number): string | null;
  getItem(k: string): string | null;
  setItem(k: string, v: string): void;
  removeItem(k: string): void;
}

const isSaved = (k: string) => k.startsWith(SAVE_PREFIX) && !NOT_SAVED.has(k);

function savedKeys(store: KeyStore): string[] {
  const keys: string[] = [];
  for (let i = 0; i < store.length; i++) {
    const k = store.key(i);
    if (k !== null && isSaved(k)) keys.push(k);
  }
  return keys.sort();
}

/** Everything the player has, right now. */
export function collectSave(store: KeyStore, now = Date.now()): SaveFile {
  const data: Record<string, string> = {};
  for (const k of savedKeys(store)) {
    const v = store.getItem(k);
    if (v !== null) data[k] = v;
  }
  return { game: SAVE_GAME, version: SAVE_VERSION, at: now, data };
}

/** True when there is anything worth keeping (a new player has nothing yet). */
export const hasProgress = (s: SaveFile) => Object.keys(s.data).length > 0;

export type SaveError = 'notJson' | 'notOurs' | 'tooNew' | 'empty';

/** Read a save file; a broken or foreign one gives the reason instead. */
export function parseSave(text: string): SaveFile | SaveError {
  let raw: unknown;
  try {
    raw = JSON.parse(text);
  } catch {
    return 'notJson';
  }
  if (!raw || typeof raw !== 'object') return 'notOurs';
  const r = raw as Partial<SaveFile>;
  if (r.game !== SAVE_GAME || typeof r.version !== 'number' || !r.data || typeof r.data !== 'object') return 'notOurs';
  if (r.version > SAVE_VERSION) return 'tooNew';
  const data: Record<string, string> = {};
  for (const [k, v] of Object.entries(r.data)) if (isSaved(k) && typeof v === 'string') data[k] = v;
  if (!Object.keys(data).length) return 'empty';
  return { game: SAVE_GAME, version: r.version, at: Number(r.at) || 0, data };
}

/** Put a save in place of the current one: every saved entry it lacks is cleared. */
export function applySave(store: KeyStore, save: SaveFile): void {
  for (const k of savedKeys(store)) if (!(k in save.data)) store.removeItem(k);
  for (const [k, v] of Object.entries(save.data)) store.setItem(k, v);
}

/** File name with the day it was made: strelite-2026-12-06.json */
export function saveFileName(at: number): string {
  const d = new Date(at);
  const p = (n: number) => String(n).padStart(2, '0');
  return `strelite-${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}.json`;
}
