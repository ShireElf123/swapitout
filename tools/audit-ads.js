#!/usr/bin/env node
/*
 * Ad-ratio audit. Every banner is a full-bleed photo with object-fit:cover,
 * which crops whatever does not match the box. That is what made banners look
 * "half showing" — we shipped 0.81:1 portrait art into a 1.68:1 landscape
 * slot, so cover threw away roughly half of every photo with no error.
 *
 * Each ad is declared with the ratio of the box it actually occupies.
 */
const fs = require('fs');
const path = require('path');
const sharp = require('sharp');

// ratio the container wants. keep in sync with the CSS in index.html
const SLOTS = {
  ad1: 1232 / 3 / 238,     // trio banner  (col width / min-height)
  ad2: 1232 / 3 / 238,
  ad3: 1232 / 3 / 238,
  ad4: 607 / 430,          // in-grid 2x2 ad
  ad5: 300 / 720,          // tall video-style banner
  ad9: 1232 / 200,         // full-row clearance strip
};
const TOLERANCE = 0.22;    // 22% — cover may nudge, not gut the composition

(async () => {
  let bad = 0;
  for (const [name, want] of Object.entries(SLOTS)) {
    const p = path.join(__dirname, '..', 'images', `${name}.jpg`);
    if (!fs.existsSync(p)) { console.log(`${name}: FAIL missing`); bad++; continue; }
    const { width, height } = await sharp(p).metadata();
    const got = width / height;
    const drift = Math.abs(got - want) / want;
    const ok = drift <= TOLERANCE;
    if (!ok) bad++;
    console.log(
      `${name}: ${ok ? 'ok  ' : 'FAIL'} ${width}x${height} = ${got.toFixed(2)}:1  ` +
      `wants ${want.toFixed(2)}:1  drift ${(drift * 100).toFixed(0)}%`
    );
  }
  console.log(bad
    ? `\naudit-ads: ${bad} of ${Object.keys(SLOTS).length} banners will be cropped`
    : `\naudit-ads: all ${Object.keys(SLOTS).length} banners match their slot`);
  process.exit(bad ? 1 : 0);
})();
