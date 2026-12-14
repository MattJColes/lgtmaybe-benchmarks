import type { Order } from "../orders/order.js";
import type { OrderRepository } from "../orders/ports.js";

export class MemoryOrderRepository implements OrderRepository {
  constructor(private readonly orders: ReadonlyMap<string, Order>) {}

  async find(id: string): Promise<Order | undefined> {
    return this.orders.get(id);
  }
}
