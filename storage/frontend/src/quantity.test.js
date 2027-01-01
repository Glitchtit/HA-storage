// Run with `npm test` (Node's built-in runner).

import test from 'node:test';
import assert from 'node:assert/strict';
import { fmtQty } from './quantity.js';

test('float noise is rounded away', () => {
  assert.equal(fmtQty(0.30000000000000004), fmtQty(0.3));
  assert.equal(fmtQty(0.30000000000000004), '0,3');
});

test('a remainder just under 0.1 reads as 0,1', () => {
  assert.equal(fmtQty(0.09999999999999998), '0,1');
});

test('whole numbers print without a separator', () => {
  assert.equal(fmtQty(2), '2');
});

test('a missing amount reads as zero', () => {
  assert.equal(fmtQty(null), '0');
});

test('small fractions are rounded to two decimals', () => {
  assert.equal(fmtQty(0.06666666666666667), '0,07');
  assert.equal(fmtQty(0.3666666666666667), '0,37');
});