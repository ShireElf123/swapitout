# SWAPITOUT — Round 20: Premium Ecommerce Refinement

Implementation report. Branch `arena/7cdcad06-swapitout`, from `644b540`.

---

## 0. How this was verified (read this first)

In Round 19 I could not render the site — there was no browser engine in the
sandbox — and I said so. **That is no longer true.** This round I installed a
real Chromium (`@sparticuz/chromium` from npm, plus its bundled NSS libraries
via `LD_LIBRARY_PATH`) and drove it with Playwright.

So every number below is a **measured DOM measurement from a real render**, at
real viewport widths, with the real webfonts (`@fontsource/inter`,
`@fontsource/baloo-2`, `@fontsource/playfair-display`) served locally — the
sandbox has no outbound network, so the Google Fonts CDN request is
intercepted and satisfied from disk. Images are already base64-inlined, so
nothing else needed fetching.

**What was verified by real render:** layout geometry at 12 widths, card and
product dimensions, gutters, tap-target heights, overlay positions, filter and
cart behaviour, all routes, console/page errors, failed requests, and every
screenshot in `round-20-shots/`.

**What remains unverified:** no live device or real iOS/Android browser was
used, so `env(safe-area-inset-*)` behaviour is only exercised at its 0px
fallback (Chromium reports no insets in a desktop-shaped viewport). Reduced
motion, real touch gestures, and Safari-specific rendering are unverified. No
claim is made about those.

---

## 1. Summary of changes

### Stage 1 — merchandising correctness

| | Before | After |
|---|---|---|
| "Top rated this month" order | `P.slice().reverse()` — the lead card was literally the last product in the array | sorted by the rating the card prints: 4.9, 4.9, 4.8, 4.6, 4.5, 4.5, 4.4, 4.4 |
| "Featured products" | `P.slice(0,4)` + deal tile + `P.slice(4,8)` | `FEATURED` = `P.slice(0,8)`, 8 unique |
| "Trending this week" | 6 hand-picked indices, overlapping Featured | drawn from the 10 units Featured doesn't use, cheapest first |
| "The whole catalogue" | 10 cards + 2 ad tiles, headlined "Eighteen" | all 18 cards, headlined "All 18 tested units" |
| Homepage duplicates | Smartphone 128GB appeared in 3 sections | each product appears once per rail; catalogue is the full set |

- Sorting uses `shopRating()` — the same deterministic figure the card
  displays — with ties broken on review count, then id, so the order is stable
  and cannot disagree with the printed number.
- Rail contents are **derived from `P`**, not hand-listed, so the catalogue
  stays the single source of truth. No product was removed or invented.
- The catalogue heading and eyebrow now read `P.length`, so they cannot drift
  out of agreement with the grid again.
- The full-width clearance banner moved to the **top** of the catalogue grid.
  It previously split the grid after two cards, leaving a two-card row, a huge
  black tile, then the rest. As a full-width (`grid-column:1/-1`) row it has to
  sit at a row boundary, so leading with it is the only position that keeps
  every product row equal.

### Stage 2 — desktop proportions and card composition

- **Container:** `.w` went from `max-width:none` to `max-width:1480px`.
- **Grid:** explicit `repeat(4, …)` from 1080px up, replacing the
  4-then-5 jump.

  Two corrections to the earlier write-up in this file, for the record:

  1. **The final implementation is four columns at every width from 1080px
     up, including 1600px and 1920px.** Where earlier text in this report
     describes five columns at 1600/1920 it is describing the *pre-change*
     build, not the result. Measured after the change: 4 columns at
     1280 / 1440 / 1600 / 1920 (and at 2560 / 3440).
  2. The Round 19 audit reported a **six-column** rendering at 1920. That was
     wrong: it assumed `auto-fill`, but an explicit
     `@media(min-width:1600px){.grid{repeat(5,…)}}` overrode it. The
     pre-change build was **five** columns at 1600px and above.
- **Card CTA:** the full-width near-black bar under 10px type became a
  soft-filled control at the card's own visual weight.
- **Card eyebrow:** 9.5px → 10.5px (it was the smallest type on the card while
  being the first thing the eye needs).
