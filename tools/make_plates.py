#!/usr/bin/env python3
"""
Build every product plate the way a marketplace builds it: the product on a
perfectly even white field, at a constant visual weight.

WHY WHITE, AND NOT A CUT-OUT
----------------------------
We researched this properly and the answer is conditional, not a matter of
taste:

  * a marketplace / grid that is itself white wants a white-plate JPEG;
  * a transparent master is the right asset when the same picture must sit on
    several *different* backgrounds (dark hero panels, pastel promo tiles);
  * Google Merchant Center warns that a cut-out of a white or cream product can
    be rendered on black — the Xbox One S here is exactly that case;
  * and a white product on a white background cannot be keyed by luminance at
    all, so any cut-out of it is a guess.

Every surface this storefront actually puts a product picture on is white or
near-white: the product card, the gallery stage, the thumbnail strip, the
category chip, the category rail. So a cut-out buys nothing here — and it is
what has been costing us: the old `mix-blend-mode:multiply` trick used the
white matte as a mask, which turns light bodies grey over any non-white
backdrop and returns a black rectangle over dark ones. That is the "see
through / washed out" look.

So: white plate, white surfaces, no blend modes. What makes the plate
invisible is not transparency — it is that the plate and the surface behind it
are the *same measured white*. That is what this script guarantees.

WHY NOT JUST SHIP THE STOCK PHOTO
---------------------------------
Because the stock photos are not the same white. Measured border values on the
current set: 255, 254, 248, 247, 239 — and the Xbox bed carries a visible grey
vignette. Dropped onto a #fff card, each one becomes a faint grey box. So each
plate is white-balanced against its own background:

  1. sample the plate colour from the border ring;
  2. flood from the border at that colour to find the true background;
  3. fit a smooth quadratic surface per channel through the background samples
     — this removes the studio vignette and any colour cast, which a flat
     multiply cannot;
  4. divide the image by that surface and scale so the background lands on 255;
  5. crop to the product silhouette and re-fit it to a constant fill.

Usage:  python3 tools/make_plates.py [images/pN.webp ...]
"""
import sys, glob, os
from collections import deque

import numpy as np
from PIL import Image, ImageFilter

OUT = 1000           # working canvas; tools/build.js downscales to 900
FILL = 0.88          # product occupies 88% of the longest side
PAD = 0.03           # and never comes closer than 3% to the frame


