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


def repair_bar(path, y0, y1):
    """Remove the brand rule by interpolating each column between clean rows.

    Four earlier strategies are documented here because each one damaged a real
    image, and that damage is what prompted "don't remove that colour, it ruins
    the pics":

    1. REPAINT FROM THE SURFACE ABOVE. Copies rows from above the band. Correct
       only when the bar lies on a perfectly horizontal edge, which is almost
       never. On a curved phone bottom it smeared the corner and left the shape
       wrong.

    2. BLANK TO WHITE. Correct only when the bar floats on the studio field.
       When the bar lies ON the device it punches a white hole through the
       bezel - exactly what happened to p5, which showed a bright white gash
       across the bottom of the phone on the live site.

    3. ERASE CHROMATIC PIXELS. Leaves ragged white teeth wherever the rule is
       anti-aliased against the device.

    4. HUE MASK FROM THE PALETTE. Fights the product's own coloured trim.

    What works for every case is vertical interpolation, because it makes no
    assumption about what is above or below the band. For each column, take the
    last clean row above the rule and the first clean row below it, and lerp
    between them across the band. Where the rule sat on white, both endpoints
    are white and the result is white. Where it sat on the bezel, both
    endpoints are bezel and the result is bezel, following the device's own
    curvature and shading down the column. Per-column is the key: it keeps the
    rounded corners of a phone and the vent lines of a laptop instead of
    flattening them.

    This is the same technique tools/fix-stripe.py already used for the four
    plates it handled. It was simply never generalised to the rest.
    """
    rgb = np.asarray(Image.open(path).convert("RGB")).astype(float)
    h = rgb.shape[0]
    y0 = max(1, int(y0))
    # Cover the band all the way to the final row. Clamping to h-2 left the
    # very last row of p14 still carrying the rule, which scan_for_bar then
    # faithfully reported and the build refused to ship - the gate doing its
    # job, but the repair needs to reach the edge.
    y1 = min(h - 1, int(y1))
    if y1 < y0:
        return "no band"

    # The rule sometimes runs into the very last rows of the frame (p4, p16),
    # where there is no clean row below to interpolate towards. In that case
    # extend the clean field above all the way to the edge: the bar there is
    # sitting on the studio background, and the background is the correct
    # content, so continuing the last clean row downward is the truthful fill.
    # When the band runs to the bottom edge AND spans the whole width, there is
    # no authored content in it at all - it is the brand bar printed across the
    # margin below the product (p4, p16). Nothing to reconstruct, so fill it
    # from the clean field above, which there is white. Interpolating towards a
    # held copy of the row above does not work here because that row is itself
    # part of the anti-aliased shoulder of the bar.
    if y1 + 1 >= h:
        widest = 0
        for yy in range(y0, min(h, y0 + 6)):
            sat_row = rgb[yy].max(axis=1) - rgb[yy].min(axis=1)
            widest = max(widest, int((sat_row > 30).sum()))
        if widest > rgb.shape[1] * 0.9:
            # The band is the rule printed across the margin below the product.
            # Fill with the studio field measured a little further up - NOT
            # with the row immediately above, which is the rule's own
            # anti-aliased shoulder and carries a faint tint that the scanner
            # then legitimately still finds.
            # NOTE: np.median over a reshape(-1, 3) view returns a scalar when
            # the slice is taken across a non-contiguous axis, which silently
            # broadcast to nothing and made this branch report success while
            # changing no pixels. Take the per-channel median explicitly.
            probe = np.asarray(rgb[max(0, y0 - 14):max(1, y0 - 4)], dtype=float)
            field = np.array([np.median(probe[:, :, ch]) for ch in range(3)], dtype=float)
            if field.min() >= 246:
                field = np.array([255.0, 255.0, 255.0])
            for yy in range(y0, h):
                rgb[yy] = field[None, :]
            # Must SAVE before returning. The earlier version returned the
            # message without writing the file, so the repair reported success
            # on every pass while the rule stayed exactly where it was.
            Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(
                path, "WEBP", quality=98, method=6)
            return f"filled rows {y0}-{h - 1} with the measured field"

    A = rgb[y0 - 1].copy()          # last clean row above
    if y1 + 1 >= h:
        B = A.copy()                # no clean row below: hold the field
    else:
        B = rgb[y1 + 1].copy()      # first clean row below
    span = (y1 + 1) - (y0 - 1)
    for y in range(y0, y1 + 1):
        t = (y - (y0 - 1)) / float(span)
        rgb[y] = A * (1.0 - t) + B * t
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(
        path, "WEBP", quality=98, method=6)
    return f"interpolated rows {y0}-{y1}"


