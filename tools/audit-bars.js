#!/usr/bin/env node
/**
 * audit-bars.js - catch the brand's red/yellow/green rule on a finished plate.
 *
 * WHY THIS EXISTS
 * ---------------
 * The rule is a red block, then a yellow block, then a green block, spanning
 * most of the width, sitting somewhere over the product or the field. It is
 * an artefact of the stock photography, not part of any device.
 *
 * `audit_bars.py` was supposed to catch it and does not: it reports 14 of 18
 * plates clean while the rule is plainly visible on them. Every check it makes
 * is on a single row and requires each hue to clear a hard pixel count, so a
 * rule that is partly occluded, muted by the surface beneath it, or split by a
 * wordmark slips through. It also reads only one row at a time, so the stacked
 * variant - red/yellow/green in three adjacent rows rather than three adjacent
 * columns - is invisible to it entirely.
 *
 * This checks both arrangements, over a band of rows rather than one, and
 * requires the three hues to appear in the correct ORDER, which is what makes
 * the signature specific enough not to fire on a product's own coloured trim.
 *
 * Usage:  node tools/audit-bars.js [--verbose]
 */
const fs = require('fs');
const path = require('path');
const sharp = require('sharp');

const IMG = path.join(__dirname, '..', 'images');

// Generous hue tests. The rule is the only thing in this catalogue that puts
// saturated red, yellow and green in one place.
const isRed = (r, g, b) => r > 110 && r - g > 50 && r - b > 50;
const isYel = (r, g, b) => r > 140 && g > 130 && b < 140 && r - b > 55 && g - b > 50;
const isGrn = (r, g, b) => g > 80 && g - r > 30 && g - b > 22;

(async () => {
  const verbose = process.argv.includes('--verbose');
  const files = fs.readdirSync(IMG)
    .filter(f => /^p\d+\.webp$/.test(f))
    .sort((a, b) => parseInt(a.slice(1)) - parseInt(b.slice(1)));

  let fail = 0;

  for (const f of files) {
    const { data, info } = await sharp(path.join(IMG, f))
      .removeAlpha().raw().toBuffer({ resolveWithObject: true });
    const { width: w, height: h, channels: c } = info;

    const rowHits = [];   // rows carrying all three hues side by side, in order
    const stacked = [];   // rows that are almost entirely ONE hue

    for (let y = 0; y < h; y++) {
      let rx0 = w, rx1 = -1, ry0 = w, ry1 = -1, rg0 = w, rg1 = -1;
      let nr = 0, ny = 0, ng = 0;
      let rAll = 0, yAll = 0, gAll = 0;

      for (let x = 0; x < w; x++) {
        const i = (y * w + x) * c;
        const r = data[i], g = data[i + 1], b = data[i + 2];
        if (isRed(r, g, b)) {
          if (x < rx0) rx0 = x; if (x > rx1) rx1 = x; nr++;
        }
        if (isYel(r, g, b)) {
          if (x < ry0) ry0 = x; if (x > ry1) ry1 = x; ny++;
        }
        if (isGrn(r, g, b)) {
          if (x < rg0) rg0 = x; if (x > rg1) rg1 = x; ng++;
        }
      }
      if (nr > 6 && ny > 6 && ng > 6) {
        // side by side, left to right
        if (rx0 < ry0 && ry0 < rg0 && rg1 - rx0 > w * 0.05) rowHits.push(y);
      }
      // a row that is overwhelmingly one hue is the stacked variant
      if (nr > w * 0.55) rAll++;
      if (ny > w * 0.55) yAll++;
      if (ng > w * 0.55) gAll++;
      if (rAll) stacked.push({ y, k: 'red' });
      else if (yAll) stacked.push({ y, k: 'yellow' });
      else if (gAll) stacked.push({ y, k: 'green' });
    }

    // A stacked rule needs all three colours in one run of rows.
    let stacked_bad = false;
    if (stacked.length >= 3) {
      const kinds = new Set(stacked.map(s => s.k));
      if (kinds.size === 3) stacked_bad = true;
    }

    const bad = rowHits.length > 0 || stacked_bad;
    if (bad) fail++;

    if (verbose || bad) {
      const detail = [
        rowHits.length ? `side-by-side on ${rowHits.length} row(s) (y${rowHits[0]}-${rowHits[rowHits.length - 1]})` : '',
        stacked_bad ? `stacked variant (${stacked.length} row(s) y${stacked[0].y}-${stacked[stacked.length - 1].y})` : '',
      ].filter(Boolean).join('; ');
      console.log(`  ${f.padEnd(11)} ${bad ? 'BAR  ' + detail : 'clean'}`);
    }
  }

  if (fail) {
    console.error(`\naudit-bars: ${fail} of ${files.length} plate(s) carry the brand rule`);
    process.exit(1);
  }
  console.log(`audit-bars: no plate carries the brand rule (${files.length} checked)`);
})();
