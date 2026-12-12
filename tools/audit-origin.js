#!/usr/bin/env node
/**
 * audit-origin.js - every absolute self-reference must name the same host.
 *
 * WHY THIS EXISTS
 * ---------------
 * canonical, og:url, og:image, twitter:image and the JSON-LD @id/url all said
 * https://swapitout.co.za. That domain is not attached to the Vercel project -
 * the project's only domain is swapitout-wheat.vercel.app, checked against the
 * Vercel API. So every one of those tags was directing Google and every social
 * card at a host that does not serve this site, and the share image was
 * declared to live there too.
 *
 * Nothing caught it because each tag was individually well-formed and the
 * existing head audit only checked that they were present.
 *
 * Usage:  node tools/audit-origin.js [--verbose]
 */
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const EXPECTED = (process.env.SITE_ORIGIN || 'https://swapitout-wheat.vercel.app')
  .replace(/\/+$/, '');

const html = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');

function grab(re) {
  const m = html.match(re);
  return m ? m[1] : null;
}

const checks = [
  ['canonical',     grab(/<link rel="canonical" href="([^"]+)"/)],
  ['og:url',        grab(/<meta property="og:url" content="([^"]+)"/)],
  ['og:image',      grab(/<meta property="og:image" content="([^"]+)"/)],
  ['twitter:image', grab(/<meta name="twitter:image" content="([^"]+)"/)],
];

// JSON-LD carries its own copies
for (const key of ['"@id"', '"url"', '"image"']) {
  const re = new RegExp(`${key}:\\s*"(https?://[^"]+)"`, 'g');
  let m;
  while ((m = re.exec(html))) checks.push([`json-ld ${key}`, m[1]]);
}

let fail = 0;
const bad = [];

for (const [name, url] of checks) {
  if (!url) { bad.push(`${name}: MISSING`); fail++; continue; }
  if (!url.startsWith(EXPECTED)) {
    bad.push(`${name}: ${url}  (expected to start with ${EXPECTED})`);
    fail++;
  }
}

// sitemap + robots must agree with the same origin
for (const f of ['sitemap.xml', 'robots.txt']) {
  const p = path.join(ROOT, f);
  if (!fs.existsSync(p)) { bad.push(`${f}: MISSING`); fail++; continue; }
  const body = fs.readFileSync(p, 'utf8');
  if (!body.includes(EXPECTED)) {
    bad.push(`${f}: does not mention ${EXPECTED}`);
    fail++;
  }
}

if (fail) {
  console.error('audit-origin:');
  for (const b of bad) console.error(`  FAIL ${b}`);
  console.error(`\naudit-origin: ${fail} absolute reference(s) disagree with ${EXPECTED}`);
  process.exit(1);
}

console.log(`audit-origin: all ${checks.length} absolute references and both crawler files agree on ${EXPECTED}`);
