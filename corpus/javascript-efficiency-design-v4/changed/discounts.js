/** A discount of `percent` (0-100) on `sku`, active from `starts` until just before `ends`. */
export function makeDiscount(sku, percent, starts, ends) {
  if (!Number.isInteger(percent) || percent < 0 || percent > 100) {
    throw new RangeError(`percent must be an integer from 0 to 100, got ${percent}`);
  }
  return { sku, percent, starts, ends };
}

/** Best percentage discount for `sku` active on `today` (`ends` is exclusive), or 0. */
export function discountFor(discounts, sku, today) {
  let best = 0;
  for (const discount of discounts) {
    const active = discount.starts <= today && today < discount.ends;
    if (discount.sku === sku && active && discount.percent > best) {
      best = discount.percent;
    }
  }
  return best;
}
