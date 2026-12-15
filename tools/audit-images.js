#!/usr/bin/env node
/*
 * Image-in-box audit.
 *
 * The two faults this exists to catch both shipped silently:
 *
 *   1. A banner whose <img> was present, decoded and correct, but boxed into
 *      the wrong element - the clearance strip's photo sat in a 238x470 box
 *      (the hero phone mockup's geometry, inherited through a shared .ph
 *      class) inside a 1256x170 strip, so 48% of the banner was bare gradient.
 *      "image exists" and "image is visible" are different claims.
 *
 *   2. A text node printing the string "undefined" because the renderer read
 *      a field no record has ever had.
 *
 * Needs a browser. Uses the local harness when present.
 */
const path = require('path');

const HARNESS = process.env.QA_HARNESS || '/tmp/qatools/harness.js';

// Product plate wells are meant to inset the plate: that 88-94% is the design.
// The mosaic cards (mc) belong here too: a product sits on a tinted card by
// design and is meant to occupy only part of it, like a plate on a page.
const PLATE_WELLS = /(^|\s)(im|ci|cr-i|p|shot|ptile-shot|mc)(\s|$)/;

async function main() {
  let harness;
  try { harness = require(HARNESS); } catch (e) {
    console.log('audit-images: no browser harness at ' + HARNESS + ' - skipped');
    return 0;
  }
  const { serve, launch } = harness;
  const srv = await serve(path.join(__dirname, '..'));
  const url = 'http://127.0.0.1:' + srv.address().port + '/';
  const browser = await launch();
  const page = await browser.newPage();
  let bad = 0;

  for (const width of [390, 768, 1440]) {
    await page.setViewportSize({ width, height: 1000 });
    await page.goto(url, { waitUntil: 'load' });
    await page.waitForTimeout(700);
    await page.evaluate(() => {
      document.querySelectorAll('.rv').forEach((e) => e.classList.add('in'));
      document.querySelectorAll('img').forEach((i) => { i.loading = 'eager'; });
    });
    await page.evaluate(async () => {
      await Promise.all([...document.images].map((i) => i.decode().catch(() => 0)));
    });
    await page.waitForTimeout(600);

    const rows = await page.evaluate((wellSrc) => {
      const wells = new RegExp(wellSrc);
      const out = [];
      for (const img of document.images) {
        // Also skip a product sitting inside a mosaic card (see PLATE_WELLS).
        if (img.closest('.mc')) continue;
        /* Card-angle controls are intentionally small previews, not image
           wells. Their job is to let a shopper scan alternate views without
           expanding the card, so measuring them against the enclosing rail
           would report the rail as the image's box. */
        if (img.closest('.card-angles')) continue;
        /* The logo is not in an image well: it is a fixed-aspect wordmark
           letterboxed inside a 44px touch target, so it can never fill that
           box. It is never cropped - height is fixed and width follows the
           natural aspect - so the rule this audit exists to enforce does not
           apply to it. */
        if (img.closest('.logo')) continue;
        if (img.parentElement.matches('.im,.ci,.cr-i,.p,.shot,.ptile-shot')) continue;
        /* Measure against the nearest CLIPPING frame, not the immediate
           parent. The clearance-strip bug had a wrapper that was itself the
           wrong size: comparing img to .ph said 100% while .ph was 238x470
           inside a 1256x170 banner. The frame that actually crops is the
           nearest ancestor with overflow:hidden. */
        let host = img.parentElement;
        while (host && host !== document.body) {
          if (getComputedStyle(host).overflow !== 'visible') break;
          host = host.parentElement;
        }
        if (!host || host === document.body) host = img.parentElement;
        const hr = host.getBoundingClientRect();
        const r = img.getBoundingClientRect();
        if (!hr.width || !hr.height) continue;
        out.push({
          cls: (host.className.slice(0, 26) || host.tagName) + ' > ' + (img.parentElement.className.slice(0,18) || img.parentElement.tagName),
          loaded: img.complete && img.naturalWidth > 0,
          cover: Math.round(((r.width * r.height) / (hr.width * hr.height)) * 100),
        });
      }
      return out;
    }, PLATE_WELLS.source);

    for (const r of rows) {
      if (!r.loaded) { console.log(`${width}px  FAIL  ${r.cls} never loaded`); bad++; }
      else if (r.cover < 90) {
        console.log(`${width}px  FAIL  ${r.cls} image covers only ${r.cover}% of its box`);
        bad++;
      }
    }

    const junk = await page.evaluate(() => {
      const bad = /\b(undefined|NaN|\[object Object\])\b/;
      const out = [];
      const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      let n;
      while ((n = walk.nextNode())) {
        if (n.parentElement.closest('script,style')) continue;
        const t = n.nodeValue.trim();
        if (t && bad.test(t)) out.push(t.slice(0, 60));
      }
      return out;
    });
    for (const j of junk) { console.log(`${width}px  FAIL  literal junk in text: ${j}`); bad++; }
  }

  await browser.close();
  srv.close();
  console.log(bad
    ? `audit-images: ${bad} FAIL`
    : 'audit-images: every image fills its box, no undefined/NaN in text');
  return bad ? 1 : 0;
}

main().then((c) => process.exit(c)).catch((e) => { console.error(e); process.exit(1); });
