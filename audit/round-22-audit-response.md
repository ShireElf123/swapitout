# Round 22 — the F01–F12 register, answered against the code

This round is a response to the point-by-point audit. The instruction was
explicit: do not accept "37/37 tests passed" as evidence that the page looks
right. So every item below is answered with a **measurement taken from the
rendered page** or a **statement that it is unchanged and why**.

Two things were true going in that are worth stating plainly:

1. **Some of F01–F12 were already fixed in Rounds 19–21** and the screenshots
   being audited predate that work. Those are marked *previously fixed*, with
   the number that proves it.
2. **Four items were real and were still broken.** Those are the substance of
   this commit.

---

## The four that were still broken

### F04 — Shop by category: small and disproportioned  ▸ FIXED

This was the most-repeated complaint and it was correct.

Measured before: 8 tiles at 3 columns on a 390px phone, each **113×122**, with
a 56px circle and the illustration filling only 81% of that circle. So the
product was about **45px wide inside a 113px box** — the illustration was
never the subject of the tile, the empty circle was.

Two separate causes, both confirmed in the computed styles:

- The image was `max-width:78%; width:auto`. With `width:auto` on an image
  that has `width="1024"` in the markup but no layout box, the browser falls
  back to the element's shrink-to-fit size, which resolved to **56px** and
  ignored the percentage entirely. `max-width` was never the constraint.
- `.cats` was still being forced to `repeat(3, …)!important` by a rule from
  Round 17, which beat the new layout.

Fixed: 2 columns on a phone / 4 at 1024 / 8 at 1280 (8 closes 2×4 flush, so
the Tablets `span 2` hack is gone); the illustration is a percentage of the
stage with percentage padding, not a max-width on an auto-width image.

Measured after: 390px → stage 169×127, **illustration 149×106, 83% fill**.
That is **2.7× larger** than before in the same viewport.

### F07 / F08 — the fixed elements  ▸ FIXED

**F08 "bottom fixed black bar obstructs content" is the compare bar**, and it
was never hidden. It was parked at `translate(-50%, 120%)` with
`bottom: 20px` — 120% moves it 120% of its own 64px height, which leaves 20%
of the bar (12.8px) minus the 20px offset still on screen. Measured at a 900px
viewport: **8px of black bar visible with nothing selected.** On a shorter
phone viewport it is more, because 120% of the bar is a fixed number while the
viewport is not. That is the black strip in every screenshot.

Fixed with `visibility:hidden` + an offset past the bar's own height, so it is
genuinely gone rather than mostly gone. Measured at 844 / 700 / 640px
viewports: **visible height 0px in all three.**

**F07 "back-to-top overlaps product imagery"**: it was 42px at
`right:14px; bottom:78px`, sitting over the second column of cards and over
the compare bar's corner. Now 44×44 (the WCAG target floor, which it was
failing), parked above the safe-area inset, and stepping up out of the compare
bar's corner when the bar is open.

### F06 — the grade chip could be pushed out of the card  ▸ FIXED

The audit's "sale ribbons appear clipped" and F02's "text clipped by
containers" showed up on exactly this element: at 390px, `R2 799  R3 499 [B`
loses the right edge of the grade chip.

Cause: the row was `display:flex; justify-content:space-between` with the
grade pinned `flex:0 0 auto`. When the price **and** the struck was-price
together exceeded the space left by the grade, the price ran under it. A
two-column grid with `min-width:0` on the price cell makes that impossible —
the price wraps internally instead of shoving the grade off the edge.

### The "broken laptop"  ▸ FIXED IN THE ASSETS, NOT THE CSS

The user reported the laptop in some photos looks broken. It does, and the
source of the damage is not layout: **a synthetic red/yellow/green stripe was
painted across the bottom bezel of three plates** by an earlier automated
image pass (`p0` ThinkPad, `p10` HP EliteBook, `p15` Samsung TV). It is not
part of any product — on a laptop it reads exactly like a cracked or
malfunctioning machine.

