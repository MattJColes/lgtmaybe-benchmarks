import { order } from "./model.js";

/** @param {import("./ports.js").OrderRepository} repository */
export function placeOrder(repository, orderId, customerId) {
  const placed = order(orderId, customerId, "pending");
  repository.save(placed);
  return placed;
}

/** @param {import("./ports.js").OrderRepository} repository */
export function confirmOrder(repository, orderId) {
  const stored = repository.get(orderId);
  if (stored === undefined) {
    throw new RangeError(`unknown order: ${orderId}`);
  }
  const confirmed = order(stored.orderId, stored.customerId, "confirmed");
  repository.save(confirmed);
  return confirmed;
}
