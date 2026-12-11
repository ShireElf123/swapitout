#!/usr/bin/env python3
"""
Locate the tricolour bar precisely enough to repair it automatically.

Getting this right took three attempts, worth recording:

  1. "a saturated row"          -> missed dark/thin bars entirely
  2. "row contains R, Y and G"  -> false positives: TVs and tablets show
                                   photographs that legitimately contain red
                                   flowers, yellow sand, green grass
  3. "three CONTIGUOUS runs of
      R then Y then G, each at
      least 20px wide, in that
      order"                     -> correct

The real bar on the ThinkPad is literally R(193..406) Y(408..620) G(620..835):
three wide adjoining blocks. No product photo produces that by accident,
because a photo's coloured regions are not three evenly-spaced horizontal
blocks side by side.

Usage:  python3 tools/find_bars.py images/p0.webp ...
        python3 tools/find_bars.py --json images/   (machine readable)
"""
import json
import os
import re
import subprocess
import sys

LINE = re.compile(r"(\d+),(\d+):\s*\((\d+),(\d+),(\d+)")
MIN_RUN = 20          # each colour block must be at least this wide
ORDERED = True        # the blocks must appear left to right as R, Y, G


def load(path):
    out = subprocess.run(
        ["convert", path, "-alpha", "off", "-depth", "8", "txt:-"],
        capture_output=True, check=True).stdout.decode("ascii", "replace")
    rows = {}
    for line in out.splitlines()[1:]:
        m = LINE.match(line)
        if not m:
            continue
        x, y, r, g, b = (int(v) for v in m.groups())
        rows.setdefault(y, []).append((r, g, b))
    return rows


def hue(r, g, b):
    if r > 95 and r - g > 45 and r - b > 45:
        return "R"
    if r > 140 and g > 110 and b < 120 and r - b > 60:
        return "Y"
    if g > 85 and g - r > 25 and b < 150:
        return "G"
    return None


def runs(px, min_run=MIN_RUN):
    """Contiguous runs of each hue family, at least min_run wide."""
    fam = {"R": [], "Y": [], "G": []}
    cur, start = None, 0
    for x, (r, g, b) in enumerate(px):
        c = hue(r, g, b)
        if c != cur:
            if cur and x - start >= min_run:
                fam[cur].append((start, x))
            cur, start = c, x
    if cur and len(px) - start >= min_run:
        fam[cur].append((start, len(px)))
    return fam


def is_bar_row(px):
    f = runs(px)
    if not (f["R"] and f["Y"] and f["G"]):
        return False
    if not ORDERED:
        return True
    # a red block, then a yellow one to its right, then a green one to the right
    for r0, r1 in f["R"]:
        for y0, y1 in f["Y"]:
            if y0 < r1 - 6:
                continue
            for g0, g1 in f["G"]:
                if g0 >= y1 - 6:
                    return True
    return False


def scan(path):
    rows = load(path)
    hits = [y for y in sorted(rows) if is_bar_row(rows[y])]
    return hits


def bands(hits, gap=8):
    if not hits:
        return []
    out, start, prev = [], hits[0], hits[0]
    for y in hits[1:]:
        if y - prev > gap:
            out.append((start, prev))
            start = y
        prev = y
    out.append((start, prev))
    return out


if __name__ == "__main__":
    as_json = "--json" in sys.argv
    files = [a for a in sys.argv[1:] if not a.startswith("-")]
    result = {}
    for f in files:
        if not os.path.exists(f):
            continue
        result[os.path.basename(f)] = bands(scan(f))

    if as_json:
        print(json.dumps(result, indent=2))
    else:
        print(f"{'image':<14} verdict")
        print("-" * 58)
        n = 0
        for name in sorted(result):
            bs = result[name]
            if not bs:
                print(f"{name:<14} clean")
            else:
                print(f"{name:<14} BAR  " + ", ".join(f"y={a}..{b}" for a, b in bs))
                n += len(bs)
        print("-" * 58)
        print(f"{n} bar(s) found across {len(result)} images")
