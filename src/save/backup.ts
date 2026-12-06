import { applySave, BACKUP_KEY, BUILD_KEY, collectSave, hasProgress, parseSave, saveFileName, type KeyStore, type SaveFile } from './saveFile';

/**
 * Ask the browser to keep the save even when space runs low (it may still say
 * no; installed apps and played-often sites are usually granted it).
 */
export async function requestPersist(): Promise<boolean> {
  try {
    if (!navigator.storage?.persist) return false;
    if (await navigator.storage.persisted()) return true;
    return await navigator.storage.persist();
  } catch {
    return false;
  }
}

/** The copy kept before the last update or import, if any. */
export function readBackup(store: KeyStore): SaveFile | null {
  try {
    const s = parseSave(store.getItem(BACKUP_KEY) ?? '');
    return typeof s === 'string' ? null : s;
  } catch {
    return null;
  }
}

/** Keep a copy of the save as it is now. False when there was nothing to keep or no room. */
export function backupNow(store: KeyStore, now = Date.now()): boolean {
  try {
    const s = collectSave(store, now);
    if (!hasProgress(s)) return false;
    store.setItem(BACKUP_KEY, JSON.stringify(s));
    return true;
  } catch {
    return false;
  }
}

/**
 * The first start of a new build keeps a copy of the save first, so a bad
 * update can be undone from the settings. True when a copy was made.
 */
export function backupOnNewBuild(store: KeyStore, build: string, now = Date.now()): boolean {
  try {
    const last = store.getItem(BUILD_KEY);
    if (last === build) return false;
    // A first visit has no build yet and nothing to keep; any earlier build does.
    const made = last !== null && backupNow(store, now);
    store.setItem(BUILD_KEY, build);
    return made;
  } catch {
    return false;
  }
}

/** Where a save waits for the reload that puts it in place (see applyPendingSave). */
export const PENDING_KEY = 'strelite.pending';

/**
 * Replace the save with another on the next start. The game writes its state
 * while it closes, so the new save is put in place only after the reload,
 * before anything reads it. Call location.reload() next.
 */
export function queueSave(session: KeyStore, next: SaveFile): void {
  session.setItem(PENDING_KEY, JSON.stringify(next));
}

/** At start, before the stores load: put a queued save in place, keeping the old one as the backup. */
export function applyPendingSave(local: KeyStore, session: KeyStore, now = Date.now()): boolean {
  try {
    const raw = session.getItem(PENDING_KEY);
    if (raw === null) return false;
    session.removeItem(PENDING_KEY);
    const next = parseSave(raw);
    if (typeof next === 'string') return false;
    backupNow(local, now);
    applySave(local, next);
    return true;
  } catch {
    return false;
  }
}

/** Hand the save to the player: the share sheet on phones, a download elsewhere. */
export async function exportSave(store: KeyStore, now = Date.now()): Promise<void> {
  const s = collectSave(store, now);
  const name = saveFileName(now);
  const text = JSON.stringify(s);
  const file = new File([text], name, { type: 'application/json' });
  try {
    if (navigator.canShare?.({ files: [file] })) {
      await navigator.share({ files: [file], title: name });
      return;
    }
  } catch (e) {
    // The player closed the share sheet: that is their answer.
    if ((e as Error)?.name === 'AbortError') return;
  }
  const url = URL.createObjectURL(file);
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

/** Let the player pick a save file; resolves with its text, or null if they picked none. */
export function pickSaveFile(): Promise<string | null> {
  return new Promise((resolve) => {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = '.json,application/json';
    input.addEventListener('change', () => {
      const f = input.files?.[0];
      if (!f) return resolve(null);
      f.text().then(resolve, () => resolve(null));
    });
    input.addEventListener('cancel', () => resolve(null));
    input.click();
  });
}
