#!/usr/bin/env python3
"""
Turn the eight generated category illustrations into plates that obey the
same contract as the product plates, so a category tile and a product card
are visually the same kind of object.

The contract (the same one tools/audit-plates.js enforces on p*.webp):
  - 1:1 canvas
  - pure white field, uniform ring
  - product isolated, filled to ~88% of the longest side
  - no alpha, no halo

The generated sources are 16:9-ish with generous margins, so the work is:
find the subject, pad it square, resize to the fill, flatten the field to
255, and crop to a centred 1:1 canvas.

Run standalone: python3 tools/make-category-plates.py
"""
from PIL import Image
import numpy as np
import os

DIR = os.path.join(os.path.dirname(__file__), '..', 'images')
NAMES = ['laptops', 'phones', 'gaming', 'cameras', 'audio', 'tvs', 'wearables', 'tablets']
CANVAS = 900
FILL = 0.88
THRESHOLD = 244


def subject_box(a):
    m = a.max(axis=2) < THRESHOLD
    if not m.any():
        return None
    ys, xs = np.where(m)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def build(name):
    src = os.path.join(DIR, f'cat-{name}.jpg')
    if not os.path.exists(src):
        print(f'  cat-{name}: missing, skipped'); return False
    im = Image.open(src).convert('RGB')
    a = np.asarray(im).astype(np.int16)
    box = subject_box(a)
    if not box:
        print(f'  cat-{name}: no subject, skipped'); return False

    x0, y0, x1, y1 = box
    pad = 12
    x0 = max(0, x0 - pad); y0 = max(0, y0 - pad)
    x1 = min(im.width, x1 + pad); y1 = min(im.height, y1 + pad)
    subj = im.crop((x0, y0, x1, y1))

    # the subject sits on a white ground, so scaling it up and re-padding on
    # a white canvas gives the same result as a cutout, without needing alpha
    scale = (CANVAS * FILL) / max(subj.width, subj.height)
    nw = max(1, int(round(subj.width * scale)))
    nh = max(1, int(round(subj.height * scale)))
    subj = subj.resize((nw, nh), Image.LANCZOS)

    canvas = Image.new('RGB', (CANVAS, CANVAS), (255, 255, 255))
    canvas.paste(subj, ((CANVAS - nw) // 2, (CANVAS - nh) // 2))

    out = np.asarray(canvas).astype(np.int16)
    # flatten anything the resample left just off-white outside the subject
    near_white = out.min(axis=2) > 250
    out[near_white] = 255
    canvas = Image.fromarray(out.astype(np.uint8))
    dst = os.path.join(DIR, f'cat-{name}.webp')
    canvas.save(dst, 'WEBP', quality=88, method=6)

    b2 = subject_box(np.asarray(canvas).astype(np.int16))
    fill = max(b2[2] - b2[0], b2[3] - b2[1]) / CANVAS * 100 if b2 else 0
    print(f'  cat-{name}: {CANVAS}x{CANVAS}  fill {fill:.1f}%')
    return True


if __name__ == '__main__':
    print('make-category-plates: normalising generated illustrations')
    n = sum(1 for name in NAMES if build(name))
    print(f'make-category-plates: {n}/{len(NAMES)} built')
