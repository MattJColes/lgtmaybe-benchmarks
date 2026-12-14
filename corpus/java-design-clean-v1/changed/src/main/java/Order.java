/** A placed order; totals are held in cents to avoid rounding. */
public record Order(String id, String customer, long totalCents) {}
