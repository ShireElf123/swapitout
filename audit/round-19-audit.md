# SWAPITOUT — Independent Ecommerce Design & Responsive Audit

**Auditor:** senior ecommerce creative direction / UI-UX / responsive QA
**Subject:** https://swapitout-wheat.vercel.app/#home (deploy `dpl_D5SbFVnG6GBtghz94HqWqEJjSJrZ`, commit `f27eb05`)
**References:** Digitaz home-8, home-7, home-4, ThemeForest full-screen preview
**Date:** 2026-12-12
**Status:** AUDIT ONLY — no CSS, image, markup or deployment changes were made.

---

## 0. Method, and what I could and could not do

**Inspected:**

- The live production page, both content chunks (full DOM text, all 18 SKUs, all rails, all banners).
- The complete compiled stylesheet as served: **118,351 bytes, 1,229 rule blocks, 47 `@media` blocks, 17 distinct breakpoints**.
- The rendered head (SEO/OG/JSON-LD), the JS bundle (`node --check` clean), the image pipeline (`tools/make_plates.py`, `tools/build.js`, `tools/audit-plates.js`).
- Both reference demos, including their actual image URLs and card anatomy.

**Constraint I must declare up front:** this sandbox has no browser engine (no `libnss3`, no `apt`, Playwright blocked). I therefore **could not capture live screenshots from a headless browser**. Instead:

- Every responsive number below is **computed from the shipping CSS cascade**, not eyeballed — container, gutter, column count, card width, image box and product width at each viewport.
- Every visual claim is reproduced as a **measured composite** (`/tmp/audit_scale.png`, `/tmp/audit_cards.png`) drawn at the real CSS dimensions.
- Prior phone screenshots supplied in this project were used for the mobile observations that depend on actual rendering.

Where a claim depends on rendering I could not perform, I say so explicitly. I have not invented problems.

---

## 1. Phase 1 — Section-by-section findings

### 1.1 Header

| Observed | Assessment |
|---|---|
| Scrolling announcement marquee (`Free delivery over R750…`) | Good — this is genuine reference behaviour and it reads as a real shop. |
| Sticky header, progress bar `.pbar` at `z-index:10` | Fine. |
| Search with live suggestions, wishlist/compare/cart badges | Solid, matches reference capability. |
| Mega menu panel `.mega-mm{width:290px}` | At 320px the content column is only **284px**, so the panel is **6px wider than its column**. LOW, but it is the only fixed-width element in the sheet. |

**Verdict:** header is genuinely competitive with the reference. No defect of consequence.

### 1.2 Hero

Full-bleed panel with kicker, 2-line display headline, CTA and 4 slides. Composition is sound.

**Defect (MEDIUM):** `.hero` text blocks have **no `max-width`** — `.hero p`, `.h1`, `.lead` are all uncapped. At 1920px the content column is **1,792px**. A single-line paragraph there would run ~200 characters. It does not break because the copy is short, but the moment anyone lengthens a line, the hero becomes unreadable. Compare `.sh p`, which *is* correctly capped at `60ch` — so the system knows better elsewhere.

### 1.3 Category tiles

Round 18 fixed the label-over-icon collision correctly: flex column, icon above, label on its own line at 11.5px, 3-across, 7th/8th tiles spanning to close the row. **Verified in the cascade.** This is now one of the strongest components on the page.

**Residual (LOW):** `.cat .n` (count badge) is `display:none`, so "3 in stock" no longer appears on the tile — but the `catrail` below still shows counts. Minor inconsistency of information.

### 1.4 Product cards — the central problem

Card anatomy today: eyebrow (`LAPTOPS · GOOD`) → 2-line title → price + strikethrough → stars → **full-width black `ADD TO CART`**.

Measured at three widths:

| Context | Card | Image box | Product rendered | Product ÷ card |
|---|---|---|---|---|
| 390px phone | 172px | 152px | **140px** | 81% |
| 1440px desktop | 314px | 282px | **259px** | 82% |
| 1920px desktop | 280px | 248px | **228px** | 81% |

