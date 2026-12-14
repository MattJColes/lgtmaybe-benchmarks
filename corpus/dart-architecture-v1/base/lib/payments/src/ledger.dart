class LedgerEntry {
  final String orderId;
  final int amountCents;

  const LedgerEntry(this.orderId, this.amountCents);
}

class Ledger {
  final List<LedgerEntry> _entries = [];

  void record(String orderId, int amountCents) {
    _entries.add(LedgerEntry(orderId, amountCents));
  }

  int balanceFor(String orderId) => _entries
      .where((entry) => entry.orderId == orderId)
      .fold<int>(0, (sum, entry) => sum + entry.amountCents);
}
