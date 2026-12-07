// Run with `npm test` (Node's built-in runner).

import test from 'node:test';
import assert from 'node:assert/strict';
import { visibleProducts } from './visibleProducts.js';

const list = [
  { id: 1, parent_id: null },
  { id: 2, parent_id: 1 },
  { id: 3 },
];

test('top-level only keeps products without a parent', () => {
  assert.deepEqual(visibleProducts(list, { topOnly: true }).map((p) => p.id), [1, 3]);
});

test('all products are kept when top-level only is off', () => {
  assert.deepEqual(visibleProducts(list, { topOnly: false }).map((p) => p.id), [1, 2, 3]);
});
