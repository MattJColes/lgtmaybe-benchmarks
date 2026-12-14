import type { Order } from "./order.js";

export interface OrderRepository {
  find(id: string): Promise<Order | undefined>;
}
