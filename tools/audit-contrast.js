/**
 * audit-contrast.js
 *
 * Two defects in this project were legibility failures that no structural
 * audit could see, because the markup was correct and only the pixels were
 * wrong:
 *
 *   1. Ad banner copy sitting over a light part of the photograph.
 *      "Console plus two pads" rendered white on a WHITE Xbox: 2.1:1.
 *   2. Scrims that fade out exactly where the copy block is, so a banner that
 *      looked fine at the top was unreadable at the headline.
 *
 * Both passed every existing check. So this audit does not inspect CSS at all
 * - it samples the REAL composited pixels behind each text block on the
 * rendered page and measures WCAG contrast against the text colour. That
 * catches scrim layering, object-position, blend modes and stacking order.
 *
 * Every text block is tagged with a unique data attribute before measuring, so
 * the rect that is measured is always the rect of the element that was found.
 * Matching by CSS selector would silently re-find the first match and measure
 * the wrong box - a check that cannot fail.
 *
 * Thresholds: WCAG 2.1 AA. Large text (>=18px, or >=14px bold) needs 3:1,
 * body copy needs 4.5:1. Blocks with their own opaque background (buttons such
 * as SHOP GAMING) are excluded - they do not depend on the photograph.
 */
const path = require('path');

const HARNESS = process.env.QA_HARNESS || '/tmp/qatools/harness.js';
const RK = path.join(__dirname, '..');

const sharp = require(path.join(RK, 'node_modules', 'sharp'));
const VIEWPORTS = [390, 768, 1440];

const lum = (r, g, b) => {
  const f = (c) => {
    const s = c / 255;
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  };
  return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
};
const ratio = (a, b) => {
  const [hi, lo] = a > b ? [a, b] : [b, a];
  return (hi + 0.05) / (lo + 0.05);
};

