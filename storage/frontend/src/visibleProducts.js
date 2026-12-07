// Client-side filter for the "Top-level only" checkbox: keeps only products
// without a parent. The list is otherwise returned unchanged.

export const visibleProducts = (list, { topOnly } = {}) =>
  topOnly ? list.filter((p) => !p.parent_id) : list;
