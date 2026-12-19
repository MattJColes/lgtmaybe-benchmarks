export const PREMIUM_MIN = 5000;

export function shippingFee(subtotal: number, premium: boolean): number {
  return subtotal >= 5000 ? 0 : 500;
}
