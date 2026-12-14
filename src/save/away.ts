import type { BaseState, BuildingKind } from '../sim/base';
import type { ResearchState } from '../sim/research';
import type { TowerId } from '../sim/content';

/** Something the clocks finished while the player was away. */
export type AwayItem =
  | { kind: 'research'; id: string }
  /** A building raised to `level` (0-based), or rebuilt from its ruins. */
  | { kind: 'building'; what: BuildingKind; job: 'upgrade' | 'rebuild'; level: number }
  /** `count` guns of one kind whose builders finished. */
  | { kind: 'guns'; def: TowerId; count: number };

/**
 * What the timers have finished by `now` but nobody has seen yet: read from the
 * saved base and research before they are settled.
 */
export function dueWhileAway(base: BaseState, research: ResearchState, now: number): AwayItem[] {
  const out: AwayItem[] = [];
  // Research stands still while the laboratory lies in ruins.
  if (research.pausedAt === null) {
    for (const a of [...research.active].sort((x, y) => x.endsAt - y.endsAt)) if (a.endsAt <= now) out.push({ kind: 'research', id: a.id });
  }
  for (const j of [...base.jobs].sort((x, y) => x.endsAt - y.endsAt)) {
    if (j.endsAt > now) continue;
    const level = base.buildings[j.what].level + (j.kind === 'upgrade' ? 1 : 0);
    out.push({ kind: 'building', what: j.what, job: j.kind, level });
  }
  const guns = new Map<TowerId, number>();
  for (const g of base.guns) if (g.job && g.job.endsAt <= now) guns.set(g.def, (guns.get(g.def) ?? 0) + 1);
  for (const [def, count] of guns) out.push({ kind: 'guns', def, count });
  return out;
}
