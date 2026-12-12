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

## Follow-up commit — category section rebuilt with real artwork

Everything in the table above was already in place; the category block was
still the weakest thing on the page, so it was rebuilt rather than left at
"bigger than it was".

**Three separate faults, all fixed**

1. **No per-category artwork existed.** Each tile borrowed the photo of
   whichever product sorted first in that category — the Laptops tile showed
   an arbitrary laptop, and the tile changed whenever the catalogue was
   reordered. Eight purpose-drawn plates now exist (`images/cat-*.webp`,
   900×900, isolated subject, pure white field, 85–86% fill) in the same
   style as the product plates, and the build inlines them like any other
   image.
2. **Density was wrong.** Eight tiles across a 1256px container is 128px per
   tile — narrower than a product-card thumbnail, on the widest screen in the
   audit. That is the literal "small and disproportionate" failure. Now
   2 / 4 / 4 columns at phone / 640+ / desktop.
3. **The stage letterboxed every plate.** Stage was 4:3 while all plates are
   1:1, discarding ~25% of each illustration box. Stage is square now.

| Width | Columns | Tile | Stage | Illustration |
|---|---|---|---|---|
| 360 | 2 | 156 | 154 | 136 |
| 390 | 2 | 171 | 169 | **149** |
| 430 | 2 | 191 | 187 | 166 |
| 768 | 4 | 162 | 160 | 141 |
| 1024 | 4 | 226 | 224 | 197 |
| 1280 | 4 | 283 | 281 | 247 |
| 1440 | 4 | 293 | 291 | **256** |

Illustration fill is 88.0% of the stage at every width. Screenshots:
`audit/round-22-shots/cat-{360,390,430,768,1024,1280,1440,1920}.jpg`.

Re-verified after the change: qa **37/37**, 0px overflow at all widths and
overlay states, hover shift **0 of 18**, `audit-plates` **18/18**,
`audit-ads` **6/6**.


## Follow-up: what a full-page look found that component checks did not

Everything above was measured component by component, and every one of those
measurements was true. Then I took a screenshot of the entire document at 390
and 1440 and found four faults that all the component checks had passed.

