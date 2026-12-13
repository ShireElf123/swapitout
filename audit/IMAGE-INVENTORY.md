# Image inventory p0–p17 and first generation batch

Nothing here is committed to `images/`. All replacements sit in
`audit/candidates/`. **No production asset has been overwritten.** PR #26
stays a draft; nothing merged, nothing deployed.

Baseline `7a052d0` (live). Branch `arena/7cdcad06-swapitout`.

---

## 1. Production image mapping

Resolved from `var P` in `index.html` — authoritative, not assumed.

| Key | Product name in catalogue |
|---|---|
| p0 | Lenovo ThinkPad P51 15.6" |
| p1 | Rugged Android Tablet 4G |
| p2 | Skyworth BS700 Portable Boom Speaker |
| p3 | PS5 DualSense Wireless Controller |
| p4 | Canon EOS-1D X Pro DSLR Body |
| p5 | Smartphone 128GB Unlocked |
| p6 | 43 inch LED Smart TV |
| p7 | Over-Ear Wireless Headphones |
| p8 | Sport Smart Watch |
| p9 | Dell Latitude 5000 Series Laptop |
| p10 | HP EliteBook 840 G5 i5 |
| p11 | Samsung Galaxy Note 64GB Unlocked |
| p12 | iPhone 8 64GB Unlocked |
| p13 | Xbox One S 1TB Console |
| p14 | Canon EOS 700D + 18-55mm Lens |
| p15 | 32 inch HD Smart TV |
| p16 | Studio Headphones with Cable |
| p17 | Fitness Tracker Smart Watch |

All 1000×1000 RGB WebP, pure white plate background.

---

## 2. Classification

Revised after inspecting **every plate at full resolution across four
quadrants each** (not thumbnails, not metrics alone).

### A. Regenerate — 2

| Key | Defect | Confirmed by |
|---|---|---|
| **p3** | Two thin **red and green glowing light strips** run down the inside of both grips, with halo bleed onto the plastic. | Full-res quadrant shows a soft bloom around each strip — a light source, not moulded plastic. Sony's DualSense light bar sits **beside the touchpad**, where Sony moved it from the DualShock's rear; there are no illuminated strips in the grips of any DualSense. |
| **p6** | **Fabricated UI text** on the TV panel: an app tile carries the pseudo-word **"Comengnd Home"**, and the status line renders **"Gaunched3"** where a real set reads "Connected". Hardware is otherwise correct — bezel, stand, screen geometry, and the Netflix / YouTube / Prime Video / Disney+ / Hulu / Spotify marks are all faithful. | Full-res zoom — see `audit/candidates/cmp-p6.jpg`. |

### B. Decided by you — approved for regeneration

**p7 — now approved.** The ear-cup branding reads **"SONIC"** over **garbled
pseudo-text** ("ADDO" / "AUDIO"). Nonsense glyphs cannot come from a real
product. Per your decision the listing is treated as **generic**: the candidate
is a premium generic over-ear headset matching the existing product's
appearance, with **no claimed model, no invented name and no branding**. The
stripe was not assumed genuine and is removed.

### C. Approved for regeneration — p10

p10 was previously "flag and not act". You directed a reference-guided
candidate to address the **trackpad smudge** and the **unreadable keycap
legends**, preserving the HP logo, keyboard layout, key positions, screen,
hinges and physical proportions.

### D. Retain — 14

p0, p1, p2, p4, p5, p8, p9, p11, p12, p13, p14, p15, p16, and **p17** (the
71-pixel red glow does not justify replacing the photograph).

### Disclosed minor blemish — 1

**p17:** 71 coloured pixels, a faint red glow on the band edge at (392–400,
673–687). Small enough to disappear at card size; noted for completeness, not
proposed for regeneration.

---

## 3. Claims that did not hold up — do not "fix" these

