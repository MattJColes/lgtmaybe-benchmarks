import { DuplicateOrder, type Order } from "../model.ts";
import type { OrderRepository } from "../ports.ts";

export class InMemoryOrderRepository implements OrderRepository {
  readonly #orders = new Map<string, Order>();

  add(order: Order): void {
    if (this.#orders.has(order.orderId)) {
      throw new DuplicateOrder(order.orderId);
    }
    this.#orders.set(order.orderId, order);
  }

  get(orderId: string): Order | undefined {
    return this.#orders.get(orderId);
  }
}