**1. The clearance strip had no photograph.** `.rad` inherited the hero phone
mockup's geometry through a shared `.ph` class - `width:238px;height:470px;
margin-left:-119px` - because `inset:0` was set but the explicit width and
height never cleared. The photo was 2360×400, decoded and present, covering
**52%** of a 7.39:1 strip. It rendered as a bare grey gradient. Fixed: **100%**.

**2. The banner pair were colour slabs.** "Limited trade-in bonus" and "Turn
old tech into cash" were a flat yellow gradient and a flat red gradient with a
22%-opacity SVG icon. No photograph at all - the exact failure the brief names.
Both replaced with generated full-bleed photography composed with the subject
to the right and a dark, empty left third for the copy.

**3. The deal panel printed "undefined".** The line under the product name read
`dealP.sub`; no record in `P` has ever had a `sub` field. Now built from
`cond`/`stock`, which exist.

**4. The quick-nav strip under the hero was still the old design.** There are
two category treatments on the page. I had rebuilt the section and never looked
at the strip: 48px circles holding arbitrary product photos, with a **10.5px**
stock count, under the 11px floor the rest of the page holds. It now uses the
same category artwork at 66px with 11px counts.

**Why the checks missed all four**

`qa.js` asserts structure, not appearance. `audit-ads.js` only knows the six
declared banner slots and `.rad` was never one of them, so "6/6 banners match
their slot" was simultaneously true and useless. `measure1.js` reports the
smallest font on the page as 11px because it measures a different element to
the 10.5px one in the strip.

So there is a new check, `npm run audit:images`, which asserts the two claims
that actually failed: that every image covers its box (measured against the
nearest clipping ancestor, not the immediate parent), and that no text node
contains `undefined`, `NaN` or `[object Object]`. I verified it works by
reintroducing the banner bug - it reports "covers only 52% of its box" at 1440
and 68% at 768, then passes once restored. An audit that has never failed is
not known to work.

---

## What is still not right, stated plainly

- **F10 section rhythm: FIXED, and re-measured properly.** Box-to-box spacing
  between sections was 47px to 236px at 1440 and 14px to 66px on a phone,
  because each section carried its own padding (63.36px desktop, 22px phone)
  plus the margin of whatever its last child happened to be. There is now one
  token, `--sec-gap: clamp(40px, 4.4vw, 68px)`, on every top-level block in
  `<main>`. Measured gap between consecutive sections, 15 pairs each:
  40/40 at 390 and 768, 56 at 1280, 63 at 1440, 68 at 1920 - **1.00x spread at
  every width**.
- **F05 is mitigated and measured, not solved.** The `.p .im img` well went
  88% → 94% → **98%**, the largest value that still keeps every plate's own
  content inside the frame. Measured at the rendered size of 212px across all
  18 plates, the tightest plate (`p1`) keeps **12px of margin on every side**,
  and `npm run audit:crop` fails the build if any subject pixel ever touches
  the frame edge.

  The underlying spread is real and cannot be closed from CSS. Measured ink
  area per plate — not a bounding box, but the fraction of the well actually
  covered by the subject — runs **19.3% to 61.8%, a 3.20× spread** (geometric
  mean of the subject box: 1.72×). The mean is now 41.8%, up from 38.4%.

  Why it cannot be equalised: every plate is scaled to fill the same fraction
  of its *longest* side, so a 16:5 console gets a short height while a 1:1
  camera fills both axes. Equalising ink area requires pushing wide plates past
  the crop ceiling — the lowest common area that respects it is **27.1%**, set
  by `p17`, so the entire grid would have to shrink from a 41.8% mean to 27.1%
  to fix a ratio. And a uniform scale cannot change a ratio at all, by
  definition; it only moves absolute size. The honest statement: the worst case
  is measurably better than at 88%, the 3.20× spread remains, and putting `p13`
  next to `p4` still shows it.
- **The page is 295 KB, inlined in a single file.** The 2.95 MB of base64
  product data that was render-blocking in Round 22 is gone; images are 42
  file requests plus one hero preload. The single-file structure is
  deliberate — it removes 42 round trips on the Edenvale counter's connection.
- **Safe-area insets are still only simulated.** They are wired
  (`env(safe-area-inset-*)`) but not verified on hardware.
- **`p6` retains a slightly overscanned app-tile row** at the bottom of the
  monitor. It is a real UI element in the photograph, not an artefact.

---

## Round 23 — the failures that were invisible to every check I had

Everything below was found in this round, in code that had already passed the
full suite. They are grouped because they share one cause: **every audit in
this repo was structural, and these were all pixel defects.** The markup was
correct in all three cases.

### The deal tile had a cropped photograph  ▸ FIXED

Stage 2 sets `.grid .ptile .ptile-shot img{height:100%;width:auto;
object-fit:contain}`. `height:100%` on an image sizes the *element* to the
cell — it does not fit the picture into it. A square 1024px plate became a
**614×614 element inside a 614×338 cell**, so the bottom third of the camera
was cut off, and the cell then grew to match, taking the tile to 650px tall
with the copy floating in dead space.

`max-height:100%` did not help, because inside an auto-height grid cell the
percentage resolves against the very thing it is meant to constrain. I proved
that with a Node probe: setting `maxHeight` to the cell's 614px changed
nothing, because the image was sizing the cell, not the reverse.

Fixed with the pattern that cannot overflow: a definite cell with an
absolutely-positioned image inside it and `object-fit:contain`. Tile
650px → 330px, plate fills its column, nothing clipped.

Worth recording: before finding the real cause I deleted a 4067-character
composition block I had written, because `.ptile` **already had** a two-column
Stage-2 rebuild and I had duplicated it. Writing a second composition for a
component that already has one is how a codebase ends up with both.

### The product grid left half a row empty  ▸ FIXED

`grid-column:span 2` at 4 and 5 columns meant the final row was half empty —
the same unbalanced-last-row fault as the category grid. Solved rather than
guessed: with 18 cards and the tile placed 6th, rows divide evenly only when
the tile's span equals the column count. It now spans 2/3/4/5 and every row
closes. Measured flush at 14 widths, 360 → 1920.

Also fixed: the tablet band started at 769px while the grid switches to 3
columns at 768, so exactly 768px got a 2-of-3 tile.

### The banner showed no product, then had unreadable copy  ▸ FIXED

"Console plus two pads" sits over a 600×1440 **portrait** photograph of a
white Xbox, in a landscape box, at `object-position:center 30%`. The visible
band was the top of the source — brick wall. At 768px the box showed 19% of
the source height and that 19% contained no console.

Aiming the crop at the console then put 12px white body copy on a near-white
product: **2.1:1**. The `:after` scrim faded to `.34` at 68% — precisely the
copy band — because it existed to reveal the product, and this product is
light. Revealing it and reading text over it are in direct conflict until the
scrim moves.

The fix is the crop, not a darker photograph. The source runs dark/light/dark
vertically — wall, white console, dark stone counter — and the copy sits at the
bottom, so anchoring the crop to the bottom puts the counter behind the text
and the console above it. `object-position:center 100%` (92% in the 768–1023
band, where the box is widest and the slice thinnest), with a copy-block scrim
that is strong at the headline and fades out before the photograph.

### `npm run audit:all` had been exiting 1 in a clean shell  ▸ FIXED

It called `node tools/audit-images.js` directly. That script launches Chromium,
which needs `LD_LIBRARY_PATH` for its bundled NSS. In my shell the variable was
exported by hand, so the gate was green; in a clean shell it was red, and
`&&` chains had been masking it. It now calls the npm script, which sets the
path itself. **The aggregate gate went from "green if you happen to have the
variable set" to a real pass/fail.**

### New: `npm run audit:contrast`

Screenshots each banner, crops to each text block, takes the **median** pixel
(the glyphs cover a minority of a line, so the median is the backdrop) and
computes WCAG contrast against the text colour — 24 blocks across
390/768/1440, AA thresholds (3:1 large, 4.5:1 body). Median, not mean, because
a mean over a text region measures a blend of the letters and the background.

It was verified in **both** directions before being trusted: with the scrim
removed it reports 6 failures (headline 1.45:1, body 1.65:1, kicker 1.00:1);
with the fix, 0.

Writing it failed twice, and both faults are recorded in the file:

- It first re-found elements **by CSS selector**. With duplicate selectors it
  measured a different element than it had found — a check that prints a
  number and cannot be right.
- It then passed **viewport-relative** rects into a clip that behaved
  differently between runs: the same element reported dark grey once and pure
  white the next. It now screenshots the banner element and crops by offsets
  measured in the same frame of reference.

### Still open, stated plainly

- **F05's 3.20× ink-area spread** — measured, documented above, not fixable
  from CSS without shrinking the whole grid.
- **Safe-area insets** are wired but only simulated, still not verified on
  hardware.
- **The `.pz` hero phone mockup** measures 0×0 at 390px against 43% of the
  hero at 1440 — it is hidden on a phone, which may be intended, but it is
  unverified rather than confirmed.
- **`#product/` banners** still render after the `.bn` strip rather than
  before it.
- **`!important` layering debt** — 249 candidates; a wholesale removal produced
  2288 diffs, so it is being retired per-component, not in one sweep.
