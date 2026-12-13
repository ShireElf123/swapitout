# Targeted image repair — evidence

Scope: the targeted repair brief only. No redesign, no product data, pricing,
stock or navigation changes, and no image that was already correct was touched.

Branch `arena/7cdcad06-swapitout`, branched from `644b540`.

---

## 1. The brief's findings vs. what the repository actually contained

Every claim was measured before anything was changed. `tools/audit_plates_extra.py`
**does not exist** in this repository, so no result is reported from it.

| Asset | Brief said | Measured in the repo | Action |
|---|---|---|---|
| p5 | smudge; 6.7% H / 5% V off centre | dx 2.45%, dy 2.50%; left 290 / right 241; background pure 255 | **none** — clean |
| p11 | smudge; L 15% / R 30% | dx 0.00%; left 302 / right 302 | **none** — clean |
| p12 | rainbow strip; smudge; poor separation | 0 saturated px; dx −0.2% | **none** — clean |
| p13 | washed out; 47% above / 33% below | body 236–252 against a 255 field (real); centring fine | **regenerated** |
| cat-tablets | 6.2° top-edge slope | top edge −5.95°, bottom edge +6.33°; left edge 0.38° | **background repaired, geometry kept** (see §4) |
| p7 | 3.8% too high; shadow smudge | dy 2.6%; saturated px are the SonicGear accent (a product feature) | **none** — clean |
| p17 | inspect | dx −0.05%, dy 1.1% | **none** — clean |
| cat-phones | inspect | centred, clean | **none** |
| ad5 | Xbox cropped | genuinely cut off at both ends | **replaced** |
| ad9 | rebuild for mobile | see §5 | **rebuilt + container fix** |
| hero0–3 | banding; mobile art direction | hero0 and hero3 banded; hero1/hero2 did not | **hero0, hero3 dithered** |

The brief's numeric offsets for p5, p11, p13 and p7 do not match this revision.
They are stale, so the numbers were not "corrected" into place.

---

## 2. Regenerated assets

| Asset | Why | Detail |
|---|---|---|
| `images/p13.webp` | Console body read 236–252 against 255 — a white console on a white card with almost no edge definition. | Fresh render, horizontal three-quarter view to match the catalogue, accurate Xbox One S details (perforated top grille, black disc slot, XBOX wordmark), no floor shadow. |

Rejected renders, and why: upright orientation (breaks the horizontal
consistency of the set); correct angle but the stock floor shadow survived
(`make_plates` recentres on the product, so a shadow left of it shifts the whole
plate); a solid black fan disc (inaccurate hardware).

**A second defect was found during the rebuild.** The render's own background
was not uniform — a smooth vignette fell to 239 in the lower right, close
enough to the plate tone that `leak_tolerance` stopped at 5 and `flatten` left
that block uncorrected. It shipped as a visible hard-edged grey rectangle behind
the console. Fixed by flattening the render's background with a local-gradient
flood *before* `make_plates`; that follows a slow vignette but stops at the
product edge.

Whitening a generated plate's background by flood-fill or by bounding box was
tried and rejected: both eat the console's near-white top surface.

## 3. Background repairs (no regeneration)

