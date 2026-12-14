package shop;

public final class Refunds {
    private Refunds() {}

    /** Whether a settled payment can be refunded to the payer. */
    public static boolean refundable(PaymentMethod method) {
        switch (method) {
            case CARD:
            case PAYPAL:
            case BANK_TRANSFER:
                return true;
            case GIFT_CARD:
                return false;
            default:
                return false;
        }
    }
}
