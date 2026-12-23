"""Shrinks the renders of the nuclear bomb to game size, puts them into the
game's palette and writes them as FRM art.

Usage: pack.py <render folder> <game folder> <output folder>
"""

import os
import struct
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import dat2
import frm

SCALE = 8
# The colors from here on move by themselves on the screen.
FIRST_MOVING = 229


def shrink(path):
    """Box filter by SCALE with premultiplied alpha: (rgb from 0 to 255, alpha)."""
    image = np.asarray(Image.open(path).convert("RGBA"), dtype=np.float64) / 255.0
    height, width = image.shape[0] // SCALE, image.shape[1] // SCALE
    blocks = image[:height * SCALE, :width * SCALE].reshape(height, SCALE, width, SCALE, 4)
    alpha = blocks[..., 3].mean(axis=(1, 3))
    color = (blocks[..., :3] * blocks[..., 3:]).mean(axis=(1, 3)) / np.maximum(alpha, 1e-6)[..., None]
    return color * 255.0, alpha


def to_palette(color, solid, colors):
    """The nearest palette color of each pixel, passing part of the error on to its neighbours."""
    color = color.copy()
    pixels = np.zeros(solid.shape, dtype=np.uint8)
    height, width = solid.shape
    for y in range(height):
        for x in range(width):
            if not solid[y, x]:
                continue
            wanted = np.clip(color[y, x], 0, 255)
            index = 1 + int(np.argmin((((colors[1:FIRST_MOVING] - wanted) * (0.55, 0.77, 0.33)) ** 2).sum(axis=1)))
            pixels[y, x] = index
            error = (wanted - colors[index]) * 0.6
            for dx, dy, share in ((1, 0, 7), (-1, 1, 3), (0, 1, 5), (1, 1, 1)):
                if 0 <= x + dx < width and y + dy < height:
                    color[y + dy, x + dx] += error * share / 16
    return pixels


def crop(pixels):
    rows = np.nonzero(pixels.any(axis=1))[0]
    columns = np.nonzero(pixels.any(axis=0))[0]
    return pixels[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1]


def write_frm(path, pixels, down):
    """One frame, the same in all six directions, `down` pixels lower than its tile."""
    height, width = pixels.shape
    frame = struct.pack(">HHIhh", width, height, width * height, 0, 0) + pixels.tobytes()
    header = struct.pack(">IHHH", 4, 10, 0, 1) + struct.pack(">6h", *([0] * 6)) + struct.pack(">6h", *([down] * 6)) + struct.pack(">6I", *([0] * 6))
    with open(path, "wb") as stream:
        stream.write(header + struct.pack(">I", len(frame)) + frame)


def main():
    renders, game, output = sys.argv[1:4]
    colors = frm.palette(dat2.Dat(os.path.join(game, "master.dat")).read("color.pal")).astype(np.float64)
    for picture, name, down in (("inventory_idle", "bomb_inventory", 0), ("inventory_ticking", "bomb_inventory_armed", 0), ("ground_idle", "bomb", 9), ("ground_ticking", "bomb_armed", 9)):
        color, alpha = shrink(os.path.join(renders, picture + ".png"))
        pixels = crop(to_palette(color, alpha > 0.5, colors))
        write_frm(os.path.join(output, name + ".frm"), pixels, down)
        print(name, pixels.shape[1], "x", pixels.shape[0])


if __name__ == "__main__":
    main()
