"""Fire effects for style В as short sprite sequences (numpy + PIL, no Blender):

  muzzle_flash  4 frames, flame cone along +x (rotate the sprite to the barrel's screen
                direction), anchor at the muzzle; draw with additive blending
  muzzle_smoke  12 frames, a puff that grows and drifts up while it fades; normal blending
  shell_burst   16 frames, flash, fireball, dark smoke and a dust ring with flying earth;
                anchor at the impact point on the ground; normal blending

Sizes are real metres at the game's pixels per metre (32 at @2x, 16 at @1x), seen through
the game camera (the ground squashed to half height). Light comes from the lower left like
the towers. Writes <dst>/effects/<name>@1x|@2x.json+.webp and an "effects" manifest entry.

Usage: python3 render_effects.py
"""
import argparse
import json
import math
import os

import numpy as np
from PIL import Image

from pack_atlas import bbox, pack, to_image

PPM = 32.0
FPS = 24


def fbm(shape, rng, octaves=5, base=4):
    """Tileable-enough value noise in [-1, 1]."""
    h, w = shape
    out = np.zeros(shape, np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        n = base * 2 ** o
        g = rng.standard_normal((n + 1, n + 1)).astype(np.float32)
        img = Image.fromarray(g, "F").resize((w, h), Image.BICUBIC)
        out += amp * np.asarray(img)
        tot += amp
        amp *= 0.55
    return out / tot


def grid(size, cx, cy):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    return (x - cx) / PPM, (y - cy) / PPM            # metres on screen


def premul(rgb, a):
    a = np.clip(a, 0, 1)[..., None]
    return np.concatenate([np.clip(rgb, 0, 1) * a, a], axis=-1)


def over(top, bottom):
    return top + bottom * (1 - top[..., 3:4])


def flash_frames(rng, n=4, size=96):
    frames = []
    for i in range(n):
        X, Y = grid(size, size * 0.25, size / 2)
        noise = fbm((size, size), rng, 4, 3)
        L = 2.2 * (1 - i / n * 0.5)                 # flame length, m
        r = np.hypot(X / L, Y / (0.35 + 0.35 * np.clip(X, 0, None) / L))
        cone = np.clip(1 - r + noise * 0.35, 0, 1) * (X > -0.15)
        core = np.exp(-(X ** 2 + Y ** 2) / 0.06)
        star = np.zeros_like(X)
        for a in (0.9, -0.9, 0.45, -0.45):          # side jets of the muzzle brake
            d = np.abs(np.sin(np.arctan2(Y, X + 1e-6) - a)) * np.hypot(X, Y)
            star += np.exp(-d ** 2 / 0.004) * np.exp(-np.hypot(X, Y) / 0.35)
        inten = np.clip(cone ** 1.5 + core + star * 0.6, 0, 1.5) * (1 - i / (n + 1))
        hot = np.clip(inten, 0, 1)
        rgb = np.stack([np.ones_like(hot), 0.55 + 0.42 * hot, 0.15 + 0.7 * hot ** 2], -1)
        frames.append(premul(rgb, hot))
    return frames


def smoke_frames(rng, n=12, size=160):
    frames = []
    base = fbm((size, size), rng, 5, 3)
    for i in range(n):
        t = i / (n - 1)
        X, Y = grid(size, size / 2, size * 0.62 - t * 0.9 * PPM)
        R = 0.45 + 1.5 * t ** 0.6
        drift = np.roll(base, int(t * 9), axis=0)
        d = np.hypot(X, Y * 1.15) / R + drift * 0.45
        dens = np.clip((1 - d) * 1.8, 0, 1) * (1 - t) ** 1.2 * 0.9
        lit = np.clip(0.5 - (X - Y) * 0.25 / R + drift * 0.2, 0, 1)     # lit from the lower left
        g = 0.36 + 0.3 * lit
        rgb = np.stack([g * 1.02, g, g * 0.94], -1)
        frames.append(premul(rgb, dens))
    return frames


def burst_frames(rng, n=16, size=352):
    frames = []
    cx, cy = size / 2, size * 0.76
    n1, n2 = fbm((size, size), rng, 5, 3), fbm((size, size), rng, 5, 4)
    debris = [(rng.uniform(-1, 1) * 2.4, rng.uniform(1.5, 5.0), rng.uniform(0.04, 0.09)) for _ in range(26)]
    for i in range(n):
        t = i / (n - 1)
        X, Y = grid(size, cx, cy)
        img = np.zeros((size, size, 4), np.float32)
        # dust ring along the ground (an ellipse: the ground is squashed by the camera)
        Rg = 0.6 + 2.6 * t ** 0.5
        dg = np.hypot(X, Y * 2.0) / Rg + n2 * 0.35
        dust = np.clip((1 - dg) * 2.0, 0, 1) * np.clip(1.3 - t * 1.25, 0, 1) * 0.9
        img = over(premul(np.stack([0.62 + 0 * X, 0.54 + 0 * X, 0.42 + 0 * X], -1), dust), img)
        # rising column of smoke and earth
        H = 0.6 + 3.2 * t ** 0.55
        Rc = 0.7 + 1.5 * t ** 0.6
        Yc = Y + H * 0.55
        dc = np.hypot(X / Rc, Yc / (H * 0.6)) + n1 * 0.4
        col = np.clip((1 - dc) * 2.2, 0, 1) * np.clip(1.25 - t, 0, 1) ** 0.8
        lit = np.clip(0.45 - (X - Yc) * 0.2 / Rc + n1 * 0.25, 0, 1)
        g = 0.16 + 0.32 * lit
        img = over(premul(np.stack([g * 1.08, g, g * 0.88], -1), col), img)
        # flying clods
        for (vx, vy, r) in debris:
            px, py = vx * t * 1.6, -(vy * t - 4.9 * t * t) * 1.0
            if py > 0.05:
                continue
            m = np.exp(-((X - px) ** 2 + (Y - py) ** 2) / (r * r)) * np.clip(1.2 - t, 0, 1)
            img = over(premul(np.stack([0.2 + 0 * X, 0.16 + 0 * X, 0.12 + 0 * X], -1), m), img)
        # fireball, only in the first frames
        if t < 0.35:
            k = 1 - t / 0.35
            Rf = 0.7 + 1.4 * t / 0.35
            df = np.hypot(X, (Y + 0.7 * Rf) * 1.1) / Rf + n2 * 0.3
            fire = np.clip((1 - df) * 2.0, 0, 1) * k
            hot = np.clip(fire * 1.4, 0, 1)
            rgb = np.stack([np.ones_like(hot), 0.45 + 0.5 * hot, 0.1 + 0.6 * hot ** 2], -1)
            img = over(premul(rgb, fire), img)
        frames.append(np.nan_to_num(img))
    return frames


def impact_frames(rng, n=14, size=352):
    """A heavy round landing on earth: no fire. Built from soft puffs of dry soil: a fan
    thrown up and outwards, a ring rolling along the ground, clods that fly and fall back,
    and the scuffed hole that stays. Light from the lower left like everything else."""
    frames = []
    cx, cy = size / 2, size * 0.72
    tex = [fbm((size, size), rng, 4, 3) for _ in range(3)]
    puffs = []                      # x0, y0(ground, screen), vx, vup, r0, r1, kind, life
    for _ in range(26):             # the thrown fan: steep, wider at the top
        a = rng.uniform(-0.9, 0.9)
        v = rng.uniform(4.0, 9.0)
        puffs.append((rng.normal(0, 0.15), rng.normal(0, 0.06), v * math.sin(a) * 0.7, v * math.cos(a),
                      rng.uniform(0.25, 0.4), rng.uniform(0.8, 1.4), 0, rng.uniform(0.8, 1.2)))
    for _ in range(22):             # the ground ring
        a = rng.uniform(0, 2 * math.pi)
        v = rng.uniform(3.0, 5.5)
        puffs.append((0.0, 0.0, v * math.cos(a), v * math.sin(a) * 0.5, rng.uniform(0.2, 0.32),
                      rng.uniform(0.7, 1.2), 1, rng.uniform(0.9, 1.2)))
    clods = [(rng.normal(0, 1.8), rng.uniform(3.0, 6.2), rng.uniform(0.05, 0.11)) for _ in range(30)]
    X, Y = grid(size, cx, cy)
    for i in range(n):
        t = i / (n - 1)
        T = t * 1.4                                   # seconds since impact
        img = np.zeros((size, size, 4), np.float32)
        # the hole first: it lies under everything
        dk = np.hypot(X, Y * 2.0) / 0.45 + tex[0] * 0.35
        hole = np.clip((1 - dk) * 3.0, 0, 1) * min(1.0, t * 8) * 0.8
        img = over(premul(np.stack([0.13 + 0 * X, 0.10 + 0 * X, 0.07 + 0 * X], -1), hole), img)
        order = sorted(range(len(puffs)), key=lambda j: -puffs[j][1])
        for j in order:
            x0, y0, vx, vu, r0, r1, kind, life = puffs[j]
            k = T / life
            if k >= 1:
                continue
            drag = (1 - math.exp(-1.6 * T)) / 1.6         # slows quickly in the air
            if kind == 0:
                px = x0 + vx * drag
                rise = vu * drag - 0.35 * T * T
                py = y0 - max(rise, 0) * 0.866
            else:
                px = x0 + vx * drag
                py = y0 + vu * drag - 0.15 * T              # ring: along the ground, lifts a little
            r = r0 + (r1 - r0) * min(1.0, T / 0.9) ** 0.6 + 0.25 * T
            d = np.hypot(X - px, (Y - py) * (0.85 if kind == 0 else 1.6)) / r + tex[j % 3] * 0.55
            dens = np.clip((1 - d) * 1.4, 0, 1) * (1 - k) ** 1.2 * (0.5 if kind == 0 else 0.45)
            if not dens.any():
                continue
            lit = np.clip(0.55 - ((X - px) - (Y - py)) * 0.6 / r + tex[(j + 1) % 3] * 0.25, 0, 1)
            g = 0.2 + 0.42 * lit
            img = over(premul(np.stack([g * 1.2, g * 1.0, g * 0.76], -1), dens), img)
        for (vx, vy, rr) in clods:
            px, h = vx * T * 0.9, vy * T - 4.9 * T * T
            if h < -0.05:
                continue
            py = -max(h, 0) * 0.866
            sp = abs(vy - 9.8 * T) * 0.02                  # a little smear along the flight
            m = np.exp(-((X - px) ** 2 / (rr * rr) + (Y - py) ** 2 / ((rr + sp) ** 2)))
            img = over(premul(np.stack([0.16 + 0 * X, 0.12 + 0 * X, 0.08 + 0 * X], -1), m), img)
        frames.append(np.nan_to_num(img))
    return frames


def tile_noise(h, w, rng, falloff=1.6, lo=2):
    """Noise that wraps in both directions (for seamless loops), in about [-1, 1]."""
    fy = np.fft.fftfreq(h)[:, None] * h
    fx = np.fft.rfftfreq(w)[None, :] * w
    f = np.hypot(fy, fx)
    amp = np.where(f >= lo, 1.0 / np.maximum(f, 1) ** falloff, 0.0)
    spec = amp * (rng.standard_normal(f.shape) + 1j * rng.standard_normal(f.shape))
    n = np.fft.irfft2(spec, s=(h, w)).astype(np.float32)
    return n / (np.abs(n).max() + 1e-6)


def stream_frames(rng, n=8, length=7.5, height=3.4):
    """Greek fire: a looping jet of burning oil along +x from the nozzle (anchor at the left
    middle). It widens and breaks up with distance, white-yellow at the core, red and sooty
    at the edges and the far end. Rotate to the nozzle's screen angle; scale x to the range."""
    W, H = int(length * PPM), int(height * PPM)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    X, Y = x / PPM, (y - H / 2) / PPM
    u = X / length
    big = tile_noise(H, W, rng, 1.5, 2)
    fine = tile_noise(H, W, rng, 1.2, 6)
    frames = []
    for i in range(n):
        sh = int(round(W * i / n))
        nb, nf = np.roll(big, sh, axis=1), np.roll(fine, sh * 2 % W, axis=1)
        r = 0.1 + 1.25 * u ** 1.05
        wob = 0.18 * u * np.roll(big[H // 2], sh)[None, :]
        d = np.abs(Y - wob) / r + nb * 0.35 * u + nf * 0.2
        dens = np.clip((1 - d) * 1.6, 0, 1) * np.clip((1.04 - u) * 4.0, 0, 1) * np.clip(X * 6, 0, 1)
        dens *= np.clip(0.75 + 0.5 * nb + 0.25 * nf, 0, 1) ** (0.3 + 1.2 * u)
        heat = np.clip((1 - d) * 1.4 - u * 0.75 + nf * 0.15, 0, 1)
        soot = np.clip(u * 1.3 - 0.55 + nb * 0.3, 0, 1) * np.clip(d, 0, 1)
        rgb = np.stack([0.75 + 0.25 * heat, 0.18 + 0.72 * heat ** 1.3, 0.04 + 0.6 * heat ** 3], -1)
        rgb = rgb * (1 - soot[..., None] * 0.8) + 0.08 * soot[..., None]
        frames.append(premul(rgb, dens * (0.85 + 0.15 * heat)))
    return frames


def burn_frames(rng, n=8, size=2.2):
    """Flames licking up from a burning target or patch of ground (loop; anchor at the base)."""
    S = int(size * PPM)
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    X, Y = (x - S / 2) / PPM, (S * 0.88 - y) / PPM       # Y up from the base
    noise = tile_noise(S, S, rng, 1.4, 2)
    frames = []
    for i in range(n):
        nz = np.roll(noise, int(round(S * i / n)), axis=0)  # flows upward
        h = 1.1 + 0.25 * nz
        w = 0.6 * np.clip(1 - Y / 1.4, 0, 1) ** 0.6
        tongues = 0.5 + 0.5 * np.cos(X * 9 + nz * 3)              # separate licks of flame
        d = np.abs(X + 0.15 * nz * Y) / (w + 1e-3) + nz * 0.35 + (1 - tongues) * np.clip(Y / 0.5, 0, 1) * 0.6
        dens = np.clip((1 - d) * 1.8, 0, 1) * np.clip(1 - Y / h, 0, 1) * (Y > -0.05)
        heat = np.clip(1 - d - Y * 0.5, 0, 1)
        rgb = np.stack([0.9 + 0.1 * heat, 0.3 + 0.6 * heat, 0.05 + 0.5 * heat ** 2], -1)
        frames.append(premul(rgb, dens))
    return frames


def flare_frames(rng, n=12, width=1.8, height=3.6):
    """HQ signal fire („Залп на щаба“): the fire basket roars up into a tall beacon flame with sparks
    flying up (loop; anchor at the base of the flame, in the basket). Normal blending; pair with
    signal_glow (additive) at the same point."""
    W, H = int(width * PPM), int(height * PPM)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    X, Y = (x - W / 2) / PPM, (H * 0.92 - y) / PPM            # metres, Y up from the base
    big = tile_noise(H, W, rng, 1.5, 2)
    fine = tile_noise(H, W, rng, 1.1, 5)
    sparks = [(rng.uniform(-0.35, 0.35), rng.uniform(0, 1), rng.uniform(0.5, 1.0), rng.uniform(0.6, 1.4))
              for _ in range(26)]
    frames = []
    for i in range(n):
        nb = np.roll(big, int(round(H * i / n)), axis=0)        # flows upward, loops
        nf = np.roll(fine, int(round(2 * H * i / n)) % H, axis=0)
        hgt = 2.6 + 0.35 * nb
        w = 0.62 * np.clip(1 - Y / 3.0, 0, 1) ** 0.7 + 0.04
        lean = 0.12 * nb * Y
        tongues = 0.5 + 0.5 * np.cos(X * 7 + nb * 3.5 + Y * 1.5)
        d = np.abs(X + lean) / w + nf * 0.3 + (1 - tongues) * np.clip(Y / 0.9, 0, 1) * 0.55
        dens = np.clip((1 - d) * 1.9, 0, 1) * np.clip(1 - Y / hgt, 0, 1) ** 0.8 * np.clip((Y + 0.08) * 8, 0, 1)
        heat = np.clip(1.15 - d - Y * 0.32 + nf * 0.1, 0, 1)
        rgb = np.stack([0.95 + 0.05 * heat, 0.32 + 0.62 * heat, 0.06 + 0.6 * heat ** 2.2], -1)
        img = premul(rgb, dens)
        sp = np.zeros((H, W), np.float32)
        for (sx, ph, br, sz) in sparks:                          # embers rise, drift and fade
            t = (ph + i / n) % 1.0
            px = W / 2 + (sx + 0.25 * math.sin(6.3 * t + sx * 9)) * PPM * (0.6 + t)
            py = H * 0.92 - (0.4 + 3.0 * t) * PPM
            r = 0.035 * sz * PPM
            g = np.exp(-((x - px) ** 2 + (y - py) ** 2) / (2 * r * r))
            sp = np.maximum(sp, g * br * (1 - t) ** 1.5)
        sp_img = premul(np.stack([np.ones_like(sp), 0.55 + 0.35 * sp, 0.15 + 0.2 * sp], -1), sp)
        frames.append(over(img, sp_img))
    return frames


def glow_frames(rng, n=12, size=4.0, color=(1.0, 0.62, 0.25)):
    """A soft pulsing halo of light round a fire or lamp (loop; additive; anchor at the centre)."""
    S = int(size * PPM)
    X, Y = grid(S, S / 2, S / 2)
    rr = np.hypot(X, Y * 1.15)
    frames = []
    for i in range(n):
        k = 1.0 + 0.12 * math.sin(2 * math.pi * i / n) + 0.05 * math.sin(6 * math.pi * i / n + 1)
        a = np.clip(np.exp(-(rr / (0.7 * k)) ** 2) * 0.75 + np.exp(-(rr / (1.6 * k)) ** 2) * 0.25, 0, 1)
        frames.append(premul(np.stack([np.full_like(a, color[0]), np.full_like(a, color[1]),
                                       np.full_like(a, color[2])], -1), a))
    return frames


def lighthouse_frames(rng, n=8, length=10.0, height=3.0):
    """HQ 7 lighthouse: the lamp's beam, a cone of warm light along +x from the lantern (anchor at the
    left middle), brightest at the lens, soft edges, faint dust shimmer (loop; additive). Rotate it
    round the lantern to sweep, then point it at the target."""
    W, H = int(length * PPM), int(height * PPM)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    X, Y = x / PPM, (y - H / 2) / PPM
    u = X / length
    dust = tile_noise(H, W, rng, 1.3, 3)
    frames = []
    for i in range(n):
        nd = np.roll(dust, int(round(W * i / n)), axis=1)
        half = 0.2 + 1.35 * u
        edge = np.clip(1 - np.abs(Y) / half, 0, 1) ** 1.2
        core = np.exp(-(Y / (0.08 + 0.25 * u)) ** 2)
        fall = np.clip(1 - u, 0, 1) ** 1.3 * np.clip(X * 4, 0, 1)
        a = (0.62 * edge + 0.45 * core) * fall * (0.85 + 0.15 * nd)
        a = np.clip(a, 0, 1)
        rgb = np.stack([np.ones_like(a), 0.88 + 0.08 * core, 0.62 + 0.3 * core], -1)
        frames.append(premul(rgb, a))
    return frames


def plume_frames(rng, n=16, width=3.2, height=7.0):
    """A column of dark smoke rising from a burning building or wreck (loop; anchor at the
    base). It starts narrow and dense, widens, leans with the wind and thins out; lit from
    the lower left like everything else. Seamless: the noise flows up one full period."""
    W, H = int(width * PPM), int(height * PPM)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    X, Y = (x - W * 0.32) / PPM, (H * 0.97 - y) / PPM      # Y up from the base, column leans right
    big = tile_noise(H, W, rng, 1.6, 2)
    fine = tile_noise(H, W, rng, 1.2, 5)
    frames = []
    for i in range(n):
        sh = int(round(H * i / n))
        nb, nf = np.roll(big, -sh, axis=0), np.roll(fine, -sh, axis=0)
        u = np.clip(Y / height, 0, 1)
        cx = 0.9 * u ** 1.6 + 0.25 * nb * u
        r = 0.35 + 1.05 * u ** 0.8
        d = np.abs(X - cx) / r + nb * 0.4 + nf * 0.18
        dens = np.clip((1 - d) * 1.5, 0, 1) * np.clip(1.0 - u ** 1.3, 0, 1) * np.clip(Y * 3, 0, 1)
        dens *= np.clip(0.7 + 0.5 * nb + 0.3 * nf, 0, 1) * 0.85
        lit = np.clip(0.5 - (X - cx) * 0.35 / r + nf * 0.2, 0, 1)
        g = 0.07 + 0.12 * lit + 0.12 * u
        rgb = np.stack([g * 1.03, g, g * 0.95], -1)
        frames.append(premul(rgb, dens))
    return frames


def _bolt_path(rng, x0, y0, x1, y1, depth=5, rough=0.35):
    pts = [(x0, y0), (x1, y1)]
    for _ in range(depth):
        new = [pts[0]]
        for (a, b), (c, d) in zip(pts, pts[1:]):
            L = math.hypot(c - a, d - b)
            mx, my = (a + c) / 2, (b + d) / 2
            nx, ny = -(d - b) / (L + 1e-6), (c - a) / (L + 1e-6)
            o = rng.normal() * rough * L
            new += [(mx + nx * o, my + ny * o), (c, d)]
        pts = new
    return pts


def _draw_path(img, pts, width, inten):
    """Add a soft line through pts (pixel coords) into the float image img."""
    H, W = img.shape
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    for (a, b), (c, d) in zip(pts, pts[1:]):
        vx, vy = c - a, d - b
        L2 = vx * vx + vy * vy + 1e-6
        t = np.clip(((x - a) * vx + (y - b) * vy) / L2, 0, 1)
        dist2 = (x - a - t * vx) ** 2 + (y - b - t * vy) ** 2
        img += inten * np.exp(-dist2 / (width * width))


def charge_frames(rng, n=8, size=2.4):
    """Rail cannon charging: a blue-white glow with crawling arcs (loop; additive; anchor
    at the centre). Place at the muzzle or the breech while the gun charges."""
    S = int(size * PPM)
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    X, Y = (x - S / 2) / PPM, (y - S / 2) / PPM
    R = np.hypot(X, Y)
    frames = []
    for i in range(n):
        pulse = 0.8 + 0.2 * math.sin(2 * math.pi * i / n)
        glow = np.exp(-(R / (0.28 * pulse)) ** 2) + 0.35 * np.exp(-(R / 0.7) ** 2)
        arcs = np.zeros((S, S), np.float32)
        for _ in range(4):
            a = rng.uniform(0, 2 * math.pi)
            L = rng.uniform(0.5, 1.0) * S / 2
            pts = _bolt_path(rng, S / 2, S / 2, S / 2 + math.cos(a) * L, S / 2 + math.sin(a) * L, 4, 0.3)
            _draw_path(arcs, pts, 0.9, 0.55)
        inten = np.clip(glow * pulse + arcs, 0, 1.4)
        hot = np.clip(inten, 0, 1)
        rgb = np.stack([0.25 + 0.75 * hot ** 3, 0.5 + 0.5 * hot ** 2, np.ones_like(hot)], -1)
        frames.append(premul(rgb, hot))
    return frames


def beam_frames(rng, n=7, length=14.0, height=1.4):
    """Rail cannon shot: a straight white-blue line along +x that flashes and then breaks
    into a fading ionised trail (additive; anchor at the left middle = the muzzle). Rotate
    to the shot's screen angle and scale x to the distance."""
    W, H = int(length * PPM), int(height * PPM)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    Y = (y - H / 2) / PPM
    u = x / W
    noise = tile_noise(H, W, rng, 1.3, 4)
    frames = []
    for i in range(n):
        t = i / (n - 1)
        w = 0.05 + 0.25 * t
        core = np.exp(-(Y / w) ** 2)
        halo = 0.5 * np.exp(-(Y / (w * 3.5)) ** 2)
        brk = np.clip(1 - t * 1.3 + noise * t * 1.2, 0, 1)
        inten = (core + halo) * brk * (1 - t) ** 0.7 * np.clip(u * 40, 0, 1)
        if i == 0:
            inten += 0.8 * np.exp(-((x / PPM) ** 2 + Y ** 2) / 0.12)   # muzzle flare
        hot = np.clip(inten, 0, 1)
        white = np.clip(core * brk * 1.2, 0, 1)
        rgb = np.stack([0.3 + 0.7 * white, 0.55 + 0.45 * white, np.ones_like(hot)], -1)
        frames.append(premul(rgb, hot))
    return frames


# -- steel bees: what a bee leaves behind as it lifts off its socket (user 2026-12-05) ------------------
BEE_LAUNCH = {    # level -> (kind, size m, frames)
    1: ("dust", 2.0, 12), 2: ("smoke", 2.2, 12), 3: ("sparks", 1.8, 10), 4: ("sun", 2.0, 10),
    5: ("magic", 2.0, 12), 6: ("magic", 2.4, 12), 7: ("magic", 2.8, 14)}


def _dots(img, xs, ys, r, inten):
    H, W = img.shape
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    for px, py, w in zip(xs, ys, inten):
        img += w * np.exp(-((x - px) ** 2 + (y - py) ** 2) / (r * r))


def bee_launch_frames(rng, level):
    """The puff, spark or magic where a bee lifts off its socket (anchor at the socket, centre)."""
    kind, size, n = BEE_LAUNCH[level]
    S = int(size * PPM) // 2 * 2
    c = S / 2
    frames = []
    if kind in ("dust", "smoke"):                      # a low ring puff that rises a little and thins
        base = fbm((S, S), rng, 5, 3)
        for i in range(n):
            t = i / (n - 1)
            X, Y = grid(S, c, c - t * 0.25 * PPM)
            R = 0.18 + 0.55 * t ** 0.55
            d = np.hypot(X, Y * 1.6) / R + np.roll(base, int(t * 6), axis=0) * 0.5
            dens = np.clip((1 - d) * 1.6, 0, 1) * (1 - t) ** 1.1 * (0.95 if kind == "dust" else 0.9)
            lit = np.clip(0.55 - (X - Y) * 0.3 / R, 0, 1)
            g = (0.62 + 0.25 * lit) if kind == "dust" else (0.2 + 0.18 * lit)
            rgb = np.stack([g * 1.04, g * 1.0, g * (0.9 if kind == "dust" else 0.97)], -1)
            frames.append(premul(rgb, dens))
        return frames
    # glowing kinds, additive: particles shot out and up from the socket
    m = {"sparks": 16, "sun": 10, "magic": 22 + 6 * (level - 5)}[kind]
    ang = rng.uniform(-math.pi, 0, m) if kind != "magic" else rng.uniform(0, 2 * math.pi, m)
    spd = rng.uniform(0.5, 1.0, m) * (S * 0.45)
    spin = rng.uniform(1.5, 3.0, m) * rng.choice([-1, 1], m)
    for i in range(n):
        t = (i + 1) / n
        img = np.zeros((S, S), np.float32)
        white = np.zeros((S, S), np.float32)
        X, Y = grid(S, c, c)
        R = np.hypot(X, Y)
        if kind == "sparks":                           # orange streaks flung up and out, falling back
            for a, v in zip(ang, spd):
                x1 = c + math.cos(a) * v * t
                y1 = c + math.sin(a) * v * t + 0.5 * S * 0.9 * t * t
                x0 = c + math.cos(a) * v * max(0, t - 0.18)
                y0 = c + math.sin(a) * v * max(0, t - 0.18) + 0.5 * S * 0.9 * max(0, t - 0.18) ** 2
                _draw_path(img, [(x0, y0), (x1, y1)], 0.9, 0.9 * (1 - t) ** 0.8)
            img += 1.2 * np.exp(-(R / 0.12) ** 2) * (1 - t) ** 2
            hot = np.clip(img, 0, 1)
            rgb = np.stack([np.ones_like(hot), 0.5 + 0.45 * hot, 0.15 + 0.6 * hot ** 2], -1)
        elif kind == "sun":                            # a warm star flare with rays, glints flung out
            th = np.arctan2(Y, X)
            rays = np.clip(np.cos(th * 6 + t * 0.8), 0, 1) ** 24 * np.exp(-R / (0.35 * (1 - t) + 0.05))
            core = np.exp(-(R / (0.16 * (1 - t) + 0.04)) ** 2)
            ring = np.exp(-((R - 0.75 * t ** 0.7) / 0.05) ** 2) * (1 - t) * 0.6
            img += (core * 1.3 + rays * 0.9) * (1 - t * 0.6) + ring
            _dots(img, c + np.cos(ang) * spd * t, c + np.sin(ang) * spd * t, 1.6, np.full(m, 1.0 - t))
            hot = np.clip(img, 0, 1)
            rgb = np.stack([np.ones_like(hot), 0.78 + 0.22 * hot, 0.38 + 0.6 * hot ** 2], -1)
        else:                                          # violet magic: a bloom, a ring wave, motes spiralling out
            big = level - 4
            glow = np.exp(-(R / (0.22 + 0.08 * big)) ** 2) * (1 - t) ** 1.5 * 1.3
            ring = np.exp(-((R - (0.5 + 0.2 * big) * t ** 0.6) / 0.06) ** 2) * (1 - t) * (0.5 + 0.15 * big)
            img += glow + ring
            r_ = spd * t ** 0.7
            a_ = ang + spin * t
            xs, ys = c + np.cos(a_) * r_, c + np.sin(a_) * r_ * 0.6 - t * S * 0.18
            tw = (1 - t) * (0.6 + 0.4 * np.sin(np.arange(m) * 2.1 + i * 1.7) ** 2)
            _dots(img, xs, ys, 1.5, tw)
            _dots(white, xs, ys, 0.8, tw)
            hot = np.clip(img, 0, 1)
            wh = np.clip(white + glow * 0.4, 0, 1)
            if level == 7:                              # gold glints among the violet
                gold = np.zeros_like(img)
                _dots(gold, xs[::3], ys[::3], 1.4, tw[::3] * 1.2)
                gold = np.clip(gold, 0, 1)
            else:
                gold = 0 * img
            rgb = np.stack([0.62 + 0.38 * wh + 0.3 * gold, 0.3 + 0.7 * wh + 0.5 * gold,
                            np.clip(1.0 - 0.6 * gold, 0, 1)], -1)
            hot = np.clip(hot + gold, 0, 1)
        frames.append(premul(np.clip(rgb, 0, 1), hot))
    return frames


def write(dst, name, frames, anchor, blend):
    os.makedirs(os.path.join(dst, "effects"), exist_ok=True)
    for tag, scale in (("@2x", 1.0), ("@1x", 0.5)):
        fr = []
        for pm in frames:
            if scale != 1.0:
                h, w = pm.shape[:2]
                size = (int(w * scale), int(h * scale))
                chans = [np.asarray(Image.fromarray(np.ascontiguousarray(pm[..., c], dtype=np.float32), "F").resize(size, Image.LANCZOS)) for c in range(4)]
                pm = np.clip(np.nan_to_num(np.stack(chans, -1)), 0, 1)
                pm[..., :3] = np.minimum(pm[..., :3], pm[..., 3:4])
            fr.append(pm)
        H, W = fr[0].shape[:2]
        boxes = [bbox(pm) for pm in fr]
        sizes = [(b[2] - b[0], b[3] - b[1]) for b in boxes]
        pos, AW, AH = pack(sizes)
        atlas = Image.new("RGBA", (AW, AH), (0, 0, 0, 0))
        sheet = {"frames": {}, "animations": {name: [f"{name}_{i:02d}" for i in range(len(fr))]}}
        for i, (pm, b, (x, y)) in enumerate(zip(fr, boxes, pos)):
            w, h = b[2] - b[0], b[3] - b[1]
            atlas.paste(to_image(pm[b[1]:b[3], b[0]:b[2]]), (x, y))
            sheet["frames"][f"{name}_{i:02d}"] = {
                "frame": {"x": x, "y": y, "w": w, "h": h}, "rotated": False, "trimmed": True,
                "spriteSourceSize": {"x": b[0], "y": b[1], "w": w, "h": h},
                "sourceSize": {"w": W, "h": H}, "anchor": {"x": anchor[0], "y": anchor[1]},
            }
        img = f"{name}{tag}.webp"
        atlas.save(os.path.join(dst, "effects", img), quality=90, method=6, alpha_quality=100)
        sheet["meta"] = {"app": "strelite art pipeline", "image": img, "format": "RGBA8888",
                         "size": {"w": AW, "h": AH}, "scale": "2" if tag == "@2x" else "1"}
        with open(os.path.join(dst, "effects", f"{name}{tag}.json"), "w") as f:
            json.dump(sheet, f, separators=(",", ":"))
        print(f"[fx] {name}{tag}: {len(fr)} frames, atlas {AW}x{AH}, "
              f"{os.path.getsize(os.path.join(dst, 'effects', img)) / 1024:.0f} kB")
    return {"sheet": f"effects/{name}", "frames": name, "count": len(frames), "fps": FPS,
            "anchor": list(anchor), "blend": blend}


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument("--dst", default=os.path.join(here, "..", "..", "public", "art"))
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--only", nargs="*", help="write only these effects and merge them into the manifest")
    a = ap.parse_args()
    extra = {   # the HQ strike's signal fire (2026-12-07); own rng so the older effects stay as they are
        "signal_flare": lambda r: (flare_frames(r), (0.5, 0.92), "normal", dict(
            loop=True, note="HQ signal fire (HQ strike, levels 2-7): the fire basket's beacon flame with rising "
                            "sparks; loop while the strike is called; anchor = buildings.hq.signal.firePx[level]. "
                            "Pair with signal_glow at the same point")),
        "signal_glow": lambda r: (glow_frames(r), (0.5, 0.5), "add", dict(
            loop=True, note="soft pulsing warm light round the signal fire or the lighthouse lamp; loop")),
        "lighthouse_beam": lambda r: (lighthouse_frames(r), (0.0, 0.5), "add", dict(
            loop=True, fps=12, lengthM=10.0, note="HQ 7 lighthouse beam along +x from the lamp "
                 "(buildings.hq.signal.firePx[7]); rotate round the lamp to sweep, then hold on the target; loop")),
    }
    if a.only:
        path = os.path.join(a.dst, "towers.json")
        with open(path) as f:
            manifest = json.load(f)
        for name in a.only:
            frames, anchor, blend, more = extra[name](np.random.default_rng(a.seed + 100 + sorted(extra).index(name)))
            manifest["effects"][name] = write(a.dst, name, frames, anchor, blend)
            manifest["effects"][name].update(more)
        with open(path, "w") as f:
            json.dump(manifest, f, indent=1, ensure_ascii=False)
        print(f"[fx] manifest: {path}")
        return
    rng = np.random.default_rng(a.seed)
    fx = {
        "muzzle_flash": write(a.dst, "muzzle_flash", flash_frames(rng), (0.25, 0.5), "add"),
        "muzzle_smoke": write(a.dst, "muzzle_smoke", smoke_frames(rng), (0.5, 0.62), "normal"),
        "shell_burst": write(a.dst, "shell_burst", burst_frames(rng), (0.5, 0.76), "normal"),
        "stone_impact": write(a.dst, "stone_impact", impact_frames(rng), (0.5, 0.72), "normal"),
        "fire_stream": write(a.dst, "fire_stream", stream_frames(rng), (0.0, 0.5), "normal"),
        "fire_burn": write(a.dst, "fire_burn", burn_frames(rng), (0.5, 0.88), "normal"),
        "rail_charge": write(a.dst, "rail_charge", charge_frames(rng), (0.5, 0.5), "add"),
        "rail_beam": write(a.dst, "rail_beam", beam_frames(rng), (0.0, 0.5), "add"),
        "smoke_plume": write(a.dst, "smoke_plume", plume_frames(rng), (0.32, 0.97), "normal"),
    }
    for lv, (kind, _, _) in BEE_LAUNCH.items():          # appended last: the rng of the older effects stays the same
        name = f"bee_launch_L{lv}"
        fx[name] = write(a.dst, name, bee_launch_frames(rng, lv), (0.5, 0.5),
                         "normal" if kind in ("dust", "smoke") else "add")
        fx[name]["note"] = (f"steel bees L{lv}: plays once where a bee lifts off its socket ({kind}); "
                            "anchor = the socket (towers.bees.levels[i].gone.fromPx)")
    fx["smoke_plume"].update(loop=True, fps=12, note="dark smoke column over a damaged building or gun; loop. "
                             "Pair with fire_burn at the breach; anchor = the base of the column")
    fx["fire_stream"].update(loop=True, lengthM=7.5, note="jet along +x from the nozzle: rotate to the nozzle's "
                             "screen angle, scale x to the range; loop while firing")
    fx["fire_burn"].update(loop=True, note="flames on a burning target or ground patch; loop")
    fx["rail_charge"].update(loop=True, note="charging glow at the muzzle; loop while charging")
    fx["rail_beam"].update(lengthM=14.0, note="shot line along +x from the muzzle: rotate to the target, scale x "
                           "to the distance; play once")
    fx["muzzle_flash"]["note"] = "flame points along +x: rotate the sprite to the barrel's screen angle"
    path = os.path.join(a.dst, "towers.json")
    with open(path) as f:
        manifest = json.load(f)
    manifest["effects"] = fx
    with open(path, "w") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=False)
    print(f"[fx] manifest: {path}")


if __name__ == "__main__":
    main()