| Asset | Defect | Method |
|---|---|---|
| `images/cat-tablets.webp` | Hard-edged grey slab at 250–253 with speckle above and left of the tablet, against a 255 field. | Flood restricted to ≥238 (the tablet's brightest pixel is 234, so the mask cannot enter the product), value-ramped lift to 255, gated by distance from the product so the anti-aliased outline is untouched, contact-shadow band excluded. Result: 0 product pixels below 236 changed; contact shadow mean 250.9 → 250.9. |

## 4. cat-tablets: why the tilt was NOT deskewed

The brief lists a 6.2° top-edge slope. Measurement shows the slope is real 3D
perspective, not a crooked scan:

- top edge **−5.95°**, bottom edge **+6.33°** — they *diverge* rightward, which is
  a vanishing point on the left, not a rotation;
- left edge **0.38°** — already vertical.

Deskewing would rotate the whole tablet and *crook* the edge that is currently
straight. It also matches its siblings: all eight category plates are 900×900
at 85.8–88.0% fill with margins within 2 px of each other; cat-tablets sits at
87.4%, 112/112 left/right.

## 5. Advertising assets

| Asset | Defect | Change |
|---|---|---|
| `images/ad5.jpg` | The Xbox One S ran out of frame on the left and its rear corner was clipped on the right — the ad was selling half a console. No crop or reposition could recover margin that was never in the source. | Replaced with a new 600×1440 photograph built to the slot: same white Xbox One S, three-quarter angle, dark stone counter, dusty red brick wall, warm side light. Console fully inside frame; upper two-thirds deliberately empty wall for the copy. Verified in the real banner geometry (320×640 gives 0 px horizontal crop), not just at the asset's aspect. |
| `images/ad9m.jpg` | **New mobile art direction.** | Portrait companion to the wide banner: accessories in the upper half, empty tabletop below for the copy. See §6. |

Slot audit unchanged: ad5 600×1440 = 0.42:1 (wants 0.42:1, drift 0%); ad9
5.90:1 (wants 6.16:1, drift 4%, within tolerance).

## 6. ad9 — two defects, measured in the browser

Browser measurements of the banner's box: **1.43:1 at 360px → 3.07:1 at 768 →
4.88:1 at 1024 → 7.39:1 at 1440**. A five-fold aspect swing from one asset.

1. **The "CLEARANCE" kicker was clipped on every desktop width.** The box was
   170px tall at 1440+ but the copy block needs about 194px. The card now takes
   its height from its own content (`clamp(196px, 15vw, 224px)`). Only `.rad`
   changed.
2. **Mobile reused the desktop crop.** At 1.43:1, `cover` threw away two thirds
   of the frame and dropped the headline onto the watch face and power bank.
   `rowAd` now emits a `<picture>` with a 767.98px breakpoint serving the
   portrait asset on phones and the wide frame above; the fallback `<img>` is
   still the desktop file. The scrim goes vertical on mobile, because a
   left-to-right gradient is meaningless at 1.43:1 — that was the direct cause
   of white text over a lit watch face.

Supporting fixes this needed: `.rad .ph picture{display:block;height:100%}`
(`<picture>` is inline by default, so the img's `height:100%` collapsed and the
banner painted as a flat scrim with no photograph), and `build.js` now inlines
`ad\d+m?` so the portrait asset is embedded like every other.

## 7. Hero banding

| Asset | Measured | Action |
|---|---|---|
| hero0 | 18 empty histogram levels; 23.9% of vertical runs in the table area ≥6px; steps visible at 1:1 | **dithered** — mean plateau run 4.82 → 3.66px, ≥6px runs 23.9% → 18.9%, max change 12 levels, laptop structure untouched |
| hero3 | 21.8% of runs ≥6px; horizontal steps visible at 1:1 in the wall | **dithered** — mean run 6.11 → 4.22px, p95 24 → 13px |
| hero1 | row-profile steps all ≤0.33 levels | **none** — nothing to dither |
| hero2 | long runs are the photograph's own bokeh; before/after indistinguishable amplified | **none** |

Two smoothing approaches were tried first and both made it **worse**, which is
why the fix is dither:

- a plain blur softened the laptop's screen border, keyboard and contact edge —
  the diff lit up exactly the detail that matters;
- an edge-preserving box average *lengthened* the plateaus (4.82 → 6.45px),
  because averaging a quantised ramp does not invent intermediate values.

## 8. Hero container fix (found while measuring)

When the hero stacks (photo band above a dark copy panel), the card is taller
than its slide — measured 557px against 510px at 768, 512 against 465 at 360.
Both were painted white there, so the exposed 45px seam printed as a **white
strip** across the bottom of the hero. Pre-existing on `main`, not introduced by
this pass. Fixed with two rules scoped to the stacked layout. This is the only
layout change in the whole pass, and only for the hero card.

---

## 9. Audit, before and after

`audit/baseline-audit.txt` is the full `npm run audit:all` output before any
correction; `audit/after-audit.txt` is the same run afterwards. A line-by-line
`diff` of the two files returns **exactly one changed line**:

```
14c14
< p13.webp: ok  fill 88.0%  ring 255/std 0.00
---
> p13.webp: ok  fill 85.7%  ring 255/std 0.00
```

That is the intended consequence of replacing p13's photograph, and it still
passes. Nothing else moved - no width, ratio, drift, contrast or reference
count changed anywhere in the run. Both runs are green:

```
audit-plates:   all 18 plates are pure white, evenly filled and consistent
audit-centre:   all 18 products sit centred in their plates
audit-gallery:  all 3 gallery angle(s) show their own product
audit-origin:   all 10 absolute references and both crawler files agree
audit-ads:      all 6 banners match their slot
audit-crop:     18/18 safe at 212px — nothing clipped
audit-head:     document head is complete
audit-images:   every image fills its box, no undefined/NaN in text
audit-contrast: 24 banner text blocks meet WCAG AA
verify-images:  OK — 27 referenced keys, all 46 resolved (0 as files, 46 inline)
```

p13's fill reads 85.7% where every other plate is 87.7–88.2% — the single
changed line in the diff. It passes the plate audit and is the honest fill of
the new photograph, not a regression: the Xbox is a squat object whose
silhouette is wider than tall, so the same 88% target on the long edge leaves a
slightly lower area fill. It is listed again in §12 as a known difference.

**A green audit is not sufficient**, so every corrected asset here was also
looked at at full size, and the built `index.html` was decoded back out and
inspected rather than the source file.

## 10. Browser verification at six widths

Real Chromium renders of the built page at **360, 390, 768, 1024, 1440 and
1920px**. Screenshots in `audit/evidence/` (`hero-*.jpg`, `ad9-*.jpg`, `ad5-*.jpg`,
`full-*.jpg`, stored at half resolution to keep the repository light), geometry
in `audit/evidence/report.json`.

Across all six widths:

- **0 broken images** (65 `<img>` elements, every one with `naturalWidth > 0`);
- **no horizontal overflow** — `documentElement.scrollWidth` equals
  `innerWidth` at every width;
- hero seam dark at every width, copy on the panel and never over the
  photograph;
- ad9: mobile serves the 928×1152 portrait at 4:5, desktop the 2360×400 wide
  frame, kicker fully visible at all six;
- ad5: console fully inside the frame in the real 300×397 banner box.

## 11. Behaviour deliberately left alone

- p5, p11, p12, p7, p17, cat-phones: measured clean against the current files.
  Reported rather than "fixed", because changing a correct image is a defect of
  its own.
- hero1, hero2: no visible quantisation.
- cat-tablets geometry: real perspective (§4).
- ad1, ad2, ad3: dimensions preserved, not touched.
- The red/yellow/green rule was not removed anywhere, and no product data,
  pricing, stock, navigation or mock-up product was altered.

## 12. Remaining known defects

- `p13` fill is 85.7% where the catalogue sits at ~88%. Visually consistent —
  the console is squat — but it is the one plate that differs.
- `ad9`'s wide desktop frame is 5.90:1 against a 6.16:1 slot, a 4% drift that
  `object-position:78%` absorbs. It is inside tolerance but not exact.
- `cat-tablets`'s background is now clean, but the photograph itself is a
  rendered mock-up with visible top-edge perspective. That is the asset, not a
  defect this pass introduced or could remove without replacing the product shot.
- The brief's reference to `tools/audit_plates_extra.py` cannot be satisfied:
  the file is not in this repository.
