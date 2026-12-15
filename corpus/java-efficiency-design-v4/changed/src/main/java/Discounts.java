import java.time.LocalDate;
import java.util.List;

final class Discounts {
    private Discounts() {}

    /** Best percentage discount for {@code sku} active on {@code today} ({@code ends} is exclusive), or 0. */
    static int discountFor(List<Discount> discounts, String sku, LocalDate today) {
        return discounts.stream()
                .filter(discount -> discount.sku().equals(sku)
                        && !today.isBefore(discount.starts())
                        && today.isBefore(discount.ends()))
                .mapToInt(Discount::percent)
                .max()
                .orElse(0);
    }
}
