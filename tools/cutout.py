#!/usr/bin/env python3
"""
Turn the studio-white product photos into proper transparent cutouts.

The problem this solves
-----------------------
Every source photo is a product on a white sweep, delivered as a 1024x1024
OPAQUE square. Our cards render the photo on a tinted "plate" surface, so the
photo's own white square shows up as a visible rectangle floating inside the
card — and on the phone screenshots this is the single biggest thing making
the storefront look amateur. It is not a crop bug: the whole image is intact,
it just has an opaque white background that does not belong to the card.

What this does
--------------
1. Works out the exact studio background tone from the image corners.
2. Builds an alpha mask by flood-filling the background INWARD FROM THE
   BORDERS ONLY. Flood filling from the edges is the important part: it will
   not punch holes in white areas *inside* the product (a white phone, a lit
   screen, a watch face), because those are not connected to the border.
3. Feathers the mask slightly so the cutout edge is clean at any size.
4. Saves a WebP with alpha, still 1024x1024 — never downscaled.

The result composites onto any plate colour, so a product floats on the card
instead of sitting in its own white box.

Usage:  python3 tools/cutout.py images/p0.webp images/p1.webp ...
        python3 tools/cutout.py --check images/p0.webp   (report only)
"""
import os
import subprocess
import sys


def run(args):
    return subprocess.run(args, capture_output=True, check=True).stdout.decode().strip()


def corner_tone(path):
    """Median colour of the four corner patches — the studio background."""
    vals = run(["convert", path,
                "(", "-crop", "40x40+0+0", "+repage", ")",
                "(", "-crop", "40x40+984+0", "+repage", ")",
                "(", "-crop", "40x40+0+984", "+repage", ")",
                "(", "-crop", "40x40+984+984", "+repage", ")",
                "+append", "-format", "%[fx:round(mean.r*255)],%[fx:round(mean.g*255)],%[fx:round(mean.b*255)]",
                "info:"])
    return vals


def has_alpha(path):
    out = run(["identify", "-format", "%[channels]", path])
    return "a" in out.lower()


def cutout(src, dst=None, fuzz=9):
    dst = dst or src
    w, h = (int(v) for v in run(["identify", "-format", "%w %h", src]).split())
    tone = corner_tone(src)

    mask = "/tmp/_cmask.png"
    # 1. make a mask: background -> transparent via border flood fill
    run(["convert", src, "-alpha", "set",
         "-bordercolor", f"rgb({tone})", "-border", "1",
         "-fuzz", f"{fuzz}%", "-fill", "none",
         "-draw", "matte 0,0 floodfill", dst and "/tmp/_cfill.png" or "/tmp/_cfill.png"])
    # 2. trim the 1px border we added, back to 1024x1024
    run(["convert", "/tmp/_cfill.png",
         "-shave", "1x1", "+repage",
         "(", "+clone", "-alpha", "extract", "-blur", "0x0.8", ")", "-alpha", "off",
         "-compose", "copy_opacity", "-composite", mask])
    # 3. write out
    run(["convert", mask, "-strip", "-quality", "86",
         "-define", "webp:method=6", "-define", "webp:alpha-quality=100", dst])

    for f in ("/tmp/_cfill.png", "/tmp/_cmask.png"):
        if os.path.exists(f):
            os.remove(f)

    # report what survived
    coverage = run(["convert", dst, "-alpha", "extract", "-format",
                    "%[fx:mean*100]", "info:"])
    print(f"  {os.path.basename(src)}: background {tone} -> "
          f"{float(coverage):.1f}% of the frame is still opaque product")
    return True


if __name__ == "__main__":
    args = [a for a in sys.argv[1:]]
    check = "--check" in args
    files = [a for a in args if not a.startswith("-")]
    if not files:
        print(__doc__)
        sys.exit(1)
    for f in files:
        if not os.path.exists(f):
            print(f"  missing: {f}")
            continue
        if check:
            print(f"  {os.path.basename(f)}: alpha={has_alpha(f)} corners={corner_tone(f)}")
        else:
            cutout(f)
