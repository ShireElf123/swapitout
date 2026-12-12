# Round 21 — Stage 2: the product card and the rails

Third and last commit of this turn. Stage 0 was content, Stage 1 was the
layout system, Stage 2 is the card itself.

## Card anatomy, in the brief's order

| element | spec | measured |
|---|---|---|
| sale badge | 12px offset inside the image layer | `top:12px; left:12px`, inside `.im` |
| image well | 1:1, white plate, contained | 194.8 × 194.8, `object-fit:contain` |
| product fill | 86–88% of the well | **88.0% both axes** |
| category | 13px, grey | 13px `--mut`, one line, ellipsis |
| title | 14px, two lines | 14px, clamped to exactly 2 |
| price | 17px bold | 17px / 800 |
| condition grade | right of the price | A/B/C chip, `justify-content:space-between` |
| action | below | full-width, 40px (44 on phone) |

The badge sits inside the `.im` layer as an absolutely positioned child, so
the photograph is no longer a sibling that can paint over it. That was the
z-index bug from Round 20; it is now structurally impossible.

## Hover

Hovering a card shows a white panel, a soft shadow, and a column of three
round 36px icons beside the image (wishlist, quick view, compare). Verified
by measurement, not by reading CSS:

```
1440px  cards=18  shifted=0  docH 8877 -> 8877
1024px  cards=18  shifted=0  docH 9996 -> 9996
 390px  cards=18  shifted=0  docH 13000 -> 13000
```

Not one of 18 cards changes x, y, width or height on hover, and the
document height does not move. The icons are opacity + `translateX` only,
and the shadow is the only other change.

On touch and at ≤1024px the icon column is hidden: a hover affordance that
cannot be hovered is a defect, and the same three actions exist on the PDP.

## Rails

The rail is one bordered container (`1px solid --line`, radius 5) with the
cards separated by `border-right:1px solid`. Measured: container border
`1px rgb(230,234,242)`, gap `0px`, each child `br=1px`. The last child drops
its divider so the strip does not end on a stray line.

Card counts per view: 5 at ≥1280, 4 at 1024–1279, 3 at 768–1023, and 2.3
visible on a phone (43% flex basis), which is the brief's swipe-row spec.

## Problems found and fixed while doing this

1. **Two card renderers.** `card()` (rails) and `shopCard()` (grids) were
   separate functions that had drifted apart. `card()` still printed the old
   small/title/trust/price/button stack. There is now one function.
2. **The Add-to-cart button was grey.** Nine `.p .add` rules had accumulated;
   the last one painted `--soft` on `--soft`. Now declared once, last, dark.
3. **The deal tile left three empty cells.** Six featured products plus the
   tile is seven cells; in a five-column grid the seventh sat alone with the
   rest of the row blank. The tile now spans the remainder of its row, so the
   grid closes flush at 2, 3, 4 and 5 columns.
4. **The deal tile had a 340px blank column.** Rebuilt as two columns (copy,
   photograph), each a flex stack, so no cell can be empty and nothing
   stretches anything else.
5. **On a phone the tile's CTA came before its product.** Reordered to
   headline → photo → saving → CTA.
6. **`margin-top:auto` on the button** pushed the price and the button apart
   on a stretched row. The action now follows the price; slack sits under
   the card's note line, where it belongs.

## Measured

`scrollWidth === innerWidth` at 360, 390, 430, 768, 1024, 1280, 1440, 1920.
Smallest font 11px at all eight. Smallest target 16px (a narrow category
word; its box is 20px tall inside a card, and the neighbouring controls are
40–44).

**No badge overlaps a title and no text overflows a card** at 390, 430, 768,
1024 or 1440 — checked against the rendered boxes of every `.p`.

37/37 browser checks pass (one was updated: the compare icon moved from
index 1 to index 2 because the brief puts wishlist first). Zero horizontal
overflow across all 64 overlay/width states.

## Honest notes

- **`capture.js` prints `img/card` at 35–42%.** That is image-box height ÷
  *card* height, and the card now carries a category line, two title lines
  and a note line it did not carry before. The plate audit still reports
  88.0% fill inside the white 1:1 well, which is what the rule refers to.
- The card's `<small>` category line and the `.rt.trust` block from Stage 0
  are now retired (`.meta-row`/`.rt.trust` are `display:none`); the grade
  moved into the price row where the brief wants it.
- Quick view, compare and wishlist all still work — verified through the
  handlers, not just visually.

## Files

- `index.html` — one card renderer, new anatomy, rail container, tile rebuild
- `audit/round-21-shots/stage2-{360,390,430,768,1024,1280,1440,1920}.jpg`
