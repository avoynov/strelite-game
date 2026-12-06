import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { ENEMIES, METRES_PER_TILE, TOWERS } from '../src/sim/content';
import {
  aimFrameName,
  fireFrameAt,
  fireFramePos,
  fireSheet,
  frameForAim,
  frameName,
  groundTier,
  newestGround,
  moveFrameName,
  releaseDelay,
  spriteScale,
  stickyFrameForAim,
  type TowerArtManifest,
  type TowerFireArt,
} from '../src/render/towers/towerArt';
import { FIRE_TIMING, FIRE_TIMINGS, timingFor, timingLength, type FireTiming } from '../src/render/towers/fireTiming';

const ART = fileURLToPath(new URL('../public/art', import.meta.url));

describe('tower art', () => {
  it('maps the simulation aim angle to one of 32 frames', () => {
    expect(frameForAim(0, 32)).toBe(0);
    expect(frameForAim(Math.PI / 2, 32)).toBe(8);
    expect(frameForAim(-Math.PI / 2, 32)).toBe(24);
    expect(frameForAim(Math.PI, 32)).toBe(16);
    expect(frameForAim(-Math.PI, 32)).toBe(16);
    expect(frameForAim(2 * Math.PI - 0.01, 32)).toBe(0);
    expect(frameForAim(0.11, 32)).toBe(1);
  });

  it('scales a sprite so that a tile is the stated number of metres', () => {
    // 12 m tile, 48 px diamond, 16 px per metre: 12 * √2 * 16 px of art span one tile width
    expect(spriteScale(48, 12, 16)).toBeCloseTo(48 / (12 * Math.SQRT2 * 16));
  });

  it('holds the current frame until the aim is clearly past the boundary', () => {
    const step = (2 * Math.PI) / 32;
    expect(stickyFrameForAim(0.55 * step, 32, 0)).toBe(0); // just over the line: stay
    expect(stickyFrameForAim(0.7 * step, 32, 0)).toBe(1);
    expect(stickyFrameForAim(0.45 * step, 32, 1)).toBe(1); // and the same on the way back
    expect(stickyFrameForAim(0.3 * step, 32, 1)).toBe(0);
    expect(stickyFrameForAim(-0.55 * step, 32, 0)).toBe(0); // across the 31 -> 0 wrap
    expect(stickyFrameForAim(-0.7 * step, 32, 0)).toBe(31);
    expect(stickyFrameForAim(Math.PI, 32, 3)).toBe(16);
  });

  // footprintRadiusM covers everything solid; only the soil patch's faded edge may reach past it.
  it.skipIf(!existsSync(join(ART, 'towers.json')))('fits every gun inside the footprint the game gives it', () => {
    const manifest = JSON.parse(readFileSync(join(ART, 'towers.json'), 'utf8')) as TowerArtManifest;
    for (const [id, tower] of Object.entries(manifest.towers)) {
      const size = TOWERS[id as keyof typeof TOWERS]?.size ?? 0;
      for (const lv of tower.levels) expect(lv.footprintRadiusM, `${id} L${lv.level}`).toBeLessThanOrEqual((size * METRES_PER_TILE) / 2);
    }
  });

  // The art arrives level by level, so check whatever the manifest lists so far.
  it.skipIf(!existsSync(join(ART, 'towers.json')))('ships every frame the manifest promises', () => {
    const manifest = JSON.parse(readFileSync(join(ART, 'towers.json'), 'utf8')) as TowerArtManifest;
    expect(manifest.directions).toBe(32);
    for (const [id, tower] of Object.entries(manifest.towers)) {
      expect(Object.keys(TOWERS), `the game has no tower "${id}"`).toContain(id);
      expect(tower.levels.length, id).toBeGreaterThan(0);
      for (const lv of tower.levels) {
        expect(lv.muzzlePx.length).toBe(manifest.directions);
        expect(lv.muzzleM.length).toBe(manifest.directions);
        for (const density of ['@1x', '@2x']) {
          const sheet = JSON.parse(readFileSync(join(ART, `${lv.sheet}${density}.json`), 'utf8')) as {
            frames: Record<string, unknown>;
            meta: { image: string };
          };
          expect(existsSync(join(ART, 'towers', sheet.meta.image)), sheet.meta.image).toBe(true);
          expect(sheet.frames[lv.base], lv.base).toBeDefined();
          for (let i = 0; i < manifest.directions; i++) {
            const name = aimFrameName(lv, (i * 2 * Math.PI) / manifest.directions, manifest.directions);
            expect(sheet.frames[name], name).toBeDefined();
          }
        }
      }
    }
  });
});

