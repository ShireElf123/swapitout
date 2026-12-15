#!/usr/bin/env python3
"""
audit-tears.py - catch a repair that damaged the product instead of the bar.

WHY THIS EXISTS
---------------
Removing the brand rule went wrong in the most visible possible way: on p5 the
repair blanked the rule's rows to white, which punched a bright white gash
across the bottom bezel of the phone. It shipped, and the only thing that caught
it was the shop owner looking at the page.

Every existing gate passed it. `audit-plates.js` checks fill, border whiteness
and field evenness; a white gash inside a dark phone improves all three. Nothing
in the suite asked "did this edit leave a hole in the product".

WHAT IT LOOKS FOR
-----------------
A horizontal run of near-white pixels that is ENCLOSED by the device - product
body to the left, to the right, and immediately above - AND that crosses
essentially the whole enclosed span. That last condition is what separates
damage from product.

The bad plate's gash covered 88% of the phone's width at those rows: the white
ran clean across the bezel, leaving only the rounded outer edges dark. Bright
product features sit inside the device instead of spanning it - the television's
app tiles fill 40-49% of its width, the ear cups' highlights 28-45%. Requiring a
near-total crossing rejects every legitimate feature while still catching the
real wound.

Validated against the real defect: the p5 plate that shipped scores 3 torn rows
339px wide. The repaired plate scores 0.

Tolerates a couple of rows so that a stray highlight on one scan line is not
reported. A real tear is a band, not a line.

Usage:  python3 tools/audit-tears.py [path ...]
"""
import os
import sys

import numpy as np
from PIL import Image

WHITE = 240        # a pixel this bright, inside a dark body, is suspicious
DARK = 120         # product body
MIN_RUN = 0.75     # share of the enclosed width that must be white
MAX_TOLERATED = 2  # isolated highlight rows are fine; a gash is a band


def tear_score(path):
    a = np.asarray(Image.open(path).convert("RGB")).astype(float)
    g = a.mean(axis=2)
    h, w = g.shape
    rows = 0
    widest = 0
    for y in range(4, h - 4):
        white = g[y] > WHITE
        if white.sum() < 20:
            continue
        dark = g[y] < DARK
        xs = np.flatnonzero(dark)
        if xs.size < 20:
            continue
        first, last = int(xs.min()), int(xs.max())
        if last - first < w * 0.15:
            continue
        inside = white[first:last]
        if inside.sum() < (last - first) * MIN_RUN:
            continue
        # Product must be present immediately above AND below, so this white
        # is a hole in the device rather than the open space beneath a TV
        # frame or stand. A real gash through a bezel keeps the dark body on
        # both sides of the suspicious row.
        if (g[y - 3, first:last] < DARK).mean() <= 0.5:
            continue
        if (g[y + 3, first:last] < DARK).mean() <= 0.5:
            continue

        rows += 1
        widest = max(widest, int(inside.sum()))
    return rows, widest


def main():
    files = sys.argv[1:] or sorted(
        os.path.join("images", f"p{n}.webp") for n in range(18))
    bad = 0
    for f in files:
        rows, widest = tear_score(f)
        if rows > MAX_TOLERATED:
            bad += 1
            print(f"  {os.path.basename(f):10} TEAR {rows} row(s), widest {widest}px")
    if bad:
        print(f"\naudit-tears: {bad} of {len(files)} plate(s) have a hole in the product")
        return 1
    print(f"audit-tears: no plate has a hole in the product ({len(files)} checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
