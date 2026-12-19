import '../lib/membership.dart';

void main() {
  if (renewalExpiry(100) != 130) {
    throw StateError("renewal must extend expiry by thirty days");
  }
}
