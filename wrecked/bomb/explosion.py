"""Packs the bomb's explosion for the game: the mushroom cloud, its light, the
small fires on the ground and the sound. Needs ffmpeg.

Usage: explosion.py <settings.py> <explosion.dat>

The settings are a Python file with these names; places are in pixels from
ground zero, times in seconds from the flash, pictures are arrays of
premultiplied red, green, blue and coverage from 0 to 1:
  frames, fps, width, height, left, top   the cloud's pictures and their corner
  cloud(n)                                picture n
  light                                   per picture: strength, east, south
  color, white, warm                      of the fire's light, the flash and
                                          the light of the wave
  time, reach, wind                       until nothing is left in the air; how
                                          far half of the light gets; how big
                                          the wind is, 1 for a small town
  fire_kinds, fire_frames, fire_width, fire_height, fire_foot
                                          the small fires, burning in a loop,
                                          and the row they stand on
  fire(kind, n)                           picture n of a fire
  fires                                   each: east, south, size, strength,
                                          kind, first picture, mirrored
  pace, ground, burn, shake               curves of (time, value) in slow
                                          motion: speed of the world, light of
                                          the ground, height of the fires, shake
  whiteness, soft, pieces                 the same without slow motion: the
                                          flash, the flash when it is turned
                                          off, how much of the flying pieces
                                          shows in front of the cloud
  sound, sound_rate                       stereo, 16 bits
"""

import itertools
import os
import runpy
import struct
import subprocess
import sys
import tempfile
import zlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np

VERSION = 2
# Red, green and blue to the light and the two colors of a video.
TO_VIDEO = np.array([[0.299, 0.587, 0.114], [-0.168736, -0.331264, 0.5], [0.5, -0.418688, -0.081312]], np.float32)
# How coarse the videos are; 1 is the finest.
CLOUD_QUALITY, FIRE_QUALITY = 1, 2


def begin(path):
    global settings
    settings = runpy.run_path(path)


def round_up(value, step):
    return (value + step - 1) // step * step


def planes(picture, width, height):
    """Light, blue, red and coverage as four grey pictures, one below the other."""
    picture = np.pad(picture, ((0, height - picture.shape[0]), (0, width - picture.shape[1]), (0, 0)))
    parts = picture[..., :3] @ TO_VIDEO.T
    parts[..., 1:] += 128 / 255
    grey = np.concatenate([parts[..., 0], parts[..., 1], parts[..., 2], picture[..., 3]])
    return np.clip(grey * 255 + 0.5, 0, 255).astype(np.uint8)


def cloud_picture(n):
    return planes(settings["cloud"](n), round_up(settings["width"], 16), round_up(settings["height"], 8))


def fire_picture(n):
    row = np.concatenate([settings["fire"](kind, n) for kind in range(settings["fire_kinds"])], 1)
    return planes(row, round_up(row.shape[1], 16), round_up(settings["fire_height"], 4))


def encode(pictures, quality):
    """The grey pictures as an MPEG-1 video."""
    first = next(pictures)
    height, width = first.shape
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "video.m1v")
        ffmpeg = subprocess.Popen(
            ["ffmpeg", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{width}x{height}", "-r", "60", "-i", "-",
             "-vf", "scale=in_range=full:out_range=full,format=yuv420p", "-color_range", "pc", "-c:v", "mpeg1video", "-q:v", str(quality), "-qmin", "1",
             "-g", "15", "-bf", "0", "-mbd", "rd", "-trellis", "2", "-cmp", "satd", "-subcmp", "satd", "-f", "mpeg1video", path],
            stdin=subprocess.PIPE)
        for picture in itertools.chain([first], pictures):
            ffmpeg.stdin.write(picture.tobytes())
        ffmpeg.stdin.close()
        if ffmpeg.wait() != 0:
            sys.exit("ffmpeg failed")
        with open(path, "rb") as stream:
            # The decoder takes a picture for whole once it sees the start of another.
            return stream.read() + b"\0\0\1\0" + bytes(12)


def fire_box(kind):
    """The part of a fire's picture with anything in it: left, top, width, height."""
    width, height = settings["fire_width"], settings["fire_height"]
    seen = np.zeros((height, width), bool)
    for n in range(settings["fire_frames"]):
        seen |= (settings["fire"](kind, n) > 1 / 255).any(axis=-1)
    rows, columns = np.nonzero(seen.any(axis=1))[0], np.nonzero(seen.any(axis=0))[0]
    left, top = max(0, columns[0] - 1), max(0, rows[0] - 1)
    return left, top, min(width, columns[-1] + 2) - left, min(height, rows[-1] + 2) - top


def main():
    source, output = sys.argv[1:3]
    begin(source)
    s = settings
    light = np.asarray(s["light"], np.float32)
    if light.shape != (s["frames"], 3):
        sys.exit("light needs strength, east and south for every picture")
    with ProcessPoolExecutor(initializer=begin, initargs=(source,)) as pool:
        cloud = encode(pool.map(cloud_picture, range(s["frames"]), chunksize=4), CLOUD_QUALITY)
        fire = encode(pool.map(fire_picture, range(s["fire_frames"]), chunksize=4), FIRE_QUALITY)
        boxes = list(pool.map(fire_box, range(s["fire_kinds"])))

    head = struct.pack("<if4i", s["frames"], s["fps"], s["width"], s["height"], s["left"], s["top"])
    head += struct.pack("<9f", *s["color"], *s["white"], *s["warm"])
    head += struct.pack("<6i", s["fire_kinds"], s["fire_frames"], s["fire_width"], s["fire_height"], s["fire_foot"], len(s["fires"]))
    head += struct.pack("<3f", s["time"], s["reach"], s["wind"])
    head += struct.pack("<4I", len(cloud), len(fire), len(s["sound"]), s["sound_rate"])
    for name in ("pace", "ground", "burn", "shake", "whiteness", "soft", "pieces"):
        head += struct.pack("<i", len(s[name])) + b"".join(struct.pack("<2f", *key) for key in s[name])
    for box in boxes:
        head += struct.pack("<4i", *box)
    head += light.tobytes()
    for east, south, size, strength, kind, phase, mirrored in s["fires"]:
        head += struct.pack("<4fI", east, south, size, strength, kind | phase << 8 | int(mirrored) << 24)

    body = head + cloud + fire + s["sound"]
    with open(output, "wb") as stream:
        stream.write(b"BOOM" + struct.pack("<iI", VERSION, zlib.crc32(body)) + body)
    print(f"{output}: {len(body) + 12} bytes; cloud {len(cloud)}, fires {len(fire)}, sound {len(s['sound'])}")


if __name__ == "__main__":
    main()
