// Run with `npm test` (Node's built-in runner).

import test from 'node:test';
import assert from 'node:assert/strict';
import { shoppingLabel } from './shoppingLabel.js';

test('nothing added says so', () => {
  assert.equal(shoppingLabel({ added: 0 }), 'Nothing missing');
});

test('added counts what was missing', () => {
  assert.equal(shoppingLabel({ added: 3, created: 2, merged: 1 }), 'Added 3');
  assert.equal(shoppingLabel({ added: 1 }), 'Added 1');
});

test('missing response says nothing was missing', () => {
  assert.equal(shoppingLabel(undefined), 'Nothing missing');
});