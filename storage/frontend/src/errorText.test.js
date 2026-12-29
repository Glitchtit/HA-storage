// Run with `npm test` (Node's built-in runner).

import test from 'node:test';
import assert from 'node:assert/strict';
import { errorText } from './errorText.js';

const fallback = 'Could not save changes. Please try again.';

test('a string detail becomes the message', () => {
  const err = { response: { data: { detail: 'Parent chain would form a cycle' } } };
  assert.equal(errorText(err, fallback), 'Parent chain would form a cycle');
});

test('an array detail (FastAPI 422) falls back', () => {
  const err = { response: { data: { detail: [{ loc: ['body', 'name'], msg: 'field required' }] } } };
  assert.equal(errorText(err, fallback), fallback);
});

test('an error without a response falls back', () => {
  assert.equal(errorText(new Error('Network Error'), fallback), fallback);
});

test('an empty or blank detail falls back', () => {
  assert.equal(errorText({ response: { data: { detail: '' } } }, fallback), fallback);
  assert.equal(errorText({ response: { data: { detail: '   ' } } }, fallback), fallback);
});

test('a missing err falls back', () => {
  assert.equal(errorText(undefined, fallback), fallback);
});