export interface Line {
  sku: string;
  cents: number;
}

/** The largest discount a coupon may give, in percent. */
export const MAX_COUPON_PERCENT = 50;

/** The total of the lines after a percentage coupon of at most MAX_COUPON_PERCENT, rounded to the nearest cent. */
export function applyCoupon(lines: Line[], percent: number): number {
  const total = lines.reduce((sum, line) => sum + line.cents, 0);
  const capped = Math.min(percent, MAX_COUPON_PERCENT);
  return Math.round(total * (1 - capped / 100));
}
