// Run with `npm test` (Node's built-in runner).

import test from 'node:test';
import assert from 'node:assert/strict';
import { searchEdited, unitForProduct } from './shoppingForm.js';

test('unitForProduct returns the product unit_id', () => {
  assert.equal(unitForProduct({ unit_id: 3 }), 3);
});

test('unitForProduct returns an empty string when there is no unit_id', () => {
  assert.equal(unitForProduct({}), '');
});

test('unitForProduct ignores Grocy-style qu_id fields', () => {
  assert.equal(unitForProduct({ qu_id_purchase: 5, qu_id_stock: 6 }), '');
});

test('searchEdited drops the picked product and its unit', () => {
  const edited = searchEdited({ product_id: 7, unit_id: 3, amount: '2', note: 'x' });
  assert.equal(edited.product_id, '');
  assert.equal(edited.unit_id, '');
});

test('searchEdited keeps the amount and note', () => {
  const edited = searchEdited({ product_id: 7, unit_id: 3, amount: '2', note: 'x' });
  assert.equal(edited.amount, '2');
  assert.equal(edited.note, 'x');
});

test('searchEdited does not mutate the form it is given', () => {
  const form = { product_id: 7, unit_id: 3, amount: '2', note: 'x' };
  searchEdited(form);
  assert.equal(form.product_id, 7);
  assert.equal(form.unit_id, 3);
});