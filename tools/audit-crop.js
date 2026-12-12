#!/usr/bin/env node
/*
 * Crop audit.
 *
 * There is a standing rule on this project that product images are never
 * cropped. The well is a fixed 1:1 box and object-fit:contain, so the only
 * way an image could be cut is if the largest dimension it is allowed to
 * occupy exceeds the well. That is now 98% of the well, which leaves 2% of
 * slack in the box and, because every plate keeps a margin around its
 * subject, real slack inside the image too.
 *
 * This asserts the second half of that: at the size the plate is actually
 * rendered, no subject pixel touches the image edge. If a future plate were
 * generated with the subject bleeding to the frame, this fails before it can
 * be clipped on screen.
 */
const fs = require('fs');
const path = require('path');
let sharp;
try { sharp = require('sharp'); } catch (e) {
  console.log('audit-crop: sharp not installed - skipped');
  process.exit(2);
}

// Must match `.p .im img{max-width:98%}` against the desktop well width.
const WELL = 216;
const RENDER = Math.round(WELL * 0.98);
const EDGE = 250;      // grey value below which a pixel counts as subject

(async () => {
  const dir = path.join(__dirname, '..', 'images');
  const plates = fs.readdirSync(dir).filter((f) => /^p\d+\.webp$/.test(f));
  let bad = 0;
  let tightest = null;

  for (const f of plates) {
    const { data, info } = await sharp(path.join(dir, f))
      .resize(RENDER, RENDER, { fit: 'contain', background: '#ffffff' })
      .greyscale()
      .raw()
      .toBuffer({ resolveWithObject: true });

    let minX = info.width, maxX = 0, minY = info.height, maxY = 0;
    for (let y = 0; y < info.height; y++) {
      for (let x = 0; x < info.width; x++) {
        if (data[y * info.width + x] < EDGE) {
          if (x < minX) minX = x;
          if (x > maxX) maxX = x;
          if (y < minY) minY = y;
          if (y > maxY) maxY = y;
        }
      }
    }
    const m = Math.min(minX, info.width - 1 - maxX, minY, info.height - 1 - maxY);
    if (!tightest || m < tightest.m) tightest = { f, m };
    if (m <= 0) {
      console.log(`  FAIL  ${f} subject touches the frame edge - it would be clipped`);
      bad++;
    }
  }

  console.log(
    bad
      ? `audit-crop: ${bad} FAIL`
      : `audit-crop: ${plates.length}/${plates.length} safe at ${RENDER}px - ` +
        `tightest margin ${tightest.m}px (${tightest.f}), nothing clipped`
  );
  process.exit(bad ? 1 : 0);
})();
