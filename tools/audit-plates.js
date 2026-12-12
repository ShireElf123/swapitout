#!/usr/bin/env node
/*
 * Plate audit. The three defects that kept coming back were all measurable,
 * so they get measured here instead of being eyeballed:
 *   - inconsistent visual weight ("some pics are showing big")
 *   - product bleeding off the canvas ("some arent proportioned right")
 *   - leftover alpha / halos ("u see edges")
 */
const fs = require('fs');
const path = require('path');
let sharp;
try { sharp = require('sharp'); } catch (e) {
  console.error('audit-plates: need sharp (npm i -D sharp)'); process.exit(2);
}

const DIR = path.join(__dirname, '..', 'images');
const MIN_FILL = 18, MAX_FILL = 56;   // bounding-box area, %
const MIN_RING = 250;                 // border must be essentially white

(async () => {
  const files = fs.readdirSync(DIR)
    .filter(f => /^p\d+\.webp$/.test(f))
    .sort((a, b) => parseInt(a.slice(1)) - parseInt(b.slice(1)));
  let bad = 0;
  for (const f of files) {
    const img = sharp(path.join(DIR, f));
    const meta = await img.metadata();
    if (meta.hasAlpha) { console.log(`${f}: FAIL still has an alpha channel`); bad++; continue; }
    const { data, info } = await img.raw().greyscale().toBuffer({ resolveWithObject: true });
    const { width: w, height: h } = info;
    let x0 = w, y0 = h, x1 = -1, y1 = -1;
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++)
        if (data[y * w + x] < 250) {
          if (x < x0) x0 = x; if (x > x1) x1 = x;
          if (y < y0) y0 = y; if (y > y1) y1 = y;
        }
    if (x1 < 0) { console.log(`${f}: FAIL empty`); bad++; continue; }
    const fill = ((x1 - x0 + 1) * (y1 - y0 + 1)) / (w * h) * 100;
    let ring = 255;
    const at = (x, y) => data[y * w + x];
    for (let x = 0; x < w; x++) { ring = Math.min(ring, at(x, 0), at(x, h - 1)); }
    for (let y = 0; y < h; y++) { ring = Math.min(ring, at(0, y), at(w - 1, y)); }
    const clipped = x0 <= 1 || y0 <= 1 || x1 >= w - 2 || y1 >= h - 2;
    const errs = [];
    if (fill < MIN_FILL || fill > MAX_FILL) errs.push(`fill ${fill.toFixed(1)}%`);
    if (clipped) errs.push('product touches the frame');
    if (ring < MIN_RING) errs.push(`border not white (min ${ring})`);
    if (errs.length) { console.log(`${f}: FAIL ${errs.join(', ')}`); bad++; }
    else console.log(`${f}: ok  fill ${fill.toFixed(1)}%`);
  }
  console.log(bad ? `\naudit-plates: ${bad} of ${files.length} failed` : `\naudit-plates: all ${files.length} plates consistent`);
  process.exit(bad ? 1 : 0);
})();
