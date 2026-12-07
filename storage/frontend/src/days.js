/* Whole-day difference between a best-before date and today.
 * Both sides are local calendar dates, so the time of day and the timezone
 * offset never change the answer. */

export function daysUntil(iso, now = new Date()) {
  if (!iso) return Infinity;
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number);
  const bb = Date.UTC(y, m - 1, d);
  const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
  return Math.round((bb - today) / 86_400_000);
}