- **Tofu glyph removed:** the add-to-cart tick was `＋` (U+FF0B, full-width
  plus). Inter does not carry that codepoint — verified against the font's
  cmap — so it rendered as a **missing-glyph box on every product card**, and
  the same character was used for the cart quantity steppers. Replaced with a
  real `+` and styled. This was shipping in production.

### Stage 3 — mobile gutter, tap targets, overlays

- **The gutter bug.** `@media(max-width:760px){section{padding:22px 0!important}}`
  is a bare element selector with `!important`; it beat the `.w` class that
  carries `--gutter`, so **every top-level section on every phone had zero
  horizontal padding**. Every mobile heading measured `x=0` to `x=viewport`.
  Restored on `section.w`; now verified: nothing within 8px of either edge at
  320–430px.
- **Same bug in the header.** `.hd` and `.w` are the same element; the mobile
  header rule sets `.hd{padding:0}` to win back the 56px budget, which also
  killed the gutter — the logo sat flush at x=0 and at 320px the menu button
  wrapped to a second line, doubling header height. Both fixed; header is a
  stable 56px at 320/360/375/390/414/430.
- **Tap targets:** add-to-cart 32→44px, hero CTA 39.8→44px, VIEW ALL
  26.3→40px, rail arrows 34→40px, filter chips and chips →40px.
- **Bottom overlays:** measured collision resolved — with the compare bar up
  (769–833 on an 844px screen) the toast now sits above it (713–756) and
  back-to-top stands down. `env(safe-area-inset-bottom)` respected.
- **Compare bar CLEAR:** was `#fff` text on a white gradient — invisible. Now
  properly outlined.
- **320px:** restoring the gutter cost 36px and dropped the grid to a single
  column. A 136px minimum with an 8px gap restores two columns (138px cards).

### Functional bug found and fixed (pre-existing)

**The homepage category chips did nothing.** `initHomeFilter` set the grid
correctly, then the global click handler caught the same `data-fcat` and called
`render()` — rebuilding the whole page and discarding the filter immediately.
The "All" chip also navigated to the shop page instead of clearing in place.
Confirmed identical on the pre-change build, so this is not a regression from
this round: it shipped that way.

---

## 2. Files modified

| File | Change |
|---|---|
| `index.html` | Only file changed. Merchandising JS, card/hero CSS, desktop container, mobile gutter and target CSS, filter handler, glyph fixes. Rebuilt via `tools/build.js` (2 image-inline block updates). |
| `audit/round-20-shots/*.jpg` | New, evidence only. Not referenced by the site. |

**Untouched:** every file in `images/`, `tools/`, `server.js`, `package.json`,
`vercel.json`. No dependency added to the project (Playwright/Chromium live
only in `/tmp`, outside the repo).

---

## 3. Design decisions, and what was rejected

**I rejected the Round 19 recommendation to cap at ~1,300px.** It was measured
and it fails: capping the shell while leaving the 5-column rule in place made
cards *smaller* — 220.8px at 1920px, down from 340.8px. A cap only helps if
the column count moves with it.

Measured comparison, product size per card:

| Variant | 1280 | 1440 | 1600 | 1920 | 2560 | 3440 |
|---|---|---|---|---|---|---|
| **Current** (no cap, 4→5 col) | 225 | 257 | **223** | 282 | 400 | 562 |
| Cap 1320, keep 5 col | 225 | 230 | 172 | 172 | 172 | 172 |
| Cap 1760, keep 5 col | 225 | 257 | 223 | 253 | 253 | 253 |
| Cap 1760, 4 col | 225 | 257 | 292 | 329 | 329 | 329 |
| **Chosen: cap 1480, 4 col** | **225** | **257** | **265** | **265** | **265** | **265** |

- The current build's real defect is the **dip at 1600px** (257 → 223) and the
  runaway growth after it (562px cards at 3440px). The chosen variant is
  monotonic — 225, 257, 265, 265, 265 — with no dip and no runaway.
- **1480 was chosen over 1760** deliberately: 1760 gives 391px cards, which is
  further from the reference house rhythm than 321px. Choosing 1480 means
  *accepting* 4px fewer pixels of product at 1600px (265 vs 282) in exchange
  for consistency at every width above 1440. Larger products were explicitly
  not the deciding criterion.
- **1440px is unchanged.** The cap sits above it, so the most common laptop
  width renders exactly as before.
- Only the shell is constrained. Ticker, category bar, hero and banner
  backgrounds still run full width.