describe.skipIf(!existsSync(join(ART, 'towers.json')))('enemy and effect art', () => {
  const manifest = existsSync(join(ART, 'towers.json')) ? (JSON.parse(readFileSync(join(ART, 'towers.json'), 'utf8')) as TowerArtManifest) : null;
  const frames = (sheet: string, density: 1 | 2) =>
    (JSON.parse(readFileSync(join(ART, `${sheet}@${density}x.json`), 'utf8')) as { frames: Record<string, { frame: { w: number; h: number } }> }).frames;

  it('has a sprite for every heading of every enemy it draws, at the size the game uses', () => {
    // Enemies without art yet (new kinds) are drawn as stand-ins by the board.
    const drawn = Object.entries(manifest!.enemies ?? {});
    expect(drawn.length).toBeGreaterThan(0);
    for (const [id, art] of drawn) {
      const def = ENEMIES[id as keyof typeof ENEMIES];
      expect(def, id).toBeDefined();
      // The sprite is real size; the simulation's hit radius may be a little tighter.
      expect(Math.abs(art.radiusM - def.radius * METRES_PER_TILE)).toBeLessThan(0.6);
      for (const density of [1, 2] as const) {
        const sheet = frames(art.sheet, density);
        for (let n = 0; n < art.directions; n++) expect(sheet[frameName(art.frames, n)], `${id} ${n} @${density}x`).toBeDefined();
      }
    }
  });

  it('draws every wall piece at the same pixels per metre as the towers', () => {
    // A wall sheet packed at another scale would stand twice as tall as the guns beside it.
    const walls = Object.values(manifest!.fences ?? {});
    expect(walls.length).toBeGreaterThan(0);
    for (const wall of walls) {
      for (const density of [1, 2] as const) {
        const sheet = JSON.parse(readFileSync(join(ART, `${wall.sheet}@${density}x.json`), 'utf8')) as {
          frames: Record<string, { sourceSize: { w: number } }>;
        };
        for (const piece of ['post', 'px', 'nx', 'py', 'ny'] as const) {
          const f = sheet.frames[wall[piece]];
          expect(f, `${wall.sheet} ${piece} @${density}x`).toBeDefined();
          expect(Math.abs(f!.sourceSize.w - wall.frameM! * manifest!.pxPerMetre[`@${density}x`])).toBeLessThanOrEqual(2);
        }
      }
    }
  });

  it('has every effect frame at both densities, and the @1x frames are the @2x ones at half size', () => {
    for (const name of ['muzzle_flash', 'muzzle_smoke', 'shell_burst']) {
      const fx = manifest!.effects?.[name];
      expect(fx, name).toBeDefined();
      const one = frames(fx!.sheet, 1);
      const two = frames(fx!.sheet, 2);
      for (let n = 0; n < fx!.count; n++) {
        const a = one[frameName(fx!.frames, n)]!.frame;
        const b = two[frameName(fx!.frames, n)]!.frame;
        // Catches a broken downscale: @1x frames that came out empty or as noise.
        expect(Math.abs(a.w - b.w / 2), `${name} ${n} width`).toBeLessThanOrEqual(4);
        expect(Math.abs(a.h - b.h / 2), `${name} ${n} height`).toBeLessThanOrEqual(4);
      }
    }
  });
});

