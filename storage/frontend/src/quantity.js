// Shared quantity formatting: rounds to 2 decimals, trims trailing zeros,
// uses a comma as the decimal separator.

export const fmtQty = (n) => {
  const v = Number(n || 0);
  return Number.isInteger(v) ? String(v) : v.toFixed(2).replace(/0+$/, '').replace(/\.$/, '').replace('.', ',');
};
