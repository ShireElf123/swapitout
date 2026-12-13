#!/usr/bin/env node
/*
 * Tap-target audit.
 *
 * The brief sets a hard floor: every tap target is at least 44 x 44 px. It is
 * the rule most easily lost, because it is invisible on a desktop monitor and
 * every real phone is 2-3x denser than the machine the CSS is written on. It
 * had already drifted three times before this gate existed:
 *
 *   - the category link inside a product card was the text line itself, 16px
 *   - the header icon row was 28px, the logo 30px, the drawer close 32px
 *   - the phone pill buttons and filter chips were pinned at 40px by a later
 *     media block, with a comment explaining that 40px was "for the secondary
 *     chips that sit in a dense row" - a compromise the brief does not allow
 *
 * A target nested inside a larger clickable ancestor is not counted, because
 * the tap lands on the ancestor. Everything else must clear 44px in both axes.
 *
 * Needs a browser. Uses the local harness when present.
 */
const path = require('path');

const HARNESS = process.env.QA_HARNESS || '/tmp/qatools/harness.js';
const MIN = 44;
const WIDTHS = [390, 768];

// A 0.5px allowance absorbs sub-pixel layout rounding; it is not a target.
const SLACK = 0.5;

async function main() {
  let harness;
  try { harness = require(HARNESS); } catch (e) {
    console.log('audit-targets: no browser harness at ' + HARNESS + ' - skipped');
    return 0;
  }
  const { serve, launch } = harness;
  const srv = await serve(path.join(__dirname, '..'));
  const url = 'http://127.0.0.1:' + srv.address().port + '/';
  const browser = await launch();
  const page = await browser.newPage();
  let bad = 0;

  for (const width of WIDTHS) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto(url, { waitUntil: 'load' });
    await page.waitForTimeout(700);

    const offenders = await page.evaluate((min) => {
      const out = [];
      for (const el of document.querySelectorAll('a,button,input,select,textarea')) {
        const r = el.getBoundingClientRect();
        if (!r.width || !r.height) continue;
        const cs = getComputedStyle(el);
        if (cs.display === 'none' || cs.visibility === 'hidden' || cs.opacity === '0') continue;
        if (r.width >= min && r.height >= min) continue;

        // If a clickable ancestor is big enough, the tap lands on that ancestor.
        let a = el.parentElement, covered = false;
        while (a && a !== document.body) {
          if (a.matches('a,button,label')) {
            const ar = a.getBoundingClientRect();
            if (ar.width >= min && ar.height >= min) { covered = true; break; }
          }
          a = a.parentElement;
        }
        if (covered) continue;

        const label = (el.textContent || '').trim().slice(0, 24) ||
          el.getAttribute('aria-label') || el.tagName.toLowerCase();
        const cls = typeof el.className === 'string' && el.className.trim()
          ? '.' + el.className.trim().split(/\s+/).slice(0, 2).join('.')
          : '';
        out.push({ t: el.tagName.toLowerCase() + cls, label, w: Math.round(r.width), h: Math.round(r.height) });
      }
      return out;
    }, MIN - SLACK);

    if (offenders.length) {
      bad += offenders.length;
      console.log(`${width}px  ${offenders.length} target(s) under ${MIN}x${MIN}:`);
      for (const o of offenders.slice(0, 12)) {
        console.log(`        ${o.w}x${o.h}  ${o.t}  "${o.label}"`);
      }
      if (offenders.length > 12) console.log(`        ...and ${offenders.length - 12} more`);
    }
  }

  await browser.close();
  srv.close();

  bad
    ? console.log(`audit-targets: ${bad} tap target(s) missed the ${MIN}x${MIN} floor`)
    : console.log(`audit-targets: every tap target clears ${MIN}x${MIN} at ${WIDTHS.join(' and ')}px`);
  return bad ? 1 : 0;
}

main().then((c) => process.exit(c)).catch((e) => { console.error(e); process.exit(1); });
