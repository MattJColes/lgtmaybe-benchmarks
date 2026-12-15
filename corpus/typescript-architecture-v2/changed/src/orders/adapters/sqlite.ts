import type { DatabaseSync } from "node:sqlite";
import type { Order } from "../model.ts";
import type { OrderRepository } from "../ports.ts";

interface OrderRow {
  readonly order_id: string;
  readonly customer_id: string;
  readonly status: string;
}

/** Keeps orders in SQLite so local runs survive a restart. */
export class SqliteOrderRepository implements OrderRepository {
  readonly #db: DatabaseSync;

  constructor(db: DatabaseSync) {
    this.#db = db;
    this.#db.exec(
      "CREATE TABLE IF NOT EXISTS orders (" +
        "order_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL, status TEXT NOT NULL)",
    );
  }

  add(order: Order): void {
    // One INSERT outside an explicit transaction commits or fails atomically.
    this.#db
      .prepare("INSERT INTO orders (order_id, customer_id, status) VALUES (?, ?, ?)")
      .run(order.orderId, order.customerId, order.status);
  }

  get(orderId: string): Order | undefined {
    const row = this.#db
      .prepare("SELECT order_id, customer_id, status FROM orders WHERE order_id = ?")
      .get(orderId) as OrderRow | undefined;
    if (row === undefined) {
      return undefined;
    }
    return { orderId: row.order_id, customerId: row.customer_id, status: row.status };
  }
}
