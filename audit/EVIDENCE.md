# Targeted image repair — evidence

Branch `arena/7cdcad06-swapitout`, branched from `644b540`. Baseline for every
comparison below is **`7a052d0`**, which is what is live in production.

Scope: the targeted repair brief only. No redesign, no product data, pricing,
stock or navigation changes, and no image that was already correct was touched.

---

## Read this first: what is what

This document separates three categories that must not be confused.

### A. DEFECTS CORRECTED — 5 images + 2 layout fixes

| # | Asset | Defect, as measured | Commit |
|---|---|---|---|
| 1 | `images/p13.webp` | Console body read 236–252 against a 255 field — a white console with almost no edge definition. Plus a hard-edged grey rectangle behind it. | `2e1898b` |
| 2 | `images/cat-tablets.webp` | Hard-edged grey slab at 250–253 with speckle, above/left of the tablet, against a 255 field. | `555bd05` |
| 3 | `images/hero0.webp` | 18 empty histogram levels; 23.9% of vertical runs ≥6px; banding steps visible at 1:1. | `d4f1b7e` |
| 4 | `images/hero3.webp` | 21.8% of runs ≥6px; horizontal banding steps visible at 1:1 in the wall. | `6040748` |
| 5 | `images/ad5.jpg` | Xbox One S cut off at both ends — the ad sold half a console. | `1e8bdd9` |
| 6 | `images/ad9.jpg` + `images/ad9m.jpg` | "CLEARANCE" kicker clipped at 4 of 6 widths; mobile reused the desktop crop and put copy on the products. | `b48a8a1` |
| 7 | hero container CSS | 45px white strip under the stacked slide at 768–1024. **Layout, not image.** Isolated in its own commit. | `49661f8` |

### B. INVESTIGATED, NO DEFECT FOUND IN THIS REVISION — 6 images, NOT touched

These are in the brief, but the shipped files do not have the described defect.
Verified on the live `7a052d0` bytes. Changing a correct image is a defect of its
own, so they were left alone. **Evidence: `investigated-no-change.jpg`.**

| Asset | Brief claimed | Measured on the shipped file | Verdict |
|---|---|---|---|
| `p5` | smudge; 6.7% H / 5% V off centre | dx **+2.45%**, dy **+2.50%**; left 290 / right 241; background pure 255 | no defect |
| `p11` | smudge; L 15% / R 30% | dx **0.00%**, dy +2.30%; left **302** / right **302** | no defect |
| `p12` | rainbow strip; smudge | **0 saturated pixels**; dx −0.20%, dy 0.00% | no defect |
| `p7` | 3.8% too high; shadow smudge | dx 0.00%, dy +2.60%; saturated pixels are the **SonicGear accent stripe**, a product feature | no defect |
| `p17` | inspect only | dx −0.05%, dy +1.10% | no defect |
| `cat-phones` | inspect only | dx −0.06%, dy +0.67% | no defect |

The brief's numeric offsets do not match this revision. They are stale, so the
numbers were reported, not "corrected" into place.

### C. FOUND, DELIBERATELY NOT CHANGED — 3 items

| Item | Why not changed |
|---|---|
| `hero1`, `hero2` banding | Measured; no visible quantisation. hero1's largest row step is 0.33 levels. hero2's long runs are its own bokeh — before/after indistinguishable even amplified. |
| `cat-tablets` 6.2° "tilt" | Not a tilt. See §4 — deskewing would have crooked the one straight edge. |
| `ad5` at 1024px viewport | The tall banner is 0px tall in a 2px-tall grid row. **Pre-existing and identical in the baseline** — verified, not caused by this pass. Reported, not fixed, because it is a layout issue outside this brief. |

---

## 1. Images corrected

### p13 — regenerated (`2e1898b`)

Fresh render: horizontal three-quarter view to match the catalogue, accurate
Xbox One S details (perforated top grille, black disc slot, XBOX wordmark), no
floor shadow.

