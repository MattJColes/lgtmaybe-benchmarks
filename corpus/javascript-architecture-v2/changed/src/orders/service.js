import { DuplicateOrder, order } from "./model.js";

// node:sqlite reports a PRIMARY KEY conflict with this extended result code.
const SQLITE_CONSTRAINT_PRIMARYKEY = 1555;

/** @param {import("./ports.js").OrderRepository} repository */
export function placeOrder(repository, orderId, customerId) {
  const placed = order(orderId, customerId, "pending");
  try {
    repository.add(placed);
  } catch (error) {
    if (error.code === "ERR_SQLITE_ERROR" && error.errcode === SQLITE_CONSTRAINT_PRIMARYKEY) {
      throw new DuplicateOrder(orderId, { cause: error });
    }
    throw error;
  }
  return placed;
}
