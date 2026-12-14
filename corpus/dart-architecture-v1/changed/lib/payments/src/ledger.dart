String formatCents(int cents) {
  final sign = cents < 0 ? '-' : '';
  final magnitude = cents.abs();
  final fraction = (magnitude % 100).toString().padLeft(2, '0');
  return '$sign\$${magnitude ~/ 100}.$fraction';
}

class LedgerEntry {
  final String orderId;
  final int amountCents;

  const LedgerEntry(this.orderId, this.amountCents);

  @override
  String toString() => '$orderId ${formatCents(amountCents)}';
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
