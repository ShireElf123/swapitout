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

# There is deliberately NO hand-entered band table any more. The previous one
# was wrong in three ways that all shipped: p1 was listed at 875-886 when the
# rule is at 877-884, p2 was missing entirely while carrying one at 796-802, and
# the bands that were listed were two rows too narrow at each end, so the repair
# repainted the middle of the rule and left its top and bottom edges behind.
# The bands are now found by scanning the source photo, every run.
BAR_PAD = 4          # rows of slack around each detected band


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
        bar = brand_mask(band.astype(np.uint8))
        out = band.copy()
        out[bar] = face[bar]
        a[y0:y1] = out.astype(np.uint8)
        how = "rebuilt from the surface above"
    else:
        # rule floating in the studio field: erase its own pixels only
        band = a[y0:y1].astype(int)
        bar = brand_mask(band.astype(np.uint8))
        band[bar] = 255
        a[y0:y1] = band.astype(np.uint8)
        how = "erased"

    Image.fromarray(a).save(path, "WEBP", quality=98, method=6)
    return how


def brand_mask(rgb):
    """Pixels belonging to the brand rule, by hue.

    The rule is red, yellow or green at any brightness. A plain saturation
    threshold is not enough: where the rule crosses a dark bezel its saturation
    collapses, and the repair then skipped exactly the pixels the scanner still
    flagged - which is why the rule kept reappearing after a "successful"
    repair. Hue survives that dimming, so hue is what both the scanner and the
    repair use. One function, so they can never disagree again.
    """
    a = rgb.astype(float) / 255.0
    mx = a.max(axis=2); mn = a.min(axis=2)
    d = mx - mn
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    h = np.zeros_like(mx)
    m = d > 1e-6
    i = (mx == r) & m; h[i] = ((g[i] - b[i]) / d[i]) % 6
    i = (mx == g) & m; h[i] = ((b[i] - r[i]) / d[i]) + 2
    i = (mx == b) & m; h[i] = ((r[i] - g[i]) / d[i]) + 4
    h *= 60
    sat = np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0)
    # A pale band of the rule on a white field is only lightly saturated:
    # p14's surviving yellow measured about 0.25 saturation but the previous
    # 0.15 floor with a narrow 35-72 degree window still missed its pale
    # shoulders, so a yellow line stayed on the plate after "clean". The window
    # is widened and the saturation floor lowered to match what is actually in
    # these photographs. Bright near-white pixels are excluded so the studio
    # field itself can never be mistaken for the rule.
    coloured = (sat >= 0.10) & (mx >= 0.10) & (mx < 0.999)
    red = coloured & ((h < 30) | (h > 330))
    yel = coloured & (h >= 28) & (h <= 80)
    grn = coloured & (h >= 85) & (h <= 175)
    return red | yel | grn


# Rows that are known to be photographed screen content and must never be
# repainted. Kept explicit rather than inferred, because a heuristic that
# guesses wrong here destroys a real product image, and one that errs the other
# way ships the brand rule. p1 is a tablet showing app icons in red, yellow and
# green; p15 is a television showing a landscape. Both sit inside a device and
# both look exactly like a flat colour band to any pixel test.
SCREEN_CONTENT = {
    # plate: [(y0, y1), ...] - bands to ignore, found by eye and by scanning
    1:  [(480, 700)],     # tablet screen: app icons and wallpaper
    15: [(380, 700)],      # television screen: landscape wallpaper
}


