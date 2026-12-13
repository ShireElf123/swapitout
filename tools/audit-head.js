#!/usr/bin/env node
/*
 * Document head audit.
 *
 * The page shipped for months with no canonical URL, no Open Graph, no
 * structured data, and four <h1> elements on the home page while /shop and
 * /swap had none. None of that is visible in a screenshot, so none of it was
 * ever caught by looking. These are cheap assertions that make each of those
 * a build failure instead.
 */
const fs = require('fs');
const path = require('path');

const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const head = html.slice(0, html.indexOf('</head>'));
let bad = 0;
const fail = (m) => { console.log('  FAIL  ' + m); bad++; };
const ok = (m) => console.log('  ok    ' + m);

const need = [
  ['canonical', /<link rel="canonical" href="https?:\/\/[^"]+">/],
  ['og:title', /property="og:title"/],
  ['og:description', /property="og:description"/],
  ['og:image', /property="og:image" content="https?:\/\/[^"]+"/],
  ['og:image:width', /property="og:image:width"/],
  ['twitter:card', /name="twitter:card"/],
  ['robots', /name="robots"/],
  ['viewport-fit=cover', /viewport-fit=cover/],
  ['json-ld', /<script type="application\/ld\+json">/],
];
console.log('audit-head:');
for (const [name, re] of need) (re.test(head) ? ok : fail)(name);
if (bad && !need.every(([, re]) => re.test(head))) {
  // fall through to the summary below
}

// The og:image must actually exist as a file.
const og = head.match(/property="og:image" content="https?:\/\/[^/]+\/([^"]+)"/);
if (og) {
  const p = path.join(__dirname, '..', og[1]);
  fs.existsSync(p) ? ok('og:image file exists (' + og[1] + ')') : fail('og:image points at missing ' + og[1]);
}

// JSON-LD must parse and be a graph.
const ld = html.match(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/);
if (ld) {
  try {
    const o = JSON.parse(ld[1]);
    const types = (o['@graph'] || [o]).map((n) => n['@type']).join(',');
    types.includes('Store') ? ok('JSON-LD parses, has Store (' + types + ')') : fail('JSON-LD has no Store node');
  } catch (e) { fail('JSON-LD does not parse: ' + e.message); }
}

// h1 discipline: exactly one per rendered view. The baked homepage markup is
// the rendered view, so count literal h1 elements inside the prerender block.
const pre = html.split('<!--PRERENDER-START-->')[1] || '';
const preEnd = pre.split('<!--PRERENDER-END-->')[0];
const h1s = (preEnd.match(/<h1[\s>]/g) || []).length;
h1s === 1 ? ok('rendered homepage carries exactly one h1') : fail('rendered homepage carries ' + h1s + ' h1 elements, want exactly 1');

console.log(bad ? `audit-head: ${bad} FAIL` : 'audit-head: document head is complete');
process.exit(bad ? 1 : 0);
