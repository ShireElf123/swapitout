# SWAPITOUT

Storefront for **SWAPITOUT** — buy, sell and swap pre-owned tech in Edenvale, South Africa.

A single static page (`index.html`) with an in-page router for Home, Shop (with category
filters and sorting), Cart, Sell/Swap, About, Contact and FAQ.

## Why the images are embedded

All 18 product photos are inlined into `index.html` as base64 data URIs. That means the
page makes **zero separate image requests**, so images cannot 404 or be blocked by a
host, sub-path or deployment-protection layer. Nothing is loaded from `dist/`, and there
are no redirects.

The only external request is Google Fonts, which degrades gracefully to system fonts.

## Workflow

```bash
npm install          # nothing to install, no dependencies
npm run build        # re-inline images/ into index.html  <-- run after editing images or the page
npm start            # serve locally on http://localhost:3000
```

`index.html` is the file you edit **and** the file that ships. Running `npm run build`
rewrites the block between `/*IMG-START*/` and `/*IMG-END*/` with the current contents of
`images/`. Keep the `images/*.webp` sources in the repo so the build is repeatable.

## Deploy

Static site — import the repo in Vercel with no framework, no build command and no output
directory (root directory `/`). `index.html` is served as-is.

## Structure

```
index.html     the whole storefront (router + styles + embedded images)
images/        product photos, p0..p17 (webp, optimised sources)
tools/build.js inlines images/ into index.html
server.js      tiny static server for local preview
vercel.json    long-lived cache headers for /images/*
```
