package shop;

public final class FeeSchedule {
    private FeeSchedule() {}

    /** Processing fee in basis points. */
    public static int rate(PaymentMethod method) {
        switch (method) {
            case CARD:
                return 290;
            case PAYPAL:
                return 349;
            case BANK_TRANSFER:
                return 80;
            case GIFT_CARD:
                return 0;
            default:
                throw new IllegalArgumentException("no fee rate for " + method);
        }
    }
}