describe('fire animation timing', () => {
  // Trebuchet-like: 16 frames at 16 fps, the stone leaves at frame 6, reload from 12.
  const fire: TowerFireArt = { sheet: 's_<DD>', animation: 'a_<DD>', dirs: 32, frames: 16, fps: 16, releaseFrame: 6, reloadFrom: 12 };

  it('names the sheet of a direction', () => {
    expect(fireSheet(fire, 7)).toEqual({ sheet: 's_07', animation: 'a_07' });
  });

  it('without a timing of its own, plays every frame at fps, then waits in the loaded pose', () => {
    expect(fireFrameAt(fire, 0, 4)).toBe(1);
    expect(fireFrameAt(fire, 5 / 16 + 0.001, 4)).toBe(6);
    expect(fireFrameAt(fire, 1 - 0.001, 4)).toBe(16);
    expect(fireFrameAt(fire, 1 + 0.001, 4)).toBe(0);
    expect(releaseDelay(fire, 4)).toBeCloseTo(5 / 16);
  });

  it('fits the whole shot into a reload shorter than the animation', () => {
    expect(fireFrameAt(fire, 0.49, 0.5)).toBe(16);
    expect(fireFrameAt(fire, 0.51, 0.5)).toBe(0);
    expect(releaseDelay(fire, 0.5)).toBeCloseTo(5 / 32);
  });

  it('follows the trebuchet\'s own pace: a quickening throw, a pause, then the winch', () => {
    const t = timingFor('trebuchet', fire);
    expect(t.frames).toBe(16);
    expect(fireFrameAt(fire, 0, 8, 'trebuchet')).toBe(1);
    // The throw speeds up: halfway through its time the arm has not gone halfway.
    expect(fireFramePos(fire, 0.17, 8, 'trebuchet')).toBeLessThan(3.5);
    expect(releaseDelay(fire, 8, 'trebuchet')).toBeCloseTo(0.34, 3);
    // Held at frame 11 during the pause after the arm rocks back.
    expect(fireFramePos(fire, 0.34 + 0.24 + 0.3 + 0.2, 8, 'trebuchet')).toBe(11);
    expect(fireFrameAt(fire, timingLength(t) + 0.01, 8, 'trebuchet')).toBe(0);
    // A short reload squeezes it all.
    expect(fireFrameAt(fire, 0.99, 1, 'trebuchet')).toBe(16);
    expect(releaseDelay(fire, 1, 'trebuchet')).toBeCloseTo(0.34 / timingLength(t), 3);
  });

  it('a recoil kicks at once and slows as it returns', () => {
    const gun: TowerFireArt = { sheet: 's', animation: 'a', dirs: 32, frames: 6, fps: 16, releaseFrame: 1, reloadFrom: 2 };
    expect(releaseDelay(gun, 2, 'zis3')).toBe(0);
    const early = fireFramePos(gun, 0.1, 2, 'zis3') - 1;
    const late = fireFramePos(gun, 0.5, 2, 'zis3') - fireFramePos(gun, 0.4, 2, 'zis3');
    expect(early).toBeGreaterThan(late * 2);
  });
});

describe('fire timings match the rendered art', () => {
  const manifest = JSON.parse(readFileSync(join(ART, 'towers.json'), 'utf8')) as TowerArtManifest;
  const towers = new Set([...Object.keys(FIRE_TIMING), ...Object.keys(FIRE_TIMINGS)]);
  for (const tower of towers) {
    it(tower, () => {
      const own = [FIRE_TIMING[tower], ...(FIRE_TIMINGS[tower] ?? [])].filter((t): t is FireTiming => !!t);
      const fires = (manifest.towers[tower]?.levels ?? []).map((l) => l.fire).filter((f): f is TowerFireArt => !!f);
      expect(fires.length).toBeGreaterThan(0);
      // Every level's shot has a timing written for its frames.
      for (const f of fires) expect(own).toContain(timingFor(tower, f));
      for (const t of own) {
        const moves = t.phases.filter((p): p is { to: number; s: number } => 'to' in p);
        expect(moves.at(-1)!.to).toBe(t.frames + 1);
        let pos = 1;
        for (const m of moves) {
          expect(m.to).toBeGreaterThanOrEqual(pos);
          pos = m.to;
        }
      }
      // Never slower than about a third of a second to get the round away.
      expect(releaseDelay(fires[0]!, 99, tower)).toBeLessThan(0.4);
    });
  }
});

