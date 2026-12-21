// Run with `npm test` (Node's built-in runner).

// TZ must be set before any Date is created, hence the dynamic import below.
process.env.TZ = 'Europe/Helsinki';
const { expiringSoon } = await import('./expiring.js');

import test from 'node:test';
import assert from 'node:assert/strict';

const now = new Date(2026, 9, 22, 12, 0); // noon on 22 Oct 2026

test('expiringSoon counts whole days across the October DST change', () => {
  const soon = expiringSoon([{ best_before_date: '2026-10-26' }], now);
  assert.equal(soon.length, 1);
  assert.equal(soon[0]._days, 4);
  assert.equal(soon[0]._bbd, '2026-10-26');
});

test('expiringSoon keeps the original entry fields', () => {
  const soon = expiringSoon(
    [{ id: 7, product_name: 'Milk', amount: 2, best_before_date: '2026-10-26' }],
    now,
  );
  assert.equal(soon[0].id, 7);
  assert.equal(soon[0].product_name, 'Milk');
  assert.equal(soon[0].amount, 2);
});

test('expiringSoon sorts by _days ascending', () => {
  const soon = expiringSoon(
    [
      { best_before_date: '2026-10-30' },
      { best_before_date: '2026-10-20' },
      { best_before_date: '2026-10-26' },
    ],
    now,
  );
  assert.deepEqual(
    soon.map((e) => e.best_before_date),
    ['2026-10-20', '2026-10-26', '2026-10-30'],
  );
  assert.deepEqual(
    soon.map((e) => e._days),
    [-2, 4, 8],
  );
});