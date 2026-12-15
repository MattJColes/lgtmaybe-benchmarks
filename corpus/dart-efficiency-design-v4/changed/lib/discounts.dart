class Discount {
  final String sku;
  final int percent;

  const Discount(this.sku, this.percent);
}

/// Best percentage discount currently offered for [sku], or 0.
int discountFor(List<Discount> discounts, String sku) => discounts
    .where((discount) => discount.sku == sku)
    .fold(0, (best, discount) => discount.percent > best ? discount.percent : best);
