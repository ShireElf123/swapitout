#!/usr/bin/env node
/* Bakes the homepage markup into the HTML at build time.

   THE PROBLEM THIS SOLVES
   <main id="app"></main> shipped empty. Every product card, every section and
   every photograph was injected by render() at runtime. On a phone that did not
   finish that script - a 1.5 MB string literal to parse, a tab killed for
   memory, an older engine - the result was a header, a footer and a blank hole
   between them. Nav and footer survived because they are real markup. Content
   must not depend on JavaScript to exist.

   HOW IT WORKS
   The page's own code is loaded in a DOM, render() is called, and the resulting
   <main> markup is written back into index.html between the PRERENDER markers.
   It is the real render(), so the baked page cannot drift from the runtime page
   - there is one renderer, not two.

   Each baked <img> is tagged with data-img="<key>" pointing at the entry in the
   image map it came from. That tag lets the build drop those photographs from
   the inline blob (they are already in the markup) while the runtime rebuilds
   its lookup table from the DOM. One copy of each image on the wire.

   On load the runtime calls render() again and replaces the baked markup with
   live, event-bound markup. The swap is invisible: same HTML, same classes.
   If the runtime never runs, the baked markup simply stays. */
const MAX_MAP_BYTES = 8 * 1024 * 1024;

function prerender(html, imgMap, galMap) {
  const { JSDOM, VirtualConsole } = require('jsdom');

  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => errors.push(e.message));

  const dom = new JSDOM(html, {
    runScripts: 'dangerously',
    virtualConsole: vc,
    url: 'https://swapitout-wheat.vercel.app/#home',
    beforeParse(w) {
      // jsdom lacks these; the page needs them and a phone has them.
      w.requestAnimationFrame = (cb) => setTimeout(() => cb(Date.now()), 0);
      w.cancelAnimationFrame = (id) => clearTimeout(id);
      w.matchMedia = w.matchMedia || function (q) {
        return { matches: false, media: q, addListener() {}, removeListener() {},
          addEventListener() {}, removeEventListener() {} };
      };
    },
  });

  const w = dom.window;
  const d = w.document;

  if (typeof w.render !== 'function') throw new Error('render() not found');

  /* Home is what ships as static HTML. Other routes still render client-side. */
  w.render();

  const app = d.getElementById('app');
  if (!app || !app.innerHTML.trim()) throw new Error('render() produced no markup');

  let markup = app.innerHTML;

  /* Reverse index. The obvious version looked up each src with
     Object.keys(map).find(k => map[k] === src), which compares 100 KB strings
     once per key per image: 43 keys x 65 images was hundreds of megabytes of
     work per build and made it appear to hang. Hash-free, one pass. */
  const srcToKey = new Map();
  for (const [k, v] of Object.entries(imgMap)) srcToKey.set(v, k);
  for (const [k, v] of Object.entries(galMap || {})) if (!srcToKey.has(v)) srcToKey.set(v, k);

  let imgCount = 0;
  markup = markup.replace(
    /<img\b([^>]*?)src="(data:image\/[a-z]+;base64,[^"]+)"/g,
    (whole, pre, src) => {
      const key = srcToKey.get(src);
      if (!key) return whole;
      imgCount++;
      // tag it, and strip any existing data-img to stay idempotent
      const cleanPre = pre.replace(/\s*data-img="[^"]*"/g, '');
      return '<img' + cleanPre + ' data-img="' + key + '" src="' + src + '"';
    }
  );

  /* Decoration, not content: the reveal helper class must not survive into
     static markup, or baked sections could start hidden. */
  markup = markup.replace(/class="([^"]*)"/g, (m, cls) => {
    const out = cls.split(/\s+/).filter((c) => c && c !== 'rv').join(' ');
    return 'class="' + out + '"';
  });

  const START = '<!--PRERENDER-START-->';
  const END = '<!--PRERENDER-END-->';
  const re = /<main id="app"(?:\s+tabindex="-1")?>[\s\S]*?<\/main>/;
  if (!re.test(html)) throw new Error('<main id="app"> not found');

  const out = html.replace(re, () => '<main id="app" tabindex="-1">' + START + markup + END + '</main>');

  /* jsdom keeps the page's timers and intervals alive. The page starts a
     slider interval and several rAF loops, so without this the build process
     never exits - it finished writing index.html and then hung until killed. */
  try { w.close(); } catch (e) { /* ignore */ }
  dom.window.close();

  return {
    html: out,
    markup,
    stats: { bytes: markup.length, images: imgCount, jsErrors: errors.length,
             errors: errors.slice(0, 3) },
  };
}

module.exports = { prerender };