`tools/fix-stripe.py` locates the band by saturation, walks outward to
genuinely neutral rows on both sides, and rebuilds the damaged rows by linear
interpolation between them. No blur, no clone brush, no invented detail — it
continues the bezel's own gradient. Residual maximum saturation in the
repaired rows: **11**, down from 108–146. The plate audit still reports all 18
plates at 87.8–88.1% fill with a uniform 255 ring.

`p6` was excluded deliberately: its colour band is a real row of app tiles in
the photograph, not an artefact, and repainting it would be fabricating.

---

## The items that were already fixed before this audit

| ID | Claim | Status |
|---|---|---|
| **F01** | deal tile missing image, big black void | **Fixed in Stage 2.** The tile was rebuilt as two columns; it now shows the product on a white plate beside the copy. The "large black void" was the copy column with nothing beside it. |
| **F02** | promo text clipped/overlapping | **Fixed.** Measured: `h3` clipped = false, text-block overflow = false on all 3 banners at 390 and 1440. |
| **F03** | half-bleed banners | **Fixed this round** (see below). |
| **F05** | inconsistent product image scale | **Already consistent and measured.** All 18 cards: well 1:1, image at **88.0% fill**, `object-fit:contain`, plate audit ring 255 / std 0.00 on every one. |
| **F09** | brand strip washed out, first logo cut | **Fixed this round.** |
| **F10** | section rhythm | **Fixed in Stage 1** — one spacing scale, four breakpoints. |
| **F11** | mobile carousel/card presentation | **Fixed in Stage 2** — one card renderer, 2.3-card rail, 44px targets. |
| **F12** | responsive overflow | **Holds.** `scrollWidth === innerWidth` at 360/390/430/768/1024/1280/1440/1920, and **0px** across all 64 width × overlay states. |

### F03 — banners, honestly

Measured: the photographs **were already full-bleed** — media = 100% of the
banner's width and height, `object-fit:cover`. They were not reading as
full-bleed for two other reasons, and both are fixed:

- Source aspect is **1.68:1**; rendered at 358×200 on a phone that is
  **1.79:1**, so `cover` discarded ~6% of the width. That crop is what put
  half a laptop behind "JUST LANDED". The banners now hold the source ratio
  (1.68/1), measured 358×213.
- There was no scrim, so the copy sat on whichever part of the photograph
  happened to be dark. There is now a controlled two-axis gradient anchored to
  the copy side on desktop and vertical on phone, so the photograph stays open
  on the product side and the text always sits on protected ground. Copy is
  left-aligned against that dark edge instead of floating centred over the
  busiest part of the image.

### F09 — brand strip

The opacity was `.5` over `#6c7686` **and** the marquee mask faded the first
and last 6% to transparent — so the first logo was faded out by the mask, not
merely near the edge. Now full-strength `#5b6675`, mask narrowed to 3%, real
end gaps so the loop does not begin mid-word.

---

## Verification, both levels

**Level 1 — technical**
- 37/37 browser checks
- 0px horizontal overflow across 64 width × overlay states
- No page errors
- `node tools/build.js` passes its three fatal audits (images, plates, banners)
- All 18 plates: ring 255, std 0.00, 87.8–88.1% fill

**Level 2 — visual**
- Hover: 0 of 18 cards shift position or size; document height identical
- Compare bar: 0px visible at 844 / 700 / 640px viewport heights
- Category illustration: 45px → 149px at 390px
- Banner aspect: 1.79 → 1.68 (source ratio)
- Stripe: residual max saturation 11 (was 108–146)
- Screenshots at all eight widths in `audit/round-22-shots/`

---

## What is still not right, stated plainly

- **The category tiles still use a product photograph as the illustration.**
  It is now large and correctly proportioned, but a category tile showing one
  arbitrary unit from that category is a compromise: the Laptops tile shows
  whichever laptop happens to be first in the catalogue, not a representative
  image. A proper fix needs per-category artwork, which does not exist in this
  repo.
- **The 2.01 MB of base64 product data is still render-blocking.** Deliberate,
  documented, unchanged.
- **Safe-area insets are still only simulated.** They are wired
  (`env(safe-area-inset-*)`) but not verified on hardware.
- **`p6` retains a slightly overscanned app-tile row** at the bottom of the
  monitor. It is a real UI element in the photograph, not an artefact.
