import type { OrderRow } from "../infra/pg.js";

export interface OrderRepository {
  find(id: string): Promise<OrderRow | undefined>;
}
