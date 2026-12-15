import { order } from "./model.js";

/** @param {import("./ports.js").OrderRepository} repository */
export function placeOrder(repository, orderId, customerId) {
  const placed = order(orderId, customerId, "pending");
  repository.add(placed);
  return placed;
}
