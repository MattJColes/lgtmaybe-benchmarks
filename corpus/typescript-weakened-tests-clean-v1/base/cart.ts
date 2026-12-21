export interface Line {
  sku: string;
  cents: number;
}

/** The total of the lines after a percentage coupon, rounded to the nearest cent. */
export function applyCoupon(lines: Line[], percent: number): number {
  const total = lines.reduce((sum, line) => sum + line.cents, 0);
  return Math.round(total * (1 - percent / 100));
}
