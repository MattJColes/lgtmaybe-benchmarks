/// Formats a total in cents as dollars, for example -250 as "-$2.50".
String formatTotal(int cents) {
  final sign = cents < 0 ? '-' : '';
  final value = cents.abs();
  return '$sign\$${value ~/ 100}.${(value % 100).toString().padLeft(2, '0')}';
}
