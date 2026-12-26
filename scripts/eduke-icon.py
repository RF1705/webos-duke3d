#!/usr/bin/env python3
"""Draw the EDuke32 webOS icon: an original, worn radiation warning sign.

Everything is computed here from the generic trefoil symbol; no game artwork
and no third-party image is used. Usage: eduke-icon.py OUTPUT.png [SIZE]
"""
import math
import struct
import sys
import zlib

SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 128
SAMPLES = 4


def hashed(x, y, seed):
    n = (x * 374761393 + y * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535


def noise(x, y, seed):
    xi, yi = math.floor(x), math.floor(y)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    top = hashed(xi, yi, seed) * (1 - fx) + hashed(xi + 1, yi, seed) * fx
    low = hashed(xi, yi + 1, seed) * (1 - fx) + hashed(xi + 1, yi + 1, seed) * fx
    return top * (1 - fy) + low * fy


def fractal(x, y, seed):
    return (noise(x, y, seed) * 4 + noise(x * 2, y * 2, seed + 1) * 2 + noise(x * 4, y * 4, seed + 2)) / 7


def sign_depth(x, y):
    """Distance into the painted sign (positive inside), unit disc coordinates."""
    r = math.hypot(x, y)
    hub = 0.135 - r
    ring = min(r - 0.80, 0.93 - r)
    # Three blades pointing down-left, down-right and up, each 60 degrees wide.
    turn = (math.atan2(x, -y) + math.pi / 3) % (2 * math.pi / 3) - math.pi / 3
    blade = min(r - 0.215, 0.70 - r, r * math.sin(math.pi / 6 - abs(turn)))
    return max(hub, ring, blade)


def shade(x, y):
    r = math.hypot(x, y)
    glow = max(0.0, 1 - r / 1.35)
    grain = fractal(x * 14 + 40, y * 14 + 40, 5) - 0.5
    base = (10 + 34 * glow + 10 * grain, 13 + 48 * glow + 10 * grain, 9 + 14 * glow + 8 * grain)

    depth = sign_depth(x, y)
    if depth <= 0:
        # Soft shadow to the lower right lifts the sign off the plate.
        if sign_depth(x - 0.03, y - 0.04) > 0:
            return tuple(c * 0.35 for c in base)
        return base

    scratch = abs(math.sin((x * 0.8 + y * 0.6) * 9 + 3 * noise(x * 3 + 9, y * 3 + 9, 21)))
    wear = fractal(x * 6 + 20, y * 6 + 20, 11)
    worn = wear > 0.67 or (scratch < 0.035 and noise(x * 5 + 7, y * 5 + 7, 31) > 0.6)
    light = 1.0 - 0.20 * (y + x) + 0.25 * (fractal(x * 18 + 60, y * 18 + 60, 41) - 0.5)
    if depth < 0.022:
        light *= 1.18 if sign_depth(x - 0.02, y - 0.02) <= 0 else 0.62
    colour = (92, 90, 80) if worn else (246, 176 - 38 * y, 18)
    return tuple(c * light for c in colour)


def main():
    raw = bytearray()
    span = SIZE * SAMPLES
    for py in range(SIZE):
        raw.append(0)
        for px in range(SIZE):
            total = [0.0, 0.0, 0.0]
            for sy in range(SAMPLES):
                for sx in range(SAMPLES):
                    x = ((px * SAMPLES + sx + 0.5) / span * 2 - 1) * 1.02
                    y = ((py * SAMPLES + sy + 0.5) / span * 2 - 1) * 1.02
                    for i, c in enumerate(shade(x, y)):
                        total[i] += min(255.0, max(0.0, c))
            raw.extend(int(c / SAMPLES ** 2 + 0.5) for c in total)

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    with open(sys.argv[1], "wb") as out:
        out.write(b"\x89PNG\r\n\x1a\n"
                  + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
                  + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


if __name__ == "__main__":
    main()
