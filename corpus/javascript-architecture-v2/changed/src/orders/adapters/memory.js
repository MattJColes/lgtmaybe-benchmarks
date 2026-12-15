export class InMemoryOrderRepository {
  #orders = new Map();

  save(order) {
    this.#orders.set(order.orderId, order);
  }

  get(orderId) {
    return this.#orders.get(orderId);
  }
}
