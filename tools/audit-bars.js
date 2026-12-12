#!/usr/bin/env node
/**
 * audit-bars.js - fail if any plate still carries the brand's
 * red/yellow/green rule.
 *
 * This delegates to tools/rebuild-plates.py --scan ON PURPOSE. The rule has now
 * survived two separate "fixes" partly because the thing that repaired it and
 * the thing that checked it were different code with different thresholds: the
 * repair keyed on saturation, the audit on hard per-row pixel counts, and a
 * rule that was dimmed by the surface beneath it fell between them. Both were
 * "passing".
 *
 * One implementation, used to repair and to verify, is the only way they cannot
 * drift apart again. The Python scanner covers both arrangements - side by side
 * (red | yellow | green) and stacked (one full-width hue per row, which p14 and
 * p16 use) - and excludes known photographed screen content by explicit
 * allow-list rather than by inference.
 *
 * Usage:  node tools/audit-bars.js
 */
const { execFileSync } = require('child_process');
const path = require('path');

const ROOT = path.join(__dirname, '..');

try {
  const out = execFileSync('python3', ['tools/rebuild-plates.py', '--scan'], {
    cwd: ROOT, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'],
  });
  process.stdout.write(out);
} catch (e) {
  if (e.stdout) process.stdout.write(e.stdout);
  if (e.stderr) process.stderr.write(e.stderr);
  process.exit(1);
}
