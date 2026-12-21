/// Formats a total in cents, for example -250 as "-$2.50".
///
/// [symbol] is the currency sign, placed after any minus sign.
String formatTotal(int cents, {String symbol = r'$'}) {
  final sign = cents < 0 ? '-' : '';
  final value = cents.abs();
  return '$sign$symbol${value ~/ 100}.${(value % 100).toString().padLeft(2, '0')}';
}
