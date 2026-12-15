import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

final class Quote {
    private Quote() {}

    static final class QuoteLineFactory {
        static QuoteLine create(String sku, long totalCents, String band) {
            return new QuoteLine(sku, totalCents, band);
        }
    }

    static String shippingBand(OrderLine line) {
        if (line.weightGrams() > 0) {
            if (line.weightGrams() <= 500) {
                if (line.fragile()) {
                    return "padded";
                } else {
                    return "letter";
                }
            } else {
                if (line.fragile()) {
                    return "crate";
                } else {
                    return "parcel";
                }
            }
        } else {
            return "digital";
        }
    }

    static long applyPercentOff(long grossCents, int percent) {
        // Finance rounds to the nearest cent, halves upwards: adding 50 before the
        // integer division by 100 does exactly that for non-negative totals.
        return (grossCents * (100 - percent) + 50) / 100;
    }

    /** Prices every line of a bulk order; catalogue and discounts hold thousands of entries. */
    static List<QuoteLine> quote(List<OrderLine> lines, List<CatalogueItem> catalogue, List<Discount> discounts) {
        Map<String, Long> unitCents =
                catalogue.stream().collect(Collectors.toMap(CatalogueItem::sku, CatalogueItem::unitCents));
        List<QuoteLine> quoted = new ArrayList<>();
        for (OrderLine line : lines) {
            long gross = unitCents.get(line.sku()) * line.quantity();
            int percent = Discounts.discountFor(discounts, line.sku());
            long net = applyPercentOff(gross, percent);
            quoted.add(QuoteLineFactory.create(line.sku(), net, shippingBand(line)));
        }
        return quoted;
    }
}
