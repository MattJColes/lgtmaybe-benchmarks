public final class Shipping {
    public static final int PREMIUM_MIN = 2500;

    public static int shippingFee(int subtotal, boolean premium) {
      if (premium && subtotal >= PREMIUM_MIN) {
        return 0;
      }
      return subtotal >= 5000 ? 0 : 500;
    }
}
