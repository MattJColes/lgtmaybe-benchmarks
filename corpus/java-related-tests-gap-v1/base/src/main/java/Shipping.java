public final class Shipping {
    public static final int PREMIUM_MIN = 5000;

    public static int shippingFee(int subtotal, boolean premium) {
      return subtotal >= 5000 ? 0 : 500;
    }
}
