// Run with `npm test` (Node's built-in runner).

import test from 'node:test';
import assert from 'node:assert/strict';
import { deleteConfirmMessage } from './deleteConfirm.js';

test('deleteConfirmMessage says that purchase and waste history goes too', () => {
  assert.match(deleteConfirmMessage('Milk'), /purchase and waste history go too/);
});

test('deleteConfirmMessage suggests deactivating instead', () => {
  assert.match(deleteConfirmMessage('Milk'), /untick Active when editing the product instead/);
});

test('deleteConfirmMessage names the product', () => {
  assert.match(deleteConfirmMessage('Big "Jumbo" Bag'), /^Delete "Big "Jumbo" Bag"\?/);
});
