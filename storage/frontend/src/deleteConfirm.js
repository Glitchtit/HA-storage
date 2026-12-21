// Deleting a product takes its stock history with it (ON DELETE CASCADE), and
// Insights' spend and waste are computed from that history.
export function deleteConfirmMessage(productName) {
  return `Delete "${productName}"? Its stock entries, barcodes and purchase and waste history go too, `
    + 'so Insights will no longer count what it cost or what was thrown away. '
    + 'To keep that history, untick Active when editing the product instead.';
}
