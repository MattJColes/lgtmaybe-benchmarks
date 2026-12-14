package shop;

public final class Checkout {
    private Checkout() {}

    /** Names the processor that settles a payment. */
    public static String processor(PaymentMethod method) {
        switch (method) {
            case CARD:
                return "card-acquirer";
            case PAYPAL:
                return "paypal";
            case BANK_TRANSFER:
                return "bank-rails";
            case GIFT_CARD:
                return "internal-ledger";
            case CRYPTO:
                return "crypto-gateway";
            default:
                throw new IllegalArgumentException("no processor for " + method);
        }
    }

    /** Order total in cents, including the processing fee. */
    public static long total(long subtotalCents, PaymentMethod method) {
        return subtotalCents + subtotalCents * FeeSchedule.rate(method) / 10_000;
    }
}
