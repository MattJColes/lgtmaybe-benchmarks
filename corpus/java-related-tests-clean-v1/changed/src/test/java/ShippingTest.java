public final class ShippingTest {
  public static void main(String[] args) {
    if (Shipping.shippingFee(4999, false) != 500) {
      throw new AssertionError("standard paid shipping");
    }
    if (Shipping.shippingFee(5000, false) != 0) {
      throw new AssertionError("standard free shipping");
    }
    if (Shipping.shippingFee(Shipping.PREMIUM_MIN - 1, true) != 500) {
      throw new AssertionError("premium paid shipping");
    }
    if (Shipping.shippingFee(Shipping.PREMIUM_MIN, true) != 0) {
      throw new AssertionError("premium free shipping");
    }
  }
}