| Brief claim | What the file actually shows |
|---|---|
| **p1 "unnatural grey, speckled band"** | Does not exist. 9,100 mid-grey px, 7,336 of them in the bottom band — the **contact shadow**. The coloured component is the genuine teal Android screen; icons and bezel are clean and correctly rendered. |
| **p5 "damaged bezel, ghosting, masking residue"** | Not reproducible. 0 coloured px. Contrast-boosted the whole panel to expose any residue — only the genuine diagonal screen reflection and normal sensor noise. 4× corner zoom shows a crisp blend curve. |
| **p11 "masking residue"** | 0 coloured px, 302/302 symmetric bezel, 17,058 mid-grey px of which 15,764 are contact shadow. Clean. |
| **p9 Dell "smudging"** | 1,413 mid-grey px total, all shadow. Clean, Dell logo intact, correct Latitude proportions. |
| **p10 HP "clean"** | Mostly holds, but the **keyboard legends are nonsense glyphs** and there is a dark smudge on the left trackpad edge. Visually invisible at card size; I am deliberately **not** opening this as a defect because the same applies to keycap type on most catalogue photography at 1000 px, and regenerating risks the HP logo and keyboard layout. Flagging it, not acting on it. |
| **p3 "red and green physical accents"** | **Wrong.** A DualSense is black/white with no red or green accents. Preserving them would preserve the defect. |
| **p7 "SonicGear accent stripe is genuine"** | **Reversed**, see §2B. |
| **p4, p8, p14 coloured elements** | **Genuine — preserve.** p4 is a Canon EOS-1D X with a 24-70mm f/2.8 L USM — authentic **L-series red ring** and real lens markings ("CANON LENS EF 24-70mm 1:2.8"). p14 is an EOS 700D with a real EF-S 18-55mm IS STM and legible barrel text. p8's red and green are **on-screen UI icons** (138 bpm heart, 456 kcal flame, running figure, music note, gear). |
| **p13 Xbox "damaged white casing"** | Corrected in the earlier pass and verified. Retain. |

### Verified clean at full resolution

p0 — "Lenovo" and "ThinkPad" crisp, red TrackPoint authentic.
p2 — "SKYWORTH" crisp on real mesh texture, control row correct.
p6 — the *hardware* is fine (bezel, stand, screen); the defect is the fake UI *content*.
p12 — iPhone 8 white face, correct home button, camera, speaker grille.
p13 — Xbox One S, correct vent perforation and Xbox logo.
p15 — 32" TV, screen imagery genuine (no fabricated logos on this one).
p16 — studio headphones, coiled cable and 6.35mm jack rendered correctly.

---

## 4. Batch 1 — four candidates, staged and awaiting approval

All four were produced **from the live file as a visual reference**, not from
text prompts. Every file is 1000×1000 WebP, border ring 255 with std 0.00, and
centred within tolerance. Nothing is committed to `images/`.

| Key | Original | Candidate | Product | Reason | KB | dx/dy | Clean |
|---|---|---|---|---|---|---|---|
| p3 | `images/p3.webp` | `audit/candidates/p3-batch1.webp` | PS5 DualSense | Remove red/green glowing grip strips | 32 | +0.25 / +1.10 | 0 coloured px |
| p6 | `images/p6.webp` | `audit/candidates/p6-batch1.webp` | 43" LED Smart TV | Remove fabricated UI text | 41 | +0.10 / +1.30 | 0 text; tiles icon-only |
| p7 | `images/p7.webp` | `audit/candidates/p7-batch1.webp` | Over-Ear Headphones | Remove stripe and garbled branding | 34 | −0.05 / +2.50 | 0 coloured px, 0 text |
| p10 | `images/p10.webp` | `audit/candidates/p10-batch1.webp` | HP EliteBook 840 G5 | Trackpad smudge + keycap glyphs | 19 | +0.05 / −0.05 | smudge gone, keys blank |

