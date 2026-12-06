import { describe, expect, it } from 'vitest';
import { FlowField } from '../src/sim/flowField';
import { arcHalfWidth, levelArcMap } from '../src/sim/levels';
import { buildArcMap, buildPathMap, MEADOW } from '../src/sim/maps';

describe('path map + flow field', () => {
  const map = buildPathMap(MEADOW);
  const flow = new FlowField(map.grid, map.goals, (x, y) => map.grid.get(x, y) === 'path');

  it('reaches the goal from the spawn by following next()', () => {
    let c = map.spawns[0]!;
    let steps = 0;
    for (;;) {
      const n = flow.next(c.x, c.y);
      if (!n) break;
      c = n;
      if (++steps > 500) throw new Error('loop');
    }
    expect(c).toEqual(map.goals[0]);
    expect(steps).toBe(flow.distanceAt(map.spawns[0]!.x, map.spawns[0]!.y));
  });

  it('marks build cells as unreachable', () => {
    expect(map.grid.get(0, 0)).toBe('build');
    expect(map.grid.get(20, 0)).toBe('blocked');
    expect(flow.distanceAt(0, 0)).toBe(-1);
  });
});

describe('walkers on the open field', () => {
  // Walk like the game does: aim for the farthest cell down the field in a straight line.
  const route = (f: FlowField, from: { x: number; y: number }) => {
    const pts: { x: number; y: number }[] = [];
    let x = from.x + 0.5;
    let y = from.y + 0.5;
    let c = from;
    for (let i = 0; i < 200; i++) {
      const n = f.next(c.x, c.y);
      if (!n) break;
      c = f.ahead(n, x, y);
      // Sample the straight leg.
      const tx = c.x + 0.5;
      const ty = c.y + 0.5;
      const steps = Math.ceil(Math.hypot(tx - x, ty - y) * 4);
      for (let k = 1; k <= steps; k++) pts.push({ x: x + ((tx - x) * k) / steps, y: y + ((ty - y) * k) / steps });
      x = tx;
      y = ty;
    }
    return pts;
  };

  it('cross the band towards the goal instead of running down its edge', () => {
    const spec = levelArcMap(12);
    const map = buildArcMap(spec, 'arc');
    const { grid } = map;
    const f = new FlowField(grid, map.goals, (x, y) => grid.get(x, y) !== 'blocked');
    let n = 0;
    let edge = 0;
    for (const s of map.arcSpawns!.filter((c) => Math.abs(c.off) <= arcHalfWidth(1, 1, 12))) {
      const pts = route(f, s);
      expect(f.distanceAt(Math.floor(pts.at(-1)!.x), Math.floor(pts.at(-1)!.y))).toBe(0);
      // Never through a rock.
      for (const p of pts) expect(grid.get(Math.floor(p.x), Math.floor(p.y))).not.toBe('blocked');
      // Past the first few cells from where it came in, it keeps off the band's edge.
      for (const p of pts.slice(12)) {
        n++;
        if (Math.abs(Math.floor(p.x) - Math.floor(p.y)) >= spec.band - 1) edge++;
      }
    }
    expect(edge / n).toBeLessThan(0.1);
  });
});
