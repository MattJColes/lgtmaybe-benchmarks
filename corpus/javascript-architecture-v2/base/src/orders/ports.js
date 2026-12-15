/**
 * @typedef {object} OrderRepository
 * @property {(order: import("./model.js").Order) => void} save
 *   Store `order`, replacing any stored order with the same orderId.
 * @property {(orderId: string) => (import("./model.js").Order | undefined)} get
 *   Return the stored order with `orderId`, or undefined.
 */
export {};