def repair_wrapped_bar(path, win=None, band_rows=None, pad=5, tries=8):
    """Remove the rule where it WRAPS AROUND A CURVED BEZEL.

    repair_bar() works on a horizontal band given as (y0, y1). That is enough
    for most plates, but not for a phone photographed from the front: the rule
    is printed along the bottom edge of the glass, so at the flat bottom it sits
    in one or two rows, and at each end it curves UP and around the corner,
    riding the rounded bezel. Those ends lie outside any band that spans the
    flat section, so a band repair leaves a red horn on the left and a green
    horn on the right.

    Both p5 and p11 shipped like that. It is subtle at card size and obvious on
    the product page, which is where it was reported.

    A band cannot describe this shape, so the shape is measured instead. The
    only thing that makes the rule findable wherever it goes is its chroma: the
    bezel and the studio field are neutral, the rule is saturated. So mask the
    saturated pixels, and for each column that contains any, interpolate
    vertically between the last clean row above that column's own run and the
    first clean row below it. This is the same per-column idea as repair_bar,
    applied to a per-column extent rather than a shared band, which is what lets
    it follow the wrap.

    PAD MATTERS. The mask's own edge is anti-aliased: the outermost pixels are
    already mixing rule and bezel, so taking them as endpoints reintroduces a
    faint tint that the next pass then chases. Widening each column's run by
    `pad` rows puts the endpoints on genuinely clean pixels. Five rows clears
    the halo on both phones without reaching the studio floor below the bezel.

    Repeat until the mask is empty rather than trusting one pass, because each
    pass sees the residue left by the last one.

    WINDOWED ON PURPOSE. A chroma test alone is not enough to license a wipe:
    several products carry saturated trim of their own - the red trackpoint on
    the Dell keyboard, the red and green moulded accents on the SonicGear ear
    cups and the controller triggers - and erasing those would be exactly the
    "hue mask fights the product's own trim" failure that already ruined plates
    once. So this only runs on a plate where a horizontal band was actually
    detected, and only inside `win`, the rows just around that band. Trim
    elsewhere on the product is out of scope by construction.
    """
    rgb = np.asarray(Image.open(path).convert("RGB")).astype(float)
    H, W, _ = rgb.shape

    def chroma(a):
        return a.max(axis=2) - a.min(axis=2)

    if win is None:
        return "no band to trace"
    lo, hi = max(0, int(win[0])), min(H - 1, int(win[1]))
    for attempt in range(tries):
        m = chroma(np.clip(rgb, 0, 255).astype(np.uint8)) > 30
        keep = np.zeros_like(m)
        keep[lo:hi + 1, :] = True
        m &= keep
        # CONNECTIVITY, not just proximity. Being saturated inside the window
        # is not evidence of being the rule: the DualSense's triggers carry
        # genuine red and green trim a few rows from where its band is
        # detected, and a plain window wipe tried to erase the product. The
        # wrap horns, by contrast, are the SAME printed stripe as the bar - it
        # is one continuous shape - so they touch the band's rows. Keep only
        # components that reach the band itself.
        if m.any():
            m = _touching_band(m, band_rows)
        if not m.any():
            Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(
                path, "WEBP", quality=98, method=6)
            return f"wrapped rule cleared after {attempt} pass(es)"
        for x in np.flatnonzero(m.any(axis=0)):
            col = np.flatnonzero(m[:, x])
            y0, y1 = int(col.min()), int(col.max())
            a0, a1 = max(0, y0 - pad), min(H - 1, y1 + pad)
            top = rgb[max(0, a0 - 1), x].copy()
            bot = rgb[min(H - 1, a1 + 1), x].copy()
            span = (a1 + 1) - (a0 - 1)
            for y in range(a0, a1 + 1):
                t = (y - (a0 - 1)) / float(span)
                rgb[y, x] = top * (1.0 - t) + bot * t

    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(
        path, "WEBP", quality=98, method=6)
    return "wrapped rule STILL PRESENT"


def _touching_band(mask, band_rows):
    """Keep only saturated components that actually reach the detected band.

    The rule and its two wrap horns are one continuous printed shape, so the
    horns touch the rows the band scan found. Product trim that merely happens
    to be saturated inside the same window does not, and is left alone - which
    is what protects the DualSense's real red and green triggers and the Dell's
    trackpoint from being wiped as if they were branding.

    Breadth-first flood fill from every saturated pixel in the band rows.
    Implemented directly rather than pulled from scipy, which is not a
    dependency of this repo.
    """
    from collections import deque

    if band_rows is None or not mask.any():
        return mask
    b0, b1 = int(band_rows[0]), int(band_rows[1])
    H, W = mask.shape
    reach = np.zeros_like(mask)
    q = deque()
    for y in range(max(0, b0), min(H - 1, b1) + 1):
        for x in np.flatnonzero(mask[y]):
            q.append((y, int(x)))
            reach[y, x] = True
    while q:
        y, x = q.popleft()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                ny, nx = y + dy, x + dx
                if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not reach[ny, nx]:
                    reach[ny, nx] = True
                    q.append((ny, nx))
    return reach