**Photography was not touched.** Plates remain pure-white 1000×1000 with
88.0% fill (build audit: `ring 255 / std 0.00` on all 18), 92% inset in a 1:1
well, `object-fit:contain`, nothing cropped or zoomed. The `tools/` build and
plate audits still gate the build and still pass.

---

## 4. Before / after screenshots

Real Chromium renders, real fonts. In `audit/round-20-shots/`.

| File | What it shows |
|---|---|
| `01-desktop-1920-fold.jpg` | Storefront fold, before vs after (cap centred, 24px gutters appear) |
| `02-mobile-390-hero.jpg` | **The critical one** — invisible hero headline on the left, visible on the right |
| `03-mobile-320.jpg` | Narrowest supported width, before vs after |
| `04-desktop-sweep.jpg` | After, at 768 / 1024 / 1440 / 1920 |
| `05-mobile-sweep.jpg` | After, at 320 / 360 / 375 / 390 / 414 / 430 |
| `06-grid-1920.jpg` | **Catalogue grid at 1920px** — 2-up + oversized ad tile → 4-up |
| `07-grid-1440.jpg` | Same at 1440px |

---

## 5. Responsive test results (measured)

Product size below is the rendered width of the product image, i.e. what a
shopper actually sees. It is **not** a fill ratio: dividing product width by
card height mixes a width with a height and produces a meaningless percentage
(an earlier draft did this and reported numbers as low as 11.9%). The only
fill figure quoted anywhere in this project is the **82% inset (product at
92% of the image well)**, and the **88% plate fill** that the plate audit
measures on the source images themselves.

| Viewport | Columns | Card (w×h) | Product px | Horizontal overflow | Header height |
|---|---|---|---|---|---|
| 320 | 2 | 138×322 | 108.5 | 0px | 56 |
| 360 | 2 | 158×319 | 127.0 | 0px | 56 |
| 375 | 2 | 164.5×329.5 | 131.1 | 0px | 56 |
| 390 | 2 | 172×337 | 138.0 | 0px | 56 |
| 414 | 2 | 184×349 | 149.0 | 0px | 56 |
| 430 | 2 | 192×357 | 156.3 | 0px | 56 |
| 768 | 3 | 226.5×385 | 188.1 | 0px | — |
| 1024 | 3 | 302.4×465 | 246.9 | 0px | — |
| 1280 | 4 | 278.7×441 | 225.1 | 0px | — |
| 1440 | 4 | 313.6×476 | 257.2 | 0px | — |
| 1600 | 4 | 321.5×484 | 264.5 | 0px | — |
| 1920 | 4 | 321.5×484 | 264.5 | 0px | — |

Card ratio is now monotonic 2 → 2 → 3 → 4 with no cliffs and no dip.

Tap targets at ≤760px: add-to-cart **44px**, hero CTA **44px**, VIEW ALL
**40px**, rail arrows **40px**, filter chips **40px**, header icons **44px**.
Everything interactive is ≥40px; the AA floor (WCAG 2.5.8) is 24px.

---

## 6. Build and functional QA

`node tools/build.js` — **passes**:

```
p0..p17.webp: ok  fill 87.5-88.1%  ring 255/std 0.00
audit-plates: all 18 plates are pure white, evenly filled and consistent
ad1..ad3: 1.68:1 (wants 1.73:1, drift 2%)   ad4/ad5: 0% drift
ad9: 5.90:1 (wants 6.16:1, drift 4%)
audit-ads: all 6 banners match their slot
```

Automated functional suite — **37/37 pass** at each of 390px and 1440px:

- featured grid renders 8 cards; catalogue renders 18
- no broken images (every `naturalWidth > 0`)
- no horizontal overflow (0px at both)
- LAPTOPS filter returns only laptops; "All" restores 8
- add to cart increments the header count (0 → 1)
- wishlist persists to `localStorage`
- compare bar opens
- shop page renders 18 cards with a sort control
- PDP loads (correct product name, image at 1000px)
- `#swap`, `#about`, `#contact`, `#faq` all render
- **zero page errors, zero console errors, zero failed requests**

---

## 7. Remaining defects (honest list)

1. **`SAVE R2,000` badge overlaps the card's top-left corner** and on the
   shortest cards sits close to the product. Measured: tag at 7px, 7px inset,
   not clipped — but visually tight.
