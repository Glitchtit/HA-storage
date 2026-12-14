import { fmtQty } from './quantity.js';

export function unitForProduct(product) {
  return product?.unit_id || '';
}

export function searchEdited(form) {
  return { ...form, product_id: '', unit_id: '' };
}

// Quantity text for a shopping row: the backend's formatted display.qty_text
// ('2,1 kg'), else the amount rounded by fmtQty plus the unit name.
export function shoppingQty(item, unit) {
  if (item?.display?.qty_text) return item.display.qty_text;
  return fmtQty(item?.amount ?? 1) + (unit ? ` ${unit.name}` : '');
}
