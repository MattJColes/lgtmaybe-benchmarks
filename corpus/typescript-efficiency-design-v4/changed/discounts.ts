export class Discount {
  readonly sku: string;
  readonly percent: number;
  readonly starts: Date;
  readonly ends: Date;

  constructor(sku: string, percent: number, starts: Date, ends: Date) {
    if (!Number.isInteger(percent) || percent < 0 || percent > 100) {
      throw new RangeError(`percent must be an integer from 0 to 100, got ${percent}`);
    }
    this.sku = sku;
    this.percent = percent;
    this.starts = starts;
    this.ends = ends;
  }
}

/** Best percentage discount for `sku` active on `today` (`ends` is exclusive), or 0. */
export function discountFor(discounts: readonly Discount[], sku: string, today: Date): number {
  let best = 0;
  for (const discount of discounts) {
    const active = discount.starts <= today && today < discount.ends;
    if (discount.sku === sku && active && discount.percent > best) {
      best = discount.percent;
    }
  }
  return best;
}
