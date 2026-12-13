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

/* ---------------------------------------------------------------
   ORIGIN - the one place the public domain is declared.

   Every absolute URL in the document (canonical, og:url, og:image,
   twitter:image, the JSON-LD @id and url fields) is derived from this,
   so they can never drift apart or point at different hosts.

   Why it matters: these all pointed at https://swapitout.co.za, which is
   not attached to the Vercel project - the project's only domain is
   swapitout-wheat.vercel.app (checked against the Vercel API). Canonical
   and og:url were therefore telling Google and every social card to
   resolve a host that does not serve this site, and og:image was telling
   them the share image lives there too.

   Change this one line when swapitout.co.za is attached to the project,
   and every reference follows. Override without editing the file with
   SITE_ORIGIN=https://example.com node tools/build.js
   --------------------------------------------------------------- */
const ORIGIN = (process.env.SITE_ORIGIN || 'https://swapitout-wheat.vercel.app')
  .replace(/\/+$/, '');

let html = fs.readFileSync(indexFile, 'utf8');

// Normalise every absolute self-reference to ORIGIN. Matches any scheme+host
// followed by a path that is either empty, "/", "#..." or "/images/..." so it
// rewrites canonical, og:url, og:image, twitter:image and the JSON-LD fields
// without touching third-party links or the tel:/mailto: ones.
const STALE = /https?:\/\/(?!www\.)[a-z0-9.-]+(?=\/?(?:#|"|$)|\/images\/)/gi;
const before = html;
html = html.replace(STALE, (m) => {
  // leave genuine third-party hosts alone
  if (/vercel\.app|schema\.org|fonts\.|cdn|google|facebook|twitter|x\.com/i.test(m)) return m;
  return ORIGIN;
});
if (before !== html) {
  const n = (before.match(STALE) || []).length;
  console.log(`Origin: rewrote ${n} absolute URL(s) to ${ORIGIN}`);
}

if (!html.includes('/*IMG-START*/')) {
  console.error('index.html is missing the /*IMG-START*/ marker block.');
  process.exit(1);
}

/* Extra angle shots for the product gallery live in images/details and are
   named <product>-<n>.webp (p9-1, p9-2, ...). They are real photographs of the
   SAME unit, unlike the old gallery which listed RELATED PRODUCTS as if they
   were more photos of the thing being viewed. */
const detailDir = path.join(imgDir, 'details');
const detailFiles = fs.existsSync(detailDir)
  ? fs.readdirSync(detailDir).filter((f) => /^[a-z0-9]+-\d+\.(jpe?g|png|webp)$/i.test(f))
  : [];

const files = fs
  .readdirSync(imgDir)
  .filter((f) => /^(p\d+|hero\d+|ad\d+m?|cat-[a-z]+|bn-[a-z]+)\.(jpe?g|png|webp)$/i.test(f))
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
   SELF-CONTAINED IMAGES. THIS IS DELIBERATE - DO NOT "OPTIMISE" IT AGAIN.

   A previous pass switched this to plain file references ("images/p0.webp")
   to cut the HTML from 2.33 MB to 308 KB. That broke every picture on the
   live site: the Vercel project runs on the Node framework preset, and with
   no "main" in package.json Vercel does not run server.js at all - it routes
   unlisted paths to the single index.html entrypoint. Only index.html and
   package.json were reachable; every /images/* request fell into that
   fallback and returned HTML instead of a picture.

   The page had been working before precisely BECAUSE it inlined base64:
   there was no second request to fail. That is the whole reason the original
   build inlined, and removing it traded a guaranteed-working page for a
   smaller one that depended on static hosting being configured correctly.

   The size is the price of the page rendering anywhere the HTML renders -
   file://, a CDN, a misconfigured host, an offline demo. If you ever do want
   external files, first prove the host serves /images/x.webp as image/webp
   and NOT as the SPA fallback HTML.
   ------------------------------------------------------------------ */
const map = {};
let bytes = 0;
let rawBytes = 0;

const MIME = {
  '.webp': 'image/webp', '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg', '.png': 'image/png'
};

for (const file of files) {
  const key = file.replace(/\.(jpe?g|png|webp)$/i, '');
  const ext = path.extname(file).toLowerCase();
  const buf = fs.readFileSync(path.join(imgDir, file));
  rawBytes += buf.length;
  map[key] = 'data:' + (MIME[ext] || 'application/octet-stream') +
    ';base64,' + buf.toString('base64');
}

bytes = Object.values(map).reduce((n, v) => n + v.length, 0);

/* Gallery images: key is the full "<product>-<n>" so the render code can look
   up every angle for a product without knowing how many exist. */
const gal = {};
for (const file of detailFiles) {
  const key = file.replace(/\.(jpe?g|png|webp)$/i, '');
  const ext = path.extname(file).toLowerCase();
  const buf = fs.readFileSync(path.join(detailDir, file));
  rawBytes += buf.length;
  gal[key] = 'data:' + (MIME[ext] || 'application/octet-stream') +
    ';base64,' + buf.toString('base64');
  bytes += gal[key].length;
}

const block =
  '/*IMG-START*/var IMG=' + JSON.stringify(map) + ';' +
  'var GAL=' + JSON.stringify(gal) + ';/*IMG-END*/';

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
  `Inlined ${files.length} images (${kb(rawBytes)} on disk -> ${kb(bytes)} base64) ` +
    `-> ${kb(Buffer.byteLength(html))} of self-contained HTML`
);
console.log(
  `Gallery: ${detailFiles.length} extra angle views for ` +
  `${new Set(detailFiles.map((f) => f.replace(/-\d+\..*$/, ''))).size} products.`
);
console.log('Images are embedded as data URIs: the page needs no second request.');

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
