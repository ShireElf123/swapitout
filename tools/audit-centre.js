#!/usr/bin/env node
/**
 * audit-centre.js - every product must sit in the middle of its plate.
 *
 * WHY THIS EXISTS
 * ---------------
 * "The phones are not centred" was reported twice and the existing gates could
 * not see it. `audit-plates.js` measures fill and whiteness from the plate's
 * own bounding box, and when the stock photograph carries a long floor
 * reflection the box stretches to include it - so a phone pressed against the
 * left edge still measures dead centre. The numbers said 50.0% and the cards
 * looked wrong, and the numbers won, twice.
 *
 * This measures the PRODUCT, not the silhouette: anything darker than 170 on
 * the mean channel. No shadow in this catalogue is that dark and no device is
 * lighter, so the box is the machine and nothing else. The brand's tricolour
 * rule is chromatic rather than dark, so it does not enter the box either.
 *
 * Tolerances are deliberately tight on x. A product can read slightly high or
 * low because stand-mounted items (the televisions) have a base that belongs
 * to the object, but there is no reason for any of these photographs to sit
 * off to one side.
 *
 * Usage:  node tools/audit-centre.js [--verbose]
 */
const fs = require('fs');
const path = require('path');
const sharp = require('sharp');

const IMG = path.join(__dirname, '..', 'images');
const MAX_DX = 2.5;   // per cent of plate width
const MAX_DY = 4.5;   // per cent of plate height

const SOLID = 170;    // mean channel below this is product body, never shadow

async function box(file) {
  const { data, info } = await sharp(file)
    .removeAlpha()
    .raw()
    .toBuffer({ resolveWithObject: true });
  const { width: w, height: h, channels: c } = info;
  let x0 = w, y0 = h, x1 = -1, y1 = -1;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const i = (y * w + x) * c;
      const g = (data[i] + data[i + 1] + data[i + 2]) / 3;
      if (g < SOLID) {
        if (x < x0) x0 = x;
        if (x > x1) x1 = x;
        if (y < y0) y0 = y;
        if (y > y1) y1 = y;
      }
    }
  }
  if (x1 < 0) return null;
  return { w, h, x0, y0, x1, y1 };
}

(async () => {
  const verbose = process.argv.includes('--verbose');
  const files = fs.readdirSync(IMG)
    .filter(f => /^p\d+\.webp$/.test(f))
    .sort((a, b) => parseInt(a.slice(1)) - parseInt(b.slice(1)));

  let fail = 0;
  const rows = [];

  for (const f of files) {
    const b = await box(path.join(IMG, f));
    if (!b) {
      console.log(`  FAIL ${f}: no product found`);
      fail++;
      continue;
    }
    const cx = ((b.x0 + b.x1) / 2 / b.w) * 100;
    const cy = ((b.y0 + b.y1) / 2 / b.h) * 100;
    const dx = cx - 50;
    const dy = cy - 50;
    const bad = Math.abs(dx) > MAX_DX || Math.abs(dy) > MAX_DY;
    if (bad) fail++;
    rows.push({ f, cx, cy, dx, dy, bad });
  }

  if (verbose || fail) {
    console.log('  plate      cx%     cy%     dx      dy');
    for (const r of rows) {
      console.log(`  ${r.f.padEnd(10)} ${r.cx.toFixed(1).padStart(6)} ${r.cy.toFixed(1).padStart(6)}` +
        `  ${(r.dx >= 0 ? '+' : '') + r.dx.toFixed(1)}  ${(r.dy >= 0 ? '+' : '') + r.dy.toFixed(1)}` +
        (r.bad ? '   <-- OFF CENTRE' : ''));
    }
    console.log('');
  }

  if (fail) {
    console.error(`audit-centre: ${fail} of ${files.length} plate(s) off centre ` +
      `(limit +/-${MAX_DX}% x, +/-${MAX_DY}% y)`);
    process.exit(1);
  }
  console.log(`audit-centre: all ${files.length} products sit centred in their plates`);
})();
