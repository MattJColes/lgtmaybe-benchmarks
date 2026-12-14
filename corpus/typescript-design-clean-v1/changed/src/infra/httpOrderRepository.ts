import type { Order } from "../orders/order.js";
import type { OrderRepository } from "../orders/ports.js";
import type { OrdersApi } from "./ordersApi.js";

export class HttpOrderRepository implements OrderRepository {
  constructor(private readonly api: OrdersApi) {}

  find(id: string): Promise<Order | undefined> {
    return this.api.getOrder(id);
  }
}
