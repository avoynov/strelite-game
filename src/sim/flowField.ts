import type { Cell, Grid } from './grid';

const DIRS: ReadonlyArray<readonly [number, number]> = [
  [1, 0],
  [-1, 0],
  [0, 1],
  [0, -1],
];

/**
 * Distance field towards the goal cells. Every walker follows the neighbour
 * with the lowest distance, so one field serves any number of enemies and any
 * number of spawn points. Path mode restricts walkable cells to the carved
 * path; the open-field modes make open ground walkable and rebuild the field
 * whenever something is built.
 *
 * With `cost`, stepping into a cell costs that much instead of 1 (siege mode:
 * a fence or gun costs the walker the detour it would rather make than break
 * through). Then the field is built with Dijkstra rather than plain BFS.
 */
export class FlowField {
  readonly dist: Int32Array;
  /** Cost of stepping into each cell; null when every step costs 1. */
  private readonly enter: Int32Array | null;
  /** Middle of the goal cells: ties between equally short ways go to the one heading straight for it. */
  private readonly gx: number;
  private readonly gy: number;

  constructor(
    readonly grid: Grid,
    goals: Cell[],
    readonly walkable: (x: number, y: number) => boolean,
    cost?: (x: number, y: number) => number,
  ) {
    this.dist = new Int32Array(grid.cols * grid.rows).fill(-1);
    let sx = 0;
    let sy = 0;
    for (const g of goals) {
      sx += g.x + 0.5;
      sy += g.y + 0.5;
    }
    this.gx = goals.length ? sx / goals.length : 0;
    this.gy = goals.length ? sy / goals.length : 0;
    if (cost) {
      this.enter = new Int32Array(grid.cols * grid.rows);
      for (let y = 0; y < grid.rows; y++) for (let x = 0; x < grid.cols; x++) this.enter[grid.index(x, y)] = cost(x, y);
      this.dijkstra(goals);
      return;
    }
    this.enter = null;
    const queue: number[] = [];
    for (const g of goals) {
      const i = grid.index(g.x, g.y);
      this.dist[i] = 0;
      queue.push(i);
    }
    for (let head = 0; head < queue.length; head++) {
      const i = queue[head]!;
      const x = i % grid.cols;
      const y = (i - x) / grid.cols;
      for (const [dx, dy] of DIRS) {
        const nx = x + dx;
        const ny = y + dy;
        if (!grid.inBounds(nx, ny) || !walkable(nx, ny)) continue;
        const ni = grid.index(nx, ny);
        if (this.dist[ni] !== -1) continue;
        this.dist[ni] = this.dist[i]! + 1;
        queue.push(ni);
      }
    }
  }

  /** Costs are small integers, so a bucket queue does it. */
  private dijkstra(goals: Cell[]): void {
    const { grid } = this;
    const enter = this.enter!;
    const buckets: number[][] = [[]];
    for (const g of goals) {
      const i = grid.index(g.x, g.y);
      this.dist[i] = 0;
      buckets[0]!.push(i);
    }
    for (let d = 0; d < buckets.length; d++) {
      const list = buckets[d];
      if (!list) continue;
      for (const i of list) {
        if (this.dist[i] !== d) continue;
        const x = i % grid.cols;
        const y = (i - x) / grid.cols;
        // A walker on a neighbour reaches the goal by stepping into this cell first.
        const via = d + enter[i]!;
        for (const [dx, dy] of DIRS) {
          const nx = x + dx;
          const ny = y + dy;
          if (!grid.inBounds(nx, ny) || !this.walkable(nx, ny)) continue;
          const ni = grid.index(nx, ny);
          if (this.dist[ni] !== -1 && this.dist[ni]! <= via) continue;
          this.dist[ni] = via;
          (buckets[via] ??= []).push(ni);
        }
      }
    }
  }

  distanceAt(x: number, y: number): number {
    return this.grid.inBounds(x, y) ? this.dist[this.grid.index(x, y)]! : -1;
  }