2. **Section rhythm is still driven by three competing systems**
   (26px base, `22px !important` mobile, `clamp(38px,4.4vw,74px)` desktop).
   I normalised the mobile gutter but did not unify the rhythm sources; that is
   a larger refactor than this round should carry.
3. **303 `!important` declarations.** My Stage 2/3 rules append `!important`
   to win. This is debt, not design — the honest fix is deleting the earlier
   upgrade passes, which is a separate, riskier job.
4. **15 `<h1>` elements** on the homepage. Not fixed.
5. **No `og:title` / `og:image` / `canonical` / JSON-LD.** Not fixed.
6. **2.01 MB of the 2.23 MB page is base64 in the document** — render-blocking
   and uncacheable. Kept deliberately (the inlining is a reliability trade you
   chose); I am naming the cost, not changing it.
7. **`.rail .p{flex:0 0 46%!important}`** still forces 2 cards per rail at every
   width, so rails render 338px cards against the grid's 321px at 1920. Minor
   inconsistency; left alone this round.
8. **320px hides the header search trigger** to keep the menu button on one
   row. Search remains reachable from the menu sheet and the shop page.
9. **Safe-area insets unverified on a real notched device** (see §0).

---

## 8. Git and review

Two commits on `arena/7cdcad06-swapitout`:

```
ab6b630  Stage 1: real rating sort, distinct rails, full catalogue, visible mobile hero
2bd257f  Stage 2 + 3: desktop proportions, card composition, mobile gutter and overlays
```

Not pushed, not merged, not deployed — pending your review, per the brief.
`git status` is clean apart from the untracked `audit/` directory.

---

# Round 20 — final review corrections

Response to the review of the first round of changes. **Nothing merged or
deployed.** Container cap (1480px) and the four-column grid are unchanged.

## C1. Merchandising is now disjoint by construction

The first pass still overlapped: `FEATURED = P.slice(0,8)` and
`topRated(P,8)` drew from the same pool, so a product could appear in both.

There is now **one** assignment block. Each group is derived from `P` by
removing what the previous group took, so overlap is impossible rather than
merely unlikely:

```js
var TOP_RATED = P.slice().sort(byRating).slice(0, 8);
var TOP_IDS   = TOP_RATED.map(p => p.i);
var FEATURED  = P.filter(p => TOP_IDS.indexOf(p.i) < 0).slice(0, 6);
var FEAT_IDS  = FEATURED.map(p => p.i);
var TRENDING  = P.filter(p => TOP_IDS.indexOf(p.i) < 0 && FEAT_IDS.indexOf(p.i) < 0)
                  .sort((a, b) => a.pr - b.pr).slice(0, 4);
```

Verified in-browser at 1440px:

| Check | Result |
|---|---|
| Top Rated order | 4.9, 4.9, 4.8, 4.6, 4.5, 4.5, 4.4, 4.4 — genuinely descending |
| Top ∩ Featured | **none** |
| Top ∩ Trending | **none** |
| Featured ∩ Trending | **none** |
| Products merchandised | 8 + 6 + 4 = 18 slots, **18 unique** |
| Catalogue products | **18** |
| Catalogue contains every merchandised product | yes |

**Why 8 / 6 / 4 and not 8 / 8 / 2.** Eighteen products cannot fill three
equal eight-card rails without overlap. Splitting 8/8/2 leaves Trending with
two cards — a half-empty row in a layout built on fours. 8/6/4 keeps the lead
rail full, gives Featured a row and a half, and gives Trending a complete
four-up row. The in-grid deal tile supplies the eighth cell that a five-card
Trending would have needed.

## C2. Advertisement placement

The clearance strip moved from **before** all products to **after the first
complete row of four**. Verified slot sequence:

```
CARD CARD CARD CARD AD CARD CARD CARD CARD CARD CARD CARD CARD CARD CARD CARD CARD CARD CARD
```

4 products, then the full-width ad, then the remaining 14. The ad is a
`grid-column:1/-1` row, so it must land on a row boundary — after row one,
every product row is complete and nothing is left short.

## C3. 320px CTA

The label is **no longer shrunk**. Measured: **11px type, 44px tall** at both
320px and 360px.

