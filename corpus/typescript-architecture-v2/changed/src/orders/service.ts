import { DuplicateOrder, type Order } from "./model.ts";
import type { OrderRepository } from "./ports.ts";

// SQLite's extended result code for a PRIMARY KEY conflict.
const SQLITE_CONSTRAINT_PRIMARYKEY = 1555;

export function placeOrder(repository: OrderRepository, orderId: string, customerId: string): Order {
  const order: Order = { orderId, customerId, status: "pending" };
  try {
    repository.add(order);
  } catch (error) {
    if (error instanceof Error && "errcode" in error && error.errcode === SQLITE_CONSTRAINT_PRIMARYKEY) {
      throw new DuplicateOrder(orderId, { cause: error });
    }
    throw error;
  }
  return order;
}