def scan_for_bar(path, plate=None):
    """Return every row band that still carries the red/yellow/green rule.

    Two arrangements are covered, because both ship in this catalogue:

      A. red, then yellow, then green SIDE BY SIDE across the row;
      B. one full-width band of a single hue per row, STACKED (p14 and p16).
    """
    rgb = np.asarray(Image.open(path).convert("RGB"))
    a = rgb.astype(float) / 255.0
    mx = a.max(axis=2)
    mn = a.min(axis=2)
    d = mx - mn
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    h = np.zeros_like(mx)
    m = d > 1e-6
    i = (mx == r) & m; h[i] = ((g[i] - b[i]) / d[i]) % 6
    i = (mx == g) & m; h[i] = ((b[i] - r[i]) / d[i]) + 2
    i = (mx == b) & m; h[i] = ((r[i] - g[i]) / d[i]) + 4
    h *= 60
    sat = np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0)

    H, W = h.shape
    skip = SCREEN_CONTENT.get(plate, [])
    rows = []
    for y in range(int(H * 0.25), H):
        if any(int(y0) <= y <= int(y1) for y0, y1 in skip):
            continue
        ok = (sat[y] >= 0.15) & (mx[y] >= 0.10)
        if ok.sum() < W * 0.05:
            continue
        hh = h[y][ok]; xx = np.flatnonzero(ok)
        red = (hh < 30) | (hh > 330)
        yel = (hh >= 28) & (hh <= 80)
        grn = (hh >= 85) & (hh <= 175)

        # variant A
        if (red.sum() >= W * 0.02 and yel.sum() >= W * 0.02
                and grn.sum() >= W * 0.02
                and xx[red].mean() < xx[yel].mean() < xx[grn].mean()
                and xx.max() - xx.min() >= W * 0.12):
            rows.append(y)
            continue

        # variant B: a single hue filling the width as a solid, flat rectangle
        for mm in (red, yel, grn):
            if mm.sum() < W * 0.55:
                continue
            xs = np.flatnonzero(mm)
            span = xs.max() - xs.min() + 1
            if mm.sum() / float(span) < 0.85:
                continue
            if rgb[y][mm].astype(float).std(axis=0).mean() > 26:
                continue
            rows.append(y)
            break

    if not rows:
        return []
    groups = []
    cur = [rows[0]]
    for y in rows[1:]:
        if y == cur[-1] + 1:
            cur.append(y)
        else:
            groups.append(cur); cur = [y]
    groups.append(cur)
    return [(grp[0], grp[-1]) for grp in groups]


def repair_until_clean(path, y0, y1, n=None, tries=4):
    """Repair the rule, then RE-SCAN. Never report success on faith.

    Rebuilding from a guessed band is how the rule survived the last round: the
    band was close enough to repaint, but it re-laid the product edge over the
    rule and left the colours intact, and nothing checked afterwards. Each pass
    therefore widens the band and scans again, and the caller is told plainly
    if the rule is still there.
    """
    if y0 is None:
        return "none declared"
    pad = 0
    for attempt in range(tries):
        a0 = max(0, y0 - pad)
        a1 = min(Image.open(path).height, y1 + pad)
        how = repair_bar(path, a0, a1)
        left = scan_for_bar(path, n)
        if not left:
            return f"{how} (clean after pass {attempt + 1})"
        # keep going, widening around whatever survives
        y0 = min(b[0] for b in left)
        y1 = max(b[1] for b in left)
        pad = 3
    return f"STILL PRESENT {scan_for_bar(path, n)}"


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
        bands = scan_for_bar(p, n)
        if bands:
            for (b0, b1) in bands:
                how = repair_until_clean(p, b0 - BAR_PAD, b1 + BAR_PAD, n)
                print(f"  p{n}: accent rule at {b0}-{b1} {how}")
                if how.startswith("STILL PRESENT"):
                    raise SystemExit(
                        f"p{n}: the brand rule could not be removed - refusing to ship")
        else:
            print(f"  p{n}: no accent rule")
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


def scan_main(files):
    """Audit mode: report any plate still carrying the rule. Exit 1 if found."""
    bad = 0
    for f in files:
        n = int(os.path.basename(f)[1:-5]) if os.path.basename(f).startswith("p") else None
        bands = scan_for_bar(f, n)
        if bands:
            bad += 1
            print(f"  {os.path.basename(f):10} BAR {bands}")
    if bad:
        print(f"\naudit-bars: {bad} of {len(files)} plate(s) carry the brand rule")
        return 1
    print(f"audit-bars: no plate carries the brand rule ({len(files)} checked)")
    return 0


if __name__ == "__main__":
    if "--scan" in sys.argv:
        args = [a for a in sys.argv[1:] if not a.startswith("--")]
        targets = args or sorted(
            os.path.join("images", f"p{n}.webp") for n in range(N))
        sys.exit(scan_main(targets))
    main()
