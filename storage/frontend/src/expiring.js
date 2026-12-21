import { daysUntil } from './days.js';

export function expiringSoon(entries, now = new Date()) {
  return entries
    .map((e) => ({ ...e, _bbd: e.best_before_date, _days: daysUntil(e.best_before_date, now) }))
    .sort((a, b) => a._days - b._days);
}