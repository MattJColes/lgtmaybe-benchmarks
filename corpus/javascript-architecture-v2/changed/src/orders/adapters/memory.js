import { DuplicateOrder } from "../model.js";

export class InMemoryOrderRepository {
  #orders = new Map();

  add(order) {
    if (this.#orders.has(order.orderId)) {
      throw new DuplicateOrder(order.orderId);
    }
    this.#orders.set(order.orderId, order);
  }

  get(orderId) {
    return this.#orders.get(orderId);
  }
}
