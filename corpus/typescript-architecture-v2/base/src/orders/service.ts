import type { Order } from "./model.ts";
import type { OrderRepository } from "./ports.ts";

export function placeOrder(repository: OrderRepository, orderId: string, customerId: string): Order {
  const order: Order = { orderId, customerId, status: "pending" };
  repository.save(order);
  return order;
}

export function confirmOrder(repository: OrderRepository, orderId: string): Order {
  const order = repository.get(orderId);
  if (order === undefined) {
    throw new Error(`order ${orderId} not found`);
  }
  const confirmed: Order = { ...order, status: "confirmed" };
  repository.save(confirmed);
  return confirmed;
}
