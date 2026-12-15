import 'model.dart';
import 'ports.dart';

Order placeOrder(OrderRepository repository, String orderId, String customerId) {
  final order = Order(orderId, customerId, 'pending');
  repository.save(order);
  return order;
}

Order confirmOrder(OrderRepository repository, String orderId) {
  final order = repository.get(orderId);
  if (order == null) {
    throw StateError('unknown order $orderId');
  }
  final confirmed = order.withStatus('confirmed');
  repository.save(confirmed);
  return confirmed;
}
