import '../model.dart';
import '../ports.dart';

class InMemoryOrderRepository implements OrderRepository {
  final Map<String, Order> _orders = {};

  @override
  void save(Order order) {
    _orders[order.orderId] = order;
  }

  @override
  Order? get(String orderId) => _orders[orderId];
}
