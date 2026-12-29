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


;(async () => {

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
    if (/vercel\.app|schema\.org|fonts\.|cdn|google|facebook|twitter|x\.com|wa\.me/i.test(m)) return m;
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
    .filter((f) => /^(p\d+|hero\d+|ad\d+m?|cat-[a-z]+|bn-[a-z]+|logo|logo-lockup)\.(jpe?g|png|webp)$/i.test(f))
    /* Deterministic ordering. The old comparator derived a number with
       parseInt(f.replace(/^\D+/,'')) which is NaN for hero0, ad5, ad9m and the
       cat- and bn- files, so their relative order came from readdir and changed
       between runs - the build was not byte-reproducible. Sort on the original
       name as the final tiebreak so two builds of the same tree always produce
       the same bytes. Note: do not write a slash-star sequence inside this
       comment; it closes the comment early and breaks the whole build. */
    .sort((a, b) => {
      const num = (f) => {
        const m = f.match(/^[a-z]+(\d+)/i);
        return m ? parseInt(m[1], 10) : Number.MAX_SAFE_INTEGER;
      };
      const grp = (f) => (f.startsWith('p') ? 0 : f.startsWith('hero') ? 1
        : f.startsWith('ad') ? 2 : f.startsWith('cat-') ? 3 : 4);
      return grp(a) - grp(b) || num(a) - num(b) || a.localeCompare(b);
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
  let sharp = null;
  try { sharp = require('sharp'); } catch { /* optional */ }
  if (!sharp) {
    process.stdout.write('WARNING: sharp not installed - images will be inlined at full size.\n');
  }

  const map = {};
  let bytes = 0;
  let rawBytes = 0;
  let encodedBytes = 0;

  const MIME = {
    '.webp': 'image/webp', '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg', '.png': 'image/png'
  };

  /* Encode at the declared cap. sharp is optional: if it is missing we fall
     back to the raw bytes rather than failing the build, but that is logged
     loudly because it roughly triples the page weight. */
  async function encodeForInline(file, dir, key, cap) {
    const src = path.join(dir, file);
    const buf = fs.readFileSync(src);
    rawBytes += buf.length;
    if (!sharp) return buf;
    try {
      const img = sharp(buf, { failOn: 'none' });
      const meta = await img.metadata();
      const longest = Math.max(meta.width || 0, meta.height || 0);
      const pipeline = longest > cap
        ? img.resize({ width: meta.width >= meta.height ? cap : null,
                       height: meta.height > meta.width ? cap : null,
                       fit: 'inside', withoutEnlargement: true })
        : img;
      // Preserve alpha for PNG-sourced assets; plates are photographic.
      return await pipeline
        .webp({ quality: QUALITY, effort: 5, smartSubsample: true })
        .toBuffer();
    } catch (e) {
      process.stdout.write(`  ! ${key}: could not re-encode (${e.message}); inlining raw\n`);
      return buf;
    }
  }

  const mainJobs = files.map(async (file) => {
    const key = file.replace(/\.(jpe?g|png|webp)$/i, '');
    const cap = key.startsWith('ad') ? MAX_SIDE_AD : MAX_SIDE;
    const out = await encodeForInline(file, imgDir, key, cap);
    return [key, out];
  });

  /* Gallery images: key is the full "<product>-<n>" so the render code can look
     up every angle for a product without knowing how many exist. */
  const gal = {};
  const galJobs = detailFiles.map(async (file) => {
    const key = file.replace(/\.(jpe?g|png|webp)$/i, '');
    const out = await encodeForInline(file, detailDir, key, MAX_SIDE);
    return [key, out];
  });

  const mainOut = await Promise.all(mainJobs);
  const galOut = await Promise.all(galJobs);

  /* Assign in file order, not completion order. sharp encodes concurrently, so
     writing straight into map inside each job made the key order depend on
     which image happened to finish first - the built page changed bytes
     between runs even when the tree was identical. */
  for (const [key, out] of mainOut) {
    encodedBytes += out.length;
    map[key] = 'data:image/webp;base64,' + out.toString('base64');
  }
  for (const [key, out] of galOut) {
    encodedBytes += out.length;
    gal[key] = 'data:image/webp;base64,' + out.toString('base64');
  }

  bytes = Object.values(map).reduce((n, v) => n + v.length, 0);
  for (const v of Object.values(gal)) bytes += v.length;

  const block =
    '/*IMG-START*/var IMG=' + JSON.stringify(map) + ';' +
    'var GAL=' + JSON.stringify(gal) + ';/*IMG-END*/';

  html = html.replace(/\/\*IMG-START\*\/[\s\S]*?\/\*IMG-END\*\//, () => block);

  /* ------------------------------------------------------------------
     INLINE ANY IMAGE REFERENCED FROM STATIC MARKUP.

     The logo and the splash lockup are written into the HTML by hand, so they
     do not pass through render() and were never covered by the blob above.
     They kept pointing at images/logo.webp, and the Vercel project serves ONLY
     index.html: every /images/* request falls through to the SPA fallback and
     returns HTML. Result: the header logo 404'd on the live site and the alt
     text "SWAPITOUT" rendered in its place - a regression that no local test
     could have caught, because file:// resolves the path happily.

     Any src="images/x.webp" still present after the blob is built is now
     rewritten to the inlined data URI, so a static image can never depend on
     the host serving files again.
     ------------------------------------------------------------------ */
  const staticRefs = [...new Set(
    [...html.matchAll(/src="images\/([A-Za-z0-9_-]+)\.(?:webp|png|jpe?g)"/g)]
      .map(m => m[1])
  )].filter(k => map[k] || gal[k]);

  for (const k of staticRefs) {
    const uri = map[k] || gal[k];
    const re = new RegExp('src="images/' + k + '\\.(?:webp|png|jpe?g)"', 'g');
    html = html.replace(re, 'src="' + uri + '"');
  }
  if (staticRefs.length) {
    process.stdout.write(
      `inlined ${staticRefs.length} static image reference(s) from markup: ` +
      staticRefs.join(', ') + '\n');
  }

  /* The hero preload below still points at images/hero0.webp for the same
     reason. It is a link, not a src, and a failed preload is only a wasted
     hint - but it is also a request that 404s, so it is emitted as the data
     URI too. */


  /* Preload the one image that is above the fold. Without this the hero
     photograph is discovered only after the script that renders it has run,
     which costs an extra round trip on first paint. */
  const heroUri = map['hero0'] || gal['hero0'] || 'images/hero0.webp';
  const heroPreload =
    '<link rel="preload" as="image" href="' + heroUri + '" fetchpriority="high">';
  html = html.replace(
    /<link rel="preload" as="image" href="(?:images\/hero0\.webp|data:image\/webp)[^"]*"[^>]*>\n?/,
    ''
  );
  html = html.replace('<link rel="preconnect" href="https://fonts.googleapis.com">',
    heroPreload + '\n<link rel="preconnect" href="https://fonts.googleapis.com">');

  /* Split the single mega-<script> so the document can paint before the
     image data is decoded. Measured on this page: the combined script put the
     render() call at 99.9% of a 3.5 MB document, which on a mid-range phone
     meant a blank content area for over a minute while nav and footer (static
     markup) had already painted. Giving the image block its own <script> lets
     the parser reach body content sooner and keeps the logic in one place. */
  html = splitImageDataScript(html);

  /* Bake the homepage into the HTML. Until now <main> shipped empty and every
     card, section and photograph came from render() at runtime. On a phone that
     did not finish that script, the page showed a header, a footer and nothing
     between them. After this, the catalogue is real markup: it paints with
     JavaScript disabled, blocked, still parsing, or dead. */
  const { prerender } = require('./prerender.js');
  const pre = prerender(html, map, gal);
  html = pre.html;

  /* Each baked <img> is tagged with data-img="<key>". Those photographs are now
     in the markup as data URIs, so keeping them in the blob too would ship every
     home-page image twice. Drop the keys the baked markup already carries; the
     runtime rebuilds its table from the DOM (see BAKED in index.html) and
     anything only client-side routes need stays in the blob. */
  const bakedKeys = new Set();
  for (const m of pre.markup.matchAll(/data-img="([^"]+)"/g)) bakedKeys.add(m[1]);

  let movedBytes = 0;
  for (const k of Array.from(bakedKeys)) {
    if (map[k]) { movedBytes += map[k].length; delete map[k]; }
    if (gal[k]) { movedBytes += gal[k].length; delete gal[k]; }
  }

  const newBlock =
    '/*IMG-START*/var IMG=' + JSON.stringify(map) + ';' +
    'var GAL=' + JSON.stringify(gal) + ';/*IMG-END*/';
  html = html.replace(/\/\*IMG-START\*\/[\s\S]*?\/\*IMG-END\*\//, () => newBlock);

  process.stdout.write(
    'prerender: baked ' + Math.round(pre.stats.bytes / 1024) + ' KB of homepage markup, ' +
    pre.stats.images + ' images tagged; ' + Math.round(movedBytes / 1024) +
    ' KB moved out of the blob (' + Object.keys(map).length + ' keys remain)\n');

  html = splitImageDataScript(html);


/* Kept deliberately simple and reversible: if the markers are absent we return
   the document untouched rather than guessing. */
function splitImageDataScript(doc) {
  /* Put the image data in its own <script> and tag it, so the parser reaches
     <main> and the render call without first walking a 1.5 MB string literal,
     and so later runs can find the block again.

     Two states have to round-trip, because the built file is the next build's
     input:
       (a) one script holding image data + all the logic -> split it;
       (b) already split but stripped of the tag          -> re-tag it.
     An earlier version only handled (a) and returned early on (b), so the id
     vanished on the next build and the audit had nothing to recognise. */
  const imgStart = doc.indexOf('/*IMG-START*/');
  if (imgStart < 0) return doc;
  const imgEnd = doc.indexOf('/*IMG-END*/');
  if (imgEnd < 0) return doc;

  const openTagStart = doc.lastIndexOf('<script', imgStart);
  if (openTagStart < 0) return doc;
  const openTagEnd = doc.indexOf('>', openTagStart) + 1;

  let bodyEnd = imgEnd + '/*IMG-END*/'.length;
  const close = doc.indexOf('</script>', bodyEnd);
  if (close < 0) return doc;

  const imgBody = doc.slice(openTagEnd, bodyEnd);
  const logicBody = doc.slice(bodyEnd, close);

  const head = doc.slice(0, openTagStart) + '<script id="__imgdata">' + imgBody;

  // Nothing but whitespace after the image block: already split, just re-tag.
  if (!logicBody.trim()) {
    return head + doc.slice(bodyEnd);
  }
  // Otherwise move the logic into its own script.
  return head + '</script>\n<script>' + logicBody + doc.slice(close);
}

  /* Fail loudly rather than emitting a broken page. The previous failure mode
     was a syntax error in this very file that produced no output at all, and a
     run that "looked" reproducible only because index.html never changed. */
  const opens = (html.match(/<script/g) || []).length;
  const closes = (html.match(/<\/script>/g) || []).length;
  if (opens !== closes) {
    throw new Error(`built document has ${opens} <script> but ${closes} </script>`);
  }
  if (!html.includes('/*IMG-START*/') || !html.includes('/*IMG-END*/')) {
    throw new Error('built document lost its IMG markers');
  }
  if (html.length < 500000) {
    throw new Error(`built document is suspiciously small: ${html.length} bytes`);
  }

  /* Refuse to ship a page whose content depends on JavaScript to become
     visible, or whose image blob swallows the whole script. Both faults
     produced a nav + footer + blank catalogue on a real phone. */
  fs.writeFileSync(indexFile, html);
  {
    const { execFileSync } = require('child_process');
    try {
      const out = execFileSync(process.execPath, [path.join(__dirname, 'audit-render.js')], {
        encoding: 'utf8',
      });
      process.stdout.write(out);
    } catch (err) {
      process.stdout.write(err.stdout || '');
      process.stderr.write(err.stderr || '');
      process.exit(1);
    }
  }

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


})().catch((e) => { console.error(e); process.exit(1); });
