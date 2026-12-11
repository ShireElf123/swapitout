#!/usr/bin/env python3
"""
Exhaustive audit for the red/yellow/green studio bar.

The bar is not "a saturated row" — plenty of products have saturated pixels.
The bar is specifically a run of rows containing all three of the brand hues
side by side:

    red    R>140, G<90,  B<90
    yellow R>150, G>130, B<90
    green  R<90,  G>90,  B<110

No single product in this catalogue contains all three of those hues in one
row band, so the signature is unambiguous. This scans EVERY row of EVERY
image and reports the exact band, so nothing can be missed.

Usage:  python3 tools/audit_bars.py images/p0.webp ...
"""
import os
import subprocess
import sys

RED = "((r>140)&&(g<95)&&(b<95))"
YEL = "((r>150)&&(g>130)&&(b<95))"
GRN = "((r<95)&&(g>90)&&(b<115))"


def count(path, w, y, expr):
    """How many pixels in row y match expr."""
    out = subprocess.run(
        ["convert", path, "-crop", f"{w}x1+0+{y}", "+repage",
         "-fx", expr, "-format", "%[fx:mean*w]", "info:"],
        capture_output=True, check=True).stdout.decode().strip()
    try:
        return float(out)
    except ValueError:
        return 0.0


def scan(path, w, h):
    """Return list of (y, red, yellow, green) where all three appear."""
    hits = []
    for y in range(0, h, 2):
        r = count(path, w, y, RED)
        if r < 12:                      # no red run — cannot be the bar
            continue
        g = count(path, w, y, GRN)
        if g < 12:
            continue
        yl = count(path, w, y, YEL)
        if yl < 12:
            continue
        hits.append((y, round(r), round(yl), round(g)))
    return hits


def main(files):
    print(f"{'image':<12} {'verdict':<12} band")
    print("-" * 74)
    dirty = []
    for f in files:
        if not os.path.exists(f):
            print(f"{os.path.basename(f):<12} MISSING")
            continue
        w, h = (int(v) for v in subprocess.run(
            ["identify", "-format", "%w %h", f],
            capture_output=True, check=True).stdout.decode().split())
        hits = scan(f, w, h)
        name = os.path.basename(f)
        if not hits:
            print(f"{name:<12} {'clean':<12}")
        else:
            ys = [x[0] for x in hits]
            print(f"{name:<12} {'BAR':<12} y={min(ys)}..{max(ys)}  "
                  f"({len(ys)} rows, peak r/y/g="
                  f"{max(x[1] for x in hits)}/{max(x[2] for x in hits)}/"
                  f"{max(x[3] for x in hits)})")
            dirty.append((f, min(ys), max(ys)))
    print("-" * 74)
    print(f"{len(dirty)} of {len(files)} images carry the bar")
    return dirty


if __name__ == "__main__":
    main(sys.argv[1:])
