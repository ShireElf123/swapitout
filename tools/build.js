#!/usr/bin/env node
/**
 * Links every image in ./images into index.html by file path.
 *
 * Why: the site is a single static page, and the whole payload used to be
 * embedded as base64 - 2.53 MB of it, render-blocking and uncacheable. The
 * files are served from ./images with an immutable cache instead. Missing
 * files are caught at build time by verify-images.js, so the old argument
 * for inlining (silent 404s) no longer applies to the risk.
 *
 * Usage:  node tools/build.js
 * Source: index.html (edit this)  ->  writes index.html in place
 * The generated block lives between /*IMG-START*\/ and /*IMG-END*\// markers.
 */
const fs = require('fs');
const path = require('path');

const root = path.resolve(__dirname, '..');
const indexFile = path.join(root, 'index.html');
const imgDir = path.join(root, 'images');

// Longest side to keep the payload reasonable while staying sharp on retina.
/* product plates stay sharp at 900; the ad banners are wide, so they get
   their own ceiling and are never upscaled. */
const MAX_SIDE = 900;
const MAX_SIDE_AD = 1400;
const QUALITY = 80;

let html = fs.readFileSync(indexFile, 'utf8');

if (!html.includes('/*IMG-START*/')) {
  console.error('index.html is missing the /*IMG-START*/ marker block.');
  process.exit(1);
}

const files = fs
  .readdirSync(imgDir)
  .filter((f) => /^(p\d+|hero\d+|ad\d+|cat-[a-z]+|bn-[a-z]+)\.(jpe?g|png|webp)$/i.test(f))
  .sort((a, b) => {
    const num = (f) => parseInt(f.replace(/^\D+/, ''), 10);
    const grp = (f) => (f.startsWith('p') ? 0 : 1);
    return grp(a) - grp(b) || num(a) - num(b);
  })
  /* The cat-* plates are generated as .jpg then normalised to .webp, so both
     sit in ./images under the same key. Keep only the .webp - it is the
     finished plate, and it is a third of the bytes of the source. */
  .filter((f) => !(/\.jpe?g$/i.test(f) &&
    fs.existsSync(path.join(imgDir, f.replace(/\.jpe?g$/i, '.webp')))));

if (!files.length) {
  console.error('No product images found in ./images');
  process.exit(1);
}

/* ------------------------------------------------------------------
   FILE REFERENCES, NOT BASE64.

   This build used to inline every image as a data URI, which put 2.53 MB
   of base64 - a third of it pure encoding overhead - directly in the HTML.
   That is render-blocking: the browser cannot paint until it has parsed
   the whole document, and 42 separate base64 images cannot be cached,
   lazy-loaded, prioritised or served from a CDN.

   The original reason for inlining was that a wrong path would leave a
   page full of broken images. That risk is now covered better: every key
   referenced by the page is verified to exist on disk by verify-images.js,
   and each one that does not is a build failure rather than a silent 404.

   The generated block keeps the same shape - `var IMG = {key: url}` - so
   no rendering code changes. Point it at ./images/<key>.<ext>, which the
   host serves with an immutable one-year cache.
   ------------------------------------------------------------------ */
const map = {};
let bytes = 0;

for (const file of files) {
  const key = file.replace(/\.(jpe?g|png|webp)$/i, '');
  map[key] = 'images/' + file;
  bytes += fs.statSync(path.join(imgDir, file)).size;
}

const block =
  '/*IMG-START*/var IMG=' + JSON.stringify(map) + ';/*IMG-END*/';

html = html.replace(/\/\*IMG-START\*\/[\s\S]*?\/\*IMG-END\*\//, () => block);

/* Preload the one image that is above the fold. Without this the hero
   photograph is discovered only after the script that renders it has run,
   which costs an extra round trip on first paint. */
const heroPreload =
  '<link rel="preload" as="image" href="images/hero0.webp" fetchpriority="high">';
html = html.replace(
  /<link rel="preload" as="image" href="images\/hero0\.webp"[^>]*>\n?/,
  ''
);
html = html.replace('<link rel="preconnect" href="https://fonts.googleapis.com">',
  heroPreload + '\n<link rel="preconnect" href="https://fonts.googleapis.com">');

fs.writeFileSync(indexFile, html);

const kb = (n) => (n / 1024).toFixed(0) + ' KB';
console.log(
  `Linked ${files.length} image files (${kb(bytes)} on disk) ` +
    `-> ${kb(Buffer.byteLength(html))} of HTML`
);

/* Refuse to finish if the page references a picture that did not get embedded.
   A missing image is a runtime 404 — silent in the build, an empty slot on the
   site. This is what let ten ad banners ship blank. */
const { execFileSync } = require('child_process');
try {
  const out = execFileSync(process.execPath, [path.join(__dirname, 'verify-images.js')], {
    encoding: 'utf8',
  });
  process.stdout.write(out);
} catch (err) {
  process.stdout.write(err.stdout || '');
  process.stderr.write(err.stderr || '');
  process.exit(1);
}

/* And refuse to finish if a product plate has drifted out of spec: wrong
   visual weight, touching the frame, or leftover alpha. Those are the three
   defects that kept coming back, and each one is measurable. */
try {
  const out = execFileSync(process.execPath, [path.join(__dirname, 'audit-plates.js')], {
    encoding: 'utf8',
  });
  process.stdout.write(out);
} catch (err) {
  if (err.code === 2) {
    process.stdout.write('audit-plates skipped (sharp not installed when not needed)\n');
  } else {
    process.stdout.write(err.stdout || '');
    process.stderr.write(err.stderr || '');
    process.exit(1);
  }
}

/* Same for banners: a photo whose ratio does not match its box is silently
   cropped by object-fit:cover, which is what made banners look half-shown. */
try {
  const out = execFileSync(process.execPath, [path.join(__dirname, 'audit-ads.js')], {
    encoding: 'utf8',
  });
  process.stdout.write(out);
} catch (err) {
  if (err.code === 2) {
    process.stdout.write('audit-ads skipped (sharp not installed)\n');
  } else {
    process.stdout.write(err.stdout || '');
    process.stderr.write(err.stderr || '');
    process.exit(1);
  }
}
