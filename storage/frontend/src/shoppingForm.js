export function unitForProduct(product) {
  return product?.unit_id || '';
}

export function searchEdited(form) {
  return { ...form, product_id: '', unit_id: '' };
}
