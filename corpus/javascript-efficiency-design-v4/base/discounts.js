/** Best percentage discount currently offered for `sku`, or 0. */
export function discountFor(discounts, sku) {
  let best = 0;
  for (const discount of discounts) {
    if (discount.sku === sku && discount.percent > best) {
      best = discount.percent;
    }
  }
  return best;
}
