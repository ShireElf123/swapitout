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
/* A key is satisfied either by an inlined data URI or by a file reference
   into ./images. Both forms resolve at render time through imgsrc(), so
   from the page's point of view they are the same contract: the key exists
   and it points at bytes that are really there. File references are then
   checked to exist on disk, which is stricter than the base64 form was. */
const refs = new Map();
/* The key pattern must allow what build.js actually emits: lowercase ids,
   digits, and hyphenated names like cat-tvs and bn-cash. An earlier version
   of this regex used [a-z0-9]+ and silently matched only 32 of the 42 keys,
   which meant the not-committed check below was inspecting two thirds of the
   page and passing the rest. */
/* The data-URI alternative must span the WHOLE value. The first version
   wrote `data:image\/` and then required the closing quote immediately after
   it, so it could only ever match the literal string "data:image/" - never a
   real base64 payload. Every key therefore looked unembedded, and this
   checker failed a build that had inlined all 42 images correctly. A regex
   that cannot match the thing it looks for is the same class of defect as
   one that matches too much: it reports a number, and the number is
   meaningless. */
for (const m of block[1].matchAll(/"([a-z0-9][a-z0-9-]*)"\s*:\s*"(data:image\/[^"]*|[^"]*images\/[^"]+)"/gi)) {
  embedded.add(m[1]);
  if (!m[2].startsWith('data:image/')) refs.set(m[1], m[2]);
}
/* ---- 2b. keys satisfied by the prerendered markup ----
   The homepage is baked into the HTML at build time, and those photographs are
   removed from the IMG blob so the page does not ship every image twice. A key
   carried by a baked <img data-img="..."> is therefore just as present as an
   inlined one: the bytes are in the document. Without this the check failed a
   build that had in fact baked all 65 home-page images correctly. */
const baked = html.match(/<!--PRERENDER-START-->([\s\S]*?)<!--PRERENDER-END-->/);
if (baked) {
  for (const m of baked[1].matchAll(/data-img="([^"]+)"/g)) embedded.add(m[1]);
}

const fsMod = require('fs');
const pathMod = require('path');
const broken = [];
for (const [k, rel] of refs) {
  if (!fsMod.existsSync(pathMod.join(root, rel))) broken.push(k + ' -> ' + rel);
}
if (broken.length) {
  console.error('verify-images: FAILED — file references point at nothing.');
  for (const b of broken) console.error('  ' + b);
  process.exit(1);
}

/* A file that exists locally but is not committed does not exist on the host,
   because the host builds from a clean clone. That is precisely how ten ad
   banners shipped blank once already: on disk, absent from git. When the page
   referenced images as base64 this could not happen; now that it references
   files by path it can, so it is checked on every build. */
let untracked = [];
try {
  const { execSync } = require('child_process');
  const tracked = new Set(
    execSync('git ls-files images/', { cwd: root })
      .toString().trim().split('\n').filter(Boolean)
  );
  if (tracked.size) untracked = [...refs.values()].filter((r) => !tracked.has(r));
} catch (e) {
  /* not a git checkout - nothing to compare against */
}
if (untracked.length) {
  console.error('verify-images: FAILED — referenced images are not committed.');
  console.error('  These exist locally but would 404 on a clean clone:');
  for (const u of untracked) console.error('  ' + u);
  process.exit(1);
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
  `verify-images: OK — ${wanted.size} referenced keys, all ${embedded.size} resolved (${refs.size} as files, ${embedded.size - refs.size} inline).`
);
