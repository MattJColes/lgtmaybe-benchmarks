class CatalogueItem {
  final String sku;
  final int unitCents;

  const CatalogueItem(this.sku, this.unitCents);
}

class OrderLine {
  final String sku;
  final int quantity;
  final int weightGrams;
  final bool fragile;

  const OrderLine(this.sku, this.quantity, this.weightGrams, this.fragile);
}

class QuoteLine {
  final String sku;
  final int totalCents;
  final String band;

  const QuoteLine(this.sku, this.totalCents, this.band);
}
