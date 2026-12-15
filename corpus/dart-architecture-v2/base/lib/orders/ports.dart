import 'model.dart';

abstract interface class OrderRepository {
  /// Stores a new [order]; throws [DuplicateOrder] if its orderId is already stored.
  void add(Order order);

  /// Returns the stored order with [orderId], or null.
  Order? get(String orderId);
}
