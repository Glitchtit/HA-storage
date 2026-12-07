// Run with `npm test` (Node's built-in runner).

import test from 'node:test';
import assert from 'node:assert/strict';
import { outcomeMessage } from './stockOutcome.js';

test('transfer with nothing in the from location names the location', () => {
  assert.equal(outcomeMessage('transfer', 5, { transferred: 0 }, 'Garage'), 'Nothing to transfer from Garage.');
  assert.equal(outcomeMessage('transfer', 5, {}, 'Garage'), 'Nothing to transfer from Garage.');
});

test('transfer that moved everything asked for gives no message', () => {
  assert.equal(outcomeMessage('transfer', 5, { transferred: 5 }, 'Garage'), null);
});

test('transfer of only part of the amount says what was moved', () => {
  assert.equal(
    outcomeMessage('transfer', 5, { transferred: 2 }, 'Garage'),
    'Only 2 of 5 transferred from Garage.',
  );
});

test('open with everything already open says so', () => {
  assert.equal(outcomeMessage('open', 3, { opened: 0 }), 'Nothing to open: everything is already open.');
});

test('open of everything asked for gives no message', () => {
  assert.equal(outcomeMessage('open', 3, { opened: 3 }), null);
});

test('consume that only partly succeeded says how much was consumed', () => {
  assert.equal(
    outcomeMessage('consume', 5, { consumed: 1, remaining_to_consume: 4 }),
    'Only 1 of 5 consumed: not enough in stock.',
  );
});

test('consume that got everything gives no message', () => {
  assert.equal(
    outcomeMessage('consume', 5, { consumed: 5, remaining_to_consume: 0 }),
    null,
  );
});

test('float rounding does not produce a message', () => {
  assert.equal(outcomeMessage('transfer', 0.3, { transferred: 0.30000000000000004 }, 'Garage'), null);
});

test('unknown and add actions give no message', () => {
  assert.equal(outcomeMessage('add', 5, { transferred: 0 }, 'Garage'), null);
  assert.equal(outcomeMessage('spoil', 5, {}, 'Garage'), null);
});