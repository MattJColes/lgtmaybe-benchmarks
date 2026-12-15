class Order {
  final String orderId;
  final String customerId;
  final String status;

  const Order(this.orderId, this.customerId, this.status);
}

/// An order with this id is already stored.
class DuplicateOrder implements Exception {
  final String orderId;

  const DuplicateOrder(this.orderId);
}
