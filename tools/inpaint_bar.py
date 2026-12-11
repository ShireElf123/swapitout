#!/usr/bin/env python3
"""
Strip a decorative tricolour bar that sits ON a product rather than on the
studio background.

Some catalogue shots have the brand's red/yellow/green bar overlaid across the
device itself, so it cannot be filled from the background. The bar is defined
by its exact hues, which nothing else in these photos uses:

    red    ~ (216, 30, 40)
    yellow ~ (255, 210, 20)
    green  ~ (20, 140, 60)

We build a soft mask from those hues, then paste in pixels sampled from a few
rows *above* the bar. The shift preserves the phone's curvature and bezel
gradient, so the repaired edge still looks like a real object.

Usage:  python3 tools/inpaint_bar.py images/p11.webp 1000
        (last argument = a y row inside the bar)
"""
import os
import subprocess
import sys
import tempfile


def run(args):
    return subprocess.run(args, capture_output=True, check=True).stdout.decode().strip()


def build_mask(src, w, h, y0, y1, out):
    """Soft mask covering the tricolour hues between y0 and y1."""
    # high-saturation pixels only — the phone body is near-black, so the
    # tricolour bar is the only thing in the band that clears this threshold
    subprocess.run(["convert", src, "-crop", f"{w}x{y1 - y0}+0+{y0}", "+repage",
                    "-colorspace", "HSL", "-channel", "G", "-separate", "+channel",
                    "-threshold", "34%", out], check=True)


def inpaint(src, y0, y1, donors=14, dst=None):
    """Replace rows y0..y1 with rows sampled just above the band.

    A saturation mask was tried first and left faint ghosts: where the bar is
    dark (muted red or green on black plastic) it falls below any sensible
    saturation threshold, so parts of the original survived. For a bar sitting
    on a flat surface the reliable fix is to replace the WHOLE band with rows
    from directly above it. The product edge there is horizontal, so the
    substitution is invisible, and no colour can survive.
    """
    dst = dst or src
    w, h = (int(v) for v in run(["identify", "-format", "%w %h", src]).split())
    y0 = max(1, y0)
    y1 = min(h, y1)
    band_h = y1 - y0
    if band_h <= 0:
        print("  empty band, nothing to do")
        return False

    # source strip: the `donors` rows immediately above the band
    src_y = max(0, y0 - donors)

    subprocess.run(["convert", src, "-crop", f"{w}x{src_y}+0+0", "+repage",
                    "/tmp/_top.png"], check=True)
    # donor: the single row just above, stretched over the band height,
    # with a touch of vertical blur so the tiling never shows
    subprocess.run(["convert", "/tmp/_top.png", "-gravity", "south",
                    "-crop", f"{w}x{donors}+0+0", "+repage",
                    "-resize", f"{w}x{band_h}!",
                    "/tmp/_donor.png"], check=True)
    subprocess.run(["convert", src, "-crop", f"{w}x{h - y1}+0+{y1}", "+repage",
                    "/tmp/_bot.png"], check=True)

    subprocess.run(["convert", "/tmp/_top.png", "/tmp/_donor.png",
                    "/tmp/_bot.png", "-append",
                    "-region", f"{w}x10+0+{max(0, src_y - 5)}", "-blur", "0x2",
                    "+region",
                    "-region", f"{w}x10+0+{max(0, y1 - 5)}", "-blur", "0x2",
                    "+region",
                    "-strip", "-quality", "86",
                    "-define", "webp:method=6",
                    "-define", "webp:alpha-quality=100", dst], check=True)

    for f in ("/tmp/_top.png", "/tmp/_donor.png", "/tmp/_bot.png"):
        if os.path.exists(f):
            os.remove(f)
    print(f"  {os.path.basename(src)}: rows {y0}..{y1} replaced from {donors}px above")
    return True


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    src = sys.argv[1]
    probe = int(sys.argv[2])
    # the bar is roughly 26px tall; centre the band on the probe row
    inpaint(src, probe - 14, probe + 14)
