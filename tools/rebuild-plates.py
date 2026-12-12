#!/usr/bin/env python3
"""
Rebuild every product plate from the ORIGINAL stock photography.

WHY THIS EXISTS
---------------
The processed plates in images/ are not the originals: each is a crop, a
background key, a vignette flatten and a resize of a 1024x1024 stock JPEG. Two
rounds of "the cutouts are broken again" were spent rebuilding from whatever
plates happened to be committed, which is how damage compounded - a plate that
had already lost its bezel was used as the source for the next rebuild, and
there was no record of where the real source was.

It is in git. Commit 5ae82ef added images/p0.jpg .. p17.jpg, 1024x1024, and
they are the only untouched masters. Everything downstream is derived.

THE TRICOLOUR BAR
-----------------
Every one of those stock photos carries the brand's red/yellow/green rule
painted somewhere on it, and on eight plates it lands on or beside the product.
It is an artefact. `audit_bars.py` cannot see it (it reports 0 of 18 while the
bars are plainly visible), and because the bar is saturated the background key
refuses to treat it as background, so it survives into the plate - where it
extends the silhouette, drags the bounding box, and pushes the product off
centre. That is the whole "the phones are not centred" complaint.

Where the bar is isolated in the white field it is erased outright. Where it
lies across the machine (p0's palmrest, p13's console face) its rows are
rebuilt from the clean surface directly above, at the bar's own columns, so
the machine keeps its shape, its texture and its ports.

Usage:
    python3 tools/rebuild-plates.py                 # all 18, into images/
    python3 tools/rebuild-plates.py 5 11            # just these plates
    python3 tools/rebuild-plates.py --keep /tmp/out # also keep the cleaned sources
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_COMMIT = "5ae82ef"          # the commit that added the untouched stock JPEGs
STAGE = "/tmp/platesrc"
N = 18

# Bar repairs, measured on the stock photos at 5ae82ef. Fourteen of the
# eighteen masters carry the brand rule; these are its row ranges, found by
# scanning every row for red/yellow/green present left-to-right in order.
BAR_ROWS = {
    0:  (806, 814),   1:  (875, 886),   3:  (602, 615),   4:  (1000, 1024),
    5:  (846, 862),   6:  (716, 725),   8:  (697, 713),   9:  (838, 848),   10: (815, 829),
    11: (861, 874),   12: (886, 900),   13: (670, 712),   15: (700, 712),
    14: (996, 1024), 16: (1012, 1024), 17: (669, 682),
}

def sh(args):
    subprocess.run(args, check=True, cwd=ROOT)


def extract(n):
    """Pull the untouched stock JPEG out of git."""
    dst = os.path.join(STAGE, f"p{n}.webp")
    r = subprocess.run(["git", "show", f"{SRC_COMMIT}:images/p{n}.jpg"],
                       capture_output=True, cwd=ROOT)
    if r.returncode != 0 or len(r.stdout) < 1000:
        raise SystemExit(f"p{n}: cannot read {SRC_COMMIT}:images/p{n}.jpg from git")
    tmp = os.path.join(STAGE, f"p{n}.jpg")
    with open(tmp, "wb") as f:
        f.write(r.stdout)
    # normalise to the webp the rest of the pipeline expects
    Image.open(tmp).convert("RGB").save(dst, "WEBP", quality=98, method=6)
    os.remove(tmp)
    return dst


def classify(path, y0, y1):
    """Decide how to remove the bar, by measuring rather than by assuming.

    Polling the band tells us whether the rule is alone on the white field, or
    lying across the machine:

      mostly chromatic          -> the rule IS the band; blank it
      chromatic + dark product  -> the rule is on the machine; rebuild the rows
                                   from the clean surface above
      chromatic + white field   -> the rule floats; erase only its own pixels
    """
    a = np.array(Image.open(path).convert("RGB")).astype(int)
    h, w, _ = a.shape
    y1 = min(y1, h)
    band = a[y0:y1]
    if band.size == 0:
        return None
    sat = band.max(axis=2) - band.min(axis=2)
    chroma = sat > 45
    dark = (band.mean(axis=2) < 150) & ~chroma
    white = (band.mean(axis=2) >= 245) & ~chroma
    tot = band.shape[0] * w
    return {
        "chroma": chroma.sum() / tot,
        "dark": dark.sum() / tot,
        "white": white.sum() / tot,
    }


def repair_bar(path, y0, y1):
    """Remove the red/yellow/green rule."""
    info = classify(path, y0, y1)
    if info is None:
        return "no band"
    a = np.array(Image.open(path).convert("RGB"))
    h = a.shape[0]
    y1 = min(y1, h)

    if info["chroma"] > 0.55:
        # the rule occupies the whole band: nothing of the product is in it
        a[y0:y1] = 255
        how = "blanked"
    elif info["chroma"] + info["dark"] > 0.45:
        # the rule lies across the machine. Take the per-column colour of the
        # clean surface directly above and paint those rows back with it,
        # keeping the neutral dark features (ports, slots) that are the
        # machine's own.
        donor = np.median(a[max(0, y0 - 30):max(1, y0 - 8)], axis=0)
        face = np.repeat(donor[None, :, :], y1 - y0, axis=0)
        band = a[y0:y1].astype(int)
        sat = band.max(axis=2) - band.min(axis=2)
        bar = sat > 45
        out = band.copy()
        out[bar] = face[bar]
        a[y0:y1] = out.astype(np.uint8)
        how = "rebuilt from the surface above"
    else:
        # rule floating in the studio field: erase its own pixels only
        band = a[y0:y1].astype(int)
        sat = band.max(axis=2) - band.min(axis=2)
        bar = (sat > 45) & (band.min(axis=2) < 250)
        band[bar] = 255
        a[y0:y1] = band.astype(np.uint8)
        how = "erased"

    Image.fromarray(a).save(path, "WEBP", quality=98, method=6)
    return how


def pad_to_square(path):
    """make_plates.py only accepts 1024x1024 sources, and blanking rows shrinks
    the image, so put the original canvas back with white."""
    im = Image.open(path).convert("RGB")
    if im.size == (1024, 1024):
        return
    out = Image.new("RGB", (1024, 1024), (255, 255, 255))
    out.paste(im, (0, 0))
    out.save(path, "WEBP", quality=98, method=6)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    keep = "/tmp/out" if "--keep" in sys.argv else None
    if keep:
        for a in sys.argv:
            if a.startswith("--keep="):
                keep = a.split("=", 1)[1]
    ids = [int(a) for a in args] or list(range(N))

    os.makedirs(STAGE, exist_ok=True)
    print(f"rebuild-plates: {len(ids)} plate(s), source {SRC_COMMIT}:images/p*.jpg")

    for n in ids:
        p = extract(n)
        if n in BAR_ROWS:
            how = repair_bar(p, *BAR_ROWS[n])
            print(f"  p{n}: accent rule {how}")
        pad_to_square(p)
        if keep:
            os.makedirs(keep, exist_ok=True)
            Image.open(p).save(os.path.join(keep, f"p{n}.webp"),
                               "WEBP", quality=98, method=6)

    # hand off to the plate builder, which crops, keys, flattens, re-centres
    srcs = [os.path.join(STAGE, f"p{n}.webp") for n in ids]
    sh([sys.executable, "tools/make_plates.py"] + srcs)

    # the builder writes in place, so move the results into the repo
    for n in ids:
        sh(["cp", os.path.join(STAGE, f"p{n}.webp"),
            os.path.join(ROOT, "images", f"p{n}.webp")])
    print(f"rebuild-plates: {len(ids)} plate(s) installed into images/")


if __name__ == "__main__":
    main()
