public final class ShippingTest {
  public static void main(String[] args) {
    if (Shipping.shippingFee(4999, false) != 500) {
      throw new AssertionError("standard paid shipping");
    }
    if (Shipping.shippingFee(5000, false) != 0) {
      throw new AssertionError("standard free shipping");
    }
  }
}
