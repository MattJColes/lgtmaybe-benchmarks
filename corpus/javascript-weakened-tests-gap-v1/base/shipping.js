export function shippingFee(subtotal) {
  if (subtotal >= 5000) {
    return 0;
  }
  return 599;
}
