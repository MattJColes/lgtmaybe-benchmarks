import { InMemoryOrderRepository } from "./adapters/memory.js";
import { SqliteOrderRepository } from "./adapters/sqlite.js";

/**
 * Use SQLite when the caller passes a database it owns, memory otherwise.
 * @param {import("node:sqlite").DatabaseSync} [database]
 * @returns {import("./ports.js").OrderRepository}
 */
export function repository(database = undefined) {
  if (database === undefined) {
    return new InMemoryOrderRepository();
  }
  return new SqliteOrderRepository(database);
}
