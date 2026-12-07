import { afterBattle, commanderLevel, isDown, parseCommander, skillsAt, type CommanderSave, type CommanderSkill } from './sim/commander';

const KEY = 'strelite.commander';

let kept: CommanderSave | undefined;

/** The Войвода as kept between battles. */
export function readCommander(): CommanderSave {
  if (kept) return kept;
  try {
    const raw = localStorage.getItem(KEY);
    kept = parseCommander(raw === null ? null : JSON.parse(raw));
  } catch {
    kept = parseCommander(null);
  }
  return kept;
}

function save(s: CommanderSave): void {
  kept = s;
  try {
    localStorage.setItem(KEY, JSON.stringify(s));
  } catch {
    // Private mode or blocked storage: it holds for this visit only.
  }
}

/** What a new battle gets of him: none while his wounds heal. */
export function commanderFor(musterLevel: number, now = Date.now()): { level: number; skills: CommanderSkill[] } | undefined {
  const s = readCommander();
  if (isDown(s, now)) return undefined;
  return { level: commanderLevel(s.xp), skills: skillsAt(musterLevel) };
}

/** A battle he stood in is over. Returns the level he reached (1-based) and whether it is new. */
export function recordCommander(kills: number, won: boolean, felled: boolean, now = Date.now()): { level: number; up: boolean } {
  const before = commanderLevel(readCommander().xp);
  const next = afterBattle(readCommander(), kills, won, felled, now);
  save(next);
  const level = commanderLevel(next.xp);
  return { level, up: level > before };
}