def plate_colour(rgb):
    """Most common colour in a border ring — what the product stands on."""
    h, w, _ = rgb.shape
    ring = np.concatenate([
        rgb[0:3, :, :].reshape(-1, 3), rgb[h - 3:h, :, :].reshape(-1, 3),
        rgb[:, 0:3, :].reshape(-1, 3), rgb[:, w - 3:w, :].reshape(-1, 3)])
    q = (ring // 8 * 8)
    vals, counts = np.unique(q, axis=0, return_counts=True)
    modal = vals[counts.argmax()].astype(np.float32)
    # Return the *mean of the real pixels* in the modal bucket, not the
    # bucket's lower edge. Quantising to //8*8 reported a 255-white plate as
    # 248, i.e. seven levels off, which silently made every downstream
    # tolerance useless.
    near = np.abs(ring.astype(np.float32) - modal).max(axis=1) <= 8
    if near.any():
        return ring[near].mean(axis=0).astype(np.float32)
    return modal


def leak_tolerance(rgb, mask, bg):
    """How close to the plate colour a pixel may be and still count as
    background.

    This has to be adaptive, and getting it wrong is how a white product gets
    eaten. The Xbox One S plate samples as #f0f0f0 while its perforated top
    panel sits at #f6f8f8 — *brighter* than its own background. A fixed
    tolerance therefore walks straight through the vents and deletes the
    machine.

    So we start tight and widen only while each extra step keeps finding
    genuine background: newly flooded pixels must stay flat and stay on the
    plate's own tone. The first step that pulls in anything different — the
    panel, a shadow, an edge — is rejected and the previous tolerance kept.
    """
    prev = None
    for tol in (3, 4, 5, 6, 7, 8, 10, 12, 14, 16, 18, 20, 24):
        m = background_mask(rgb, bg, tol)
        if prev is None:
            prev = (m, tol)
            continue
        added = m & ~prev[0]
        n = int(added.sum())
        if n < 40:                      # nothing new: tolerance has plateaued
            return m, tol
        px = rgb[added].astype(np.float64)
        # the plate's own tone, allowing for a gentle studio vignette
        if px.std() > 5.0 or np.abs(px.mean(axis=0) - bg).max() > 6.0:
            return prev                  # this step started eating the product
        prev = (m, tol)
    return prev


def background_mask(rgb, bg, tol=26):
    """The outer background: pixels near the plate colour *connected to the
    border*. Connectivity is what stops a light product from being eaten from
    the inside — its pixels match the plate colour but are not reachable from
    the edge without crossing a silhouette."""
    d = np.abs(rgb.astype(np.int16) - bg.astype(np.int16)).max(axis=2)
    cand = d <= tol
    h, w = cand.shape
    seen = np.zeros((h, w), bool)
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


def flatten(rgb, mask, bg):
    """Divide out the background's slow shading (vignette, colour cast) so the
    field behind the product is an even 255 everywhere.

    A single flat multiply — what we were doing before — leaves the vignette
    in place: the corners stay 246 while the centre is 255, and that grey
    corner is the box you see on a white card. A quadratic surface fit absorbs
    the gradient instead, so the plate edge disappears into the surface."""
    h, w, _ = rgb.shape
    ys, xs = np.mgrid[0:h, 0:w]
    X = np.stack([np.ones_like(xs), xs, ys, xs * xs, xs * ys, ys * ys], -1).astype(np.float64)
    X = X.reshape(-1, 6)

    # subsample the background to keep the least-squares fit cheap
    idx = np.flatnonzero(mask.reshape(-1))
    if idx.size > 60000:
        idx = idx[:: max(1, idx.size // 60000)]
    A = X[idx]
    src = rgb.reshape(-1, 3).astype(np.float64)[idx]

    field = np.empty((h * w, 3), np.float64)
    for c in range(3):
        coef, *_ = np.linalg.lstsq(A, src[:, c], rcond=None)
        field[:, c] = X @ coef
    field = field.reshape(h, w, 3)
    # a bad fit (product covers most of the frame) must not blow the image out
    floor = float(bg.min()) * 0.55
    field = np.clip(field, floor, 255.0)

    # Correct the BACKGROUND to a measured 255 and leave the PRODUCT exactly
    # as photographed. Two reasons, and both were bugs we shipped:
    #   * dividing a low-contrast surface by an interpolated field amplifies
    #     its own noise, which is what made the Xbox's perforated top panel
    #     blotchy;
    #   * forcing the whole frame toward white destroys the very contrast a
    #     white console needs. Left alone, the panel sits at ~238 against a
    #     255 field — that 17-level step IS the edge definition.
    gain = 255.0 / field
    corrected = rgb.astype(np.float64) * gain
    w = mask.astype(np.float64)[..., None]
    # feather the seam by a few pixels so the boundary is not a hard cut
    wimg = Image.fromarray((w[..., 0] * 255).astype(np.uint8), "L")
    wimg = wimg.filter(ImageFilter.GaussianBlur(4))
    w = (np.array(wimg, np.float64) / 255.0)[..., None]

    out = rgb.astype(np.float64) * (1.0 - w) + corrected * w
    return np.clip(out, 0, 255)


def soft_white_point(a, knee=250.0):
    """Lift the top of the range to pure white WITHOUT stepping the gradient.

    This replaces a hard clip that did `a[a.min(axis=2) >= 246] = 255`. On a
    product whose own body is near-white that is a quantisation straight across
    the product: on the iPhone's glass bezel it collapsed 35% of the pixels to
    255 in a single step, and the result read as a blocky, posterised smear. It
    shipped that way on every plate whose background measured >=250, which is
    most of the catalogue - and it was mistaken for compression noise, then for
    a bad resize, before the clip was found.

    A white point should compress the range smoothly, not cut it. Everything at
    or below `knee` is untouched; above it, pixels ramp up to 255 along a
    smoothstep, so the gradient stays monotonic and no pixel gains a neighbour
    it did not have. The knee sits at 250 rather than 246 deliberately: the
    stock haze this is meant to remove lives at 247-249, while product bodies
    that are genuinely white begin at 246 and must keep their modelling.
    """
    a = a.astype(np.float64)
    lo = a.min(axis=2, keepdims=True)
    t = np.clip((lo - knee) / max(1e-6, (255.0 - knee)), 0.0, 1.0)
    t = t * t * (3.0 - 2.0 * t)          # zero slope at the knee: no seam
    return np.clip(a + (255.0 - a) * t, 0, 255)


def silhouette(arr):
    """Bounding box of the solid product, at a threshold that has stopped
    eating haze.

    A single threshold cannot work across this set. p13 carries an Xbox with a
    very soft studio shadow that touches 247 at its fringe; p11's whole plate
    is 247 grey, so its haze survives even a 248 cut. Tightening until the box
    stops shrinking leaves the object itself, which is what we actually want
    to fill the frame. tools/audit-plates.js measures the same way, so the
    generator and the audit cannot drift apart again.
    """
    a = np.asarray(arr)
    g = a.mean(axis=2) if a.ndim == 3 else a.astype(np.float64)
    prev = None
    for t in (250, 248, 246, 244, 242, 240):
        ys, xs = np.where(g < t)
        if ys.size == 0:
            break
        cur = (xs.min(), ys.min(), xs.max(), ys.max())
        if prev is not None:
            if abs(max(cur[2] - cur[0], cur[3] - cur[1])
                   - max(prev[2] - prev[0], prev[3] - prev[1])) <= 3:
                return prev
        prev = cur
    return prev


def solid_box(arr, t=170):
    """Bounding box of the actual product body, ignoring its soft shadow.

    `silhouette()` deliberately runs a loose threshold so the crop includes the
    studio shadow, which is what makes the plate look like a photograph rather
    than a sticker. But that same looseness is why several products ended up
    off centre: p5 and p11 carry a reflection that extends well to the right of
    the phone, so the crop was centred on shadow-plus-phone and the phone
    itself sat at 33% and 35% of the width. Measured by eye that reads as a
    product jammed against the left edge with dead space beside it.

    The product body is unambiguously dark - no shadow in this catalogue goes
    below 170 - so a strict threshold isolates it exactly.
    """
    a = np.asarray(arr)
    g = a.mean(axis=2) if a.ndim == 3 else a.astype(np.float64)
    ys, xs = np.where(g < t)
    if ys.size == 0:
        return None
    return xs.min(), ys.min(), xs.max(), ys.max()


def recentre(canvas):
    """Centre the plate on the product body, discarding the stock reflection.

    Three approaches were tried before this one, and the failures are the
    reason it looks the way it does:

    1. TRANSLATION. Sliding the product to the middle drove the stock floor
       reflection into the frame border; `audit-plates.js` failed the plate for
       a border reading 247 instead of 255, which is correct - that is a grey
       smudge on a white card. Clamping the slide protected the border and left
       the product off centre, i.e. it did not fix the defect at all.

    2. SYMMETRIC CROP ALONE. Needs its square to fit inside the canvas. p5 and
       p11 sit at 33% of the width, the square fell under 40% of the frame, and
       the routine declined to act - which is why those plates stopped changing.

    3. PAD, THEN CROP. Centring is then arithmetic, and it did put both phones
       at exactly 50.0%. But padding shrinks the subject, the re-fit needed to
       recover the fill pushed the reflection back over the border, and the
       plate failed again. The reflection and a centred product simply cannot
       both fit.

    So: crop to the product's own box, with a small margin, and rebuild the
    square from that. The reflection is asymmetric debris inherited from the
    stock photograph; the product is the subject. This is the only variant that
    satisfies centring, fill and border cleanliness at the same time.
    """
    box = solid_box(canvas)
    if box is None:
        return canvas, 0.0, 0.0
    x0, y0, x1, y1 = box
    w, h = canvas.size
    cx = (x0 + x1 + 1) / 2.0
    cy = (y0 + y1 + 1) / 2.0
    if abs(cx - w / 2.0) <= w * 0.01 and abs(cy - h / 2.0) <= h * 0.01:
        return canvas, 0.0, 0.0

    # a margin so the product never sits flush against the crop, scaled to the
    # product's own size rather than the frame
    pw = x1 - x0 + 1
    ph = y1 - y0 + 1
    m = int(round(max(pw, ph) * 0.06)) + 2
    l = max(0, x0 - m)
    t = max(0, y0 - m)
    r = min(w, x1 + m)
    bt = min(h, y1 + m)
    crop = canvas.crop((l, t, r, bt))

    # square it on white, then scale to the same fill the rest of the script uses
    side = max(crop.size)
    sq = Image.new("RGB", (side, side), (255, 255, 255))
    sq.paste(crop, ((side - crop.width) // 2, (side - crop.height) // 2))

    # Fit to the same FILL the rest of the script targets, measured the same
    # way `audit-plates.js` measures it: the SILHOUETTE, shadow included. Fitting
    # the body instead overshoots to 93% because the reflection is counted by
    # the audit but was not in the denominator. Two passes converge.
    out = Image.new("RGB", (w, h), (255, 255, 255))
    out.paste(sq, ((w - side) // 2, (h - side) // 2))
    for _ in range(3):
        b = silhouette(np.array(out))
        if b is None:
            break
        cur = max(b[2] - b[0] + 1, b[3] - b[1] + 1)
        k = (FILL * w) / float(cur)
        if 0.995 < k < 1.005:
            break
        k = min(k, 1.25)
        nw = max(1, int(round(w * k)))
        nh = max(1, int(round(h * k)))
        scaled = out.resize((nw, nh), Image.LANCZOS)
        out = Image.new("RGB", (w, h), (255, 255, 255))
        out.paste(scaled, ((w - nw) // 2, (h - nh) // 2))
    return out, cx - w / 2.0, cy - h / 2.0

def feather_edges(canvas, band=30):
    """Fade only the SHADOW near the frame edge, never the product.

    The stock photographs carry a long soft floor reflection. Sliding the plate
    so the product is centred drives that reflection into the frame border, and
    `audit-plates.js` - correctly - refuses a plate whose border is not pure
    white: the difference is only 247-251 out of 255, invisible to a reader but
    a visible grey smudge on a white card.

    A blanket feather was tried first and failed two ways: it pulled the fill
    down to 83% (it was eating the shadow that the fill measurement counts) and
    it still left 254 rather than 255 once the webp encoder had been through
    it. So the ramp is applied per pixel, and only to pixels that are NOT part
    of the product body and lie within `band` of an edge. The product itself is
    never touched, so the fit is unchanged, and what fades is only the soft
    out-of-focus reflection that has no business reaching the frame.
    """
    a = np.array(canvas).astype(np.float64)
    h, w, _ = a.shape
    band = min(band, h // 6, w // 6)
    if band <= 0:
        return canvas

    g = a.mean(axis=2)
    body = g < 200                     # product plus its darker shadow core
    body = np.asarray(Image.fromarray((body * 255).astype(np.uint8), "L")
                      .filter(ImageFilter.MaxFilter(9))) > 127

    yy = np.minimum(np.arange(h), np.arange(h)[::-1])[:, None]
    xx = np.minimum(np.arange(w), np.arange(w)[::-1])[None, :]
    d = np.minimum(yy, xx).astype(np.float64)
    t = np.clip(d / float(band), 0.0, 1.0)[:, :, None]
    t = np.where(body[:, :, None], 1.0, t)      # product is exempt
    a = a * t + 255.0 * (1.0 - t)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")

def make(src, dst):
    if os.path.abspath(src) == os.path.abspath(dst):
        im0 = Image.open(src)
        if im0.size != (1024, 1024):
            raise SystemExit(
                f"{src} is {im0.size[0]}x{im0.size[1]} — that is an output of this "
                "script, not a source photo. Re-running it would process an "
                "already-processed plate and make it slowly worse. Restore the "
                "stock photos first.")
    im = Image.open(src)
    if im.mode != "RGB":
        b = Image.new("RGBA", im.size, (255, 255, 255, 255))
        im = Image.alpha_composite(b, im.convert("RGBA")).convert("RGB")
    rgb = np.array(im)

    bg = plate_colour(rgb)
    mask, tol = leak_tolerance(rgb, None, bg)
    # A perforated panel on a light plate is, pixel by pixel, within tolerance
    # of the background — so a raw flood punches thousands of one-pixel holes
    # through the vents and the machine looks speckled and half eaten. Opening
    # the mask (erode, then dilate) removes any background blob thinner than
    # the structuring element while leaving the real background, which is
    # large and connected, exactly where it was.
    mimg = Image.fromarray((mask * 255).astype(np.uint8), "L")
    mimg = mimg.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))
    mask = np.array(mimg) > 127
    print(f"    plate {bg[0]:.0f}  tolerance {tol}  background {mask.mean()*100:.0f}%")

    flat = flatten(rgb, mask, bg)

    # Silhouette bbox, measured the same way tools/audit-plates.js measures it:
    # any pixel meaningfully off white. Using the mask's complement instead was
    # subtly wrong — the opened mask leaves a thin unpainted rim, so the crop
    # came out wider than the object and p13 landed at 82% fill while the
    # audit, which looks at real ink, saw something else.
    box = silhouette(flat)
    if box is None:
        return None
    x0, y0, x1, y1 = box[0], box[1], box[2] + 1, box[3] + 1
    img = Image.fromarray(flat.astype(np.uint8), "RGB").crop((x0, y0, x1, y1))

    pw, ph = img.size
    k = (FILL * OUT) / float(max(pw, ph))
    nw, nh = max(1, int(round(pw * k))), max(1, int(round(ph * k)))
    img = img.resize((nw, nh), Image.LANCZOS)

    canvas = Image.new("RGB", (OUT, OUT), (255, 255, 255))
    ox, oy = (OUT - nw) // 2, (OUT - nh) // 2
    canvas.paste(img, (ox, oy))

    # NOTE: no synthetic shadow. We tried one — an ellipse plus a blurred
    # silhouette — and it fought the real product photography: several stock
    # shots already carry their own floor reflection (p11, p12, p17), so the
    # result was two shadows in different places, plus a bbox that included
    # the stock reflection and pushed the product off centre. Real plates keep
    # their own treatment; all this script does is make the field behind them
    # a uniform, measured white.

    # ---- white point ----------------------------------------------------
    # Several of these stock photographs carry a faint horizontal studio haze
    # (p11 has a band at 247-249 spanning the whole frame, well above the
    # background tolerance, so the flood never sees it). Left in, it reads as
    # a dirty grey stripe across the card and it also confuses every
    # silhouette measurement. Clipping the top of the range to pure white is
    # the standard Levels white-point move: it removes haze and leaves the
    # product alone, because nothing solid in the product sits above 246.
    if bg.min() >= 250:
        canvas = Image.fromarray(
            soft_white_point(np.array(canvas)).astype(np.uint8), "RGB")

    # ---- fit correction -------------------------------------------------
    # The stock photo carries a soft shadow around the product. Resampling
    # spreads that halo, so the silhouette measured *after* scaling is a few
    # per cent larger than the one we scaled to. Left alone, that is why p13
    # landed at 81% where the target was 88%. Measure the finished plate and
    # correct once; the audit measures exactly this, so it converges.
    for _ in range(3):
        box = silhouette(np.array(canvas))
        if box is None:
            break
        side = max(box[2] - box[0] + 1, box[3] - box[1] + 1)
        ratio = (FILL * OUT) / float(side)
        if 0.995 < ratio < 1.005:
            break
        nw2 = max(1, int(round(canvas.width * ratio)))
        nh2 = max(1, int(round(canvas.height * ratio)))
        if max(nw2, nh2) >= OUT * 1.14:
            break                                  # never upscale into the frame
        scaled = canvas.resize((nw2, nh2), Image.LANCZOS)
        canvas = Image.new("RGB", (OUT, OUT), (255, 255, 255))
        canvas.paste(scaled, ((OUT - nw2) // 2, (OUT - nh2) // 2))

    # ---- centre on the product, not on its shadow ------------------------
    canvas, dx, dy = recentre(canvas)
    if dx or dy:
        print(f"    recentred on the product body (was {dx:+.0f}, {dy:+.0f} px off)")

    canvas.save(dst, "WEBP", quality=88, method=6)
    return nw, nh


if __name__ == "__main__":
    files = sys.argv[1:] or sorted(
        glob.glob(os.path.join("images", "p*.webp")),
        key=lambda p: int(os.path.basename(p)[1:-5]))
    for f in files:
        r = make(f, f)
        print(f"{os.path.basename(f):10} {'%dx%d' % r if r else 'FAILED'}")
