#!/usr/bin/env node
/**
 * audit-gallery.js - every gallery angle must actually be the same product.
 *
 * WHY THIS EXISTS
 * ---------------
 * The Dell page shipped with four "angle photos" that were four DIFFERENT
 * laptops, one of them a blown-out photocopy. The homepage gallery looked
 * plausible on a phone screenshot and the code was correct - `galOf()` really
 * did return that product's own files - so nothing caught it, because no check
 * asked the only question that matters: is the thing in the picture the same
 * thing as the hero?
 *
 * It cannot be answered by filename, by the build, or by an existing image
 * audit. It has to be answered by looking at the pixels.
 *
 * HOW
 * ---
 * A difference hash (dHash): scale to 9x8 greyscale, compare each pixel with
 * its right-hand neighbour, and keep the 64 resulting bits as a 64-bit
 * signature. Identical framing gives a tiny Hamming distance; a different
 * machine, a different colour, or a wrongly-exposed copy gives a large one.
 *
 * Gallery shots are different ANGLES of the same object, so they are expected
 * to differ from the hero more than two copies of one image would - the gate
 * is deliberately loose (MAX_DISTANCE) and is there to catch a fundamentally
 * different subject, not to demand identical photographs.
 *
 * A second, independent check catches the other half of the same fault: a
 * posterized or blown-out image has almost all its pixels on a handful of
 * luminance levels. A normal photograph spreads across the range.
 *
 * Usage:  node tools/audit-gallery.js [--verbose]
 */
const fs = require('fs');
const path = require('path');
const sharp = require('sharp');

const ROOT = path.join(__dirname, '..');
const IMG = path.join(ROOT, 'images');
const DETAILS = path.join(IMG, 'details');

// A difference hash was tried first and CANNOT do this job: a closed-lid shot
// of the right laptop and a different all-black laptop hash almost identically
// (old set 84-111 bits apart, new set 67-111 - no separation at all). What
// actually distinguishes one machine from another at thumbnail size is its
// COLOUR makeup, and that separates the two sets cleanly:
//
//   correct angles vs hero : 0.548 - 0.888 intersection
//   wrong laptops vs hero  : 0.370 - 0.500
//
// The threshold sits in that gap.
const MIN_COLOUR_MATCH = 0.53;   // 3D histogram intersection against the hero
const MIN_LEVELS = 40;           // distinct luminance levels inside the product
const MIN_CLIP_SHARE = 0.60;     // share of body pixels allowed on the top 5

const BINS = 6;

/** Coarse 3D RGB histogram over the product, normalised to sum to 1. */
async function colour(file) {
  const { data, info } = await sharp(file)
    .flatten({ background: '#ffffff' })
    .removeAlpha()
    .resize(160, 160, { fit: 'fill' })
    .raw()
    .toBuffer({ resolveWithObject: true });
  const { width: w, height: h, channels: c } = info;
  const h3 = new Float64Array(BINS * BINS * BINS);
  const q = 256 / BINS;
  let n = 0;
  for (let i = 0; i < w * h; i++) {
    const r = data[i * c], g = data[i * c + 1], b = data[i * c + 2];
    if (Math.min(r, g, b) >= 235) continue;          // skip studio white
    const ri = Math.min(BINS - 1, Math.floor(r / q));
    const gi = Math.min(BINS - 1, Math.floor(g / q));
    const bi = Math.min(BINS - 1, Math.floor(b / q));
    h3[ri * BINS * BINS + gi * BINS + bi]++;
    n++;
  }
  if (!n) return h3;
  for (let i = 0; i < h3.length; i++) h3[i] /= n;
  return h3;
}

/** 1.0 = identical colour makeup; 0 = nothing in common. */
function intersection(a, b) {
  let s = 0;
  for (let i = 0; i < a.length; i++) s += Math.min(a[i], b[i]);
  return s;
}

/** Distinct luminance levels and how concentrated they are, inside the subject. */
async function tonality(file) {
  const { data, info } = await sharp(file)
    .flatten({ background: '#ffffff' })
    .removeAlpha()
    .greyscale()
    .raw()
    .toBuffer({ resolveWithObject: true });
  const vals = data;
  const hist = new Uint32Array(256);
  let body = 0;
  for (let i = 0; i < vals.length; i++) {
    if (vals[i] < 200) { hist[vals[i]]++; body++; }   // ignore white background
  }
  if (!body) return { levels: 256, share: 0, body: 0 };
  const levels = hist.reduce((n, c) => n + (c > 0 ? 1 : 0), 0);
  const top = Array.from(hist).sort((a, b) => b - a).slice(0, 5);
  const share = top.reduce((a, b) => a + b, 0) / body;
  return { levels, share, body };
}

(async () => {
  const verbose = process.argv.includes('--verbose');
  if (!fs.existsSync(DETAILS)) {
    console.log('audit-gallery: no images/details directory, nothing to check');
    return;
  }

  const files = fs.readdirSync(DETAILS).filter(f => /^p\d+-\d+\.webp$/.test(f));
  if (!files.length) {
    console.log('audit-gallery: no gallery angles, nothing to check');
    return;
  }

  let fail = 0;
  for (const f of files.sort()) {
    const code = f.split('-')[0];
    const hero = path.join(IMG, `${code}.webp`);
    if (!fs.existsSync(hero)) {
      console.error(`  ${f.padEnd(14)} FAIL no hero plate ${code}.webp to compare against`);
      fail++;
      continue;
    }

    const d = intersection(await colour(hero), await colour(path.join(DETAILS, f)));
    const t = await tonality(path.join(DETAILS, f));

    const problems = [];
    if (d < MIN_COLOUR_MATCH) {
      problems.push(`does not look like ${code} (colour match ${d.toFixed(2)} < ${MIN_COLOUR_MATCH})`);
    }
    if (t.levels < MIN_LEVELS) {
      problems.push(`posterized (only ${t.levels} luminance levels)`);
    }
    if (t.share > MIN_CLIP_SHARE) {
      problems.push(`crushed tonality (${Math.round(t.share * 100)}% of pixels on 5 levels)`);
    }

    if (problems.length) {
      fail++;
      console.error(`  ${f.padEnd(14)} FAIL ${problems.join('; ')}`);
    } else if (verbose) {
      console.log(`  ${f.padEnd(14)} ok   colour ${d.toFixed(2)}`
        + `  levels ${String(t.levels).padStart(3)}  top5 ${Math.round(t.share * 100)}%`);
    }
  }

  if (fail) {
    console.error(`\naudit-gallery: ${fail} of ${files.length} gallery angle(s) are wrong`);
    process.exit(1);
  }
  console.log(`audit-gallery: all ${files.length} gallery angle(s) show their own product`);
})();
