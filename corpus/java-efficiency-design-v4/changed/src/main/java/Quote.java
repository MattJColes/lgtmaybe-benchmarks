import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.function.LongBinaryOperator;

final class Quote {
    private Quote() {}

    static long shippingCents(OrderLine line) {
        if (line.weightGrams() <= 0) {
            return 0;
        }
        if (line.weightGrams() <= 500) {
            return line.fragile() ? 600 : 350;
        }
        if (line.weightGrams() <= 2000) {
            return line.fragile() ? 1200 : 800;
        }
        return 2500;
    }

    static String shippingBand(OrderLine line) {
        if (line.weightGrams() <= 0) {
            return "digital";
        }
        if (line.weightGrams() < 500) {
            return line.fragile() ? "padded" : "letter";
        }
        if (line.weightGrams() <= 2000) {
            return line.fragile() ? "fragile-parcel" : "parcel";
        }
        return "freight";
    }

    static long applyPercentOff(long grossCents, long percent) {
        // Finance rounds to the nearest cent, halves upwards: adding 50 before the
        // integer division by 100 does exactly that for non-negative totals.
        return (grossCents * (100 - percent) + 50) / 100;
    }

    static final Map<String, LongBinaryOperator> ROUNDING_STRATEGIES = Map.of("half_up", Quote::applyPercentOff);

    static List<QuoteLine> quote(
            List<OrderLine> lines, Map<String, Long> unitCents, List<Discount> discounts, LocalDate today) {
        return quote(lines, unitCents, discounts, today, "half_up");
    }

    /** Prices a bulk order; it can hold thousands of lines and of active discounts. */
    static List<QuoteLine> quote(
            List<OrderLine> lines,
            Map<String, Long> unitCents,
            List<Discount> discounts,
            LocalDate today,
            String rounding) {
        LongBinaryOperator roundNet =
                Objects.requireNonNull(ROUNDING_STRATEGIES.get(rounding), () -> "unknown rounding: " + rounding);
        List<QuoteLine> quoted = new ArrayList<>();
        for (OrderLine line : lines) {
            Long unit = unitCents.get(line.sku());
            if (unit == null) {
                throw new IllegalArgumentException("unknown sku: " + line.sku());
            }
            long gross = unit * line.quantity();
            long net = roundNet.applyAsLong(gross, Discounts.discountFor(discounts, line.sku(), today));
            quoted.add(new QuoteLine(line.sku(), net, shippingCents(line), shippingBand(line)));
        }
        return quoted;
    }
}
