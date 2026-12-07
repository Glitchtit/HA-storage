// Run with `npm test` (Node's built-in runner).

// TZ must be set before any Date is created, hence the dynamic import below.
process.env.TZ = 'Europe/Helsinki';
const { daysUntil } = await import('./days.js');

import test from 'node:test';
import assert from 'node:assert/strict';

const now = new Date(2026, 11, 7, 0, 30); // 00:30 local on 7 Dec 2026

test('daysUntil on the best-before day is 0', () => {
  assert.equal(daysUntil('2026-12-07', now), 0);
});

test('daysUntil for yesterday is -1', () => {
  assert.equal(daysUntil('2026-12-06', now), -1);
});

test('daysUntil for tomorrow is 1', () => {
  assert.equal(daysUntil('2026-12-08', now), 1);
});

test('daysUntil accepts a datetime string', () => {
  assert.equal(daysUntil('2026-12-07T00:00:00', now), 0);
});

test('daysUntil across the DST change still counts calendar days', () => {
  assert.equal(daysUntil('2026-10-26', new Date(2026, 9, 24, 12, 0)), 2);
});

test('daysUntil without a date is Infinity', () => {
  assert.equal(daysUntil(null), Infinity);
  assert.equal(daysUntil(''), Infinity);
});