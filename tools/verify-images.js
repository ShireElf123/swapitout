#!/usr/bin/env node
/**
 * Fail the build when a photograph the page references is not embedded.
 *
 * Why this exists
 * ---------------
 * The ad banners are .jpg, and `images/*.jpg` was in .gitignore. Vercel builds
 * from a clean clone, so tools/build.js found no ad files, inlined only the
 * product plates, and quietly produced an index.html where every `imgsrc("adN")`
 * fell back to a relative path that did not exist in the deployment. The page
 * shipped with blank advertisement slots and nothing anywhere reported it,
 * because a missing image is a runtime 404, not a build error.
 *
 * This checker closes that hole: it reads every image key the render code can
 * ask for and asserts that the built page embeds it.
 *
 * Run automatically at the end of tools/build.js, and standalone via:
 *   node tools/verify-images.js
 */
const fs = require('fs');
const path = require('path');

const root = path.resolve(__dirname, '..');
const indexFile = path.join(root, 'index.html');
const imgDir = path.join(root, 'images');

const html = fs.readFileSync(indexFile, 'utf8');

/* ---- 1. what can the render code ask for? ---- */
const wanted = new Set();

// imgsrc("literal")
for (const m of html.matchAll(/imgsrc\(\s*["']([a-z0-9]+)["']\s*\)/gi)) {
  wanted.add(m[1]);
}
// data sources in the hero/slide arrays: img:"heroN"
for (const m of html.matchAll(/\bimg\s*:\s*["']([a-z0-9]+)["']/gi)) {
  wanted.add(m[1]);
}
// promoBanner / gridAd / rowAd object literals: {img:"adN"
for (const m of html.matchAll(/\bimg\s*:\s*"([a-z0-9]+)"/gi)) {
  wanted.add(m[1]);
}
// explicit hero/ad references inside template literals
for (const m of html.matchAll(/imgsrc\(\s*"([a-z0-9]+)"\s*\)/gi)) {
  wanted.add(m[1]);
}

/* product plates come from the data array: {i:"p0", ... */
for (const m of html.matchAll(/\{i:\s*"(p\d+)"/g)) {
  wanted.add(m[1]);
}

/* ---- 2. what did the build actually embed? ---- */
const block = html.match(/\/\*IMG-START\*\/([\s\S]*?)\/\*IMG-END\*\//);
if (!block) {
  console.error('verify-images: no IMG block in index.html — run tools/build.js first.');
  process.exit(1);
}
const embedded = new Set();
for (const m of block[1].matchAll(/"([a-z0-9]+)"\s*:\s*"data:image\//gi)) {
  embedded.add(m[1]);
}

/* ---- 3. what exists on disk but was skipped? ---- */
const onDisk = new Set(
  fs
    .readdirSync(imgDir)
    .map((f) => f.replace(/\.(jpe?g|png|webp)$/i, ''))
    .filter((f) => /^(p\d+|hero\d+|ad\d+)$/i.test(f))
);

const missing = [...wanted].filter((k) => !embedded.has(k)).sort();
const skipped = [...onDisk].filter((k) => !embedded.has(k)).sort();

if (missing.length || skipped.length) {
  console.error('\nverify-images: FAILED — the page would ship with broken pictures.');
  if (missing.length) {
    console.error('  referenced but NOT embedded:');
    for (const k of missing) {
      const exists = onDisk.has(k);
      console.error(
        `    ${k}  ${exists ? '(on disk — the build skipped it)' : '(FILE IS MISSING from images/)'}`
      );
    }
  }
  if (skipped.length) {
    console.error('  on disk but never embedded: ' + skipped.join(', '));
  }
  console.error(
    '\n  Fix: make sure the source file exists under images/ AND is not ignored by\n' +
      '  .gitignore. Vercel builds from a clean clone, so anything untracked does\n' +
      '  not exist during the build.\n'
  );
  process.exit(1);
}

console.log(
  `verify-images: OK — ${wanted.size} referenced keys, all ${embedded.size} embedded assets accounted for.`
);
