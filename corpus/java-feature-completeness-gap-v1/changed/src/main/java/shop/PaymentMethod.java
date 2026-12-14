package shop;

public enum PaymentMethod {
    CARD,
    PAYPAL,
    BANK_TRANSFER,
    GIFT_CARD,
    /** Paid on chain through the crypto gateway. Settled payments are final. */
    CRYPTO
}
