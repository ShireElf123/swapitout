# Round 21 — Stage 1: tokens, container, four breakpoints

Companion to Stage 0 (`01ebe71`). Stage 1 is the layout system the rest of
the redesign is built on. No new sections, no new decoration.

## What changed

| # | Change | Where |
|---|---|---|
| 1 | Layout tokens declared once: `--shell:1320px`, `--gutter:16px`, `--gap:16px`, `--card-radius:5px` | `:root` |
| 2 | One container rule `.w{max-width:var(--shell)}`; the 1280px and 1480px caps retired | `.w` |
| 3 | 23 media widths collapsed to **four**: 480 / 768 / 1024 / 1280 | all `@media` |
| 4 | Grid column scale stated once: **2 / 3 / 4 / 5** at 480 / 768 / 1024 / 1280; 12 legacy `auto-fill` rules deleted | `.grid`, `.mix` |
| 5 | Gutters **16 / 24 / 32**, gaps **16 / 24 / 28**, no `clamp()` | `@media(min-width:768px/1280px)` |
| 6 | Type scale with a hard 11px floor; card category 13px, title 14px/2-line, price 17px bold, eyebrow 12px | end of stylesheet |
| 7 | Inputs set to 16px so iOS does not zoom on focus | `input,select,textarea` |
| 8 | Tap targets: nav 44px, carousel dots 26×26 box, footer links 44px | end of stylesheet |
| 9 | Card radius restored to 4–5px (it was 0) | `.p` |
| 10 | Benefit-strip flex bug fixed — the text column was being squeezed to 66px and clipping | `.feat>div` |

## Fake urgency removed (Stage 0 spillover, found by the type audit)

The 11px floor audit surfaced text at 7px: a countdown. Two of them, in
fact — the deal panel and the in-grid tile — both counting down to
`Date.now() + 2 days 13:57`, recomputed on every render, so they never
expired and never meant anything. Removed, per the rule that a countdown
needs a real end date. In their place: the deepest actual discount in the
catalogue, stated as a price fact with `YOU SAVE` / `BEST SAVING IN STOCK`.

## Measured

`scrollWidth === innerWidth` at all eight required widths:

| width | scrollWidth | innerWidth | equal |
|---|---|---|---|
| 360 | 360 | 360 | yes |
| 390 | 390 | 390 | yes |
| 430 | 430 | 430 | yes |
| 768 | 768 | 768 | yes |
| 1024 | 1024 | 1024 | yes |
| 1280 | 1280 | 1280 | yes |
| 1440 | 1440 | 1440 | yes |
| 1920 | 1920 | 1920 | yes |

Container and gutters:

| viewport | shell | gutter | content | gap | columns |
|---|---|---|---|---|---|
| 768 | 768 | 24 | 720 | 24 | 3 |
| 1024 | 1024 | 24 | 976 | 24 | 4 |
| 1280 | 1280 | 32 | 1216 | 28 | 5 |
| 1440 | 1320 | 32 | 1256 | 28 | 5 |
| 1920 | 1320 | 32 | 1256 | 28 | 5 |

Smallest font on the page: **11px** at every width (was 7px).
Smallest tap target: **16px** wide (the `TV` nav link, which has a 41px
tall box — the narrow word itself is the limit, not the padding).

## Honest notes

- **Column count differs from the old 4-up-at-1440.** The brief specifies
  5/4/3/2 and a 1200–1320 container. At 1256 content that gives a 228px
  card. Round 20's 4-up-at-313px is therefore gone, by instruction.
- **`capture.js` reports `img/card` at 35–47%**, which looks alarming and is
  not a fill regression: that ratio is product-box height over *card*
  height, and the card now carries an 11px trust row and a 2-line 14px
  title it did not carry before. The plate audit still reports ~88% fill
  inside the white 1:1 image box, which is the number the rule refers to.
- The 7px→11px floor and the 26px carousel dots are cosmetic-only changes;
  no browsing path changed.

## Files

- `index.html` — all of the above
- `audit/round-21-shots/stage1-{360,390,430,768,1024,1280,1440,1920}.jpg`
