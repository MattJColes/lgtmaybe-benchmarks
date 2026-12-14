import 'line_item.dart';
import 'order_totals.dart';

class OrderService {
  final Map<String, List<LineItem>> _orders = {};

  void add(String orderId, LineItem item) {
    if (item.quantity <= 0) {
      throw ArgumentError.value(item.quantity, 'quantity', 'must be positive');
    }
    _orders.putIfAbsent(orderId, () => <LineItem>[]).add(item);
  }

  List<LineItem> itemsFor(String orderId) =>
      List.unmodifiable(_orders[orderId] ?? const <LineItem>[]);

  int totalFor(String orderId) => orderTotal(itemsFor(orderId));
}
