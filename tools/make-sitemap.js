#!/usr/bin/env node
/**
 * make-sitemap.js - generate sitemap.xml and robots.txt for the live origin.
 *
 * WHY THIS EXISTS
 * ---------------
 * The site had neither, so search engines had no declaration of what to crawl
 * and no robots file to point them at a sitemap. For a shop that lives entirely
 * on one page with hash routes that is not fatal, but the canonical URL was
 * also pointing at a host that does not serve the site, so between the two
 * there was nothing telling a crawler what the real address is.
 *
 * The origin is read from the same place tools/build.js reads it, so the
 * sitemap can never disagree with the canonical tag.
 *
 * Usage:  node tools/make-sitemap.js
 */
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const ORIGIN = (process.env.SITE_ORIGIN || 'https://swapitout-wheat.vercel.app')
  .replace(/\/+$/, '');

const today = new Date().toISOString().slice(0, 10);

// The catalogue is one document with hash routes; those are not separate URLs
// to a crawler, so the whole site is a single entry. Listing #shop/LAPTOPS and
// friends as separate <url> entries would be noise, and worse, hash fragments
// are not indexed independently.
const sitemap = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>${ORIGIN}/</loc>
    <lastmod>${today}</lastmod>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>
</urlset>
`;

const robots = `# SWAPITOUT - buy, sell and swap pre-owned tech, Edenvale
User-agent: *
Allow: /

Sitemap: ${ORIGIN}/sitemap.xml
`;

fs.writeFileSync(path.join(ROOT, 'sitemap.xml'), sitemap);
fs.writeFileSync(path.join(ROOT, 'robots.txt'), robots);
console.log(`make-sitemap: wrote sitemap.xml and robots.txt for ${ORIGIN}`);
