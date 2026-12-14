const BULK_THRESHOLD = 10;
const BULK_DISCOUNT = 0.05;

export function lineTotal(item) {
  return item.unitCents * item.quantity;
}

export function discountFor(subtotalCents, itemCount) {
  return itemCount >= BULK_THRESHOLD ? Math.round(subtotalCents * BULK_DISCOUNT) : 0;
}
