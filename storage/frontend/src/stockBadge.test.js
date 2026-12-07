// Run with `npm test` (Node's built-in runner).

import test from 'node:test';
import assert from 'node:assert/strict';
import { badgeFor } from './stockBadge.js';

test('badgeFor green gives a tick', () => {
  assert.deepEqual(badgeFor('green'), { icon: '✅', cls: 'text-emerald-400' });
});

test('badgeFor yellow gives a warning', () => {
  assert.deepEqual(badgeFor('yellow'), { icon: '⚠️', cls: 'text-yellow-400' });
});

test('badgeFor red gives a cross', () => {
  assert.deepEqual(badgeFor('red'), { icon: '❌', cls: 'text-red-400' });
});

test('badgeFor an unknown or missing status gives a cross', () => {
  assert.deepEqual(badgeFor(undefined), { icon: '❌', cls: 'text-red-400' });
});