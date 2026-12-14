function formatCents(cents) {
  return "$" + (cents / 100).toFixed(2);
}

export function renderReceipt(order) {
  const lines = order.items.map(
    (item) => `${item.quantity} x ${item.name}  ${formatCents(item.unitCents * item.quantity)}`,
  );
  const total = order.items.reduce((sum, item) => sum + item.unitCents * item.quantity, 0);
  return [...lines, `Total  ${formatCents(total)}`].join("\n");
}
