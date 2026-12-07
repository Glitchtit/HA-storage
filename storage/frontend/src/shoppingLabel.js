// Pure helper: turns the backend response of the recipe to-shopping endpoint
// ({added, created, merged}) into the label the button shows. "Added N" when
// something was actually missing, "Nothing missing" when everything was in
// stock or already on the shopping list.

export function shoppingLabel(result) {
  const added = result?.added;
  if (typeof added === 'number' && added > 0) {
    return `Added ${added}`;
  }
  return 'Nothing missing';
}