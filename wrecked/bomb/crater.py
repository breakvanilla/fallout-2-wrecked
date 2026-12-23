"""Draws the bomb's crater as the game shows it: a wide shallow dish with a
burnt middle, a ring of thrown earth and a ring of stones, seen from the art
camera, lit from the front left, in the game's palette and at its own pixel
size.

Per pixel: a color of the palette, 0 where the floor shows; how dark the floor
is there, 128 as it is; and how much the ground glows at first.

Usage: crater.py <master.dat> <crater.dat> [pictures]
"""

import os
import struct
import sys
import zlib

import numpy as np
from numba import njit
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

sys.path.insert(0, os.environ.get("WRECKED_TOOLS", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
from dat2 import Dat
from frm import palette as read_palette

# How wide the hole is on the picture, in pixels. The game takes from the file
# how far it reaches: where nobody walks, and whether it fits near a way out.
SIZE = 304
# Seed of each crater, and its size to the big one; the game takes the small
# one where the big one would swallow a way out.
CRATERS = [(17, 1.0), (17, 0.5)]
# Points of the ground and of the picture to a pixel, and how much of a height
# shows from the art camera.
SCALE, FINE, UP = 2.0, 3, 0.866
# Colors from here on glow or move.
COLORS = 0xE5
SUN = np.array([-0.62, 0.42, 0.66])
SUN /= np.linalg.norm(SUN)
STONES = [(74, 73, 71), (78, 74, 70), (100, 79, 60), (64, 56, 50), (96, 70, 56)]


def smooth(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (np.asarray(b, float) - a) * t[..., None]


class Noise:
    """Smooth noise around 0 with a spread of about 1."""

    def __init__(self, seed):
        rng = np.random.default_rng(seed)
        size = 1024
        grain = np.fft.rfft2(rng.standard_normal((size, size)))
        fy, fx = np.fft.fftfreq(size)[:, None], np.fft.rfftfreq(size)[None]
        away = np.hypot(fx, fy)
        away[0, 0] = 1
        self.tables = []
        # Rough, with ever finer bumps on the bumps, and smooth.
        for band in (np.where(away < 1 / 64, 0, away ** -2.3), np.where((away < 1 / 80) | (away > 1 / 36), 0, 1.0)):
            table = np.fft.irfft2(grain * band, (size, size))
            self.tables.append(table / table.std())

    def __call__(self, x, y, size, shift=0, plain=False):
        # `size` pixels from one bump to the next.
        k = 64.0 / size
        return map_coordinates(self.tables[plain], [y * k + shift * 37.7, x * k + shift * 91.3], order=1, mode="grid-wrap")

    def around(self, angle, count, along, shift=0):
        """`count` smooth bumps around ground zero, that wander with `along`."""
        reach = count * 64 / (2 * np.pi)
        return self(np.cos(angle) * reach + along, np.sin(angle) * reach + along * 0.6, 64, shift, True)


@njit
def shadow(z, scale, sx, sy, rise):
    """How far a point lies below the edge of the light: 0 is lit."""
    height, width = z.shape
    dark = np.zeros_like(z)
    top = z.max()
    for y in range(height):
        for x in range(width):
            here = z[y, x]
            worst = 0.0
            step = 1.0
            while step < 900:
                line = here + step / scale * rise
                if line > top:
                    break
                px, py = int(x + sx * step), int(y + sy * step)
                if px < 0 or py < 0 or px >= width or py >= height:
                    break
                worst = max(worst, (z[py, px] - line) / (1.0 + step / scale * 0.05))
                step += 1.0 + step * 0.01
            dark[y, x] = worst
    return dark


@njit
def look(z, scale, x0, y0, width, height, fine, up):
    """For every fine pixel of the picture, the ground seen there."""
    rows, columns = z.shape
    seen = np.full((height * fine, width * fine, 2), -1.0)
    for column in range(width * fine):
        gx = (((column + 0.5) / fine - width / 2) - x0) * scale
        ix = int(gx)
        if ix < 0 or ix >= columns:
            continue
        low = float(height * fine)
        for row in range(rows - 1, -1, -1):
            south = y0 + row / scale
            v = (south * 0.5 - z[row, ix] * up + height / 2) * fine
            if v < low:
                first = max(0, int(np.ceil(v)))
                last = min(height * fine - 1, int(np.ceil(low)) - 1)
                for pixel in range(first, last + 1):
                    # Between this row of the ground and the one before.
                    t = (pixel - v) / max(low - v, 1e-6)
                    seen[pixel, column, 0] = min(rows - 1.0, row + t)
                    seen[pixel, column, 1] = ix
                low = v
    return seen


@njit
def nearest(rgb, colors):
    height, width, _ = rgb.shape
    result = np.zeros((height, width), np.uint8)
    for y in range(height):
        for x in range(width):
            best = 1e18
            for index in range(1, COLORS):
                d0, d1, d2 = rgb[y, x, 0] - colors[index, 0], rgb[y, x, 1] - colors[index, 1], rgb[y, x, 2] - colors[index, 2]
                d = 3 * d0 * d0 + 4 * d1 * d1 + 2 * d2 * d2
                if d < best:
                    best = d
                    result[y, x] = index
    return result


class Ground:
    """A piece of ground around ground zero: heights, colors, how much of it
    covers the floor, and how dark the floor is."""

    def __init__(self, seed, rim, wide, part):
        self.rng, self.noise, self.rim = np.random.default_rng(seed), Noise(seed), rim
        self.width = round(rim * wide) * 2
        self.height = round(self.width / 4 + 20) * 2
        self.x0, self.y0 = -self.width / 2, -self.height
        self.x, self.y = np.meshgrid(np.arange(int(self.width * SCALE)) / SCALE + self.x0, np.arange(int(self.height * 2 * SCALE)) / SCALE + self.y0)
        self.r, self.a = np.hypot(self.x, self.y), np.arctan2(self.y, self.x)
        around = self.noise.around
        # 1 on the rim, which is no circle.
        self.q = self.r / (rim * (1 + 0.04 * around(self.a, 6, 0, 1) + 0.04 * around(self.a, 17, 0, 2) + 0.022 * around(self.a, 46 * part, self.r * 0.05, 3)))

    def crumbs(self, size, where, high, contrast):
        """Loose earth: lumps with dark gaps between them."""
        count = int(self.width * self.height * 2 / size ** 2)
        middles = np.column_stack([self.rng.uniform(self.x0, -self.x0, count), self.rng.uniform(self.y0, -self.y0, count)])
        away, cell = cKDTree(middles).query(np.column_stack([self.x.ravel(), self.y.ravel()]), k=2)
        lump = smooth(0, size * 0.55, (away[:, 1] - away[:, 0]).reshape(self.x.shape))
        tone = self.rng.uniform(-1, 1, count)[cell[:, 0].reshape(self.x.shape)]
        self.z += high * size * 0.30 * lump * (1 + 0.5 * tone) * where
        self.color *= (1 + where * (contrast * (lump - 0.62) + 0.22 * tone))[..., None]

    def stones(self, count, place, sizes, colors):
        """Angular stones, `place(turn)` rims from ground zero."""
        rng = self.rng
        for _ in range(count):
            turn = rng.uniform(0, 2 * np.pi)
            away = place(turn)
            size = sizes[0] * (sizes[1] / sizes[0]) ** (rng.random() ** 2.2)
            cx, cy = np.cos(turn) * away * self.rim, np.sin(turn) * away * self.rim
            reach = int(size * 1.7 * SCALE) + 2
            px, py = int((cx - self.x0) * SCALE), int((cy - self.y0) * SCALE)
            if min(px, py) < reach or px + reach >= self.x.shape[1] or py + reach >= self.x.shape[0]:
                continue
            part = np.s_[py - reach:py + reach, px - reach:px + reach]
            xx, yy = (self.x[part] - cx) / size, (self.y[part] - cy) / size
            spin = rng.uniform(0, np.pi)
            u, v = xx * np.cos(spin) + yy * np.sin(spin), -xx * np.sin(spin) + yy * np.cos(spin)
            # The lowest of a few tilted planes.
            lump = np.full_like(u, 1.0)
            for side in range(6):
                t = side * np.pi / 3 + rng.uniform(-0.4, 0.4)
                lump = np.minimum(lump, (1 - (u * np.cos(t) + v * np.sin(t) * 1.35)) * rng.uniform(1.0, 2.4))
            lump = np.clip(lump, 0, 1)
            on = lump > 0.12
            self.z[part] += lump * size * 0.45
            tone = np.array(colors[rng.integers(len(colors))], float) * rng.uniform(0.65, 1.15)
            self.color[part] = np.where(on[..., None], tone, self.color[part])
            self.cover[part] = np.maximum(self.cover[part], on * 1.0)
            # Its shadow on the ground beside it.
            self.shade[part] -= 46 * np.exp(-((xx - 0.7) ** 2 + (yy + 0.5) ** 2) * 1.1) * ~on


def dish(seed, part):
    """The crater: `part` 1 is the big one. Its shapes shrink with it, its
    crumbs and stones do not."""
    g = Ground(seed, SIZE / 2 * part, 2.35 if part == 1 else 2.6, part)
    x, y, a, q, noise, around = g.x, g.y, g.a, g.q, g.noise, g.noise.around
    drawn_out = np.log(np.maximum(q, 0.05))

    def step(at, high, shift):
        return high * smooth(at - 0.06, at + 0.06, q + 0.045 * around(a, 12, 0, shift) + 0.012 * noise(x, y, 40 * part, shift + 1))

    g.z = -29 + step(0.34, 7, 40) + step(0.64, 9, 42) + step(0.95, 13, 44)
    g.z += 7 * np.exp(-((q - 1.05) / 0.10) ** 2) * (0.8 + 0.4 * noise(x, y, 30 * part, 4)) + 0.9 * noise(x, y, 44 * part, 5, True) * smooth(1.8, 1.0, q)
    g.z *= part

    g.color = np.zeros(q.shape + (3,)) + (80, 63, 48)
    g.color = mix(g.color, (70, 56, 45), smooth(0.98, 0.7, q))
    g.color = mix(g.color, (36, 31, 28), smooth(0.62, 0.30, q + 0.10 * noise(x, y, 30 * part, 6)))
    g.color *= (1 + 0.16 * around(a, 60 * part, 10 * drawn_out, 7))[..., None]
    # Thin pale lines down the slope.
    lines = 200 * part
    line = np.abs(around(a + 0.05 * noise(x, y, 40 * part, 17), lines, g.r * 0.12, 8))
    line = smooth(0.20, 0.03, line) * smooth(-0.6, 0.7, around(a, lines * 0.7, g.r * 0.9, 9))
    g.color = mix(g.color, (104, 88, 70), 0.45 * line * smooth(1.0, 0.9, q) * smooth(0.3, 0.45, q))
    g.color = mix(g.color, (30, 26, 23), 0.6 * smooth(0.2, 1.2, noise(x, y, 44 * part, 10) + 0.5 * around(a, 20, q * 4, 11)))
    # The thrown earth ends in tongues and flecks.
    torn = q + 0.16 * around(a, 15, q * 9, 31) + 0.128 * noise(x, y, 26 * part, 32) + 0.08 * noise(x, y, 7, 33)
    g.cover = np.where(q < 1.03, 1, smooth(1.55, 1.10, torn))
    g.shade = np.full_like(q, 128.0)
    g.crumbs(8 if part == 1 else 6, smooth(0.98, 1.10, q), 0.6, 0.42)
    g.crumbs(3.4, smooth(0.2, 1.05, q), 0.14, 0.34)
    rng = g.rng
    many = part ** 1.5
    g.stones(round(90 * many), lambda turn: 0.3 + 0.7 * rng.random(), (1.4, 5 if part == 1 else 3.6), [STONES[0], STONES[2], (60, 52, 46)])
    g.stones(round(560 * many), lambda turn: 1.36 + 0.13 * rng.standard_normal() + 0.10 * np.sin(5 * turn + 1) + 0.45 * rng.random() ** 4, (1.6, 9 if part == 1 else 6), STONES)
    # Soot, with streaks away from ground zero.
    g.shade -= 58 * smooth(2.1, 1.1, q + 0.2 * around(a, 19, q * 3, 12))
    streak = np.clip(around(a, 90 * part, 0, 13) - 0.9, 0, 1) * 3
    reach = 1.7 + 0.6 * np.clip(0.5 + 0.5 * around(a, 27 * part, 0, 14), 0, 1) ** 1.6
    g.shade -= 30 * np.clip(streak, 0, 1) * smooth(reach + 0.1, reach - 0.9, g.r / g.rim)
    g.heat = 0.16 * smooth(0.24, 0.0, q)
    return g


def draw(seed, part, palette):
    g = dish(seed, part)
    z, width, height = g.z, g.width, g.height
    north, east = np.gradient(z, 1 / SCALE)
    steep = np.sqrt(1 + east * east + north * north)
    facing = np.clip((-east * SUN[0] - north * SUN[1] + SUN[2]) / steep, 0, None) / SUN[2]
    flat = np.hypot(SUN[0], SUN[1])
    lit = 1 - 0.85 * smooth(0.0, 2.2, shadow(z, SCALE, SUN[0] / flat, SUN[1] / flat, SUN[2] / flat))
    hollow = np.clip((gaussian_filter(z, 7 * SCALE) - z) / 5, -0.3, 1)
    light = 0.32 * (1 - 0.6 * hollow) + 0.66 * np.minimum(facing, 1.8) * lit
    # Darker with depth.
    deep = 34 * part
    light *= 0.30 + 0.70 * (1 - smooth(0.04 * deep, deep, -gaussian_filter(z, 2)))
    color = g.color * light[..., None]

    seen = look(z, SCALE, g.x0, g.y0, width, height, FINE, UP)
    there = seen[..., 0] >= 0
    rows = np.clip(seen[..., 0], 0, z.shape[0] - 1).astype(int)
    columns = np.clip(seen[..., 1], 0, z.shape[1] - 1).astype(int)

    def shrink(values):
        return values.reshape(height, FINE, width, FINE, -1).mean((1, 3)).squeeze()

    picture = shrink(color[rows, columns])
    # Pixels as the game's artists left them: crisp, with grain.
    soft = np.stack([gaussian_filter(picture[..., c], 1.0) for c in range(3)], -1)
    picture += 0.75 * (picture - soft)
    rng = np.random.default_rng(1)
    grain = rng.standard_normal((height, width))
    picture *= 1 + 0.12 * grain[..., None]
    picture += rng.standard_normal((height, width, 3)) * 2.6
    index = nearest(np.clip(picture, 4, 255), palette)
    v, u = np.mgrid[0:height, 0:width]
    edge = np.clip(np.minimum(np.minimum(u, width - 1 - u), 2 * np.minimum(v, height - 1 - v)) / 50, 0, 1)
    # The earth thins out grain by grain.
    index[shrink(np.clip(g.cover, 0, 1)[rows, columns] * there) * edge < 0.04 + 0.92 * rng.random((height, width))] = 0
    shade = shrink(g.shade[rows, columns] * there + 128.0 * ~there)
    shade = 128 + (shade - 128) * edge + 5 * grain
    shade = np.where(np.abs(shade - 128) < 7, 128, np.clip(shade, 12, 128)).round().astype(np.uint8)
    warm = shrink(g.heat[rows, columns] * there)
    warm = np.where(warm > 0.12, np.clip(warm * 330, 0, 255), 0).astype(np.uint8)
    return index, shade, warm


def main():
    palette = read_palette(Dat(sys.argv[1]).read("color.pal")).astype(float)
    with open(sys.argv[2], "wb") as stream:
        stream.write(b"CRT1" + struct.pack("<I", len(CRATERS)))
        for number, (seed, part) in enumerate(CRATERS):
            index, shade, warm = draw(seed, part, palette)
            height, width = index.shape
            packed = zlib.compress(np.stack([index, shade, warm]).tobytes(), 9)
            stream.write(struct.pack("<3HI", width, height, round(SIZE / 2 * part), len(packed)) + packed)
            print(f"{width}x{height}, {len(packed)} bytes")
            if len(sys.argv) > 3:
                picture = np.dstack([palette[index].astype(np.uint8), np.where(index > 0, 255, 0).astype(np.uint8)])
                Image.fromarray(picture).save(f"{sys.argv[3]}{number}.png")


if __name__ == "__main__":
    main()