Before/after: `cmp-p3.jpg`, `cmp-p6.jpg`, `cmp-p7.jpg`, `cmp-p10.jpg`.

### Per-candidate notes

**p3** — Sony's DualSense light bar sits beside the touchpad; there are no
illuminated strips in the grips of any DualSense. Strips removed with the
original as reference, so silhouette, grip length and angle, thumbsticks, D-pad
and all four face buttons are unchanged. Two text-only attempts were rejected
first (splayed grips, split D-pad).

**p6** — Only the screen *content* was rebuilt. Bezel, screen geometry,
pedestal stand with flat foot, straight-on angle, composition and contact
shadow are preserved from the reference. Every tile is a simple geometric
pictogram with **no letters, words or brand marks** — no invented names, per
your instruction. The brief's own fallback (icon tiles rather than invented
words) was used deliberately.

**p7** — Treated as a generic listing: no model claimed, no invented name, no
branding at all. Stripe removed rather than assumed genuine. Preserved the
three-quarter angle, oval ear cups, stitched headband cushion, slider arms,
yoke, fold hinge and right-cup controls. Verified to have **zero text** at full
resolution — the defect that triggered the replacement.

**p10** — Viewpoint was allowed to settle to a cleaner head-on framing; the
bounding-box aspect ratio is 1.244 against the original's 1.247, so physical
proportions are unchanged. HP logo verified legible and correctly formed at 8×
zoom. Keycaps are now **blank and clean** rather than carrying gibberish —
chosen deliberately over invented lettering.

### Rejected along the way

- p3 attempt 1 (text-only): splayed elongated grips, D-pad split into four keys.
- p3 attempt 2 (text-only): buttons correct, grips still too long.
- p7 attempt 1 (earlier pass): faint grey box in the background, 245–252, with
  a 255 border — the exact residue class this project exists to remove.

## 5. What I did not do

- Did not modify `images/`, `index.html`, CSS, catalogue data, pricing or stock.
- Did not regenerate the 15 plates classified clean.
- Did not remove the Canon L-series red ring, p8's on-screen UI colours, or the
  teal Android screen on p1.
- Did not merge, promote or deploy anything.

---

## 6. Systemic finding: clipped contact shadows (measured)

Corrects an earlier hand-waved claim of "14 of 18". Measured properly: for every
plate, the modal row where the shadow meets the background, the **single-row
jump** at that row, and the **width of the span** showing it. A real shadow
fades over many rows; a masked cut-out steps several levels in one row across
hundreds of pixels.

Data: `audit/shadow-edges.json`.

| Plate | Cut row | Row jump | Span | Verdict |
|---|---|---|---|---|
| p0 | 853 | 8.9 | 407 px | **clipped** |
| p1 | 948 | 3.3 | 93 px | **clipped** |
| p2 | 901 | 7.1 | 422 px | **clipped** |
| p3 | 813 | 3.1 | 251 px | **clipped** |
| p4 | 958 | 3.2 | 117 px | **clipped** |
| p5 | 964 | 5.6 | 199 px | **clipped** |
| p6 | 816 | 5.3 | 422 px | **clipped** |
| p10 | 852 | 6.2 | 422 px | **clipped** |
| p11 | 962 | 8.9 | 197 px | **clipped** |
| p16 | 962 | 5.8 | 176 px | **clipped** |
| p17 | 950 | 4.3 | 100 px | **clipped** |
| p7 | 966 | 1.8 | 341 px | natural |
| p8 | 939 | 1.7 | 100 px | natural |
| p12 | 939 | 2.3 | 186 px | natural |
| p13 | 723 | 1.0 | 33 px | natural |
| p15 | 840 | 0.7 | 224 px | natural |
| p9, p14 | — | — | — | measured as scattered, i.e. no single straight cut |

**11 of 18 clipped, 5 natural, 2 inconclusive.**

Two caveats, stated deliberately:

