import '../lib/membership.dart';

void main() {
  if (renewalExpiry(100) <= 100) {
    throw StateError("renewal must extend expiry by thirty days");
  }
}
