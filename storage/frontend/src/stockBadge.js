// Stock badge for a recipe ingredient, derived from the backend's
// availability status ("green" | "yellow" | "red", storage/app/availability.py).
//
// No JSX here on purpose: Node's built-in test runner imports this file
// directly.

export function badgeFor(status) {
  if (status === 'green') return { icon: '✅', cls: 'text-emerald-400' };
  if (status === 'yellow') return { icon: '⚠️', cls: 'text-yellow-400' };
  return { icon: '❌', cls: 'text-red-400' };
}