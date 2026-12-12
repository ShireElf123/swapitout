#!/usr/bin/env python3
"""
Fix the two real defects in the committed product plates.

Both defects came from the original border flood-fill, and neither is about
product brightness:

  1. SEMI-TRANSPARENT BODIES. The flood left partial alpha across the whole
     device, so a laptop renders as a grey see-through sheet over a tinted
     card. A product body must be fully opaque.

  2. WHITE SHADOW GHOSTS. The studio drop shadow survived as semi-transparent
     WHITE pixels — a pale blob glued under every device. It cannot be
     recoloured for a tinted plate, so it has to go; CSS supplies the shadow.

This does not classify pixels by luminance (that approach erased white
products and made bodies translucent). It works off the existing alpha
channel plus one narrow test for near-white semi-transparent pixels, which
is exactly the signature of the shadow and of nothing else.

Usage:  python3 tools/fix_plates.py            # all p*.webp in ./images
        python3 tools/fix_plates.py --check    # report only
"""
import glob
import os
import sys

from PIL import Image

# alpha at or above this is body, not fringe -> force fully opaque
BODY_ALPHA = 78
# a semi-transparent pixel brighter than this is studio shadow, not product
SHADOW_LUM = 236
# luminance ceiling for the un-white step at soft edges
KEEP_SOFT_BELOW = 246


def luminance(r, g, b):
    return 0.299 * r + 0.587 * g + 0.114 * b


def fix(path, dst=None, check=False):
    dst = dst or path
    im = Image.open(path).convert("RGBA")
    w, h = im.size
    px = im.load()

    body = fringe = shadow = 0
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            lum = luminance(r, g, b)

            if a >= BODY_ALPHA:
                # solid product: never see-through
                px[x, y] = (r, g, b, 255)
                body += 1
            elif lum >= SHADOW_LUM:
                # bright and nearly transparent: the baked studio shadow
                px[x, y] = (0, 0, 0, 0)
                shadow += 1
            else:
                # genuine anti-aliased edge or a dark reflection: un-white it
                # so the rim does not carry a pale halo
                f = a / 255.0
                r2 = int(min(255, max(0, (r - 255 * (1 - f)) / f)))
                g2 = int(min(255, max(0, (g - 255 * (1 - f)) / f)))
                b2 = int(min(255, max(0, (b - 255 * (1 - f)) / f)))
                px[x, y] = (r2, g2, b2, a)
                fringe += 1

    if check:
        return {"body": body, "shadow": shadow, "fringe": fringe, "size": im.size}

    im.save(dst, "WEBP", quality=94, method=6)
    return {"body": body, "shadow": shadow, "fringe": fringe, "size": im.size}


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    check = "--check" in sys.argv[1:]
    files = args or sorted(
        glob.glob(os.path.join("images", "p*.webp")),
        key=lambda p: int(os.path.basename(p)[1:-5]),
    )
    for f in files:
        r = fix(f, check=check)
        act = "would" if check else "did"
        print(
            f"{os.path.basename(f):10} {r['size'][0]}x{r['size'][1]}  "
            f"body {r['body']:6d}  {act} drop {r['shadow']:5d} shadow px  "
            f"fringe {r['fringe']:5d}"
        )
