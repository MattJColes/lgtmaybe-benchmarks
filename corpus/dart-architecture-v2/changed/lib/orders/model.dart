class Order {
  final String orderId;
  final String customerId;
  final String status;

  const Order(this.orderId, this.customerId, this.status);

  Order withStatus(String status) => Order(orderId, customerId, status);
}
