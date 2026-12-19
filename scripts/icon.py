"""Generate a neutral original placeholder icon; no game artwork."""
import struct
import zlib
import sys

size = 128
pixels = bytearray()
for y in range(size):
    pixels.append(0)
    for x in range(size):
        bg = (26, 34, 30)
        stripe = 23 < x < 104 and (32 < y < 44 or 58 < y < 70 or 84 < y < 96)
        pixels.extend((111, 190, 130) if stripe else bg)

def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

with open(sys.argv[1], "wb") as file:
    file.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b""))