1. p0 and p10 show a jump of ~6–9 levels into a value of ~245, then reach pure
   white about 30 rows lower. That is consistent with a product that has a flat
   base **plus** a soft shadow; the "jump" is the base edge, not necessarily a
   mask. They are grouped with the clipped set because the step is large, but
   they are the weakest cases.
2. a single-row step of 3 levels against a 250 background is at the edge of
   perceptibility. This is a real artefact of cut-out compositing, but it is
   **not** what makes an image look unprofessional at card size. The visible
   defects remain p2's rectangular grey block and shadow edge, p6's fabricated
   text, p3's strips and p7's garbled branding.

The practical conclusion: the brief's worry about "unnatural shadows" is
justified but is **one systemic compositing artefact across most of the
catalogue**, not sixteen separate repairs. Fixing it for every plate means
regenerating nearly the whole catalogue, which conflicts with "do not generate
unnecessary replacements".

---

## 7. p2 and p5 resolved

**p5 — CLEAN, retain.** Body is centred to dx −0.05%, dy −0.05% with identical
293 px margins left and right. Background is flat 255 with std 0.00 in every
sampled corner. The earlier "+2.45% off-centre" reading was an artefact of
including the soft shadow in the bbox. p5 has only the borderline systemic
shadow step (2.8 levels) and does **not** justify regeneration.

**p2 — DEFECTIVE, regenerated.** Confirmed two separable faults:
1. a machine-cut shadow bottom, 7.3 level single-row step across 422 px;
2. a hard-edged rectangular grey block to the right of the body with a crisp
   vertical left edge and a horizontal top — a pasted cut-out, not a shadow.

A compositing fix was tried first, as the brief suggested. It removed the hard
bottom step (6.63 → 2.17) and left the product **bit-identical**, but it did
**not** remove the rectangular grey block. That block is structural, so p2 was
regenerated instead.

## 8. Compositing fix: tested, partial, not adopted as the catalogue fix

The feathering routine was written, validated (product pixels bit-identical,
only pixels ≥200 touched, lossless output so no re-encode noise), and run across
the 11 clipped plates. Results:

- edges softened on 10 of 11;
- **but the visible defect on p2 was a grey block, not an edge**, and feathering
  cannot remove it;
- the remaining steps are 1–3 levels on a 250 background, which is at the
  threshold of perception and invisible at card size.

Conclusion: the systemic shadow artefact is real but is **not** worth
regenerating 11 products for. It is recorded here, and the fixer is preserved
at `audit/tools/soften-shadow-edges.py` should the client ever want the whole
catalogue touched up. Adopting it would also change nearly every plate, which
the brief rules out ("do not generate unnecessary replacements").

---

## 9. p12 — CORRECTED: was wrongly classified clean

**The earlier "clean" verdict was unsound.** It rested on "0 strongly saturated
pixels", which proves nothing about edge definition or surface smudges — a
different measurement entirely. Measured properly:

| Property | p12 as shipped | What it means |
|---|---|---|
| Max saturation (free-range) | 30 | no rainbow strip survives; that earlier claim does not reproduce |
| Body luminance vs background | **242 against 255** | only 13 levels of separation |
| Left edge ramp | **10+ levels over ~1px, with muddy intermediates (142, 180, 191)** | soft, hazy cut-out edge |
| Chin surface (x350–650, y856–880) | mean 241 with **std dropping to 1.2** | faint horizontal smudge streak |

So the smudge and the soft-edge problem are **both real**, and the earlier
recommendation was right: generate a fresh, properly lit white iPhone rather
than rescue the cut-out.

**p12 is now regenerated and staged** (`audit/candidates/p12-batch1.webp`).
Body reads at 240.4, edge is crisp, chin is clean. The "rainbow strip" claim is
recorded as **not reproducible** — I am not going to fix `p12`.

Lesson recorded: saturation count is not an edge or smudge test. Any future
"clean" verdict on a white-on-white product needs an edge-ramp measurement.
