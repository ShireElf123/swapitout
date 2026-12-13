# Image inventory p0–p17 and first generation batch

Nothing here is committed to `images/`. All replacements sit in
`audit/candidates/` for review. **No production asset has been overwritten.**

Baseline `7a052d0` (live). Branch `arena/7cdcad06-swapitout`. PR #26 stays a
draft.

---

## 1. Production image mapping

Resolved from `var P` in `index.html` — this is the authoritative mapping, not
an assumption.

| Key | Product name in catalogue | File |
|---|---|---|
| p0 | Lenovo ThinkPad P51 15.6" | `images/p0.webp` |
| p1 | Rugged Android Tablet 4G | `images/p1.webp` |
| p2 | Skyworth BS700 Portable Boom Speaker | `images/p2.webp` |
| p3 | PS5 DualSense Wireless Controller | `images/p3.webp` |
| p4 | Canon EOS-1D X Pro DSLR Body | `images/p4.webp` |
| p5 | Smartphone 128GB Unlocked | `images/p5.webp` |
| p6 | 43 inch LED Smart TV | `images/p6.webp` |
| p7 | Over-Ear Wireless Headphones | `images/p7.webp` |
| p8 | Sport Smart Watch | `images/p8.webp` |
| p9 | Dell Latitude 5000 Series Laptop | `images/p9.webp` |
| p10 | HP EliteBook 840 G5 i5 | `images/p10.webp` |
| p11 | Samsung Galaxy Note 64GB Unlocked | `images/p11.webp` |
| p12 | iPhone 8 64GB Unlocked | `images/p12.webp` |
| p13 | Xbox One S 1TB Console | `images/p13.webp` |
| p14 | Canon EOS 700D + 18-55mm Lens | `images/p14.webp` |
| p15 | 32 inch HD Smart TV | `images/p15.webp` |
| p16 | Studio Headphones with Cable | `images/p16.webp` |
| p17 | Fitness Tracker Smart Watch | `images/p17.webp` |

All are 1000×1000 RGB WebP. Plate background is pure `255,255,255`; the card
well is `#fff` and the plate sits on `--plate: #f7f9fc` only in thumbnail rails.

---

## 2. Inventory classification

Measured on the shipped files. "Coloured px" counts strongly saturated pixels;
"edge" is the median 10→90% transition width at the strongest edges.

### A. Definitely needs regeneration — 2

| Key | Defect | Evidence |
|---|---|---|
| **p3** | Two thin red and green **glowing light strips** curve down the inside of both grips, with halo bleed onto the surrounding plastic. A DualSense has no such accents. | 1,711 coloured px in two components (915 + 796); the red reads `#e07060` with a soft bloom, i.e. a light source, not moulded plastic. |
| **p7** | A red/yellow/**green** stripe running the length of **both** ear cups, mirrored. | ~1,800 coloured px in two components mirrored left/right. |

### B. Needs closer inspection — 0 remaining

Every other plate was inspected and either failed to reproduce the described
defect or turned out to be genuine. See §3.

### C. Already clean — retain — 16

p0, p1, p2, p4, p5, p6, p8, p9, p10, p11, p12, p13, p14, p15, p16, p17.

---

## 3. Claims that did not hold up — do not "fix" these

This section exists because acting on the brief's descriptions would destroy
good product photography.

| Brief claim | What the file actually shows |
|---|---|
| **p1 "unnatural grey, speckled band"** | Does not exist. 9,100 mid-grey px, and 7,336 of them are in the bottom row band — that is the **contact shadow**. The one coloured component is the teal Android screen, which is genuine. |
| **p5 / p11 "damaged bezels, ghosting, masking residue"** | Not reproducible. p5 shows 0 coloured px; its strongest edges are clean (a 4× zoom of the top-left corner shows a crisp blend curve). p11 shows 0 coloured px, bezel intact, 17,058 mid-grey px of which 15,764 are the contact shadow. Both were already verified clean in the previous pass. |
| **p9 Dell "masking or smudging"** | No residue. Only 1,413 mid-grey px total, all in the shadow region. Clean studio shot with intact Dell logo. |
| **p3 "red and green physical accents — preserve them"** | **Wrong.** A DualSense is black/white with no red or green. The marks are a glowing light strip, not moulded plastic. Preserving them would preserve the defect. |
| **p7 "SonicGear accent stripe"** | Recorded as a genuine feature in an earlier pass. Re-examined: **reversed.** SonicGear sells solid-colour units (white, red, yellow, black, green) — not a red/yellow/green triple stripe on a black unit, and the site's brand hex `#d81f2a / #ffd21f / #5fae2f` matches 0% of the stripe pixels within 28. |
| **p4, p8, p14 "coloured elements"** | **Genuine — must be preserved.** p4 is a Canon EF 24-70mm f/2.8L II USM with its authentic **L-series red ring** and real lens markings. p14 is an EF-S 18-55mm with real markings and coating refraction. p8's red and green are **on-screen UI icons** (heart rate, flame, running figure, music note). |
| **p13 Xbox "damaged white casing"** | Already corrected in the previous pass and verified. Retain. |

### Caveat on p7's stripe — I am not certain

The stripe is rendered convincingly: it has real 3D contour, shading and a
highlight along the shoulder of the ear cup, which is not what a flat overlay
looks like. It also does not match the site's brand hex, so it is not this
site's rule.

It could be a genuine design motif on a specific SonicGear model I could not
identify. **If you have the physical unit and it has this stripe, keep p7.** The
proposed replacement removes it.

---

## 4. Batch 1 — two replacements, awaiting approval

Both were produced **from the live file as a visual reference**, not from a
text description alone. That matters: two text-only attempts at the controller
both produced distorted grips, and were rejected before anything was staged.

| | p3 | p7 |
|---|---|---|
| Original file | `images/p3.webp` | `images/p7.webp` |
| Replacement staged at | `audit/candidates/p3-batch1.webp` | `audit/candidates/p7-batch1.webp` |
| Product | PS5 DualSense Wireless Controller | Over-Ear Wireless Headphones |
| Reason | Remove glowing red/green light strips | Remove red/yellow/green stripe |
| Dimensions | 1000×1000 | 1000×1000 |
| File size | 32 KB | 44 KB |
| Coloured px after | **0** | **0** |
| Border ring | 255, std 0.00 | 255, std 0.00 |
| Centring dx / dy | +0.25% / +1.10% | −0.05% / +0.75% |
| Fill | 87.9% | 87.7% |
| Before/after | `audit/candidates/batch1-p3-p7.jpg` | same |

### Rejected along the way

- p3 attempt 1 (text-only): grips splayed and elongated, D-pad split into four
  separate keys, action buttons scattered. Rejected on geometry.
- p3 attempt 2 (text-only): D-pad and buttons correct, grips still too long and
  splayed. Rejected on proportions.
- p7 attempt 1: product good, but the background carried a faint **grey box**
  (245–252) with a 255 border — the exact residue class this project exists to
  remove. Re-flattened before staging.

---

## 5. What I did not do

- Did not modify `images/`, `index.html`, CSS, catalogue data, pricing or stock.
- Did not touch the 16 plates classified clean.
- Did not remove the Canon L-series red ring, the on-screen UI colours on p8,
  or the teal Android screen on p1.
- Did not merge, promote or deploy anything.
