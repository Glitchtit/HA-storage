// Run with `npm test` (Node's built-in runner).

import test from 'node:test';
import assert from 'node:assert/strict';
import { mergeConfirmMessage } from './mergeConfirm.js';

test('mergeConfirmMessage gives the exact confirmation string', () => {
  assert.equal(
    mergeConfirmMessage('Flour', 'Wholegrain Flour'),
    'Merge "Flour" into "Wholegrain Flour"? "Flour" will be removed.',
  );
});

test('mergeConfirmMessage uses names as given, quotes and spaces included', () => {
  assert.equal(
    mergeConfirmMessage('Big "Jumbo" Bag', 'Spaced Name'),
    'Merge "Big "Jumbo" Bag" into "Spaced Name"? "Big "Jumbo" Bag" will be removed.',
  );
});

test('mergeConfirmMessage with empty names still gives the exact string', () => {
  assert.equal(mergeConfirmMessage('', ''), 'Merge "" into ""? "" will be removed.');
});