**A second defect was found during the rebuild.** The render's own background
was not uniform — a smooth vignette fell to 239 in the lower right, close enough
to the plate tone that `leak_tolerance` stopped at 5 and `flatten` left that
block uncorrected. It shipped as a visible hard-edged grey rectangle behind the
console. Fixed by flattening the render's background with a local-gradient flood
*before* `make_plates`; that follows a slow vignette but stops at the product edge.

Rejected renders: upright orientation (breaks horizontal consistency); correct
angle but the stock floor shadow survived (`make_plates` recentres on the
product, so a shadow left of it shifts the whole plate); a solid black fan disc
(inaccurate hardware).

Whitening a generated plate's background by flood-fill or by bounding box was
tried and rejected: both eat the console's near-white top surface.

### cat-tablets — background repaired (`555bd05`)

Flood restricted to ≥238 (the tablet's brightest pixel is 234, so the mask
cannot enter the product), value-ramped lift to 255, gated by distance from the
product so the anti-aliased outline is untouched, contact-shadow band excluded.
Result: **0** product pixels below 236 changed; contact shadow mean
250.9 → 250.9.

### hero0, hero3 — banding dithered (`d4f1b7e`, `6040748`)

| Asset | Before | After |
|---|---|---|
| hero0 | mean plateau run 4.82px, ≥6px runs 23.9%, 18 empty levels | 3.66px, 18.9%, max change 12 levels |
| hero3 | mean run 6.11px, p95 24px | 4.22px, p95 13px |

Two smoothing approaches were tried first and both made it **worse**, which is
why the fix is dither:

- a plain blur softened the laptop's screen border, keyboard and contact edge —
  the diff lit up exactly the detail that matters;
- an edge-preserving box average *lengthened* the plateaus (4.82 → 6.45px),
  because averaging a quantised ramp does not invent intermediate values.

Composition, crop and colour are unchanged in both — a re-encode of the same
frame, not a new photograph.

### ad5 — replaced (`1e8bdd9`)

New 600×1440 photograph built to the slot: same white Xbox One S, three-quarter
angle, dark stone counter, dusty red brick wall, warm side light. Console fully
inside frame, upper two-thirds deliberately empty wall for the copy. Verified in
the real banner geometry (320×640 gives **0 px horizontal crop**), not just at
the asset's own aspect.

### ad9 — mobile art direction (`b48a8a1`)

Browser measurements of the banner box: **1.43:1 at 360px → 3.07:1 at 768 →
4.88:1 at 1024 → 7.39:1 at 1440**. A five-fold aspect swing from one asset.

1. **Kicker clipped at 4 of 6 widths.** Box was 170px tall at 1440+ but the copy
   needs ~194px. The card now takes height from its content
   (`clamp(196px, 15vw, 224px)`). Only `.rad` changed.
2. **Mobile reused the desktop crop.** `rowAd` now emits a `<picture>` with a
   767.98px breakpoint serving the portrait asset on phones. The scrim goes
   vertical on mobile — a left-to-right gradient is meaningless at 1.43:1 and
   was the direct cause of white text over a lit watch face.

Supporting fixes: `.rad .ph picture{display:block;height:100%}` (`<picture>` is
inline by default, so the img's `height:100%` collapsed and the banner painted as
a flat scrim); `build.js` now inlines `ad\d+m?` so the portrait asset is embedded.

## 2. The 768px hero CSS fix — isolated (`49661f8`)

**This commit touches one file: `index.html`, CSS only, 27 insertions. No image
changes.** It is separate so it can be reviewed, or dropped, on its own.

When the hero stacks (photo band above a dark copy panel) the card is taller than
its slide — measured 557px against 510px at 768, 512 against 465 at 360. Both
were painted white, so the exposed 45px seam printed as a **white strip** across
the bottom of the hero. Pre-existing on `7a052d0`, visible in the "before"
column of `ba-hero-6widths.jpg`.

Fixed with two rules scoped to the stacked layout. This is the only layout change
in the whole pass.