(async () => {
  let harness;
  try { harness = require(HARNESS); } catch (e) {
    console.log('audit-contrast: no browser harness at ' + HARNESS + ' - skipped');
    return;
  }
  const { serve, launch } = harness;
  const srv = await serve(RK);
  const url = 'http://127.0.0.1:' + srv.address().port + '/';
  const browser = await launch();
  const page = await browser.newPage();

  let failures = 0;
  let checked = 0;
  let skipped = 0;

  for (const w of VIEWPORTS) {
    await page.setViewportSize({ width: w, height: 900 });
    await page.goto(url, { waitUntil: 'load' });
    await page.evaluate(() => {
      document.querySelectorAll('img').forEach((i) => (i.loading = 'eager'));
    });
    await page.waitForTimeout(1400);

    // Tag every measurable text block. Unique attributes, so the later lookup
    // is guaranteed to hit the same element.
    const count = await page.evaluate(() => {
      let n = 0;
      document.querySelectorAll('.vbnr, .rad, .bn').forEach((banner) => {
        const bcs = getComputedStyle(banner);
        if (bcs.display === 'none' || bcs.visibility === 'hidden') return;
        if (!banner.getBoundingClientRect().width) return;

        banner.querySelectorAll('h1,h2,h3,p,.kick,.go').forEach((el) => {
          const r = el.getBoundingClientRect();
          if (r.width < 8 || r.height < 8) return;
          const s = getComputedStyle(el);
          if (s.visibility === 'hidden' || s.display === 'none') return;
          // Skip blocks that carry their own opaque background.
          const bg = s.backgroundColor;
          const alpha = bg.startsWith('rgba') ? Number(bg.match(/[\d.]+/g)[3]) : 1;
          if (alpha > 0.6) { return; }
          el.setAttribute('data-audit-c', String(n));
          n++;
        });
      });
      return n;
    });

    for (let i = 0; i < count; i++) {
      const info = await page.evaluate((idx) => {
        const el = document.querySelector(`[data-audit-c="${idx}"]`);
        if (!el) return null;
        el.scrollIntoView({ block: 'center' });
        const r = el.getBoundingClientRect();
        const s = getComputedStyle(el);
        return {
          tag: el.tagName.toLowerCase() + (el.className && typeof el.className === 'string'
            ? '.' + el.className.split(' ')[0] : ''),
          x: r.left, y: r.top, w: r.width, h: r.height,
          color: s.color, size: parseFloat(s.fontSize), weight: Number(s.fontWeight) || 400,
          text: (el.textContent || '').trim().slice(0, 28).replace(/\s+/g, ' '),
          parent: (el.closest('.vbnr,.rad,.bn') || {}).className || '?',
        };
      }, i);
      if (!info) continue;

      // Let the scroll settle before screenshotting that region.
      await page.waitForTimeout(160);
      // Coordinate handling in page.screenshot({clip}) proved unreliable here
      // - the same element reported a plausible dark grey on one run and pure
      // white on the next, which means the crop was landing somewhere else.
      // So instead of clipping the page, screenshot the BANNER element and crop
      // inside that image using offsets measured in the same frame of
      // reference. No scroll, no viewport, no document coordinates involved.
      const rel = await page.evaluate((idx) => {
        const el = document.querySelector(`[data-audit-c="${idx}"]`);
        const banner = el.closest('.vbnr,.rad,.bn');
        if (!banner) return null;
        banner.setAttribute('data-audit-b', '1');
        banner.scrollIntoView({ block: 'center' });
        const b = banner.getBoundingClientRect();
        const t = el.getBoundingClientRect();
        return { left: Math.round(t.left - b.left), top: Math.round(t.top - b.top),
                 w: Math.round(t.width), h: Math.round(t.height),
                 bw: Math.round(b.width), bh: Math.round(b.height),
                 onScreen: t.top >= 0 && t.bottom <= 900 };
      }, i);

      if (!rel || !rel.onScreen || rel.w < 8 || rel.h < 4) { skipped++; continue; }
      if (rel.left < 0 || rel.top < 0 ||
          rel.left + rel.w > rel.bw || rel.top + rel.h > rel.bh) { skipped++; continue; }

      await page.waitForTimeout(140);
      const bannerEl = await page.$('[data-audit-b="1"]');
      if (!bannerEl) { skipped++; continue; }
      const bannerBuf = await bannerEl.screenshot();
      await page.evaluate(() => {
        const b = document.querySelector('[data-audit-b="1"]');
        if (b) b.removeAttribute('data-audit-b');
      });

      const real = await sharp(bannerBuf).metadata();
      const sx = real.width / rel.bw;
      const buf = await sharp(bannerBuf).extract({
        left: Math.max(0, Math.round(rel.left * sx)),
        top: Math.max(0, Math.round(rel.top * sx)),
        width: Math.min(real.width - Math.round(rel.left * sx), Math.round(rel.w * sx)),
        height: Math.min(real.height - Math.round(rel.top * sx), Math.round(rel.h * sx)),
      }).png().toBuffer();

      const { data, info: meta } = await sharp(buf)
        .raw().toBuffer({ resolveWithObject: true });
      const ch = meta.channels;
      const rs = [], gs = [], bs = [];
      for (let k = 0; k < data.length; k += ch) {
        rs.push(data[k]); gs.push(data[k + 1]); bs.push(data[k + 2]);
      }
      // Median, not mean: glyphs cover a minority of a text line's area, so
      // the median approximates the backdrop and ignores the letters.
      const med = (a) => a.sort((p, q) => p - q)[a.length >> 1];
      const bg = { r: med(rs), g: med(gs), b: med(bs) };

      const m = info.color.match(/[\d.]+/g).map(Number);
      const cr = ratio(lum(m[0], m[1], m[2]), lum(bg.r, bg.g, bg.b));
      const large = info.size >= 18 || (info.size >= 14 && info.weight >= 700);
      const need = large ? 3.0 : 4.5;

      checked++;
      if (cr < need) {
        failures++;
        // Keep the exact crop that failed: a measured failure that cannot be
        // reproduced by eye is more likely a probe bug than a design bug.
        const fs = require('fs');
        fs.writeFileSync(
          `/tmp/contrast-fail-${w}-${i}.png`, buf
        );
        console.log(
          `  FAIL ${w}px  ${info.tag}  ${cr.toFixed(2)}:1 (need ${need}:1)` +
          `  "${info.text}" ${info.color} @${info.size}px on rgb(${bg.r},${bg.g},${bg.b})`
        );
      }
    }

    await page.evaluate(() => {
      document.querySelectorAll('[data-audit-c]')
        .forEach((el) => el.removeAttribute('data-audit-c'));
    });
  }

  await browser.close();
  srv.close();

  if (failures) {
    console.log(`\naudit-contrast: ${failures} of ${checked} text blocks below WCAG AA`);
    process.exit(1);
  }
  console.log(
    `audit-contrast: ${checked} banner text blocks meet WCAG AA` +
    (skipped ? ` (${skipped} off-screen, not measured)` : '')
  );
})();
