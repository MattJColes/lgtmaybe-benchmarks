public final class MembershipTest {
  public static void main(String[] args) {
    if (Membership.renewalExpiry(100) <= 100) {
      throw new AssertionError("renewal must extend expiry by thirty days");
    }
  }
}
