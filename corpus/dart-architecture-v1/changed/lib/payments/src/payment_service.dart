import 'ledger.dart';

class PaymentService {
  final Ledger _ledger = Ledger();

  void charge(String orderId, int amountCents) {
    if (amountCents <= 0) {
      throw ArgumentError.value(amountCents, 'amountCents', 'must be positive');
    }
    _ledger.record(orderId, amountCents);
  }

  int paidFor(String orderId) => _ledger.balanceFor(orderId);
}
