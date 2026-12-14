const STORE_LOCALE = "en-AU";
const STORE_CURRENCY = "AUD";

const currency = new Intl.NumberFormat(STORE_LOCALE, {
  style: "currency",
  currency: STORE_CURRENCY,
});

function formatCents(cents) {
  return currency.format(cents / 100);
}

export function renderReceipt(order) {
  const lines = order.items.map(
    (item) => `${item.quantity} x ${item.name}  ${formatCents(item.unitCents * item.quantity)}`,
  );
  const total = order.items.reduce((sum, item) => sum + item.unitCents * item.quantity, 0);
  return [...lines, `Total  ${formatCents(total)}`].join("\n");
}
