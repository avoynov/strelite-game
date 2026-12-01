/**
 * How long each stage of the game takes. A stage is one headquarters level:
 * building it, building the laboratory to match, and researching what it
 * brings. Plain numbers, so both the base and the research tree read them.
 */

export const MIN = 60;
export const HOUR = 60 * MIN;
export const DAY = 24 * HOUR;

/**
 * Days each stage (act) of the game takes, from building its headquarters to
 * the end of its research: a logistic curve on the stage's logarithm,
 * f(n) = 181.65·n^2.664 / (n^2.664 + 11.85^2.664), no more than n + 78 days,
 * rounded to the hour below two days and to the half day above. Stage 9 ends
 * at 200 days.
 */
export const STAGE_DAYS = [0.25, 38 / 24, 4.5, 9.5, 16.5, 25.5, 36, 47, 59, 70.5, 82] as const;
/** Of a stage: building the headquarters, building the laboratory, research. */
export const STAGE_SPLIT = { hq: 0.08, lab: 0.12, research: 0.8 };

/** Rounds a time in seconds: to 5 minutes under an hour, to the hour under two days, else to the half day. */
export function roundTime(seconds: number): number {
  if (seconds < HOUR) return Math.max(5 * MIN, Math.round(seconds / (5 * MIN)) * 5 * MIN);
  if (seconds < 2 * DAY) return Math.round(seconds / HOUR) * HOUR;
  return Math.round(seconds / (DAY / 2)) * (DAY / 2);
}

/** Seconds of building in a stage (1-based): its headquarters' or its laboratory's share. */
export function stageBuildSeconds(stage: number, part: 'hq' | 'lab'): number {
  return stage <= 1 ? 0 : roundTime(STAGE_DAYS[stage - 1]! * DAY * STAGE_SPLIT[part]);
}


