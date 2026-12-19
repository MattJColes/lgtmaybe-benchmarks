export const PREMIUM_MIN = 2500;

export function shippingFee(subtotal: number, premium: boolean): number {
  if (premium && subtotal >= PREMIUM_MIN) {
    return 0;
  }
  return subtotal >= 5000 ? 0 : 500;
}
