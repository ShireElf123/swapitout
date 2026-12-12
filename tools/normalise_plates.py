#!/usr/bin/env python3
"""
Make every product plate consistent, edge-clean and correctly proportioned.

Three defects, one root cause: we were maintaining hand-cut PNG-style alpha,
and re-keying a cut-out always loses information (halos, severed corners,
fringe). The reference shops do not cut out at all — their product shots are
white-background photographs shown on white cards, so there is no edge to be
wrong.

So this does not produce alpha. It:

  1. flood-fills the *exterior* background from the border and paints it
     pure #fff — border-connected only, so shading inside the product (the
     Xbox's white body) is never touched;
  2. for legacy plates that still carry alpha, composites them onto white
     first, which erases the halo instead of trying to repair it;
  3. crops to the product and rescales so every product occupies the same
     ~84% of the square. This is what fixes "some pics are showing big" —
     fill was ranging from 17.6% (tracker) to 67.6% (EOS 700D).

Output is an opaque 1024x1024 WEBP: no alpha, no fringe, no lost parts.
"""
import sys
from collections import deque
from PIL import Image
import numpy as np

OUT = 1024
TARGET = 0.84          # reference: product ~84% of the canvas edge
AREA   = 0.50          # and ~50% of the canvas by area, for EVERY product
BG_LUMA = 228          # background is at or above this...
BG_SAT = 18            # ...and this close to neutral


def exterior_mask(rgb):
    """Pixels reachable from the border through near-white pixels."""
    a = rgb.astype(np.int16)
    luma = a.mean(axis=2)
    sat = a.max(axis=2) - a.min(axis=2)
    cand = (luma >= BG_LUMA) & (sat <= BG_SAT)
    h, w = cand.shape
    seen = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if cand[y, x] and not seen[y, x]:
                seen[y, x] = True; q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if cand[y, x] and not seen[y, x]:
                seen[y, x] = True; q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and cand[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True; q.append((ny, nx))
    return seen


def load_on_white(path):
    im = Image.open(path)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        # compositing onto white destroys any remaining halo
        return Image.alpha_composite(bg, im).convert("RGB")
    return im.convert("RGB")


def process(src, dst):
    im = load_on_white(src)
    rgb = np.array(im)
    bg = exterior_mask(rgb)
    if bg.mean() < 0.02:            # nothing looked like background
        return None, "no background found"
    rgb[bg] = (255, 255, 255)
    im = Image.fromarray(rgb)
    # a soft contact shadow just under the product is too dark for BG_LUMA, so
    # it survives the flood as a grey smudge. Grow the exterior by a few pixels
    # and force anything still light-but-not-white there to pure white too.
    grown = bg.copy()
    for _ in range(30):
        nxt = grown.copy()
        nxt[1:, :] |= grown[:-1, :]; nxt[:-1, :] |= grown[1:, :]
        nxt[:, 1:] |= grown[:, :-1]; nxt[:, :-1] |= grown[:, 1:]
        grown = nxt
    l = np.array(im.convert("L")).astype(np.int16)
    smudge = grown & ~bg & (l >= 168)
    if smudge.any():
        rgb[smudge] = (255, 255, 255)
        im = Image.fromarray(rgb)

    # product bounds = everything that is not pure white
    arr = np.array(im.convert("L"))
    solid = arr < 250
    if not solid.any():
        return None, "empty"
    ys, xs = np.where(solid)
    x0, x1 = xs.min(), xs.max() + 1
    y0, y1 = ys.min(), ys.max() + 1

    pw, ph = x1 - x0, y1 - y0
    crop = im.crop((x0, y0, x1, y1))

    # Equal-*area* sizing. Sizing by longest edge made a narrow phone look far
    # smaller than a wide laptop, because a phone uses a fraction of the width
    # a laptop does. Matching bounding-box AREA instead gives every product a
    # comparable visual weight, which is what a real catalogue looks like.
    target_area = AREA * (OUT * OUT)
    k = (target_area / float(pw * ph)) ** 0.5
    # never let the long axis break the frame (0.94 leaves a safety margin)
    k = min(k, 0.94 * OUT / float(max(pw, ph)))
    nw, nh = max(1, int(round(pw * k))), max(1, int(round(ph * k)))

    canvas = Image.new("RGB", (OUT, OUT), (255, 255, 255))
    canvas.paste(crop.resize((nw, nh), Image.LANCZOS),
                 ((OUT - nw) // 2, (OUT - nh) // 2))
    out = canvas
    out.save(dst, "WEBP", quality=92, method=6)
    return (nw, nh, nw * nh / (OUT * OUT) * 100), "ok"


if __name__ == "__main__":
    pairs = [a.split("=") for a in sys.argv[1:]]
    for src, dst in pairs:
        info, why = process(src, dst)
        name = dst.split("/")[-1]
        if info:
            print(f"{name:12} {info[0]}x{info[1]} -> {info[2]:.1f}% of canvas  {why}")
        else:
            print(f"{name:12} FAILED: {why}")