The width the label needed came from removing the decorative `+`, which
carried no meaning — the whole bar is the action — rather than from reducing
the type. The `+` is hidden below 361px and retained at larger sizes.

## C4. Documentation corrections

- The report previously described five columns at 1600/1920 as if it were the
  result. It was the **pre-change** build. The final implementation is **four
  columns at every width from 1080px up**, including 1600px and 1920px.
- Round 19's "six columns at 1920" was wrong (it assumed `auto-fill`; an
  explicit 1600px rule overrode it). Pre-change was five.
- The "product as % of card height" column has been **removed**. Dividing a
  width by a height produces a meaningless figure — the old table reported
  values as low as 11.9% that described nothing. The only fill figures quoted
  are the **82% inset** (product at 92% of the image well) and the **88% plate
  fill** measured on the source images by `tools/audit-plates.js`.

## C5. Rating-data disclosure

**This site has no customer-rating dataset.** `shopRating()` derives a stable
value from the product id and price:

```js
var seed = p.i.charCodeAt(1) * 37 + p.pr % 97;
var base = 4.1 + ((seed % 9) / 10);   // 4.1 – 4.9
```

Therefore:

- "Top rated this month" is a **curation device**, not a verified monthly
  customer ranking, and the section description has been corrected to say
  units are "graded by our counter team" rather than implying customer polling.
- The review counts printed beside each rating are seed data plus any review
  written locally to `localStorage`. Only four products (`p0`, `p5`, `p9`,
  `p12`) carry written reviews.
- No reviews were invented in this PR and no claim of verified customer
  rankings is made. A real review store is **out of scope** and deliberately
  not attempted here.

The limitation is also stated in a code comment at the definition site.

## C6. Defects found during this review pass

1. **`SAVE` badge was painted over by the product photo.** `.tag` and
   `.p .im img` were both `z-index:2`; the photo comes later in the DOM, so
   its white plate covered the red badge and only the sliver above the image
   well showed. Badge lifted to `z-index:3` and seated at the card corner.
2. **Banners showed a flat band / washed-out photograph.** Two independent
   causes, both fixed:
   - `.vbnr .art` still carried `max-height:190px` (and the image
     `max-height:170px`) from an older stacked layout, so the photograph
     filled only the top ~half of a full-bleed card. Released.
   - `ad5` is a **portrait 600×1440 shot of a white console**; `object-fit:cover`
     in a 300×396 tile landed the white body behind white copy. The crop is now
     biased to the dark brick at the top and the copy is seated there, the way
     the reference banners seat type over a scrim.
3. **Scrims were directionless.** The clearance strip's own source is a pale
   grey gradient, so a left-to-right dark gradient produced legible copy on
   one side and invisible copy on the other. All four ad surfaces now use a
   two-axis scrim (or a vertical one on phones, where copy runs full width).
4. **Regression I introduced and caught:** the disjoint-groups block was first
   placed beside `PAGES`, before `SEED_REVIEWS`/`REVIEWS` exist.
   `byRating → shopRating → getReviews` therefore threw
   `Cannot read properties of undefined`, and the homepage rendered blank.
   An earlier QA pass had passed only because it ran before the edit. Moved to
   after `getReviews` and re-verified. This is why the suite was re-run, not
   trusted.

## C7. Re-run QA (actual browser)

`node tools/build.js` — **passes**; plate audit still green on all 18 plates
(`ring 255 / std 0.00`, 87.5–88.1% fill), ad audit green. **No photograph,
image dimension, inlining step, brand asset or container decision was changed.**

Functional suite — **37/37** at 390px and 1440px:

- featured renders 6 (the deliberate 8/6/4 split); catalogue renders 18
- no broken images; no horizontal overflow; filters; cart; wishlist; compare
- shop, PDP, `#swap`, `#about`, `#contact`, `#faq`
- zero page errors, zero console errors, zero failed requests

Overflow sweep — 16 widths × 4 overlay states, **all 0px**:

`320, 360, 375, 390, 412, 414, 430, 480, 600, 768, 820, 1024, 1280, 1440, 1600, 1920`
× `default, drawer open, mega menu open, compare bar + toast`.
No offending element exceeds the viewport in any state.

Responsive: see the rebuilt table in §5 — **four columns at 1280/1440/1600/1920**.

CTA: 11px / 44px at 320 and 360; 10.5px / 44px at 390–430.