> **To exclude it from a merge:** drop `49661f8`. Nothing else depends on it.
> `git revert --no-commit 49661f8` on top of the branch will do it cleanly.

## 3. cat-tablets: why the tilt was NOT deskewed

The brief lists a 6.2° top-edge slope. Measurement shows real 3D perspective:

- top edge **−5.95°**, bottom edge **+6.33°** — they *diverge* rightward, which is
  a vanishing point on the left, not a rotation;
- left edge **0.38°** — already vertical.

Deskewing would rotate the whole tablet and *crook* the edge that is currently
straight. It also matches its siblings: all eight category plates are 900×900 at
85.8–88.0% fill with margins within 2px of each other; cat-tablets sits at
87.4%, 112/112 left/right.

## 4. Audit, before and after

`audit/baseline-audit.txt` is the full `npm run audit:all` before any correction;
`audit/after-audit.txt` is the same run afterwards. A line-by-line `diff` returns
**exactly one changed line**:

```
14c14
< p13.webp: ok  fill 88.0%  ring 255/std 0.00
---
> p13.webp: ok  fill 85.7%  ring 255/std 0.00
```

That is the intended consequence of replacing p13's photograph, and it still
passes. Nothing else moved — no width, ratio, drift, contrast or reference count
changed anywhere in the run. Both runs are green:

```
audit-plates:   all 18 plates are pure white, evenly filled and consistent
audit-centre:   all 18 products sit centred in their plates
audit-bars:     no plate carries the brand rule (18 checked)
audit-tears:    no plate has a hole in the product (18 checked)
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
changed line. It passes and is the honest fill of the new photograph: the Xbox is
a squat object whose silhouette is wider than tall. Listed again in §6.

**A green audit is not sufficient**, so every corrected asset was also looked at
at full size, and the built `index.html` was decoded back out and inspected
rather than the source file.

## 5. Browser verification at six widths

Real Chromium renders of the built page at **360, 390, 768, 1024, 1440, 1920px**,
each rendered from **both** builds.

| File | What it shows |
|---|---|
| `ba-images-all-corrected.jpg` | Before/after for all 5 corrected images |
| `ba-hero-6widths.jpg` | Hero, before vs after, all 6 widths |
| `ba-ad9-6widths.jpg` | ad9 banner, before vs after, all 6 widths |
| `ba-ad5-5widths.jpg` | ad5 banner, before vs after, 5 widths (see §6) |
| `investigated-no-change.jpg` | The 6 assets with no defect, and their measurements |
| `hero-*.jpg`, `ad9-*.jpg`, `ad5-*.jpg`, `full-*.jpg` | Individual captures |
| `report.json` | Measured geometry per width |

Across all six widths:

- **0 broken images** — 65 `<img>` elements, every one with `naturalWidth > 0`;
- **no horizontal overflow** — `documentElement.scrollWidth` equals `innerWidth`;
- hero seam dark at every width; copy on the panel, never over the photograph;
- ad9: mobile serves the 928×1152 portrait at 4:5, desktop the 2360×400 wide
  frame, kicker fully visible at all six;
- ad5: console fully inside the frame in the real 300×397 banner box.

## 6. Remaining known defects

- `p13` fill is 85.7% where the catalogue sits at ~88%. Visually consistent — the
  console is squat — but it is the one plate that differs.
- `ad9`'s wide desktop frame is 5.90:1 against a 6.16:1 slot, a 4% drift that
  `object-position:78%` absorbs. Inside tolerance, not exact.
- `ad5` is 0px tall at the 1024px viewport (2px grid row). Pre-existing in
  `7a052d0`, identical before and after, not addressed by this brief.
- `cat-tablets`'s background is clean, but the photograph is a rendered mock-up
  with visible top-edge perspective. That is the asset, not a defect this pass
  introduced or could remove without replacing the product shot.
- The brief's reference to `tools/audit_plates_extra.py` cannot be satisfied:
  the file is not in this repository.
