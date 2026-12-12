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
  4-then-5 jump. This resolves the discrepancy in the Round 19 report:
  there was **no six-column rendering**. The audit assumed `auto-fill`; in fact
  `@media(min-width:1600px){.grid{repeat(5,…)}}` is an explicit rule that
  overrides the `auto-fill` base. Measured: 4 columns at 1280/1440,
  **5** at 1600/1920, 5 at 2560/3440.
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

| Viewport | Columns | Card | Product | Product as % of card | Overflow | Header h |
|---|---|---|---|---|---|---|
| 320 | 2 | 138×299 | 108.5 | 36.3% | 0 | 56 |
| 360 | 2 | 158×319 | 127.0 | 39.8% | 0 | 56 |
| 375 | 2 | 164.5×329.5 | 131.1 | 39.8% | 0 | 56 |
| 390 | 2 | 172×337 | 138.0 | 40.9% | 0 | 56 |
| 414 | 2 | 184×349 | 149.0 | 42.7% | 0 | 56 |
| 430 | 2 | 192×357 | 156.3 | 43.8% | 0 | 56 |
| 768 | 3 | 226.5×385 | 188.1 | 48.8% | 0 | — |
| 1024 | 3 | 302.4×465 | 246.9 | 53.1% | 0 | — |
| 1280 | 4 | 278.7×441 | 225.1 | 51.0% | 0 | — |
| 1440 | 4 | 313.6×476 | 257.2 | 54.0% | 0 | — |
| 1600 | 4 | 321.5×484 | 264.5 | 54.7% | 0 | — |
| 1920 | 4 | 321.5×484 | 264.5 | 54.7% | 0 | — |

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
