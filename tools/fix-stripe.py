#!/usr/bin/env python3
"""
Repair the synthetic colour stripe that an earlier automated pass painted
across the bottom edge of four product plates.

What it is: a red / yellow / green horizontal rule about 4-6px tall,
sitting on the lower bezel of p0, p10 and p15 and across a row of logos in
p6. It is not part of any product photograph - it is an artefact, and on a
laptop it reads as a "broken" machine.

How it is repaired: for every column in the band, replace the affected
rows by interpolating between the last clean row above the band and the
first clean row below it. That continues the bezel's own gradient through
the damaged rows, so no blur, no clone brush, no invented detail. Where
the rows above and below are themselves detailed the interpolation is
linear per column, which is correct for a thin horizontal band.

The band is located by measuring, not by a hardcoded y: scan for rows with
unusually high saturation on an otherwise grey/neutral object, and take the
contiguous run.

Run standalone:  python3 tools/fix-stripe.py
"""
from PIL import Image
import numpy as np
import os, sys

DIR = os.path.join(os.path.dirname(__file__), '..', 'images')

# (file, search_from, search_to, context) - the windows were found by the
# saturation scan below; context keeps it from eating the product itself.
TARGETS = [
    ('p0.webp',  760, 860, None),        # Lenovo ThinkPad - palm-rest edge
    ('p10.webp', 760, 860, None),        # HP EliteBook    - palm-rest edge
    ('p15.webp', 660, 760, None),        # Samsung TV      - bottom bezel
    # p6 is a monitor showing an app shelf. The stripe runs across the
    # bottom row of app tiles, which are themselves saturated, so the
    # hysteresis cannot find a neutral row to anchor on. Its band is
    # declared, and the repair takes its endpoints from the dark bezel
    # beneath the tile row (a clean, uniform surface).
    # ('p6.webp', ...) removed: its colour band is a real app-tile row in
    # the photograph, not an artefact, so it must not be repainted.
]

SAT_THRESHOLD = 60      # max-min channel spread that counts as "coloured"
ROW_COVERAGE  = 0.55    # fraction of sampled columns that must be coloured
CLEAN_MAXSAT  = 12      # a row is a trustworthy endpoint only below this


def find_band(im, y0, y1):
    a = np.asarray(im).astype(np.int16)
    h, w, _ = a.shape
    y0 = max(0, y0); y1 = min(h, y1)
    rows = []
    for y in range(y0, y1):
        row = a[y, ::4, :]
        sat = row.max(axis=1) - row.min(axis=1)
        # only count pixels that are also reasonably bright, so a genuinely
        # dark object with a tint does not register
        lit = row.max(axis=1) > 60
        frac = float(((sat > SAT_THRESHOLD) & lit).mean())
        rows.append((y, frac))
    band = [y for y, f in rows if f >= ROW_COVERAGE]
    if not band:
        return None
    return min(band), max(band)


def row_maxsat(a, y):
    row = a[y, ::4, :]
    return int((row.max(axis=1) - row.min(axis=1)).max())


def walk_out(a, y, step, limit):
    """Step away from the band until a genuinely neutral row is found.

    The first pass of this repair used `pad = 3` from the detected band and
    still left a faint tint, because the rows three pixels away are the
    anti-aliased shoulder of the same stripe: the band measured 811-812 but
    the damage ran 808-816. Endpoints have to be rows that are actually
    neutral, not merely rows outside the strongest part of it.
    """
    while 0 <= y < a.shape[0] and limit > 0:
        if row_maxsat(a, y) <= CLEAN_MAXSAT:
            return y, True
        y += step
        limit -= 1
    return y, False


def repair(path, y0, y1, forced=None):
    im = Image.open(path).convert('RGB')
    found = forced if forced else find_band(im, y0, y1)
    if not found:
        print(f'  {os.path.basename(path)}: no band in {y0}-{y1}, skipped')
        return False
    top, bot = found
    a = np.asarray(im).astype(np.float64)
    A, okA = walk_out(a, top, -1, 24)     # last neutral row above
    B, okB = walk_out(a, bot, +1, 24)     # first neutral row below
    if not (okA and okB):
        print(f'  {os.path.basename(path)}: no clean endpoint near {top}-{bot}, skipped')
        return False

    n = B - A
    for y in range(A + 1, B):
        t = (y - A) / n
        a[y] = a[A] * (1 - t) + a[B] * t
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    out.save(path, 'WEBP', quality=92, method=6)
    left = max(row_maxsat(a.astype(np.int16), y) for y in range(A + 1, B)) if B > A + 1 else 0
    print(f'  {os.path.basename(path)}: band {top}-{bot}, rebuilt rows {A+1}-{B-1}'
          f' from {A}/{B}, residual maxsat {left}')
    return True


if __name__ == '__main__':
    print('fix-stripe: rebuilding the synthetic colour band')
    changed = 0
    for name, y0, y1, forced in TARGETS:
        p = os.path.join(DIR, name)
        if not os.path.exists(p):
            print(f'  {name}: missing, skipped'); continue
        if repair(p, y0, y1, forced):
            changed += 1
    print(f'fix-stripe: {changed} plate(s) repaired')
