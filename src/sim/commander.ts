/**
 * Войвода (user 2026-12-07): the player's commander. He lives in the Военен
 * съвет (the muster), steps onto the field in every battle, fights there and
 * grows between battles with what he lived through. Felled, he is out until
 * his wounds heal (real time). He starts with no skill: "Напред!" opens once
 * the Военен съвет stands at the top level a headquarters V allows, his own
 * strike once it stands at the top a headquarters VIII allows.
 */

export type CommanderSkill = 'forward' | 'strike';

export const COMMANDER = {
  /** Tiles per second as he walks to where he is sent (straight, he is one man). */
  speed: 1.6,
  /** Reach of his rifle, tiles; he hits flyers too. */
  range: 3.5,
  /** Seconds between his shots. */
  interval: 1,
  /** Damage of a shot at level 1, and how much each level adds. */
  damage: 14,
  damagePerLevel: 6,
  /** Health at level 1, and how much each level adds. */
  hp: 300,
  hpPerLevel: 90,
  /** Enemies within this of him (plus their own reach) strike at him, at this share of their blows. */
  threat: 0.5,
  /** Experience at which each level starts (level 1 at 0). */
  levels: [0, 40, 110, 220, 380, 600, 900, 1300, 1800, 2400] as const,
  /** Experience: per kill of his own, per battle he stood in, and more for a battle won. */
  xpKill: 2,
  xpBattle: 10,
  xpWin: 15,
  /** Minutes his wounds take to heal, by level (1-based): base plus per level. */
  healMinutes: 10,
  healPerLevel: 5,
} as const;

export const SKILLS = {
  /** Напред!: guns within `reach` of him fire `rate` times as fast for `seconds`. */
  forward: { muster: 4, cooldown: 60, seconds: 10, reach: 4, rate: 1.25 },
  /** His strike: the enemy with most health within twice his reach takes `shots` of his shots at once, through `pierce` of its armour. */
  strike: { muster: 7, cooldown: 45, shots: 25, pierce: 0.5 },
} as const;

export const SKILL_IDS: readonly CommanderSkill[] = ['forward', 'strike'];

/** Level (1-based) at an amount of experience. */
export function commanderLevel(xp: number): number {
  let l = 1;
  for (let i = 1; i < COMMANDER.levels.length; i++) if (xp >= COMMANDER.levels[i]!) l = i + 1;
  return l;
}

export const MAX_COMMANDER_LEVEL = COMMANDER.levels.length;

/** Experience still needed for the next level, or null at the top. */
export function toNextLevel(xp: number): number | null {
  const l = commanderLevel(xp);
  return l >= MAX_COMMANDER_LEVEL ? null : COMMANDER.levels[l]! - xp;
}

export const commanderDamage = (level: number): number => COMMANDER.damage + COMMANDER.damagePerLevel * (level - 1);
export const commanderHp = (level: number): number => COMMANDER.hp + COMMANDER.hpPerLevel * (level - 1);
export const healSeconds = (level: number): number => (COMMANDER.healMinutes + COMMANDER.healPerLevel * level) * 60;

/** Skills the Военен съвет opens at a level (0-based; its top level follows the headquarters'). */
export function skillsAt(musterLevel: number): CommanderSkill[] {
  return SKILL_IDS.filter((s) => musterLevel >= SKILLS[s].muster);
}

/** Experience a battle gives him. */
export function battleXp(kills: number, won: boolean): number {
  return COMMANDER.xpBattle + kills * COMMANDER.xpKill + (won ? COMMANDER.xpWin : 0);
}

/** What is kept of him between battles. */
export interface CommanderSave {
  xp: number;
  /** Epoch ms his wounds have healed by; absent when he is well. */
  downUntil?: number;
}

export function parseCommander(raw: unknown): CommanderSave {
  const o = (raw && typeof raw === 'object' ? raw : {}) as Record<string, unknown>;
  const xp = typeof o.xp === 'number' && Number.isFinite(o.xp) && o.xp >= 0 ? Math.floor(o.xp) : 0;
  const s: CommanderSave = { xp };
  if (typeof o.downUntil === 'number' && Number.isFinite(o.downUntil)) s.downUntil = o.downUntil;
  return s;
}

/** After a battle: experience added; felled, he heals from now. */
export function afterBattle(s: CommanderSave, kills: number, won: boolean, felled: boolean, now: number): CommanderSave {
  const xp = s.xp + battleXp(kills, won);
  return felled ? { xp, downUntil: now + healSeconds(commanderLevel(xp)) * 1000 } : { xp };
}

export const isDown = (s: CommanderSave, now: number): boolean => (s.downUntil ?? 0) > now;
