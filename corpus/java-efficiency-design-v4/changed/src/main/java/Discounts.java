import java.util.List;

final class Discounts {
    private Discounts() {}

    /** Best percentage discount currently offered for {@code sku}, or 0. */
    static int discountFor(List<Discount> discounts, String sku) {
        return discounts.stream()
                .filter(discount -> discount.sku().equals(sku))
                .mapToInt(Discount::percent)
                .max()
                .orElse(0);
    }
}
