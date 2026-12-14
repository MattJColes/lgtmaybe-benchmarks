import { discountFor, lineTotal } from "./pricing.js";

export function itemCount(cart) {
  return cart.items.reduce((count, item) => count + item.quantity, 0);
}

export function cartTotal(cart) {
  const subtotal = cart.items.reduce((sum, item) => sum + lineTotal(item), 0);
  return subtotal - discountFor(subtotal, itemCount(cart));
}
