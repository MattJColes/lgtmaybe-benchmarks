import type { OrderRepository } from "../orders/ports.js";
import type { OrderRow, PgClient } from "./pg.js";

export class PgOrderRepository implements OrderRepository {
  constructor(private readonly client: PgClient) {}

  async find(id: string): Promise<OrderRow | undefined> {
    const rows = await this.client.query("SELECT * FROM orders WHERE order_id = $1", [id]);
    return rows[0];
  }
}