  /**
   * Next cell to step into from (x, y), or null at the goal / unreachable.
   * On open ground many neighbours are equally short (steps go only along the
   * axes); the tie goes to the one nearest the goal in a straight line, so a
   * walker heads across the field towards it instead of running along one
   * axis to the field's edge and then down the edge.
   */
  next(x: number, y: number): Cell | null {
    const here = this.distanceAt(x, y);
    if (here <= 0) return null;
    // The neighbour this cell's distance came through: its own distance plus the cost of stepping in.
    let best: Cell | null = null;
    let bestVia = here + 1;
    let bestLine = Infinity;
    for (const [dx, dy] of DIRS) {
      const nx = x + dx;
      const ny = y + dy;
      const d = this.distanceAt(nx, ny);
      if (d < 0) continue;
      const via = d + (this.enter ? this.enter[this.grid.index(nx, ny)]! : 1);
      if (via > bestVia) continue;
      const line = Math.hypot(nx + 0.5 - this.gx, ny + 0.5 - this.gy);
      if (via < bestVia || line < bestLine) {
        bestVia = via;
        bestLine = line;
        best = { x: nx, y: ny };
      }
    }
    return best;
  }

  /** Open, plain ground: walkable, reaches the goal, and costs a single step (no fence or gun on it). */
  plain(x: number, y: number): boolean {
    if (this.distanceAt(x, y) < 0 || !this.walkable(x, y)) return false;
    return !this.enter || this.enter[this.grid.index(x, y)] === 1;
  }

  /**
   * Whether a walker of half-width `r` can go in a straight line from
   * (x0, y0) to (x1, y1) over plain ground only.
   */
  clearLine(x0: number, y0: number, x1: number, y1: number, r = WALKER_HALF_WIDTH): boolean {
    const dx = x1 - x0;
    const dy = y1 - y0;
    const len = Math.hypot(dx, dy);
    if (len < 1e-6) return this.plain(Math.floor(x0), Math.floor(y0));
    const nx = (-dy / len) * r;
    const ny = (dx / len) * r;
    return this.clearRay(x0, y0, x1, y1) && this.clearRay(x0 + nx, y0 + ny, x1 + nx, y1 + ny) && this.clearRay(x0 - nx, y0 - ny, x1 - nx, y1 - ny);
  }

  /** Every cell a thin ray passes through is plain ground (grid traversal, corners included). */
  private clearRay(x0: number, y0: number, x1: number, y1: number): boolean {
    let cx = Math.floor(x0);
    let cy = Math.floor(y0);
    const ex = Math.floor(x1);
    const ey = Math.floor(y1);
    const dx = x1 - x0;
    const dy = y1 - y0;
    const sx = dx > 0 ? 1 : -1;
    const sy = dy > 0 ? 1 : -1;
    const tdx = dx !== 0 ? Math.abs(1 / dx) : Infinity;
    const tdy = dy !== 0 ? Math.abs(1 / dy) : Infinity;
    let tx = dx !== 0 ? (dx > 0 ? cx + 1 - x0 : x0 - cx) * tdx : Infinity;
    let ty = dy !== 0 ? (dy > 0 ? cy + 1 - y0 : y0 - cy) * tdy : Infinity;
    if (!this.plain(cx, cy)) return false;
    for (let guard = 0; (cx !== ex || cy !== ey) && guard < 256; guard++) {
      if (Math.abs(tx - ty) < 1e-9) {
        // Through a corner exactly: both side cells must be open too.
        if (!this.plain(cx + sx, cy) || !this.plain(cx, cy + sy)) return false;
        cx += sx;
        cy += sy;
        tx += tdx;
        ty += tdy;
      } else if (tx < ty) {
        cx += sx;
        tx += tdx;
      } else {
        cy += sy;
        ty += tdy;
      }
      if (!this.plain(cx, cy)) return false;
    }
    return true;
  }

  /**
   * The farthest cell, at most `max` steps down the field from `from`, that a
   * walker standing at (x, y) can walk to in a straight line. Walkers aim for
   * it rather than the next cell, so on open ground they cross the field on a
   * straight, natural line and only bend round rocks, guns and fences.
   */
  ahead(from: Cell, x: number, y: number, max = LOOK_AHEAD): Cell {
    let best = from;
    let c: Cell | null = from;
    for (let i = 0; i < max; i++) {
      c = this.next(c.x, c.y);
      if (!c || !this.plain(c.x, c.y) || !this.clearLine(x, y, c.x + 0.5, c.y + 0.5)) break;
      best = c;
      if (this.distanceAt(c.x, c.y) <= 0) break;
    }
    return best;
  }
}

/** How far down the field a walker looks for a straight line, in steps. */
const LOOK_AHEAD = 14;
/** Half the width a walker needs beside its line, in cells, so it does not graze rocks and guns. */
const WALKER_HALF_WIDTH = 0.3;
