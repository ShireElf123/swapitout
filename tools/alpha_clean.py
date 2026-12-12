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

# Two thresholds, not a single ramp.
#
# The first version mapped luminance linearly from paper down to a floor,
# which meant a laptop body sitting at luminance ~70 on a 255 paper landed at
# 0.88 alpha — 12% see-through. Every dark product rendered washed-out grey
# over a tinted plate, and the Dell was bad enough to look broken.
#
# Only the thin anti-aliased rim between paper and product needs a gradient.
# Everything decisively darker than the paper is solid product and must be
# fully opaque. So: above EDGE_HI -> transparent, below EDGE_LO -> opaque,
# linear only in the narrow band between.
EDGE_HI = 10   # how far below paper still counts as background
EDGE_LO = 44   # how far below paper is definitely product


def paper_luma(im):
    """The studio sweep tone.

    NOT sampled from the corners. The committed plates are already cutouts, so
    the corners are transparent black — sampling them yields 0 and the whole
    product is then classified as "darker than paper" and erased. The sweep is
    whatever the brightest cluster of OPAQUE pixels is, which holds whether the
    source is a raw studio photo or a previous cutout.
    """
    w, h = im.size
    px = im.load()
    hist = {}
    for y in range(0, h, 5):
        for x in range(0, w, 5):
            r, g, b, a = px[x, y]
            if a < 200:          # ignore already-transparent margin
                continue
            lum = int(0.299 * r + 0.587 * g + 0.114 * b)
            hist[lum] = hist.get(lum, 0) + 1
    if not hist:
        return 255
    # the studio sweep dominates the frame, so take the mode of the bright half
    bright = {k: v for k, v in hist.items() if k >= 200}
    pool = bright or hist
    return max(pool.items(), key=lambda kv: kv[1])[0]


def clean(path, dst=None, verbose=True):
    dst = dst or path
    im = Image.open(path).convert("RGBA")
    w, h = im.size
    paper = paper_luma(im)
    hi = paper - EDGE_HI          # >= hi  -> fully transparent
    lo = paper - EDGE_LO          # <= lo  -> fully opaque
    band = max(1.0, hi - lo)

    px = im.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            if lum <= lo:
                k = 1.0                 # solid product: never see-through
            elif lum >= hi:
                k = 0.0                 # studio paper
            else:
                k = (hi - lum) / band   # thin anti-aliased rim only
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