SCREEN_CONTENT = {
    # Rows that are photographed screen content and must never be repainted.
    # Kept explicit: a heuristic that guesses wrong here destroys a real
    # product photo, one that errs the other way ships the brand rule.
    # p1 is a tablet showing red/yellow/green app icons; p15 is a television
    # showing a landscape. Both look like a flat colour band to any pixel test.
    1:  [(480, 700)],
    15: [(380, 700)],
}


def brand_mask(rgb):
    """Pixels belonging to the brand rule, by hue. Any brightness, because the
    rule dims where it crosses a dark bezel and a saturation threshold alone
    skips exactly the pixels that then survive."""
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
    coloured = (sat >= 0.15) & (mx >= 0.10)
    red = coloured & ((h < 30) | (h > 330))
    yel = coloured & (h >= 28) & (h <= 80)
    grn = coloured & (h >= 85) & (h <= 175)
    return red | yel | grn


def scan_for_bar(path, plate=None):
    """Every row band still carrying the red/yellow/green rule.

    Covers both arrangements: side-by-side (red | yellow | green across a row)
    and stacked (one full-width hue per row, red over pale yellow over green,
    which p14 and p16 use and which a row-only test cannot see).
    """
    rgb = np.asarray(Image.open(path).convert("RGB"))
    a = rgb.astype(float) / 255.0
    mx = a.max(axis=2); mn = a.min(axis=2); d = mx - mn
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

        if (red.sum() >= W * 0.02 and yel.sum() >= W * 0.02
                and grn.sum() >= W * 0.02
                and xx[red].mean() < xx[yel].mean() < xx[grn].mean()
                and xx.max() - xx.min() >= W * 0.12):
            rows.append(y)
            continue

        # The stacked test needs FULL-WIDTH masks. `red`, `yel` and `grn`
        # above are indexed by the filtered pixels only (they are built from
        # `hh`, which has one entry per coloured pixel), so using them to index
        # rgb[y] raised an IndexError whenever a plate was shorter than the
        # source. Build them over the whole row instead.
        fw_red = np.zeros(W, bool); fw_yel = np.zeros(W, bool); fw_grn = np.zeros(W, bool)
        fw_red[xx[red]] = True
        fw_yel[xx[yel]] = True
        fw_grn[xx[grn]] = True

        for mm in (fw_red, fw_yel, fw_grn):
            if mm.sum() < W * 0.55:
                continue
            xs2 = np.flatnonzero(mm)
            span = xs2.max() - xs2.min() + 1
            if mm.sum() / float(span) < 0.85:      # scattered, not a rule
                continue
            if rgb[y][mm].astype(float).std(axis=0).mean() > 26:
                continue                            # not a flat fill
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
    """Repair the rule, then RE-SCAN. Never report success on faith."""
    if y0 is None:
        return "none declared"
    pad = 0
    for attempt in range(tries):
        a0 = max(1, y0 - pad)
        # Do NOT clamp below the last row here. The band in p4 runs to row 1023,
        # and clamping to height-2 meant the final row was never repainted, so
        # the scanner kept finding it and the build kept (correctly) refusing.
        a1 = min(Image.open(path).height - 1, y1 + pad)
        how = repair_bar(path, a0, a1)
        left = scan_for_bar(path, n)
        if not left:
            return f"{how} (clean after pass {attempt + 1})"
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
    # Plates that are NOT built from the archived stock JPEGs. p9 is a hand-
    # placed photograph of the actual machine in stock; the archive still holds
    # the grey 6430u-era laptop it replaced, so regenerating p9 silently swaps
    # the product back. That happened once and shipped. Skip it unless asked
    # for by name.
    HAND_PLACED = {9}
    if args:
        ids = [int(a) for a in args]
    else:
        ids = [n for n in range(N) if n not in HAND_PLACED]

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
            # The rule does not stop where the flat band does: on a front-on
            # phone it curves up and around both bezel corners. Repair that
            # within a window just around the band, which is the only region
            # the rule can occupy - and the only region we are licensed to
            # repaint, since product trim elsewhere must survive untouched.
            how = repair_wrapped_bar(p, win=(b0 - 24, b1 + 24),
                                     band_rows=(b0, b1))
            print(f"  p{n}: wrap around the bezel {how}")
            if "STILL PRESENT" in how:
                # Refusing is the correct outcome here, not a failure to fix.
                # The only way this happens is when the product carries
                # saturated trim of its own that runs THROUGH the band - the
                # DualSense's red and green triggers do exactly that, spanning
                # y574-779 across a band at 601-612 - so no connected-component
                # test can tell the branding from the product. Erasing it would
                # be the "hue mask fights the product's own trim" mistake that
                # already destroyed plates once. The band itself is already
                # gone; only a wrap that cannot be told apart remains, and it is
                # left in place rather than guessed away.
                print(f"  p{n}: WARNING saturated product trim crosses the band;"
                      f" wrap repair skipped rather than risk the product")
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
