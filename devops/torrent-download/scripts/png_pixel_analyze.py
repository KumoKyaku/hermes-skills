#!/usr/bin/env python
"""Analyze screenshot pixels WITHOUT PIL/numpy (both broken in hermes venv).

Usage:
  python png_pixel_analyze.py <image.png> [x0 y0 x1 y1]

Finds saturated (colored) pixel clusters in the given region and prints their
x/y distribution — e.g. locating GUI toolbar buttons in a screenshot so you can
click them with pyautogui. Pure stdlib (struct + zlib + manual PNG unfilter
for filters 0-4, 8-bit RGB/RGBA).

Example (FDM window at L=443 T=173):
  python png_pixel_analyze.py fdm_toolbar.png 440 200 900 300
  -> x clusters reveal button columns; y rows reveal the toolbar row.

Caveat: cross-check clusters against the actual window layout (title bar /
menu bar / toolbar / list headers differ by app) before clicking — menu text
looks like "buttons" too. After any GUI click, re-screenshot and verify.
"""
import struct
import sys
import zlib
from collections import Counter


def decode_png(path):
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos = 8
    idat = b""
    w = h = colortype = None
    while pos < len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        chunk = data[pos + 8 : pos + 8 + length]
        if ctype == b"IHDR":
            w, h, _, colortype = struct.unpack(">IIBB", chunk[:10])
        elif ctype == b"IDAT":
            idat += chunk
        pos += 12 + length
    raw = zlib.decompress(idat)
    channels = {2: 3, 6: 4}[colortype]
    stride = w * channels
    out = bytearray(h * stride)
    prev = bytearray(stride)
    p = 0
    for y in range(h):
        f = raw[p]
        p += 1
        line = bytearray(raw[p : p + stride])
        p += stride
        if f == 1:  # Sub
            for i in range(channels, stride):
                line[i] = (line[i] + line[i - channels]) & 0xFF
        elif f == 2:  # Up
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif f == 3:  # Average
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif f == 4:  # Paeth
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                b_ = prev[i]
                c = prev[i - channels] if i >= channels else 0
                pa, pb, pc = abs(b_ - c), abs(a - c), abs(a + b_ - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b_ if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        out[y * stride : (y + 1) * stride] = line
        prev = line
    return w, h, channels, out


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    path = sys.argv[1]
    x0, y0, x1, y1 = 0, 0, None, None
    if len(sys.argv) >= 6:
        x0, y0, x1, y1 = map(int, sys.argv[2:6])
    w, h, ch, buf = decode_png(path)
    x1 = x1 or w
    y1 = y1 or h
    print(f"decoded {w}x{h} ch={ch}  region x[{x0}:{x1}] y[{y0}:{y1}]")

    buckets = Counter()
    rows = Counter()
    for y in range(y0, y1):
        row = y * w * ch
        for x in range(x0, x1):
            i = row + x * ch
            r, g, b = buf[i], buf[i + 1], buf[i + 2]
            if max(r, g, b) - min(r, g, b) > 40:  # saturated pixel
                buckets[x // 8] += 1
                rows[y] += 1

    print("== x clusters (candidate button columns) ==")
    for x8, c in sorted(buckets.items()):
        if c > 30:
            print(f"  x~{x8 * 8}: {c}px")
    print("== y rows (candidate toolbar/menu rows) ==")
    for y, c in sorted(rows.items()):
        if c > 30:
            print(f"  y={y}: {c}px")


if __name__ == "__main__":
    main()
