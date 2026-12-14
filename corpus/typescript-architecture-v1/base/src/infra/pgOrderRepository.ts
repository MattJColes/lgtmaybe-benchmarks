import type { Order } from "../orders/order.js";
import type { OrderRepository } from "../orders/ports.js";
import type { PgClient } from "./pg.js";

export class PgOrderRepository implements OrderRepository {
  constructor(private readonly client: PgClient) {}

  async find(id: string): Promise<Order | undefined> {
    const rows = await this.client.query("SELECT * FROM orders WHERE order_id = $1", [id]);
    const row = rows[0];
    if (row === undefined) {
      return undefined;
    }
    return { id: row.order_id, customerId: row.customer_ref, totalCents: row.total_cents };
  }
}
