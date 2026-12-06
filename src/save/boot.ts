import { applyPendingSave, backupOnNewBuild, requestPersist } from './backup';

// Runs before any other module reads the save (main.ts imports it first).
try {
  applyPendingSave(localStorage, sessionStorage);
  backupOnNewBuild(localStorage, __BUILD_ID__);
} catch {
  // Blocked storage: nothing to keep.
}
void requestPersist();
