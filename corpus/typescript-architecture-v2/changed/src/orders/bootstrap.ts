import type { DatabaseSync } from "node:sqlite";
import { InMemoryOrderRepository } from "./adapters/memory.ts";
import { SqliteOrderRepository } from "./adapters/sqlite.ts";
import type { OrderRepository } from "./ports.ts";

/** Use SQLite when the caller passes a database it owns, memory otherwise. */
export function repository(db?: DatabaseSync): OrderRepository {
  if (db === undefined) {
    return new InMemoryOrderRepository();
  }
  return new SqliteOrderRepository(db);
}