The *ratio* is consistent (that is the good news — round 18's 88%-fill plates hold together). The problem is **absolute scale relative to the screen**:

| Viewport | Product as % of screen width |
|---|---|
| 320px | 75.9% *(but 1 column — see 2.2)* |
| 390px | **35.9%** |
| 768px | 37.5% |
| 1024px | 24.3% |
| 1280px | 17.7% |
| 1920px | **11.9%** |

At 1920 the catalogue becomes six thin columns of small objects floating in white. That is the single biggest reason the site does not yet read as "premium ecommerce" at desktop.

**Defect (HIGH):** `.p .add{margin-top:auto; font-size:10px; padding:9px 8px}` produces a button **~32px tall** at every breakpoint. It is the loudest element on every card (a solid black bar) while being the smallest type on the card (10px, 9px below 420px). Hierarchy is inverted: the least important reading task has the greatest visual weight.

### 1.5 Product detail

`.im.big` is a real gallery: `aspect-ratio:1/1`, `max-height:64vh` mobile / `74vh` desktop, image at 92%, thumbnails below, zoom viewer, sticky gallery at `top:82px`. Plate is flat `#fff`. **This is the best-built component in the project.**

**Defect (MEDIUM):** `.pd-thumbs button` is **58px** on mobile — the product thumbnails are larger than the page's primary CTA (32px). Touch targets are also 58px which is fine; the inconsistency is the point.

### 1.6 Rails ("Top rated this month", "Featured", "Trending")

**Serious defect (HIGH).** "Top rated this month" is rendered by `P.slice().reverse()` — the catalogue in **reverse insertion order**. It is **not sorted by rating**. First items served: Fitness Tracker (4.4), Studio Headphones (4.1), 32" TV (4.1)… while Xbox One S (4.9) and EliteBook (4.9) sit fifth and eighth. A shopper who reads "Top rated" and sees a 4.1 first learns the label is decoration. This is the most damaging credibility defect on the site.

**Defect (HIGH):** the three rails + the "whole catalogue" + Featured grid are **subsets of the same 18 SKUs with heavy repetition**. Observable in one screenful:

- Smartphone 128GB appears in **Featured, Trending and the catalogue**.
- DualSense appears in **Trending and the catalogue**.
- 32" TV and Over-Ear Headphones each appear **twice within 2,000px** of scroll.

With only 18 products, repetition is unavoidable — but *three* rails is the wrong answer to a short catalogue. It makes the shop look bigger than it is, then immediately exposes that it isn't.

**Defect (MEDIUM):** "The whole catalogue — Eighteen tested units" is followed by a `.mix` grid that renders **ten** cards plus two ad tiles, not eighteen. The label over-promises.

### 1.7 Cart / Drawer / Checkout / Swap / Compare

Drawer, cart page with quantities, coupons, delivery threshold, compare bar, swap score widget. Functionally rich. No broken interaction found in code review (`node --check` clean; all `data-*` handlers present).

**Defect (HIGH — accessibility/UX):** four elements compete for the bottom of the viewport:

| Element | position | bottom | z-index |
|---|---|---|---|
| `.ts` (toast) | fixed | **26px** | **90** |
| `.cmp-bar` (compare) | fixed | **20px** | 84 |
| `.fbar` (mobile filter bar) | sticky | 0 | 45 |
| `.btt` (back to top) | fixed | 22px → 78px mobile | 50 |

The toast and the compare bar occupy **the same 6px band**, and the toast is on top. On a phone, `.ts` at `bottom:26px` sits directly over the sticky `.fbar`. Add to cart → confirm toast covers the filter bar and, when comparing, the compare bar. There is no reserved "bottom stack" in the layout.

### 1.8 Footer / About / Contact / FAQ

Standard, well-tokenised, four-column. No misalignment found. Footer drops to stacked columns on mobile correctly.

---

## 2. Phase 2 — Responsive proportion audit

### 2.1 The container is full-bleed at every desktop width

```css
:root{ --gutter: clamp(18px, 4.2vw, 64px) }
.w   { max-width:none; padding-left:var(--gutter); padding-right:var(--gutter) }
```

There is **no maximum content width**. Measured consequence:

| Viewport | Gutter | Content | Columns | Card | Product |
|---|---|---|---|---|---|
| 320 | 18 | 284 | **1** | 284 | 243 |
| 360 | 18 | 324 | 2 | 157 | 126 |
| 375 | 18 | 339 | 2 | 164 | 133 |
| 390 | 18 | 354 | 2 | 172 | 140 |
| 414 | 18 | 378 | 2 | 184 | 151 |
| 430 | 18 | 394 | 2 | 192 | 158 |
| 768 | 32 | 703 | 2 | 345 | 288 |
| 1024 | 43 | 938 | 3 | 302 | 249 |
| 1280 | 54 | 1172 | 4 | 279 | 227 |
| 1440 | 61 | 1319 | 4 | 314 | 259 |
| **1920** | **64** | **1792** | **6** | 280 | **228** |

### 2.2 Two hard breakage points

**Finding R1 (HIGH) — 320px collapses to a single column.**
`.grid{ grid-template-columns:repeat(auto-fill,minmax(150px,1fr)); gap:10px }` with content 284px fits exactly one 150px track. So the smallest supported phone gets **one 284px-wide card per row**, then at 360px it jumps to two 157px cards. A 29% viewport change produces a 100% layout change, and the 320px card is a 264px image with a 284px-wide black button — the exact "compressed poster" look we are trying to eliminate.

**Finding R2 (HIGH) — 1920px reflows to six columns of the same card.**
Because the card track is `minmax(258px,1fr)` on a 1,792px container, 1920px yields **6 columns at 280px** — narrower than the 1440px card (314px). So "more screen" makes each product *smaller than on a laptop*. Product falls to **11.9% of screen width**. There is no `>1600px` composition pass.

### 2.3 Uniformity is good where it matters

- Gutters are consistent (single `--gutter` token, applied once). **No inconsistent page gutters found.**
- **No horizontal page overflow found** at any of the eleven viewports. No element exceeds the content box except `.mega-mm` (290px vs 284px), which stays inside the viewport.
- Product photos are **never cropped**: `object-fit:contain` throughout, verified in cascade. This is a standing rule the code honours.
- Text does not touch screen edges at any width (minimum 18px gutter). **No finding.**

### 2.4 Touch targets

| Control | Height | WCAG 2.5.8 (AA, 24px) | WCAG 2.5.5 (AAA, 44px) |
|---|---|---|---|
| `.p .add` ADD TO CART | **~32px** | pass | **FAIL** |
| `.pd-thumbs button` | 58px | pass | pass |
| `.btt` | 42px | pass | **FAIL** (marginal) |
| `.cat` tile | ~120px | pass | pass |

The primary commerce action is the worst target on the page.

### 2.5 Breakpoint discipline

**17 distinct breakpoints** (380, 420, 520, 560, 600, 640, 700, 760, 820, 900, 901, 960, 1000, 1080, 1100, 1280, 1600) across 47 media blocks. `900` appears **16 times**, `901` once — a `max-width:900` / `min-width:901` pair is a hand-rolled "desktop" branch. There is no stated set of device classes, so every new rule picks its own width. This is the root cause of most spacing inconsistency below.

---

## 3. Phase 3 — Product image & merchandising audit

### 3.1 What is genuinely good (credit where due)

Round 18 rebuilt all 18 plates properly, and it shows:

- **Every plate is a measured, uniform pure white.** Border ring = **255.0, std 0.00** on all 18 — verified in `audit-plates.js` output. That is the exact condition required for a white plate to be invisible on a white card. **My composite test measured a 0-level seam** between plate and card on all 18.
- Product occupies **87.5–88.2%** of the longest side, consistently. This is Amazon-standard framing.
- No halos, no lost parts, no alpha fringe (opaque plates, no keying).
- Source is 1024px, shipped at 900px — **supersampled on retina at card size**, which is why the product edges look clean.

**Against the references, on asset quality alone, SwapItOut is *better* than Digitaz.** The references serve grid images at **300×300** (`product_24_1-300x300.jpg`) into a ~287px card — effectively 1× with no retina headroom. That is worth saying plainly: we are not losing on photography resolution.

### 3.2 What the references do better

| Reference behaviour | SwapItOut | Impact |
|---|---|---|
| Boxed ~1320px container; 4 columns of ~287px at *every* desktop width | Full-bleed; 4 cols at 1280, **6** at 1920 | Reference composition is stable and deliberate; ours drifts |
| Product fills its box edge-to-edge (image *is* the box) | Product fills 92% of a padded inner box | Our `padding:16px` + 8% inset costs ~25px of product on every card |
| 3 text rows (eyebrow, title, price) then movement on hover | 5 rows + a permanent full-width black CTA | Reference cards read as product; ours read as posters |
| Cards sit on a tinted `#f6f6f6` field with hairline borders | Flat white on white, hairline border only | Reference cards have separation; ours rely on a 1px border |
| Section rhythm ~24–40px, one value | `section{padding:26px 0}` → `22px` mobile → `section.w{padding-top:clamp(38,4.4vw,74px)}` | Three competing rhythm systems |

### 3.3 The core merchandising verdict

> **The most needed single change is to make the product bigger on desktop by capping the container, not by enlarging the image inside it.**

A 1,300px max-width container with 4 columns and 22px gaps gives a **~308px card**, and with padding reduced to 12px a **282px product** — versus 227px today at 1280 and 228px at 1920. That is a **+24% product scale at 1280** and **+24% at 1920**, achieved by *removing* screen real estate, not adding decoration. Product then sits at ~22% of screen width at 1920 instead of 11.9%, and the whole grid stops looking sparse.

I want to be explicit that this is *not* the same as "make images bigger inside containers": the 92% inset is already near the useful maximum. The gain comes from **column count and container width**.

---

## 4. Phase 4 — Spacing, edges and alignment

### 4.1 There is no spacing scale

Observed values in the shipping sheet:

- Section vertical padding: **26px** (base), **22px** (mobile `!important`), **`clamp(38px,4.4vw,74px)`** (`section.w`). Three different systems.
- `.sh` (section head) bottom margin redefined **six times**: `18px` → `clamp(20px,2.2vw,32px)` → `16px` → `13px` → `14px` → and a separate `padding-top:4px` compensation.
- `.sh h2` font-size redefined to **nine** different values: 22, `clamp(21,2.1vw,30)`, `clamp(20,2vw,26)`, 19, 18, 17, `clamp(19,2vw,25)`, 18, plus a mobile 18.

None of these is wrong in isolation; together they mean **two section heads with identical markup can be different heights on the same page**. That is exactly the "not quite aligned" feeling a shopper cannot name.

### 4.2 Card internal padding

`.p` padding is redefined **24 times**: 14 → 16 → 11 → 10 → 13 → 11 → 16!important → 11!important → `10px 10px 11px!important`. The last one wins. Every prior value is dead weight that still affects specificity battles.

### 4.3 Text measure

- `.sh p{max-width:60ch}` ✅ correct.
- `.tp{max-width:680px}` ✅ correct.
- `.hero p`, `.h1`, `.lead`, `.bnr-tx p`, `.vbnr-tx p`, `.sh h2` — **no max-width.** At 1,792px content these run arbitrarily long. Currently masked by short copy; not safe for real content.

### 4.4 Edges

No text or button sits within 18px of the viewport edge at any width. **No clipping found.** Mobile safe areas are handled (`viewport-fit=cover`, `#btt` moved to `bottom:78px` to clear `.fbar`). This is competent work.

---

## 5. Phase 5 — Scored comparison (honest)

| # | Category | Score | SwapItOut today | What the reference does better | Specific improvement |
|---|---|---|---|---|---|
| 1 | Desktop composition | **5** | Full-bleed, 1,792px content at 1920, 6 columns, product 11.9% of screen | Boxed ~1320, fixed 4-up, stable composition at every width | Cap `.w` at ~1300px above 1440; force 4 columns |
| 2 | Mobile composition | **6** | Deliberate: 3-across categories, 2-up cards, sticky filter bar, safe areas | Narrower cards per row, image-led, tighter type scale | Fix the 320px 1-column collapse; raise product to ≥40% of width |
| 3 | Product image presentation | **6** | Plates are excellent (pure 255, 88% fill, 1024 source) — **better than reference assets** | Product fills the whole box; no inner padding | Reduce `.p .im img` inset and card padding from 16→12 |
| 4 | Product grid consistency | **5** | `auto-fill` reflow: 1/2/3/4/6 columns; card 157→345px | Deliberate fixed column counts per breakpoint | Replace `auto-fill` with explicit column counts |
| 5 | Product card proportions | **5** | Image + 5 text rows + dominant black CTA bar | 3 rows, quiet price movement, hover reveal | Demote CTA to text-link/compact, or show on hover on desktop |
| 6 | Whitespace & spacing | **5** | 3 section rhythms, 6 `.sh` margins, 24 `.p` paddings | One rhythm (~24–40px), consistent | Define a 4/8 spacing scale and use it once |
| 7 | Typography | **6** | Good Inter scale, strong display sizes | Consistent heading sizes, larger minimum body | Kill the 9 `!important` heading sizes; min 11px |
| 8 | Colour consistency | **7** | Disciplined tokens (`--r --y --g --ink --mut --soft --line`) | Similar rigour, plus tinted section grounds | Keep as is; add one tinted section ground for depth |
| 9 | Navigation | **6** | Mega menu, chips, sticky toolbar, search | Cleaner panel geometry | Widen `.mega-mm` on small screens |
| 10 | Visual hierarchy | **5** | 3 rails + featured + catalogue, all re-showing the same 18 SKUs | Distinct modules with distinct content | Collapse to 2 rails; make each genuinely different |
| 11 | Professional credibility | **5** | "Top rated" not sorted by rating; "whole catalogue" shows 10 | Labels match behaviour | Sort the rail; fix the count claim |
| 12 | Overall visual polish | **6** | Round 18 genuinely lifted this: white wells, solid plates, card eyebrows | More refined card chrome | 303 `!important` and 1,229 rules belie polish |

### **Overall: 5.6 / 10**

Honest read: **competent and now technically clean underneath, but not yet "professionally designed" at desktop.** The photography pipeline and mobile scaffolding are genuinely good. The layout system (container, columns, spacing scale, card anatomy) is ad-hoc, and that is what the eye registers as "not quite there". Credibility defects (#11) are the fastest to fix for the largest perceptual gain.

---

## 6. Phase 6 — Functional & technical quality

| Check | Result |
|---|---|
| Broken image refs | **None.** `verify-images.js`: 28 referenced keys, all 32 assets embedded |
| Missing product images | None — 18/18 plates pass the audit |
| JS syntax | `node --check` clean |
| Console errors | None found in code review (browser unavailable — **untested in a real engine**) |
| Broken links / dead buttons | None found; all `data-page` routes exist |
| Cart interaction | Logic coherent (quantity, coupons, delivery threshold, compare, drawer) |
| Layout shift | `<img>` carry `width`/`height`; 9 of 21 lazy-loaded. Risk low |
| **Payload** | `index.html` = **2.23 MB**, of which **2.01 MB is base64 images** (1.51 MB decoded) |
| Duplicated CSS | `.p` ×24, `.p .im` ×12, `.p .add` ×9, `.w` ×9, `.grid` ×9, `.sh h2` ×9, `.cat` ×7 |
| `!important` count | **303** (0.25 per rule) |
| Responsive conflicts | Compounded cascade: later `!important` blocks override earlier ones (e.g. `.cat` geometry set 3× before round 18) |
| **Accessibility — heading order** | **15 `<h1>` elements** (hero carousel) and 4 `<h2>`. Screen readers get 15 top-level headings |
| Accessibility — CTA target | 32px, fails WCAG 2.5.5 AAA |
| Accessibility — alt text | All `<img>` have `alt`; 14 are `alt=""` (some decorative-pattern items, e.g. category tiles, arguably should be named) |
| SEO — title/description/lang | ✅ present and good (`en-ZA`) |
| **SEO — Open Graph** | ❌ **none** (`og:title`, `og:image`, `og:description` absent) |
| **SEO — canonical** | ❌ absent |
| **SEO — JSON-LD** | ❌ **0 blocks** — no `Product`, `Offer`, `AggregateRating`, `LocalBusiness` |

**The performance note that matters:** 2.01 MB of base64 in the HTML document means those bytes are **render-blocking, uncached, and re-downloaded on every visit**. They also cannot be lazy-loaded by the browser, since they are already present in the DOM. For a South African mobile audience on metered data, this is the most consequential technical issue after the layout system. (This is an architectural trade the project made deliberately to make images unfailable — I am not recommending replacing it, only naming the cost.)

---

## 7. Phase 7 — Prioritised defect register

### CRITICAL

**No CRITICAL-severity defects found.** Nothing is broken, clipped off-screen, or inaccessible in the "site does not work" sense. That is a genuine finding, not a compliment — the previous rounds fixed the real breakage.

### HIGH

| ID | Location | Problem | Severity | Recommended correction | Expected result |
|---|---|---|---|---|---|
| H1 | `#rail1` "Top rated this month" | Rail is `P.slice().reverse()` — **not sorted by rating**. 4.4 first, 4.9 fifth. | HIGH | `P.slice().sort((a,b)=>shopRating(b).r-shopRating(a).r)` | Label matches behaviour; credibility restored |
| H2 | `.w` container | Full-bleed `max-width:none`; 1,792px content at 1920 → **6 columns**, product 11.9% of screen | HIGH | `max-width:1300px` above 1440px | Product 228→282px; composition becomes deliberate |
| H3 | `.grid` | `auto-fill` reflow → **1 column at 320px**, 2 at 360, 3 at 1024, 6 at 1920 | HIGH | Explicit counts: 2 / 3 / 4 / 4 | No collapse, no drift |
| H4 | `.p .add` | CTA is 32px tall (fails WCAG 2.5.5 AAA) yet visually dominant; 9px type below 420px | HIGH | Min 44px height, 11px type; demote weight | Legible, tappable, hierarchy no longer inverted |
| H5 | Homepage rails | 3 rails + featured + catalogue all re-show the same 18 SKUs; Smartphone 128GB appears 3× | HIGH | Reduce to 2 rails with genuinely different sort (new-in / best-rated) | Page stops looking padded |
| H6 | Bottom overlay stack | `.ts` (z90, bottom 26) overlaps `.cmp-bar` (z84, bottom 20) and sits over sticky `.fbar` on mobile | HIGH | One reserved bottom stack, mutually exclusive | Toast never covers an active control |
| H7 | "The whole catalogue — Eighteen" | Section renders **10** product cards + 2 ads, not 18 | HIGH | Show all 18, or fix the label | Claim matches reality |

### MEDIUM

| ID | Location | Problem | Severity | Recommended correction | Expected result |
|---|---|---|---|---|---|
| M1 | `section` | Three competing rhythms: `26px`, `22px!important`, `clamp(38,4.4vw,74px)` | MEDIUM | One scale (e.g. 40/56/72) | Predictable vertical rhythm |
| M2 | `.sh` | Bottom margin set 6×; `.sh h2` 9 sizes | MEDIUM | One definition with a clamp | Identical heads render identically |
| M3 | `.p` | Padding set 24×; last `!important` wins | MEDIUM | One value + a mobile override | Cascade becomes readable |
| M4 | Whole sheet | 303 `!important`, 1,229 rules, 17 breakpoints | MEDIUM | Consolidate to a stated breakpoint set (3) | Future changes stop fighting themselves |
| M5 | `.hero p / .h1 / .lead / .bnr-tx p / .vbnr-tx p` | No `max-width` → unbounded measure at 1,792px | MEDIUM | Cap at 60–68ch | Text stays readable with longer copy |
| M6 | `.p .im` | 16px card padding + 8% image inset costs ~25px of product per card | MEDIUM | Padding 16→12, inset 92→96% | +8% product scale for free |
| M7 | `.pd-thumbs button` | 58px thumbnails vs 32px primary CTA | MEDIUM | Rebalance the type/target scale | Consistent control sizing |
| M8 | Document head | 15 `<h1>`, no OG tags, no canonical, **0 JSON-LD** | MEDIUM | One `<h1>` per view; add OG + `Product`/`LocalBusiness` schema | Search and social presentation |
| M9 | Whole page | 2.01 MB base64 in HTML = uncacheable render-blocking payload | MEDIUM | Keep inlining, but lower quality/size on ad art; consider per-page split later | Faster first paint on mobile data |

### LOW

| ID | Location | Problem | Severity | Recommended correction | Expected result |
|---|---|---|---|---|---|
| L1 | `.mega-mm` | 290px panel in a 284px column at 320px | LOW | `max-width:100%` | No edge overhang |
| L2 | `.cat .n` | Count badge hidden, but `catrail` still shows counts | LOW | Reinstate or remove consistently | Consistent information |
| L3 | `.btt` | 42px, not 44px | LOW | 44px | Smallest touch-target failure closed |
| L4 | Category tile `<img alt="">` | Product shown as a category icon with empty alt | LOW | Name the category in alt | Better screen-reader parity |
| L5 | `.stats` | 4 stats in 2 rows on mobile | LOW | Acceptable; consider 2×2 with tighter type | Minor polish |

---

## 8. Phase 8 — Recommended art direction

**The direction: restraint and scale, not decoration.**

The identity is already right — red/yellow/green on white, Baloo display logo, honest "tested, cash, swap" messaging. Do not touch it. What is missing is **a layout system with the confidence to leave things out**.

Three principles for the next round:

1. **Spend screen space on the product, not on chrome.** A capped container, four columns, less card padding, and a quieter CTA together move the product from 11.9% → ~22% of screen width at 1920. That is the difference between "grid of small things on white" and "catalogue".
2. **One value per decision.** One container width. One set of four breakpoints. One section rhythm. One card padding. The current sheet has 24 `.p` paddings and 9 `.sh h2` sizes; every one of those is a place where two identical-looking things can render differently.
3. **Labels must not lie.** "Top rated" needs to be sorted by rating. "Eighteen" needs to show eighteen. With 18 SKUs, the fix for a short catalogue is fewer, better-motivated rails — not three rails that repeat the same products.

**Explicitly not recommended:** more sections, more animation, darker surfaces, more badge colours, larger hero. None of those address what is actually wrong.

---

## 9. Required closing summary

### The five biggest visual weaknesses

1. **Desktop product scale is too small.** 11.9% of screen width at 1920; 228px products in a 1,792px field. The catalogue reads sparse, not premium.
2. **The product card's hierarchy is inverted.** A 32px, 9–10px-type black CTA bar is the loudest object on every card, while being the smallest text on it.
3. **No spacing scale.** Three section rhythms, six section-head margins, nine heading sizes — two identical sections can render at different heights.
4. **Rail repetition.** Three rails plus featured plus catalogue re-show the same 18 products; the page looks bigger than it is and then reveals that it isn't.
5. **The container has no maximum.** Composition at 1440 and at 1920 are different designs, neither of them chosen.

### The five most important mobile corrections

1. **Fix the 320px single-column collapse** — one 284px card per row is a broken composition on the smallest supported phone.
2. **Raise product scale on phones** from 35.9% to ≥40% of viewport width (reduce card padding, raise image inset).
3. **Enlarge the primary CTA** to ≥44px tall with ≥11px type (currently 32px / 9.5px).
4. **Reserve a single bottom stack** for toast / compare / filter bar / back-to-top — they currently overlap in a 6px band.
5. **Remove the 8.5px CTA type at ≤420px** — it is below any legible minimum.

### The five most important desktop corrections

1. **Cap the container at ~1,300px** and force a **4-column** grid.
2. **Replace `auto-fill` with explicit column counts** so 1024/1280/1440/1920 are deliberate.
3. **Reduce card padding 16→12px and image inset 92→96%** for free product scale.
4. **Demote the card CTA** to a compact control (or reveal on hover on desktop) so price and product lead.
5. **Consolidate to 2 rails** with distinct, honest sorts.

### Product-image presentation corrections

1. **Keep the plates exactly as they are** — pure 255 ring, 88% fill, 1024 source, `contain`, never cropped. This is the strongest part of the build and better than the reference's 300×300 assets.
2. **Increase rendered product size by changing the container and column count**, not by enlarging the image inside its box (the 92% inset is already near useful maximum).
3. **Cut card padding 16→12px** and lift the image inset to 96% — worth roughly +8% product scale at no cost.
4. **Uniform 1:1 image boxes** everywhere, as now; keep aspect ratio locked so the catalogue shadow/whitespace stays consistent across all 18 SKUs.
5. **Name the category-tile images in `alt`** — they carry product photography but ship with `alt=""`.

### Proposed implementation sequence

| Stage | Work | Risk | Why first |
|---|---|---|---|
| 1 | Sort the "Top rated" rail; fix the "Eighteen" claim; reduce 3 rails → 2 | Trivial | Highest credibility gain per line changed |
| 2 | Container cap + explicit column counts (2/3/4/4) at 4 breakpoints | Low | Fixes desktop scale, 320px collapse and 1920 drift in one change |
| 3 | Card padding/inset + CTA size and demotion | Low | Product scale and hierarchy |
| 4 | Spacing scale: one section rhythm, one `.sh`, one `.p` padding | Medium (touches many rules) | Removes the "not quite aligned" feeling |
| 5 | Bottom overlay stack; touch-target pass; `<h1>`/OG/JSON-LD | Low | Accessibility + search |
| 6 | Prune duplicated CSS and `!important` (303 → target <100) | Medium | Makes stage 4 stick |

Each stage is independently verifiable, and stages 1–3 alone would move the overall score roughly 5.6 → ~7.

### Changes that should NOT be made

1. **Do not reintroduce `mix-blend-mode:multiply`** on product imagery, or any blend mode. It is what caused the grey/see-through products; the white plate + white well is the correct mechanism.
2. **Do not return to transparent cut-outs.** Every surface is white; a cut-out buys nothing here, adds edge risk, and Merchant Center warns white/cream products (Xbox, EliteBook) can render on black.
3. **Do not re-key the plates from processed files** — `tools/make_plates.py` now guards against this; keep the guard.
4. **Do not add sections, rails, animations or badge colours.** The page does not need more; it needs less duplication and more scale.
5. **Do not darken the site to look expensive.** White is the correct ground for white-plate photography and is doing real work.
6. **Do not replace the single-file / inlined-image architecture.** It is a deliberate reliability trade; optimise within it rather than swapping it.
7. **Do not force a fixed grid that breaks 2-up on phones** — 2-up is correct on phones; 4-up is correct on desktop.
8. **Do not "fix" the 88% plate fill.** It is measured, consistent, and correct.

---

*Nothing in this document has been implemented. No CSS, image, markup, commit or deployment change was made.*
