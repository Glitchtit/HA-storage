// Run with `npm test` (Node's built-in runner).

import test from 'node:test';
import assert from 'node:assert/strict';
import { searchEdited, shoppingQty, unitForProduct } from './shoppingForm.js';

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

test('shoppingQty shows the backend qty_text, not the raw float', () => {
  const item = { amount: 2.0999999999999996, display: { qty_text: '2,1 kg' } };
  assert.equal(shoppingQty(item, { name: 'Kilogram' }), '2,1 kg');
});

test('shoppingQty rounds the amount when there is no qty_text', () => {
  assert.equal(shoppingQty({ amount: 0.30000000000000004 }, null), '0,3');
  assert.equal(shoppingQty({ amount: 2.0999999999999996 }, { name: 'Kilogram' }), '2,1 Kilogram');
  assert.equal(shoppingQty({}, null), '1');
});
