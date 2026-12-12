#!/usr/bin/env node
/**
 * Inlines every image in ./images into index.html as a base64 data URI.
 *
 * Why: the site is a single static page. When the images are separate files,
 * one wrong path, a 404 on a subpath, or a hosting/protection layer that
 * blocks sub-resource requests leaves a page full of broken images. With the
 * bytes embedded there are zero image requests, so images cannot fail.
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

const map = {};
let bytes = 0;

for (const file of files) {
  const key = file.replace(/\.(jpe?g|png|webp)$/i, '');
  const mime = /\.png$/i.test(file) ? 'image/png' : /\.webp$/i.test(file) ? 'image/webp' : 'image/jpeg';
  const buf = fs.readFileSync(path.join(imgDir, file));
  const b64 = buf.toString('base64');
  map[key] = `data:${mime};base64,${b64}`;
  bytes += b64.length;
}

const block =
  '/*IMG-START*/var IMG=' + JSON.stringify(map) + ';/*IMG-END*/';

html = html.replace(/\/\*IMG-START\*\/[\s\S]*?\/\*IMG-END\*\//, () => block);

fs.writeFileSync(indexFile, html);

const kb = (n) => (n / 1024).toFixed(0) + ' KB';
console.log(
  `Inlined ${files.length} images (${kb(bytes)} of base64) into index.html ` +
    `-> ${kb(Buffer.byteLength(html))} total`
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
