import type { Order } from "../model.ts";
import type { OrderRepository } from "../ports.ts";

export class InMemoryOrderRepository implements OrderRepository {
  readonly #orders = new Map<string, Order>();

  save(order: Order): void {
    this.#orders.set(order.orderId, order);
  }

  get(orderId: string): Order | undefined {
    return this.#orders.get(orderId);
  }
}
