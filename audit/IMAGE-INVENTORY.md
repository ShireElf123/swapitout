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

### B. Needs your decision — 1

**p7.** The stripe question is now settled by evidence that has nothing to do
with brand colours: the ear-cup branding reads **"SONIC"** over **garbled
pseudo-text** ("ADDO" / "AUDIO"). Genuine SonicGear Airphone III / Airphone 3
units carry the SonicGear logo plus the model name on each ear cup, and are
sold in solid colourways (white, red, yellow, black, green) — never as a black
unit with a red/yellow/green triple stripe. Nonsense glyphs cannot come from a
real product: they indicate a generated image.

**Recommendation: regenerate p7.** But per your instruction I have **not**
proposed it — the candidate is marked ON HOLD in `cmp-p7.jpg`.

### C. Retain — 15

p0, p1, p2, p4, p5, p8, p9, p10, p11, p12, p13, p14, p15, p16, p17.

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

## 4. Batch 1

| | p3 | p6 |
|---|---|---|
| Original file | `images/p3.webp` | `images/p6.webp` |
| Replacement staged at | `audit/candidates/p3-batch1.webp` | pending |
| Product | PS5 DualSense Wireless Controller | 43" LED Smart TV |
| Reason | Remove red/green glowing grip strips | Remove fabricated UI text |
| Dimensions | 1000×1000 | — |
| File size | 32 KB (was 33 KB) | — |
| Coloured px after | **0** | — |
| Border ring | 255, std 0.00 | — |
| Centring dx / dy | +0.25% / +1.10% | — |
| Comparison | `audit/candidates/cmp-p3.jpg` | — |

p3 was produced **from the live file as a visual reference**, not from text
alone. Two text-only attempts were rejected first: one gave splayed, elongated
grips with the D-pad split into four loose keys, the second kept the buttons
right but the grips too long. The reference-guided render preserves the
silhouette, grip length, grip angle, thumbstick placement, D-pad and button
layout.

p6 is held until you approve the p3 method — regenerating a TV means
composing a completely new screen image, and I would rather not build that on
an unapproved approach.

---

## 5. What I did not do

- Did not modify `images/`, `index.html`, CSS, catalogue data, pricing or stock.
- Did not regenerate the 15 plates classified clean.
- Did not remove the Canon L-series red ring, p8's on-screen UI colours, or the
  teal Android screen on p1.
- Did not remove p7's stripe — held for your decision.
- Did not merge, promote or deploy anything.
