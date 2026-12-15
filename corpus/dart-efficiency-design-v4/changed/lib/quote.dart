import 'discounts.dart';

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
  final int shippingCents;
  final String band;

  const QuoteLine(this.sku, this.totalCents, this.shippingCents, this.band);
}

int shippingCents(OrderLine line) {
  if (line.weightGrams <= 0) return 0;
  if (line.weightGrams <= 500) return line.fragile ? 600 : 350;
  if (line.weightGrams <= 2000) return line.fragile ? 1200 : 800;
  return 2500;
}

String shippingBand(OrderLine line) {
  if (line.weightGrams <= 0) return 'digital';
  if (line.weightGrams < 500) return line.fragile ? 'padded' : 'letter';
  if (line.weightGrams <= 2000) return line.fragile ? 'fragile-parcel' : 'parcel';
  return 'freight';
}

int applyPercentOff(int grossCents, int percent) {
  // Finance rounds to the nearest cent, halves upwards: adding 50 before the
  // integer division by 100 does exactly that for non-negative totals.
  return (grossCents * (100 - percent) + 50) ~/ 100;
}

const roundingStrategies = <String, int Function(int, int)>{'half_up': applyPercentOff};

/// Prices a bulk order; it can hold thousands of lines and of active discounts.
List<QuoteLine> quote(
  List<OrderLine> lines,
  Map<String, int> unitCents,
  List<Discount> discounts,
  DateTime today, {
  String rounding = 'half_up',
}) {
  final roundNet = roundingStrategies[rounding]!;
  final quoted = <QuoteLine>[];
  for (final line in lines) {
    final unit = unitCents[line.sku];
    if (unit == null) {
      throw ArgumentError.value(line.sku, 'sku', 'unknown sku');
    }
    final gross = unit * line.quantity;
    final net = roundNet(gross, discountFor(discounts, line.sku, today));
    quoted.add(QuoteLine(line.sku, net, shippingCents(line), shippingBand(line)));
  }
  return quoted;
}
