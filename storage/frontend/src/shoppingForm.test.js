// Run with `npm test` (Node's built-in runner).

import test from 'node:test';
import assert from 'node:assert/strict';
import { unitForProduct } from './shoppingForm.js';

test('unitForProduct returns the product unit_id', () => {
  assert.equal(unitForProduct({ unit_id: 3 }), 3);
});

test('unitForProduct returns an empty string when there is no unit_id', () => {
  assert.equal(unitForProduct({}), '');
});

test('unitForProduct ignores Grocy-style qu_id fields', () => {
  assert.equal(unitForProduct({ qu_id_purchase: 5, qu_id_stock: 6 }), '');
});