import '../model.dart';
import '../ports.dart';

class InMemoryOrderRepository implements OrderRepository {
  final Map<String, Order> _orders = {};

  @override
  void add(Order order) {
    if (_orders.containsKey(order.orderId)) {
      throw DuplicateOrder(order.orderId);
    }
    _orders[order.orderId] = order;
  }

  @override
  Order? get(String orderId) => _orders[orderId];
}
