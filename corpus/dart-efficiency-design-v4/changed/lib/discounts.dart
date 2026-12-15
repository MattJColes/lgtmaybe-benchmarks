class Discount {
  final String sku;
  final int percent;
  final DateTime starts;
  final DateTime ends;

  Discount(this.sku, this.percent, this.starts, this.ends) {
    if (percent < 0 || percent > 100) {
      throw ArgumentError.value(percent, 'percent', 'must be between 0 and 100');
    }
  }
}

/// Best percentage discount for [sku] active at [today] ([Discount.ends] is exclusive), or 0.
int discountFor(List<Discount> discounts, String sku, DateTime today) => discounts
    .where(
      (discount) =>
          discount.sku == sku && !today.isBefore(discount.starts) && today.isBefore(discount.ends),
    )
    .fold(0, (best, discount) => discount.percent > best ? discount.percent : best);
