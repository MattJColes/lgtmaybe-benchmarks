export const SHIPPING_RATES = { freeAbove: 5000, flat: 599 };

export function shippingFee(subtotal) {
  if (subtotal > SHIPPING_RATES.freeAbove) {
    return 0;
  }
  return SHIPPING_RATES.flat;
}
