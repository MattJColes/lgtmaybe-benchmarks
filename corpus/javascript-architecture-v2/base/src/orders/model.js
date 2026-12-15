/** @typedef {{ orderId: string, customerId: string, status: string }} Order */

/** @returns {Order} */
export function order(orderId, customerId, status) {
  return Object.freeze({ orderId, customerId, status });
}

/** An order with this id is already stored. */
export class DuplicateOrder extends Error {}
