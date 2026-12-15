import java.time.LocalDate;

record Discount(String sku, int percent, LocalDate starts, LocalDate ends) {
    Discount {
        if (percent < 0 || percent > 100) {
            throw new IllegalArgumentException("percent must be between 0 and 100, got " + percent);
        }
    }
}
