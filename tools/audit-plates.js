#!/usr/bin/env node
/*
 * Plate audit.
 *
 * Every defect that came back round after round is measurable, so it gets
 * measured here instead of being eyeballed:
 *
 *   - a plate that is not pure white  -> a visible grey box on a white card
 *                                         (this is the "see through" look:
 *                                         the plate edge WAS the artefact)
 *   - a plate with a vignette         -> uneven field, grey corners
 *   - inconsistent visual weight      -> "some pics are showing big"
 *   - product bleeding off the canvas -> "some arent proportioned right"
 *   - leftover alpha                  -> halos, "u see edges"
 *
 * Since round 18 the plates are opaque white-background photographs, so the
 * checks are: no alpha, a border ring that is uniform 255, and a constant
 * longest-side fill with clear margin.
 *
 * Run automatically by tools/build.js; standalone via: node tools/audit-plates.js
 */
const fs = require('fs');
const path = require('path');
let sharp;
try { sharp = require('sharp'); } catch (e) {
  console.error('audit-plates: need sharp (npm i -D sharp)'); process.exit(2);
}

const DIR = path.join(__dirname, '..', 'images');

const FILL_MIN = 0.84;      // longest side of the silhouette / canvas
const FILL_MAX = 0.92;
const RING_MIN = 254;       // every border pixel must be white
const RING_STD_MAX = 1.0;   // and the field must be flat, not vignetted
const MIN_COVERAGE = 0.06;  // at least 6% of the plate is product

(async () => {
  const files = fs.readdirSync(DIR)
    .filter(f => /^p\d+\.webp$/.test(f))
    .sort((a, b) => parseInt(a.slice(1)) - parseInt(b.slice(1)));

  let bad = 0;
  for (const f of files) {
    const img = sharp(path.join(DIR, f));
    const meta = await img.metadata();
    if (meta.hasAlpha) { console.log(`${f}: FAIL still has an alpha channel`); bad++; continue; }

    const { data, info } = await img.raw().toBuffer({ resolveWithObject: true });
    const { width: w, height: h, channels: ch } = info;
    const lum = (x, y) => {
      const i = (y * w + x) * ch;
      return 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
    };

    // --- silhouette bbox: any pixel that is solidly product.
    // 246, not 250, on purpose. Several of these stock photographs carry a
    // very soft studio shadow (p13, the Xbox, worst of all): it touches 247 at
    // its faintest fringe, which is invisible in a card but would drag a
    // 250-threshold bbox 3% wider and report a fill of 94% for a product that
    // is actually sitting at 88%. The shadow is part of the photograph's
    // treatment and is kept; it is simply not the product.
    // A silhouette measured at several thresholds shrinks as the threshold
    // tightens, and then stops: what is left is the solid product. The lowest
    // threshold before it starts eating the object is the honest measure.
    // One fixed threshold cannot work across the set — p11's plate is 247
    // grey (an off-white stock photograph), so its soft haze survives even a
    // 248 cut while p13's haze does not.
    let x0 = w, y0 = h, x1 = -1, y1 = -1;
    for (const t of [250, 248, 246, 244, 242, 240]) {
      let a0 = w, b0 = h, a1 = -1, b1 = -1;
      for (let y = 0; y < h; y++) {
        for (let x = 0; x < w; x++) {
          if (lum(x, y) < t) {
            if (x < a0) a0 = x; if (x > a1) a1 = x;
            if (y < b0) b0 = y; if (y > b1) b1 = y;
          }
        }
      }
      if (a1 < 0) break;
      const side = Math.max(a1 - a0 + 1, b1 - b0 + 1);
      const prev = Math.max(x1 - x0 + 1, y1 - y0 + 1);
      // stop once tightening no longer removes haze (the side stabilises)
      if (x1 >= 0 && Math.abs(side - prev) <= 3) break;
      x0 = a0; y0 = b0; x1 = a1; y1 = b1;
    }
    let ink = 0;
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++)
        if (lum(x, y) < 246) ink++;
    if (x1 < 0) { console.log(`${f}: FAIL empty plate`); bad++; continue; }

    // --- border ring: pure and flat
    let ringMin = 255;
    let sum = 0, sum2 = 0, n = 0;
    const probe = (x, y) => {
      const v = lum(x, y);
      if (v < ringMin) ringMin = v;
      sum += v; sum2 += v * v; n++;
    };
    for (let x = 0; x < w; x++) { probe(x, 0); probe(x, h - 1); }
    for (let y = 0; y < h; y++) { probe(0, y); probe(w - 1, y); }
    const mean = sum / n;
    const std = Math.sqrt(Math.max(0, sum2 / n - mean * mean));

    const fill = Math.max(x1 - x0 + 1, y1 - y0 + 1) / Math.max(w, h);
    const coverage = ink / (w * h);
    const clipped = x0 <= 1 || y0 <= 1 || x1 >= w - 2 || y1 >= h - 2;

    const errs = [];
    if (ringMin < RING_MIN) errs.push(`border not pure white (min ${ringMin.toFixed(0)})`);
    if (std > RING_STD_MAX) errs.push(`uneven plate field (std ${std.toFixed(2)})`);
    if (fill < FILL_MIN || fill > FILL_MAX) errs.push(`fill ${(fill * 100).toFixed(1)}%`);
    if (clipped) errs.push('product touches the frame');
    if (coverage < MIN_COVERAGE) errs.push(`product only ${(coverage * 100).toFixed(1)}% of plate`);

    if (errs.length) { console.log(`${f}: FAIL ${errs.join(', ')}`); bad++; }
    else console.log(`${f}: ok  fill ${(fill * 100).toFixed(1)}%  ring ${ringMin.toFixed(0)}/std ${std.toFixed(2)}`);
  }

  console.log(bad
    ? `\naudit-plates: ${bad} of ${files.length} failed`
    : `\naudit-plates: all ${files.length} plates are pure white, evenly filled and consistent`);
  process.exit(bad ? 1 : 0);
})();