describe('movement loops', () => {
  const walk = { frames: 12, cycleM: 1.85, names: 'infantry_DD_FF' };
  const props = { frames: 4, fps: 20, names: 'airship_DD_FF' };

  it('steps by distance travelled', () => {
    expect(moveFrameName(walk, 3, 0, 0, 0)).toBe('infantry_03_00');
    expect(moveFrameName(walk, 3, 1.85 / 2, 99, 0)).toBe('infantry_03_06');
    expect(moveFrameName(walk, 15, 1.85, 0, 0)).toBe('infantry_15_00');
    expect(moveFrameName(walk, 0, 0, 0, 0.5)).toBe('infantry_00_06');
  });

  it('turns propellers by time', () => {
    expect(moveFrameName(props, 7, 0, 0, 0)).toBe('airship_07_00');
    expect(moveFrameName(props, 7, 50, 0.05, 0)).toBe('airship_07_01');
    expect(moveFrameName(props, 7, 0, 0.2, 0)).toBe('airship_07_00');
  });

  it('has every movement frame the manifest names', () => {
    const m = JSON.parse(readFileSync(join(ART, 'towers.json'), 'utf8')) as TowerArtManifest;
    for (const e of Object.values(m.enemies ?? {})) {
      if (!e.move) continue;
      const frames = (JSON.parse(readFileSync(join(ART, `${e.sheet}@1x.json`), 'utf8')) as { frames: Record<string, unknown> }).frames;
      for (let d = 0; d < e.directions; d++) {
        expect(frames[frameName(e.frames, d)]).toBeTruthy();
        for (let f = 0; f < e.move.frames; f++) expect(frames[moveFrameName(e.move, d, (f + 0.5) * (e.move.cycleM ?? 0), (f + 0.5) / (e.move.fps ?? 1), 0)]).toBeTruthy();
      }
    }
  });

  it.skipIf(!existsSync(join(ART, 'towers.json')))('lays the ground the player picked from those the headquarters unlocked, with every texture and bare frame it names', () => {
    const manifest = JSON.parse(readFileSync(join(ART, 'towers.json'), 'utf8')) as TowerArtManifest;
    const tiers = manifest.ground?.tiers ?? [];
    expect(tiers.length).toBeGreaterThan(1);
    // Headquarters levels are 0-based in the game, `fromHq` 1-based. A headquarters unlocks a
    // ground; with no pick the newest unlocked is laid; a pick it does not reach falls back.
    const top = tiers.at(-1)!;
    expect(groundTier(manifest, 10)?.tier).toBe(top.tier);
    expect(groundTier(manifest, 0)?.tier).toBe(tiers[0]!.tier);
    expect(newestGround(manifest, 10)).toBe(top.tier);
    for (const t of tiers) {
      expect(groundTier(manifest, t.fromHq - 1, t.tier)).toBe(t);
      expect(groundTier(manifest, 10, t.tier)).toBe(t);
      if (t.fromHq > 1) expect(groundTier(manifest, t.fromHq - 2, t.tier)?.fromHq).toBeLessThan(t.fromHq);
      // The headquarters lost (a lower one): the highest ground it still has.
      expect(groundTier(manifest, t.fromHq - 1, top.tier)).toBe(t);
      for (const name of [t.field, t.road]) {
        const def = manifest.ground?.[name];
        expect(def && !Array.isArray(def), name).toBe(true);
        if (def && !Array.isArray(def)) for (const d of ['1x', '2x']) expect(existsSync(join(ART, `${def.image}@${d}.webp`)), `${def.image}@${d}`).toBe(true);
      }
    }
    expect(groundTier({ ground: {} }, 5)).toBeNull();
    // Paved tiers draw bare frames: every one named must be in its sheet.
    const frames = (sheet: string) => (JSON.parse(readFileSync(join(ART, `${sheet}@1x.json`), 'utf8')) as { frames: Record<string, unknown> }).frames;
    for (const [id, tower] of Object.entries(manifest.towers)) {
      for (const lv of tower.levels) if (lv.baseBare) expect(frames(lv.baseBare.sheet)[lv.baseBare.frame], `${id} ${lv.baseBare.frame}`).toBeTruthy();
    }
    for (const b of Object.values(manifest.buildings ?? {})) {
      if (!b?.bare) continue;
      const f = frames(b.bare.sheet);
      expect(b.bare.levels.length).toBe(b.levels.length);
      for (const n of b.bare.levels) expect(f[n], n).toBeTruthy();
    }
    for (const tr of Object.values(manifest.traps ?? {})) {
      if (!tr.paved) continue;
      const f = frames(tr.paved.sheet);
      for (const n of [...tr.paved.armed, tr.paved.spent]) expect(f[n], n).toBeTruthy();
    }
  });
});
