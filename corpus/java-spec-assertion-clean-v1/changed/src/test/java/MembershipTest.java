public final class MembershipTest {
  public static void main(String[] args) {
    if (Membership.renewalExpiry(100) != 130) {
      throw new AssertionError("renewal must extend expiry by thirty days");
    }
  }
}
