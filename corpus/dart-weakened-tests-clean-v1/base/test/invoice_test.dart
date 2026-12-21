import 'package:invoice/invoice.dart';
import 'package:test/test.dart';

void main() {
  test('formats whole dollars and cents', () {
    expect(formatTotal(1083), equals(r'$10.83'));
  });

  test('puts the sign before the symbol', () {
    expect(formatTotal(-250), equals(r'-$2.50'));
  });
}
