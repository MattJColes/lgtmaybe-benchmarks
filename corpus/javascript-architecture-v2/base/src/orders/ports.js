/**
 * @typedef {object} OrderRepository
 * @property {(order: import("./model.js").Order) => void} add
 *   Store a new order; throw DuplicateOrder if its orderId is already stored.
 * @property {(orderId: string) => (import("./model.js").Order | undefined)} get
 *   Return the stored order with `orderId`, or undefined.
 */
export {};
