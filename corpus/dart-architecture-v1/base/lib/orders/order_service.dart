import '../payments/payments.dart';

class Order {
  final String id;
  final int totalCents;

  const Order(this.id, this.totalCents);
}

class OrderService {
  final PaymentService payments;

  OrderService(this.payments);

  void checkout(Order order) {
    payments.charge(order.id, order.totalCents);
  }

  bool isPaid(Order order) => payments.paidFor(order.id) >= order.totalCents;
}
