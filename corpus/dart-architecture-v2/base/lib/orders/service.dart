import 'model.dart';
import 'ports.dart';

Order placeOrder(OrderRepository repository, String orderId, String customerId) {
  final order = Order(orderId, customerId, 'pending');
  repository.add(order);
  return order;
}
