#!/usr/bin/env python3
"""
Repair a product cutout's alpha channel.

Why the existing cutouts look wrong
-----------------------------------
tools/cutout.py flood-fills inward from the border with a fixed fuzz. On a
studio sweep that catches the *paper*, but it has three failure modes:

  1. It keeps the product's contact shadow, which is white-ish paper that is
     NOT connected to the border at the same tolerance. Result: a hard white
     smudge glued under a phone on a grey plate.
  2. A white product (an iPhone, a silver watch band) is close enough to the
     paper tone that the flood bites into it from the outside edge. Result:
     chewed edges and halos.
  3. The residual semi-transparent fringe keeps the white studio colour, so
     the device carries a light rim that reads as a halo on any plate.

What this does instead
----------------------
Alpha is rebuilt from luminance. Studio paper is near-white and fully
connected to the border; a product body is dark, coloured, or textured. So:

    alpha = clamp((paper - L) / (paper - floor), 0, 1)

with `paper` sampled from the corners and `floor` a little below it. Bright
paper -> alpha 0. Dark product -> alpha 1. The soft falloff at the edge is
preserved as a genuine anti-aliased gradient rather than a binary cut.

Shadows are deliberately removed rather than kept: a baked white drop
shadow cannot be recoloured to suit a tinted plate, and on a gradient card it
is the single most obviously "pasted on" artefact. The CSS supplies a real
shadow instead, which matches every surface.

Colour is also un-multiplied against white at the soft edge so the device
does not carry a pale halo.

Usage:  python3 tools/alpha_clean.py images/p5.webp images/p11.webp
        python3 tools/alpha_clean.py --all
"""
import sys
import os
from PIL import Image

# How far below the paper tone luminance must fall before it counts as
# fully opaque product. 46/255 catches matte black bodies while still
# keeping faint reflections on glass from punching holes.
FLOOR = 46


def paper_luma(im):
    """Median luminance of four corner patches — the studio sweep tone."""
    w, h = im.size
    s = 34
    px = im.load()
    vals = []
    for ox, oy in ((0, 0), (w - s, 0), (0, h - s), (w - s, h - s)):
        for y in range(oy, oy + s, 3):
            for x in range(ox, ox + s, 3):
                r, g, b = px[x, y][:3]
                vals.append(0.299 * r + 0.587 * g + 0.114 * b)
    vals.sort()
    return vals[len(vals) // 2]


def clean(path, dst=None, floor=FLOOR, verbose=True):
    dst = dst or path
    im = Image.open(path).convert("RGBA")
    w, h = im.size
    paper = paper_luma(im)
    span = max(8.0, paper - floor)

    px = im.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            # 1 inside the product, 0 on paper
            k = (paper - lum) / span
            if k < 0:
                k = 0.0
            elif k > 1:
                k = 1.0
            # ease the knee so the anti-aliased rim stays smooth
            k = k * k * (3 - 2 * k)
            na = int(round(a * k))
            if na == 0:
                px[x, y] = (r, g, b, 0)
                continue
            # un-multiply the white backing at partial coverage, otherwise
            # every edge keeps a pale halo
            if na < 250:
                f = na / 255.0
                r2 = int(min(255, max(0, (r - 255 * (1 - f)) / f)))
                g2 = int(min(255, max(0, (g - 255 * (1 - f)) / f)))
                b2 = int(min(255, max(0, (b - 255 * (1 - f)) / f)))
                px[x, y] = (r2, g2, b2, na)
            else:
                px[x, y] = (r, g, b, 255)

    # trim the fully transparent margin so the photo fills its plate, while
    # leaving a 2px cushion so nothing touches the edge
    bbox = im.getbbox()
    if bbox:
        l, t, r, b = bbox
        l = max(0, l - 2); t = max(0, t - 2)
        r = min(w, r + 2); b = min(h, b + 2)
        im = im.crop((l, t, r, b))

    # square it back up on transparency so every card gets the same box
    side = max(im.size)
    pad = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    pad.paste(im, ((side - im.size[0]) // 2, (side - im.size[1]) // 2))

    # Never UPSCALE: enlarging a crop adds no detail and only softens it.
    # Downscaling an oversized crop to 1024 is fine and keeps the grid even.
    if side > 1024:
        pad = pad.resize((1024, 1024), Image.LANCZOS)
    elif side < 1024:
        canvas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
        canvas.paste(pad, ((1024 - side) // 2, (1024 - side) // 2))
        pad = canvas

    pad.save(dst, "WEBP", quality=92, method=6)
    if verbose:
        print(f"{os.path.basename(path)}: paper={paper:.0f} -> {dst} {pad.size}")
    return paper


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)
    if args[0] == "--all":
        files = sorted(
            os.path.join("images", f)
            for f in os.listdir("images")
            if f.startswith("p") and f.endswith(".webp")
        )
    else:
        files = args
    for f in files:
        clean(f)
