#!/usr/bin/env node
/* Guards the two faults that made the live site show nav, footer and a blank
   product area. Both were invisible to every other audit because the HTML was
   well-formed and the JavaScript happy-path worked.

   1. Content must not depend on JavaScript to become visible. Every section
      ships with class="rv", which is opacity:0 until a script adds .in. If a
      single init call throws, .in is never added and the catalogue stays
      invisible while the static nav and footer paint normally.
   2. The image blob must live in its own <script>, so the parser reaches the
      markup and the render call without first walking a multi-megabyte string
      literal. An earlier "split" silently did nothing and shipped one script
      covering 88% of the document with render() on the final line.
*/
const fs = require('fs');
const path = require('path');

const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const problems = [];

/* ---- 1. reveal must be scoped to a class that JS itself sets ---- */
// Only an UNSCOPED .rv rule is a fault. ".js .rv{opacity:0}" is correct.
if (/(^|\})\s*\.rv\{opacity:0/m.test(html) || /\n\.rv\{opacity:0/.test(html)) {
  problems.push('.rv is hidden without a .js guard - a script error hides the catalogue');
}
if (!/\n\.js \.rv\{/.test(html)) {
  problems.push('no .js .rv rule - the reveal is either always on or always off');
}
if (!/documentElement\.className\s*\+=/.test(html) && !/classList\.add\(\s*"js"/.test(html)) {
  problems.push('no early "js" class is set, so the .js-scoped reveal rules never apply');
}

/* ---- 2. image blob must be alone in its own script ---- */
const scripts = [];
const re = /<script([^>]*)>/g;
let m;
while ((m = re.exec(html))) {
  const start = m.index;
  const end = html.indexOf('</script>', start);
  if (end < 0) { problems.push('unterminated <script>'); break; }
  scripts.push({ attrs: m[1] || '', start, end, len: end - start });
}
const blob = scripts.find((s) => s.len > 400000);
if (!blob) {
  problems.push('no image-data script found over 400 KB - did the build change shape?');
} else {
  if (!/__imgdata/.test(blob.attrs)) {
    problems.push('the large script is not the image data script');
  }
  if (/,function render|function render\(/.test(html.slice(blob.start, blob.end))) {
    problems.push('page logic is inside the image-data script - the split did not happen');
  }
  const share = blob.len / html.length;
  if (share > 0.95) {
    problems.push(`image script covers ${(share * 100).toFixed(0)}% of the document`);
  }
}
/* render() legitimately runs last - it needs the DOM. What matters is that it
   sits in the LOGIC script, after the image blob has been closed, so the parser
   has already walked past the body markup by the time the blob is read. */
const renderAt = html.lastIndexOf('render();');
if (renderAt >= 0 && blob) {
  if (renderAt < blob.end) {
    problems.push('render() is inside the image blob script, not the logic script');
  }
}

/* ---- 3. reveal must be called before anything that can throw ---- */
const revealCall = html.indexOf('observeReveals();\n\n  /* Each enhancement');
if (revealCall < 0 && !/observeReveals\(\);\s*\n\s*\/\* Each enhancement/.test(html)) {
  const plain = html.indexOf('observeReveals();');
  const safe = html.indexOf('initSlider()');
  if (plain > 0 && safe > 0 && plain > safe) {
    problems.push('observeReveals() still runs after the fragile init calls');
  }
}


/* ---- 4. the homepage must exist as real markup ----
   The whole page used to be <main id="app"></main>, filled only by render().
   On a phone that did not finish the script, the catalogue simply was not
   there: header, footer, blank hole. Content must be in the document. */
const pre = html.match(/<!--PRERENDER-START-->([\s\S]*?)<!--PRERENDER-END-->/);
if (!pre) {
  problems.push('no prerendered homepage - <main> is empty until JavaScript runs');
} else {
  const baked = pre[1];
  const cards = (baked.match(/class="p[ "]/g) || []).length;
  const imgs = (baked.match(/<img\b/g) || []).length;
  if (baked.length < 500000) {
    problems.push(`prerendered homepage is only ${Math.round(baked.length / 1024)} KB`);
  }
  if (cards < 30) problems.push(`only ${cards} product cards are static HTML (expected 36)`);
  if (imgs < 50) problems.push(`only ${imgs} images are static HTML (expected 65)`);
  if (/class="[^"]*\brv\b/.test(baked)) {
    problems.push('prerendered markup still carries the .rv reveal class and could start hidden');
  }
}

if (problems.length) {
  console.error('audit-render: FAILED');
  problems.forEach((p) => console.error('  - ' + p));
  process.exit(1);
}
console.log(
  `audit-render: content is visible without JS, the image blob owns its own ` +
    `script (${(blob.len / 1024 / 1024).toFixed(2)} MB, ` +
    `${((blob.len / html.length) * 100).toFixed(0)}% of the page), and reveal runs first`
);
