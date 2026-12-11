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


def inpaint(src, y0, y1, shift=34, dst=None):
    dst = dst or src
    w, h = (int(v) for v in run(["identify", "-format", "%w %h", src]).split())
    y0 = max(0, y0 - 4)
    y1 = min(h, y1 + 4)

    band_h = y1 - y0
    work = f"/tmp/_ip_{os.path.basename(src)}.png"
    run(["convert", src, work])

    build_mask(src, w, h, y0, y1, "/tmp/_mask.png")

    # donor region: the same rectangle shifted up by `shift` rows
    run(["convert", work, "-crop", f"{w}x{band_h}+0+{max(0, y0 - shift)}",
         "+repage", "/tmp/_donor.png"])
    # feather the mask so the join is invisible
    run(["convert", "/tmp/_mask.png", "-blur", "0x1.4", "/tmp/_maskf.png"])

    run(["convert", "/tmp/_donor.png", "/tmp/_maskf.png",
         "-compose", "CopyOpacity", "-composite", "/tmp/_patch.png"])
    # composite the patch onto the full frame at the band's position
    run(["convert", work, "/tmp/_patch.png", "-geometry", f"+0+{y0}",
         "-compose", "over", "-composite",
         "-strip", "-quality", "84", "-define", "webp:method=6", dst])

    for f in (work, "/tmp/_mask.png", "/tmp/_maskf.png",
              "/tmp/_donor.png", "/tmp/_patch.png"):
        if os.path.exists(f):
            os.remove(f)
    print(f"  {os.path.basename(src)}: inpainted rows {y0}..{y1} from {shift}px above")
    return True


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    src = sys.argv[1]
    probe = int(sys.argv[2])
    # the bar is roughly 26px tall; centre the band on the probe row
    inpaint(src, probe - 14, probe + 14)
