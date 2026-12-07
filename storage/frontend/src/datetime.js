export function formatDateTime(s) {
  if (!s) return '—';
  const d = new Date(s.replace(' ', 'T') + 'Z');
  if (isNaN(d.getTime())) return s;
  // Date + time separately: fi-FI toLocaleString inserts the Finnish word "klo".
  return `${d.toLocaleDateString('fi-FI')} ${d.toLocaleTimeString('fi-FI')}`;
}