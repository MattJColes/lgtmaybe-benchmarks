import 'discounts.dart';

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

class QuoteLineFactory {
  static QuoteLine create(String sku, int totalCents, String band) {
    return QuoteLine(sku, totalCents, band);
  }
}

String shippingBand(OrderLine line) {
  if (line.weightGrams > 0) {
    if (line.weightGrams <= 500) {
      if (line.fragile) {
        return 'padded';
      } else {
        return 'letter';
      }
    } else {
      if (line.fragile) {
        return 'crate';
      } else {
        return 'parcel';
      }
    }
  } else {
    return 'digital';
  }
}

int applyPercentOff(int grossCents, int percent) {
  // Finance rounds to the nearest cent, halves upwards: adding 50 before the
  // truncating division by 100 does exactly that for non-negative totals.
  return (grossCents * (100 - percent) + 50) ~/ 100;
}

/// Prices every line of a bulk order; catalogue and discounts hold thousands of entries.
List<QuoteLine> quote(
  List<OrderLine> lines,
  List<CatalogueItem> catalogue,
  List<Discount> discounts,
) {
  final unitCents = {for (final item in catalogue) item.sku: item.unitCents};
  final quoted = <QuoteLine>[];
  for (final line in lines) {
    final gross = unitCents[line.sku]! * line.quantity;
    final percent = discountFor(discounts, line.sku);
    final net = applyPercentOff(gross, percent);
    quoted.add(QuoteLineFactory.create(line.sku, net, shippingBand(line)));
  }
  return quoted;
}
