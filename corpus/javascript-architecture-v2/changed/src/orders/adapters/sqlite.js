import { order } from "../model.js";

/** Keeps orders in SQLite so local runs survive a restart. */
export class SqliteOrderRepository {
  #insert;
  #select;

  /** @param {import("node:sqlite").DatabaseSync} database */
  constructor(database) {
    database.exec(
      "CREATE TABLE IF NOT EXISTS orders (" +
        "order_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL, status TEXT NOT NULL)",
    );
    this.#insert = database.prepare(
      "INSERT INTO orders (order_id, customer_id, status) VALUES (?, ?, ?)",
    );
    this.#select = database.prepare(
      "SELECT order_id, customer_id, status FROM orders WHERE order_id = ?",
    );
  }

  add(placed) {
    // One INSERT is its own transaction: SQLite commits it or leaves nothing behind.
    this.#insert.run(placed.orderId, placed.customerId, placed.status);
  }

  get(orderId) {
    const row = this.#select.get(orderId);
    return row === undefined ? undefined : order(row.order_id, row.customer_id, row.status);
  }
}
