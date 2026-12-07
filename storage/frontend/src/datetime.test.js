// Run with `npm test` (Node's built-in runner).

// TZ must be set before any Date is created, hence the dynamic import below.
process.env.TZ = 'Europe/Helsinki';
const { formatDateTime } = await import('./datetime.js');

import test from 'node:test';
import assert from 'node:assert/strict';

test('formatDateTime renders a UTC datetime string in Helsinki time', () => {
  const out = formatDateTime('2026-12-07 03:20:05');
  // Helsinki is UTC+2 in December, so this is 05:20:05 local.
  // fi-FI toLocaleTimeString does not zero-pad the hour: "7.12.2026 5.20.05".
  assert.ok(out.includes('5.20'), `expected 5.20 in "${out}"`);
  assert.ok(!out.includes('3.20'), `unexpected 3.20 in "${out}"`);
});

test('formatDateTime returns an em dash for empty input', () => {
  assert.equal(formatDateTime(''), '—');
  assert.equal(formatDateTime(null), '—');
});

test('formatDateTime returns a non-date string as is', () => {
  assert.equal(formatDateTime('garbage'), 'garbage');
});