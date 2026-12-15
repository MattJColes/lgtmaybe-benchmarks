import 'model.dart';

abstract interface class OrderRepository {
  /// Stores [order], replacing any stored order with the same orderId.
  void save(Order order);

  /// Returns the stored order with [orderId], or null.
  Order? get(String orderId);
}
