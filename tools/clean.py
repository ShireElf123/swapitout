#!/usr/bin/env python3
"""
Remove the artificial red/yellow/green colour bar baked into some of the
product photos, then normalise the white studio background.

Why this exists
---------------
Several source photos ship with a decorative tricolour bar sitting just under
the product. It is not part of the product: in a card grid it reads as a
cropped or glitched edge, and it is exactly the kind of thing that makes a
catalogue look untrustworthy.

Detection
---------
The bar is a run of rows that reaches BOTH image edges with high saturation.
Product pixels never do that (products sit inset on a white studio sweep), so
"left edge vivid AND right edge vivid" is a precise signal.

Repair
------
Every row from the bar's top edge down is rebuilt from the closest clean row
above, which restores the white sweep and its soft contact shadow. A tiny
blur hides the seam. The result stays 1024x1024 — the images are never
downscaled.

Usage:  python3 tools/clean.py images/p4.webp images/p14.webp ...
"""
import os
import subprocess
import sys


def run(args):
    return subprocess.run(args, capture_output=True, check=True).stdout.decode().strip()


def edge_sat(path, y, w):
    """Saturation of a thin strip at the left and right image edges."""
    l = run(["convert", path, "-crop", f"6x1+0+{y}", "+repage",
             "-colorspace", "HSL", "-channel", "G", "-separate", "+channel",
             "-format", "%[fx:mean]", "info:"])
    r = run(["convert", path, "-crop", f"6x1+{w - 6}+{y}", "+repage",
             "-colorspace", "HSL", "-channel", "G", "-separate", "+channel",
             "-format", "%[fx:mean]", "info:"])
    return float(l), float(r)


def band_sat(path, y, w):
    """Saturation across the middle half of a row (skips edge furniture)."""
    v = run(["convert", path, "-crop", f"{w // 2}x1+{w // 4}+{y}", "+repage",
             "-colorspace", "HSL", "-channel", "G", "-separate", "+channel",
             "-format", "%[fx:mean]", "info:"])
    return float(v)


def find_bars(path, w, h):
    """Every run of rows that is a vivid band of colour.

    Two shapes occur in this catalogue:
      * a tricolour bar that runs the full image width, and
      * a sticker band laid across the front of a device, inset on the sweep.
    Both are long horizontal runs of very saturated pixels, so a run of vivid
    rows is the signal. Products themselves are dark, white or metallic — they
    do not produce a saturated band spanning the middle half of the frame.
    """
    vivid_rows = []
    for y in range(int(h * 0.20), h, 2):
        l, r = edge_sat(path, y, w)
        mid = band_sat(path, y, w)
        full_width = l > 0.45 and r > 0.45
        inset_band = mid > 0.55 and (l > 0.20 or r > 0.20)
        if full_width or inset_band:
            vivid_rows.append(y)
    if not vivid_rows:
        return []

    runs, start, prev = [], vivid_rows[0], vivid_rows[0]
    for y in vivid_rows[1:]:
        if y - prev > 8:                 # gap — close the run
            runs.append((start, prev))
            start = y
        prev = y
    runs.append((start, prev))

    def vivid(y):
        l, r = edge_sat(path, y, w)
        return (l > 0.30 and r > 0.30) or band_sat(path, y, w) > 0.40

    # widen each run to catch the anti-aliased top and bottom edges
    out = []
    for a, b in runs:
        while a > 0 and vivid(a - 2):
            a -= 2
        while b < h - 1 and vivid(b + 2):
            b += 2
        # a coloured sticker bleeds a few soft rows below its crisp edge
        b = min(h, b + 12)
        out.append((a, b))
    return out


def clean(src, dst=None):
    dst = dst or src
    w, h = (int(v) for v in run(["identify", "-format", "%w %h", src]).split())
    bars = find_bars(src, w, h)
    if not bars:
        print(f"  {os.path.basename(src)}: clean, no bar found")
        return False

    print(f"  {os.path.basename(src)}: {len(bars)} bar(s) at "
          + ", ".join(f"y={a}..{b}" for a, b in bars))

    cur = src
    for n, (a, b) in enumerate(bars):
        # A row just above the band tells us which columns hold product pixels
        # (dark/mid-grey) as opposed to clean white. We only repaint the white
        # columns, so silhouette and shadow are preserved exactly.
        probe = max(0, a - 4)
        mask = f"/tmp/_m{n}.png"
        run(["convert", cur, "-crop", f"{w}x1+0+{probe}", "+repage",
             "-colorspace", "Gray", "-threshold", "88%", mask])
        # white (255) = background, black = product

        keep = max(1, a - 6)
        stage = f"/tmp/_s{n}.png"
        fill = f"/tmp/_f{n}.png"
        band = f"/tmp/_b{n}.png"
        out = f"/tmp/_o{n}.png"

        run(["convert", cur, "-crop", f"{w}x{keep}+0+0", "+repage", stage])
        # clean row stretched to the band height
        run(["convert", stage, "-gravity", "north",
             "-crop", f"{w}x1+0+{keep - 1}", "+repage",
             "-resize", f"{w}x{b - keep}!", fill])
        # the band's original pixels, kept wherever the product sits
        run(["convert", cur, "-crop", f"{w}x{b - keep}+0+{keep}", "+repage", band])
        run(["convert", band, mask, "-resize", f"{w}x{b - keep}!",
             "-compose", "CopyOpacity", "-composite", fill, "+swap",
             "-compose", "over", "-composite", band])
        run(["convert", stage, band, "-append", out])

        tail_from = b
        if h > tail_from:
            run(["convert", cur, "-crop", f"{w}x{h - tail_from}+0+{tail_from}",
                 "+repage", "/tmp/_tail.png"])
            run(["convert", out, "/tmp/_tail.png", "-append", "/tmp/_joined.png"])
            os.remove("/tmp/_tail.png")
            out = "/tmp/_joined.png"

        run(["convert", out, "-region", f"{w}x12+0+{keep - 6}", "-blur", "0x3",
             "+region", "/tmp/_merged.png"])
        cur = "/tmp/_merged.png"
        for f in (stage, fill, band, mask, out):
            if os.path.exists(f):
                os.remove(f)

    run(["convert", cur, "-strip", "-quality", "84",
         "-define", "webp:method=6", dst])
    if os.path.exists("/tmp/_merged.png"):
        os.remove("/tmp/_merged.png")
    return True


if __name__ == "__main__":
    files = [a for a in sys.argv[1:] if not a.startswith("-")]
    if not files:
        print(__doc__)
        sys.exit(1)
    changed = 0
    for f in files:
        if not os.path.exists(f):
            print(f"  missing: {f}")
            continue
        if clean(f):
            changed += 1
    print(f"rebuilt {changed} of {len(files)}")
