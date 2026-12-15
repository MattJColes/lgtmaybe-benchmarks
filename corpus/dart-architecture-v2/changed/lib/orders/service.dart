import 'adapters/json_lines_file.dart';
import 'model.dart';
import 'ports.dart';

Order placeOrder(OrderRepository repository, String orderId, String customerId) {
  final order = Order(orderId, customerId, 'pending');
  try {
    repository.add(order);
  } on UniqueKeyViolation {
    throw DuplicateOrder(orderId);
  }
  return order;
}
